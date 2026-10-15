#!/usr/bin/env python3
"""rebuild_luareg.py — 从 synthv-studio 全内存 minidump 中重建 Lua luaL_Reg 注册表。

发现（2026-10-13 实测）：本 dump 由 dbgcore 写入，Memory64ListStream 描述符区
存在堆残留噪声；可靠做法是按 4 字节粒度扫描描述符区，同步出全部
(StartOfMemoryRange, DataSize) 对，再按 VA 聚合。

原理：
  luaL_setfuncs 消费的注册表是 C 数组：[{const char* name; lua_CFunction fn;} ... {NULL,NULL}]
  name 指向 .rdata 字符串，fn 指向解壳后 .text 代码。
  扫描主模块内存中所有 (name→rdata, fn→text) 指针对，按 8 字节连续性聚合成表，
  输出每张表的方法列表与函数 VA（可交给 Ghidra/REA 反编译）。

用法:
  python rebuild_luareg.py <dump.dmp> [--out luareg.json] [--min-methods 3]
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

IMAGE_BASE = 0x140000000
TEXT_VA, TEXT_SZ = 0x140001000, 0x11FA000      # 运行时解壳后的 .text（含壳生成的代码）
RDATA_VA, RDATA_SZ = 0x1411FB000, 0x688000     # .rdata
GTS_VA, GTS_SZ = 0x141A4E000, 0x3A7000         # .gTs（壳数据节）
MODULE_RANGES = [  # (va, size)，dbgcore dump 实测 15 段
    (0x140000000, 0x1000), (0x140001000, 0x11FA000), (0x1411FB000, 0x688000),
    (0x141883000, 0x95000), (0x141918000, 0x4000), (0x14191C000, 0x3000),
    (0x14191F000, 0x10000), (0x14192F000, 0x2000), (0x141931000, 0xE4000),
    (0x141A15000, 0x33000), (0x141A48000, 0x6000), (0x141A4E000, 0x3A7000),
    (0x141DF5000, 0x2000), (0x141DF7000, 0x10DC000), (0x142ED3000, 0xD000),
]


def resync_memory64(data: bytes, stream_rva: int, stream_size: int):
    """从含堆残留的 Memory64List 描述符区恢复连续内存链。

    滑窗扫描所有 (va, sz) 候选（va 为用户态规范地址、sz 为页倍数），
    再按 va 连续性把候选聚成链；主模块链（va 从 IMAGE_BASE 起）即目标。
    返回 (va, size, file_off)，file_off 按 dump 内数据实际存放顺序累计。"""
    hits = []
    p = stream_rva + 8
    end = stream_rva + stream_size
    while p + 12 <= end:
        va, sz = struct.unpack_from("<QI", data, p)
        if 0x10000 <= va < 0x7FFFFFFFFFF and 0 < sz <= 0x20000000 and (sz & 0xFFF) == 0:
            hits.append((p, va, sz))
        p += 4
    chains = []
    for h in hits:
        if chains and h[0] - chains[-1][-1][0] <= 16 and h[1] == chains[-1][-1][1] + chains[-1][-1][2]:
            chains[-1].append(h)
        else:
            chains.append([h])
    main_chain = next((c for c in chains if c[0][1] <= IMAGE_BASE < c[0][1] + sum(x[2] for x in c)), None)
    if main_chain is None:
        return [], chains
    # 文件偏移：链中各段在 dump 数据区是连续存放的，但起始 fo 未知；
    # 用 PE 头校验：搜每个 fo 候选下主链首段是否为 MZ。dump 数据区从 base_rva 开始，
    # 在其中定位 'MZ' + 主链 va 序列的起点。
    _, base_rva = struct.unpack_from("<II", data, stream_rva)
    fo = base_rva
    ranges = []
    for _, va, sz in main_chain:
        ranges.append((va, sz, fo))
        fo += sz
    return ranges, chains


class DumpReader:
    def __init__(self, data, ranges):
        self.data = data
        self.ranges = ranges

    def va_to_off(self, va):
        for base, sz, fo in self.ranges:
            if base <= va < base + sz:
                return fo + (va - base)
        return None

    def read(self, va, length):
        fo = self.va_to_off(va)
        if fo is None:
            return None
        return self.data[fo:fo + length]

    def read_cstr(self, va, maxlen=64):
        fo = self.va_to_off(va)
        if fo is None:
            return None
        end = self.data.find(b"\0", fo, fo + maxlen)
        if end < 0:
            return None
        s = self.data[fo:end]
        if not s or not all(0x20 <= b < 0x7F for b in s):
            return None
        return s.decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--min-methods", type=int, default=3)
    args = ap.parse_args()

    data = args.dump.read_bytes()
    # stream 9 (Memory64List) rva 从目录读：Signature(4) Version(4) NumberOfStreams(4) StreamDirectoryRva(4)
    nstreams, dir_rva = struct.unpack_from("<II", data, 8)  # Version 在 4..8，NumberOfStreams/DirRva 在 8..16
    mem64_rva = None
    mem64_size = 0
    for i in range(min(nstreams, (len(data) - dir_rva) // 12)):
        stype, rva, size = struct.unpack_from("<III", data, dir_rva + i * 12)
        if stype == 9:
            mem64_rva = rva
            mem64_size = size
    if mem64_rva is None:
        print("[luareg] no Memory64List", file=sys.stderr)
        return 1

    ranges, chains = resync_memory64(data, mem64_rva, mem64_size)
    print(f"[luareg] {len(chains)} chains; main chain {len(ranges)} ranges", file=sys.stderr)
    rd = DumpReader(data, ranges)

    # 校验主模块 PE 头在 0x140000000
    hdr = rd.read(IMAGE_BASE, 2)
    if hdr != b"MZ":
        print(f"[luareg] MZ not at {IMAGE_BASE:#x} (got {hdr})", file=sys.stderr)
        return 1

    # 1) .rdata 候选方法名 VA
    name_vas = {}
    rdata = rd.read(RDATA_VA, RDATA_SZ)
    for m in re.finditer(rb"[\x20-\x7e]{3,60}\x00", rdata):
        s = m.group()[:-1].decode()
        if re.match(r"^[a-z_][A-Za-z0-9_]{2,59}$", s):
            name_vas[RDATA_VA + m.start()] = s
    print(f"[luareg] {len(name_vas)} candidate names in .rdata", file=sys.stderr)

    # 2) 扫主模块全部段的 (name, fn) 对
    exec_lo, exec_hi = TEXT_VA, TEXT_VA + TEXT_SZ
    tables = []
    cur = []
    for base, sz, fo in ranges:
        if not (IMAGE_BASE <= base < IMAGE_BASE + 0x2F00000):
            continue
        region = data[fo:fo + sz]
        for off in range(0, len(region) - 16, 8):
            nptr, fptr = struct.unpack_from("<QQ", region, off)
            nm = name_vas.get(nptr)
            if nm is not None and exec_lo <= fptr < exec_hi:
                cur.append((base + off, nm, nptr, fptr))
            else:
                if len(cur) >= args.min_methods:
                    tables.append(cur)
                cur = []
    if len(cur) >= args.min_methods:
        tables.append(cur)

    print(f"[luareg] {len(tables)} registration tables", file=sys.stderr)
    out = []
    for t in tables:
        out.append({
            "table_va": t[0][0],
            "methods": [{"name": n, "name_va": f"{np:#x}", "fn_va": f"{fp:#x}"} for _, n, np, fp in t],
        })
    out.sort(key=lambda x: x["table_va"])
    if args.out:
        args.out.write_text(json.dumps(out, indent=1), "utf-8")
        print(f"[luareg] wrote {args.out}", file=sys.stderr)
    for t in out:
        names = [m["name"] for m in t["methods"]]
        print(f"  {t['table_va']:#x} ({len(names)}): {', '.join(names[:14])}{' ...' if len(names) > 14 else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
