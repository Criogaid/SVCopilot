#!/usr/bin/env python3
"""fix_pe_rawptrs.py — 把 carve 出的 PE 段表 PointerToRawData 修正为 file==RVA 布局。

背景：carve_pe_from_dump.py 生成的 synthv-unpacked-fixed.exe 段表里 PointerToRawData
是原始磁盘值（指向错位数据），导致 Ghidra/REA 按错误偏移加载 .text，函数全丢
（"No procedure exists at 0x140eee270"）。本脚本：
  1. 每段 PointerToRawData := VirtualAddress（file 偏移==RVA）
  2. 文件长度补到 max(VA+raw_size) 以覆盖全部段
产物：captures/synthv-unpacked-fixed.exe（原文件不动）

用法:
  python -X utf8 fix_pe_rawptrs.py ../captures/synthv-unpacked-fixed.exe --out ../captures/synthv-unpacked-fixed.exe
"""
import argparse
import struct
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    img = bytearray(args.src.read_bytes())
    pe = int.from_bytes(img[0x3c:0x40], "little")
    nsec = int.from_bytes(img[pe + 6:pe + 8], "little")
    opt = int.from_bytes(img[pe + 20:pe + 22], "little")
    off = pe + 24 + opt
    end = 0
    for i in range(nsec):
        e = off + i * 40
        vsize, vaddr, rsize, _ = struct.unpack("<IIII", img[e + 8:e + 24])
        # file==RVA：raw 指针 = VA，文件需覆盖到 VA+raw_size
        img[e + 20:e + 24] = struct.pack("<I", vaddr)
        end = max(end, vaddr + rsize)
        end = max(end, vaddr + vsize)
        name = bytes(img[e:e + 8]).rstrip(b"\x00").decode("latin1")
        print(f"{name:10} rawptr := {vaddr:#x}, file must cover {vaddr + rsize:#x}")
    if len(img) < end:
        img.extend(b"\x00" * (end - len(img)))
        print(f"padded file to {end:#x} ({end / 1024 / 1024:.1f} MiB)")
    args.out.write_bytes(img)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
