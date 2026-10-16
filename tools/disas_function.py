#!/usr/bin/env python3
"""disas_function.py — 从精确函数头 VA 线性反汇编单个函数，结构化输出。

用途：helper（0x140eee270/0x140805450）、闭包构造器（0x140f360e0/0x140f08af0）
等已定位函数的语义分析。输出每条指令 + 所有 call 目标 + 所有 rip-relative lea 目标
（字符串自动解码），JSON 落盘。

终止条件：连续 3 条 int3/边界，或 `ret` 后紧跟 int3/nop 填充，或达 max_bytes。

用法:
  python -X utf8 disas_function.py synthv-unpacked-fixed.exe \
      --at 0x140eee270=helper_objfactory 0x140805450=helper_view --out ../captures/func-disasm.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

import capstone

BASE = 0x140000000
RIP = capstone.x86.X86_REG_RIP


def read_cstr(img: bytes, va: int, maxlen: int = 96) -> str | None:
    off = va - BASE
    if off < 0 or off >= len(img):
        return None
    s = img[off:off + maxlen]
    e = s.find(b"\x00")
    if e < 0:
        return None
    try:
        t = s[:e].decode("utf-8")
    except UnicodeDecodeError:
        return None
    if t and all(32 <= ord(c) < 127 for c in t):
        return t
    return None


def disas_function(img: bytes, va: int, max_bytes: int = 0x2000):
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    start = va - BASE
    code = img[start:start + max_bytes]
    insns = []
    calls = []
    leas = []
    last_was_ret = False
    for insn in md.disasm(code, va):
        entry = {
            "va": hex(insn.address),
            "bytes": insn.bytes.hex(),
            "text": f"{insn.mnemonic} {insn.op_str}".strip(),
        }
        # rip-relative lea：解析目标，字符串则内联解码
        if insn.mnemonic == "lea" and len(insn.operands) == 2:
            op0, op1 = insn.operands
            if op1.type == capstone.x86.X86_OP_MEM and op1.mem.base == RIP:
                target = insn.address + insn.size + op1.mem.disp
                s = read_cstr(img, target)
                entry["lea_target"] = hex(target)
                if s and len(s) >= 2:
                    entry["str"] = s
                leas.append({"site": hex(insn.address), "target": hex(target), "str": s})
        if insn.mnemonic == "call" and insn.operands and insn.operands[0].type == capstone.x86.X86_OP_IMM:
            calls.append({"site": hex(insn.address), "target": hex(insn.operands[0].imm)})
        insns.append(entry)
        # 终止：ret 后跟填充，或连续 int3
        if insn.mnemonic in ("ret", "jmp") and last_was_ret:
            insns.pop()
            break
        last_was_ret = insn.mnemonic in ("ret",)
        if insn.mnemonic == "int3":
            pad = img[insn.address - BASE:insn.address - BASE + 8]
            if pad[:3] == b"\xcc\xcc\xcc":
                insns.pop()
                break
        if len(insns) > 4000:
            break
    return insns, calls, leas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bin", type=Path)
    ap.add_argument("--at", nargs="+", required=True, help="VA=label 函数头")
    ap.add_argument("--max-bytes", type=lambda x: int(x, 0), default=0x2000)
    ap.add_argument("--out", type=Path, default=Path("../captures/func-disasm.json"))
    args = ap.parse_args()
    img = args.bin.read_bytes()
    out = {}
    for spec in args.at:
        va_s, label = spec.split("=")
        va = int(va_s, 16)
        insns, calls, leas = disas_function(img, va, args.max_bytes)
        call_counts = {}
        for c in calls:
            call_counts[c["target"]] = call_counts.get(c["target"], 0) + 1
        out[label] = {
            "func_va": hex(va),
            "insn_count": len(insns),
            "calls": calls,
            "call_target_counts": call_counts,
            "leas": leas,
            "insns": insns,
        }
        top = sorted(call_counts.items(), key=lambda kv: -kv[1])[:8]
        print(f"{label} @ {va:#x}: {len(insns)} insns, top calls: {top}")
    args.out.write_text(json.dumps(out, indent=1), "utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
