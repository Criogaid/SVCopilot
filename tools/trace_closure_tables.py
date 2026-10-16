#!/usr/bin/env python3
"""trace_closure_tables.py — 从注册点回溯闭包表指针，读表内 .text 指针（C 入口）。

实测注册模式（MainEditorView 等 5 个注册器内）：
    call 0x140f360e0                ; 闭包 userdata 构造（虚调用克隆实现对象）
    lea rax, [rip+X]  → 静态 .rdata 闭包表 VA（每个 API 名一张表）
    mov qword [rbp-0x48], rax       ; 表指针写入闭包对象首 qword
    mov qword [rbp-0x40], rsi       ; 上下文对象
    ...
    lea rax, [rip+Y] → "apiName"
    call 0x140eee270                ; 注册

本工具对 lua-bindings-full.json 的全部 reg_site 执行：
  1. 反汇编 reg_site 前 0x100 字节
  2. 取最后一条「目标在 .rdata/.data 且不指向字符串」的 lea → 闭包表 VA
  3. 读表内 6 个 qword，落在 .text 内的记为候选 C 入口
  4. 对候选入口反汇编前 0x60 字节确认 thunk 形态

用法:
  python -X utf8 trace_closure_tables.py ../captures/synthv-unpacked-fixed.exe \
      --bindings ../captures/lua-bindings-full.json --out ../captures/closure-tables.json
"""
import argparse
import json
import sys
from pathlib import Path

import capstone

from disas_function import read_cstr

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP
# 节边界（file==RVA）：.text 约 0x1000..0x11FA000，.rdata/.data 其后到 0x2EE0000
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x11FA000
DATA_LO, DATA_HI = BASE + 0x11FA000, BASE + 0x2EE0000
TABLE_QWORDS = 6


def find_closure_table(img: bytes, md, reg_site: int, back: int = 0x100):
    """reg_site 前最后一个指向数据区非字符串的 lea 目标 = 闭包表 VA。"""
    start = reg_site - back - BASE
    code = img[start:reg_site - BASE]
    table_va = None
    table_store = None
    insns = list(md.disasm(code, BASE + start))
    for idx, insn in enumerate(insns):
        if insn.mnemonic == "lea" and len(insn.operands) == 2:
            op0, op1 = insn.operands
            if op1.type != capstone.x86.X86_OP_MEM or op1.mem.base != RIP:
                continue
            target = insn.address + insn.size + op1.mem.disp
            if not (DATA_LO <= target < DATA_HI):
                continue
            # 排除字符串（名字簇 0x14136000 附近等）
            s = read_cstr(img, target)
            if s and 3 <= len(s) <= 45:
                continue
            # 该 lea 后 4 条内应有 mov [mem], reg 存表指针
            for nxt in insns[idx + 1:idx + 5]:
                if nxt.mnemonic == "mov" and nxt.op_str.startswith(("qword ptr [rbp", "qword ptr [rsp")):
                    table_va = target
                    table_store = hex(nxt.address)
                    break
    return table_va, table_store


def read_table(img: bytes, table_va: int):
    off = table_va - BASE
    entries = []
    for i in range(TABLE_QWORDS):
        q = int.from_bytes(img[off + i * 8:off + i * 8 + 8], "little")
        ent = {"slot": i, "value": hex(q)}
        if TEXT_LO <= q < TEXT_HI:
            ent["kind"] = "text_ptr"
        elif q == 0:
            ent["kind"] = "null"
        else:
            ent["kind"] = "other"
        entries.append(ent)
    return entries


def peek_thunk(img: bytes, md, va: int, nbytes: int = 0x60):
    start = va - BASE
    texts = []
    for insn in md.disasm(img[start:start + nbytes], va):
        texts.append(f"{insn.mnemonic} {insn.op_str}".strip())
        if insn.mnemonic == "ret":
            break
    return texts


B_HEAD = bytes.fromhex("48895c2408574883ec20")  # mov[rsp+8],rbx; push rdi; sub rsp,0x20


def classify_table(img: bytes, table_va: int):
    """直挂族（形态 B）识别：slot0 =「call impl; test bl,1; je; mov edx,size; call delete」。
    返回 impl VA 或 None。"""
    off = table_va - BASE
    s0 = int.from_bytes(img[off:off + 8], "little")
    if img[s0 - BASE:s0 - BASE + len(B_HEAD)] != B_HEAD:
        return None
    for k in range(len(B_HEAD), len(B_HEAD) + 8):
        if img[s0 - BASE + k] == 0xE8:
            disp = int.from_bytes(img[s0 - BASE + k + 1:s0 - BASE + k + 5], "little", signed=True)
            return s0 + k + 5 + disp
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--bindings", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--peek", nargs="*", default=["setCurrentGroup", "setScale", "getFxParams"],
                    help="对这些名字附带 thunk 反汇编文本")
    args = ap.parse_args()
    args = ap.parse_args()
    img = args.bin.read_bytes()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    bindings = json.loads(args.bindings.read_text(encoding="utf-8"))
    out = {}
    for cls, rec in bindings.items():
        for name, mrec in rec["members"].items():
            site = int(mrec["reg_sites"][0], 16)
            table_va, store = find_closure_table(img, md, site)
            entry = {"class": cls, "name": name, "reg_site": mrec["reg_sites"][0], "name_va": mrec["name_va"]}
            if table_va:
                entry["closure_table"] = hex(table_va)
                entry["table_store_site"] = store
                tbl = read_table(img, table_va)
                entry["table"] = tbl
                text_ptrs = [t for t in tbl if t["kind"] == "text_ptr"]
                if text_ptrs and name in args.peek:
                    entry["thunk_disasm"] = peek_thunk(img, md, int(text_ptrs[0]["value"], 16))
                impl = classify_table(img, table_va)
                if impl:
                    entry["form_b_impl"] = hex(impl)
                    if name in args.peek:
                        entry.setdefault("thunk_disasm", peek_thunk(img, md, impl, nbytes=0x80))
            out.setdefault(cls, {})[name] = entry
    total = sum(len(v) for v in out.values())
    with_table = sum(1 for v in out.values() for e in v.values() if "closure_table" in e)
    with_text = sum(1 for v in out.values() for e in v.values()
                    if any(t["kind"] == "text_ptr" for t in e.get("table", [])))
    args.out.write_text(json.dumps(out, indent=1), "utf-8")
    print(f"{total} members, {with_table} closure tables found, {with_text} have .text pointers -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
