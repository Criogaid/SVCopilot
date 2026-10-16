#!/usr/bin/env python3
"""disas_window.py — 反汇编 VA 附近固定窗口（不做函数边界检测），输出结构化清单。

用于查看注册点前后文（闭包构造 + 名字 lea + 注册 call 的完整序列）。

用法:
  python -X utf8 disas_window.py synthv-unpacked-fixed.exe --at 0x140b975b6 --before 0x140 --after 0x60 --label setCurrentGroup
"""
import argparse
import json
import sys
from pathlib import Path

import capstone

from disas_function import read_cstr

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP


def disas_window(img: bytes, center_va: int, before: int, after: int):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    start = center_va - before - BASE
    code = img[start:center_va + after - BASE]
    insns = []
    for insn in md.disasm(code, BASE + start):
        entry = {"va": hex(insn.address), "text": f"{insn.mnemonic} {insn.op_str}".strip()}
        if insn.mnemonic == "lea" and len(insn.operands) == 2:
            op0, op1 = insn.operands
            if op1.type == capstone.x86.X86_OP_MEM and op1.mem.base == RIP:
                target = insn.address + insn.size + op1.mem.disp
                s = read_cstr(img, target)
                entry["lea_target"] = hex(target)
                if s and len(s) >= 2:
                    entry["str"] = s
        insns.append(entry)
    return insns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--at", required=True, help="中心 VA (hex)")
    ap.add_argument("--before", type=lambda x: int(x, 0), default=0x100)
    ap.add_argument("--after", type=lambda x: int(x, 0), default=0x40)
    ap.add_argument("--label", default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    img = args.bin.read_bytes()
    va = int(args.at, 16)
    insns = disas_window(img, va, args.before, args.after)
    for i in insns:
        line = i["va"] + "  " + i["text"]
        if "str" in i:
            line += '   ; "' + i["str"] + '"'
        print(line)
    if args.out:
        payload = {args.label or hex(va): insns}
        args.out.write_text(json.dumps(payload, indent=1), "utf-8")
        print(f"wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
