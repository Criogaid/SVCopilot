#!/usr/bin/env python3
"""extract_bound_functions.py — 从逐名字注册循环中抽出 (API 名, 注册调用点) 与上下文闭包构造。

实测注册形态（MainEditorView 注册器 0x140b972f0 等）：
    lea rax, [rip+name_str]
    mov [rbp+X], rax            ; 名字入栈结构
    lea r8, [rbp+X]
    mov rdx, rbx                ; 对象/表
    lea rcx, [rbp+Y]
    call 0x140eee270            ; 逐名字注册 helper
闭包 C 函数在本函数更早处构造（call 0x140f360e0 / 0x140f08af0 产出的 userdata 内），
静态无法直接拿到 C 入口，但 (名字, 注册点 VA) 已可锚定；配合运行时可再取 fn 地址。

用法:
  python extract_bound_functions.py synthv-unpacked-fixed.exe \
      --func 0x140b972f0=MainEditorView 0x140ba7dd0=TrackMixer ...
输出 ../captures/lua-bindings-full.json:
  {class: {register_fn, helper, members: {name: {name_va, reg_site}}}}
"""
import argparse
import json
import re
import sys
from pathlib import Path

import capstone

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP


def is_name(img, target):
    s = img[target - BASE:target - BASE + 48]
    e = s.find(b"\x00")
    if 3 <= e <= 45 and re.match(rb"^[A-Za-z_][A-Za-z0-9_]{2,44}$", s[:e]):
        return s[:e].decode(), target
    return None


def extract(img, func_va):
    """扫整个注册函数，抽 (name, name_va, 注册 call 点)。"""
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    start = func_va - BASE
    code = img[start:start + 0x4000]
    members = {}
    pending = None  # 最近一次指向 .rdata 名字串的 lea
    helper_calls = {}
    for insn in md.disasm(code, func_va):
        if insn.address - BASE > start + 0x3ff0:
            break
        if insn.mnemonic == "lea" and len(insn.operands) == 2:
            op0, op1 = insn.operands
            if op1.type == capstone.x86.X86_OP_MEM and op1.mem.base == RIP:
                target = insn.address + insn.size + op1.mem.disp
                rva = target - BASE
                if rva >= 0x11FB000:  # 数据区
                    hit = is_name(img, target)
                    if hit:
                        pending = hit
                elif pending is None:
                    pass
        elif insn.mnemonic == "call" and pending is not None:
            # 名字 lea 之后第一个 call 即注册/闭包构造点
            if len(insn.operands) == 1 and insn.operands[0].type == capstone.x86.X86_OP_IMM:
                site = insn.operands[0].imm
                name, name_va = pending
                rec = members.setdefault(name, {"name_va": hex(name_va)})
                rec.setdefault("reg_sites", []).append(hex(insn.address))
                helper_calls.setdefault(hex(site), 0)
                helper_calls[hex(site)] += 1
                pending = None
    # 主 helper = 被调用最多的直接 call 目标
    helper = max(helper_calls, key=helper_calls.get) if helper_calls else None
    return members, helper, helper_calls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--func", nargs="+", required=True, help="VA=ClassName")
    ap.add_argument("--out", type=Path, default=Path("../captures/lua-bindings-full.json"))
    args = ap.parse_args()
    img = args.bin.read_bytes()
    out = {}
    for spec in args.func:
        va_s, label = spec.split("=")
        va = int(va_s, 16)
        members, helper, calls = extract(img, va)
        out[label] = {"register_fn": hex(va), "helper": helper, "helper_calls": calls, "members": members}
        print(f"{label}: {len(members)} members, helper={helper}, distinct call targets={len(calls)}")
    args.out.write_text(json.dumps(out, indent=1), "utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
