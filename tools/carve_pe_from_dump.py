#!/usr/bin/env python3
"""carve_pe_from_dump.py — 从全内存 dump 中整体切出主模块解壳镜像，重建可加载 PE。

前提（locate_image_in_dump.py 实证）：主模块 15 个内存段在 dump 数据区连续存放，
起始 file 0xe3ff844（VA 0x140000000），总跨度 0x2EE0000（46.9MB）。
切出后 file 内偏移 == RVA，把磁盘 PE 的节表 PointerToRawData 改成 RVA、
SizeOfRawData 对齐 VSize，即得 Ghidra 可加载的"运行时 PE"。

用法:
  python carve_pe_from_dump.py <dump.dmp> <disk.exe> --out synthv-unpacked-fixed.exe
"""
import argparse
import json
import struct
import sys
from pathlib import Path

IMAGE_FILE_OFF = 0xE3FF844
IMAGE_SPAN = 0x2EE0000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", type=Path)
    ap.add_argument("exe", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--map", type=Path, default=Path("captures/image-map.json"))
    args = ap.parse_args()

    with args.dump.open("rb") as f:
        f.seek(IMAGE_FILE_OFF)
        img = bytearray(f.read(IMAGE_SPAN))
    if len(img) != IMAGE_SPAN:
        print(f"[carve] short read {len(img):#x}", file=sys.stderr)
        return 1
    if img[:2] != b"MZ":
        print("[carve] no MZ at carve start", file=sys.stderr)
        return 1

    e = struct.unpack_from("<I", img, 0x3C)[0]
    nsec = struct.unpack_from("<H", img, e + 6)[0]
    opt_size = struct.unpack_from("<H", img, e + 20)[0]
    sect_off = e + 24 + opt_size
    patched = []
    for i in range(nsec):
        p = sect_off + i * 40
        name = img[p:p + 8].rstrip(b"\0").decode(errors="replace")
        vsize, va_rva, rawsize = struct.unpack_from("<III", img, p + 8)
        raw_aligned = (vsize + 0xFFF) & ~0xFFF
        # 运行时 PE：file 偏移 == RVA
        struct.pack_into("<II", img, p + 16, va_rva, raw_aligned)  # PointerToRawData, SizeOfRawData
        struct.pack_into("<I", img, p + 8, vsize)  # VirtualSize 不变
        patched.append((name, va_rva, vsize, raw_aligned))
    for row in patched:
        print(f"  {row[0]:10s} RVA {row[1]:#9x} VSize {row[2]:#9x}", file=sys.stderr)

    args.out.write_bytes(img)
    print(f"[carve] wrote {args.out} ({len(img)/1048576:.1f} MB)", file=sys.stderr)

    # 校验：.rdata 内已知名字的 VA 反推
    anchor = img.find(b"getPhonemesForGroup\x00")
    print(f"[carve] getPhonemesForGroup at RVA {anchor:#x} -> VA {0x140000000 + anchor:#x}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
