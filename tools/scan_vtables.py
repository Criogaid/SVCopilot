#!/usr/bin/env python3
"""scan_vtables.py — 全 .text 扫描「clone-thunk 五联」签名，重建 (类, 方法) → vtable 映射。

签名（实测 MainEditorView setCurrentGroup 等 132 个闭包表）：
    lea rax, [rip+X]     ; rax = 自身 vtable
    mov [rdx], rax
    mov rax, [rcx+8]
    mov [rdx+8], rax
    mov rax, rdx
    ret
即 48 8D 05 xx xx xx xx 48 89 02 48 8B 41 08 48 89 42 08 48 8B C2 C3

每个 thunk 的 lea 目标是「该 API 专属闭包表」；每个闭包表 6 个槽全指向同簇 thunk
（slot0/1 = 析构/拷贝等通用 thunk，slot2-5 = 生命周期/调用 thunk）。
本工具：
  1. 全 .text 按字节签名扫五联
  2. 对每个 thunk：lea 目标 = 闭包表；扫描表 6 槽的 thunk 簇
  3. 与 closure-tables.json 的 (类, API 名) 对上 → 输出 (类, 方法名, thunk VA, 闭包表)
  4. slot5 thunk 前找 lea → 真正的 C 实现入口

用法:
  python -X utf8 scan_vtables.py ../captures/synthv-unpacked-fixed.exe \
      --closure ../captures/closure-tables.json --out ../captures/vtable-map.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

import capstone

from disas_function import read_cstr

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP
TEXT_LO, TEXT_HI = 0x1000, 0x11FA000
# lea rax,[rip+d32]; mov [rdx],rax; mov rax,[rcx+8]; mov [rdx+8],rax; mov rax,rdx; ret
SIG_RE = re.compile(
    b"\x48\x8d\x05(?P<d>.{4})\x48\x89\x02\x48\x8b\x41\x08\x48\x89\x42\x08\x48\x8b\xc2\xc3",
    re.DOTALL,
)
import json
import sys
from pathlib import Path

import capstone

from disas_function import read_cstr

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP
TEXT_LO, TEXT_HI = 0x1000, 0x11FA000
# 48 8D 05 <disp32> 48 89 02 48 8B 41 08 48 89 42 08 48 8B C2 C3
SIG = b"\x48\x8d\x05" + b"...." + b"\x48\x89\x02\x48\x8b\x41\x08\x48\x89\x42\x08\x48\x8b\xc2\xc3"


def find_matches(img: bytes):
    """返回 [(thunk_off, vtable_va)]，.text 范围内所有签名匹配。"""
    out = []
    for m in SIG_RE.finditer(img, TEXT_LO, TEXT_HI):
        thunk_off = m.start()
        disp = int.from_bytes(m.group("d"), "little", signed=True)
        out.append((thunk_off, BASE + thunk_off + 7 + disp))  # rel32 基准 = lea 指令尾
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--closure", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    img = args.bin.read_bytes()
    closure = json.loads(args.closure.read_text(encoding="utf-8"))

    # closure_table VA -> (class, name)
    tbl_owner = {}
    for cls, members in closure.items():
        for name, e in members.items():
            if "closure_table" in e:
                tbl_owner.setdefault(int(e["closure_table"], 16), (cls, name))

    # 1) 签名扫描：thunk VA -> vtable VA
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    thunks = {}
    for thunk_off, vtable_va in find_matches(img):
        thunks[BASE + thunk_off] = vtable_va
    found = len(thunks)
    print(f"signature thunks found: {found}")

    # 2) 闭包表收录：slot0 是签名 thunk 且 lea 指回本表（slot2-5 形态各异，见 WORKLOG）
    tables = {}
    for thunk_va, vt in thunks.items():
        slots = []
        off = vt - BASE
        ok = True
        for i in range(1):
            q = int.from_bytes(img[off + i * 8:off + i * 8 + 8], "little")
            slots.append(q)
            if q not in thunks or thunks[q] != vt:
                ok = False
        q = int.from_bytes(img[off:off + 8], "little")
        # slot0 校验签名自指；slot2-5 形态各异，直接读出（见 WORKLOG）
        for i in range(1, 6):
            q2 = int.from_bytes(img[off + i * 8:off + i * 8 + 8], "little")
            slots.append(q2)
        if q not in thunks or thunks[q] != vt:
            ok = False
        if ok:
            tables[vt] = slots
    print(f"closure tables fully covered by signature thunks: {len(tables)}")

    # 3) 名字绑定 + slot5 前的 lea → 真实现
    out = {}
    for vt, (cls, name) in tbl_owner.items():
        if vt not in tables:
            continue
        slots = tables[vt]
        rec = {
            "class": cls, "name": name, "vtable": hex(vt),
            "thunks": [hex(s) for s in slots],
        }
        # slot5 thunk 反汇编 0x40 字节找 lea
        s5 = slots[5]
        impl = []
        for insn in md.disasm(img[s5 - BASE:s5 - BASE + 0x40], s5):
            impl.append(f"{insn.mnemonic} {insn.op_str}".strip())
            if insn.mnemonic == "lea" and len(insn.operands) == 2:
                op0, op1 = insn.operands
                if op1.type == capstone.x86.X86_OP_MEM and op1.mem.base == RIP:
                    t = insn.address + insn.size + op1.mem.disp
                    rec.setdefault("slot5_lea_targets", []).append(hex(t))
            if insn.mnemonic == "ret":
                break
        rec["slot5_disasm"] = impl
        out.setdefault(cls, {})[name] = rec
    total = sum(len(v) for v in out.values())
    args.out.write_text(json.dumps(out, indent=1), "utf-8")
    print(f"named bindings resolved: {total} -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
