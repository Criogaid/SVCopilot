#!/usr/bin/env python3
"""disas_registration.py — 反汇编隐藏 API 的绑定注册函数，提取每个名字注册的 C 闭包地址。

模式（.text 实测）：绑定注册函数内连续出现
    lea rax, [rip+disp]      ; name 字符串
    ...
    call reg_helper          ; lua_register / luaL_setfuncs 等价物
本工具从已知 lea 引用点向上回溯函数头（对齐的 prologue 或连续 nop/cc 填充后），
线性反汇编整个函数，抽出所有 (name 字符串, C 函数 VA) 对。

用法:
  python disas_registration.py synthv-unpacked-fixed.exe --at 0x140b975a0 0x140ba803d ...
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

import capstone

BASE = 0x140000000


def find_func_start(img: bytes, off: int, max_back: int = 0x4000) -> int:
    """向上回溯函数起点：int3(cc) 填充或对齐 nop 后的第一条指令。"""
    i = off
    while i > off - max_back:
        # 常见 epilogue padding: cc cc / 90 90 90 (>=3) 后即新函数
        seg = img[i - 16:i]
        if b"\xcc\xcc\xcc" in seg or b"\x90\x90\x90" in seg:
            j = max(seg.rfind(b"\xcc\xcc\xcc"), seg.rfind(b"\x90\x90\x90"))
            return i - 16 + j + 3
        i -= 1
    return max(off - 0x2000, 0x1000)


def extract(img: bytes, at_va: int):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    off = at_va - BASE
    start = find_func_start(img, off)
    code = img[start:start + 0x3000]
    out = []
    leas = {}  # reg -> (name_va)
    for insn in md.disasm(code, BASE + start):
        m = insn.mnemonic
        if m == "lea" and len(insn.operands) == 2:
            op0, op1 = insn.operands
            if op1.type == capstone.x86.X86_OP_MEM and op1.mem.base == capstone.x86.X86_REG_RIP:
                target = insn.address + insn.size + op1.mem.disp
                s = img[target - BASE:target - BASE + 48]
                e = s.find(b"\x00")
                if 3 <= e <= 45 and re.match(rb"^[A-Za-z_][A-Za-z0-9_]{2,44}$", s[:e]):
                    leas[op0.reg] = (target, s[:e].decode())
        # call reg 或 push reg 后 call —— 记录调用点与当时已知名字 lea
        if m == "call":
            out.append((insn.address, dict(leas)))
    return start, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--at", nargs="+", required=True, help="隐藏 API 名字 lea 引用点 VA (hex)")
    args = ap.parse_args()
    img = args.bin.read_bytes()
    result = {}
    for a in args.at:
        va = int(a, 16)
        start, calls = extract(img, va)
        names = {}
        for addr, leas in calls:
            for reg, (nva, name) in leas.items():
                names.setdefault(name, []).append(hex(addr))
        result[hex(va)] = {"func_start": hex(BASE + start), "names_in_func": sorted(names)}
        print(f"== lea-site {va:#x} -> function @ {BASE + start:#x}: {sorted(names)[:20]}")
    json.dump(result, open("../captures/registration-disasm.json", "w"), indent=1)
    print("saved ../captures/registration-disasm.json")


if __name__ == "__main__":
    sys.exit(main())
