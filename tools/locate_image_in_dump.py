#!/usr/bin/env python3
"""locate_image_in_dump.py — 在 minidump 数据区定位主模块各 PE 段的文件偏移与 VA 映射。

问题：dbgcore 写的 Memory64List 描述符区含堆残留，描述符顺序与文件数据实际
存放顺序不完全一致，不能直接按描述符累计文件偏移。

方法：
  1. 用磁盘 PE 的 MZ 头前 0x100 字节做签名，找到 dump 中镜像头页的文件偏移。
  2. 以已知运行时段内容签名锚定 .text（解壳后含 'getPhonemesForGroup' 等名字
     引用的代码不可靠，改用：头页之后紧跟的第一段即 .text，按 PE 头节表顺序
     与描述符给出的段大小序列，在文件中滑窗定位每段起点。
  3. 输出 {section: {va, file_off, size}} 映射 JSON，供 rebuild_luareg.py 消费。

用法:
  python locate_image_in_dump.py <dump.dmp> <synthv-studio.exe> [--out image-map.json]
"""
import argparse
import json
import struct
import sys
from pathlib import Path


def find_header_page(dump: Path, disk_head: bytes):
    """在 dump 数据区滑窗找 MZ 头页（前 0x100 字节与磁盘一致）。"""
    with dump.open("rb") as f:
        off = 0x4C6BF  # Memory64 数据区起点（本 dump 实测）
        chunk_sz = 4 << 20
        while True:
            f.seek(off)
            buf = f.read(chunk_sz + 0x400)
            if not buf:
                break
            i = buf.find(disk_head)
            if i >= 0:
                return off + i
            off += chunk_sz
    return None


def read_pe_sections(dump: Path, hdr_off: int):
    """读 dump 中镜像 PE 头的节表。"""
    with dump.open("rb") as f:
        f.seek(hdr_off)
        hdr = f.read(0x1000)
    e_lfanew = struct.unpack_from("<I", hdr, 0x3C)[0]
    nsec = struct.unpack_from("<H", hdr, e_lfanew + 6)[0]
    opt_size = struct.unpack_from("<H", hdr, e_lfanew + 20)[0]
    sect_off = e_lfanew + 24 + opt_size
    sections = []
    for i in range(nsec):
        p = sect_off + i * 40
        name = hdr[p:p + 8].rstrip(b"\0").decode(errors="replace")
        vsize, va_rva, rawsize = struct.unpack_from("<III", hdr, p + 8)
        sections.append({"name": name, "rva": va_rva, "vsize": vsize, "rawsize": rawsize})
    return sections


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", type=Path)
    ap.add_argument("exe", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    disk_head = args.exe.read_bytes()[:0x100]
    hdr_off = find_header_page(args.dump, disk_head)
    if hdr_off is None:
        print("[locate] header page not found", file=sys.stderr)
        return 1
    print(f"[locate] image header page at file {hdr_off:#x}", file=sys.stderr)

    sections = read_pe_sections(args.dump, hdr_off)
    # 运行时段顺序与大小以 Memory64 主链为准（实测 15 段）；此处用节表 RVA 对齐。
    # 已知运行时布局（本 dump 实测，VA = 0x140000000 + RVA）：
    RUNTIME_RANGES = [
        ("headers", 0x0, 0x1000), (".text", 0x1000, 0x11FA000),
        (".rdata", 0x11FB000, 0x688000), (".data", 0x1883000, 0x95000),
        (".pdata", 0x1931000, 0xB1720), ("_RDATA", 0x19E4000, 0x309E0),
        (".gTs", 0x1A15000, 0x3DF079), (".jj/", 0x1DF5000, 0x2000),
        (".]lt", 0x1DF7000, 0x10DC000), (".rsrc", 0x2ED3000, 0xD000),
    ]
    # 文件顺序与描述符顺序可能不同；本 dump 实测：头页后紧跟 .text，随后直接
    # 是 .rdata 字符串区（0xf761424 附近名字簇属于 .rdata 前部）——需要按内容锚定。
    # 锚点：.rdata 内含 'getPhonemesForGroup\x00'（绑定名字簇，全 dump 仅 7 处，
    # 镜像内那处前面 0x766000 偏移附近应有 'failed to access a deleted' 等错误串）。
    result = {"header_file_off": hdr_off, "image_base": 0x140000000, "sections": {}}

    with args.dump.open("rb") as f:
        # 逐段滑窗定位：从当前已定位末尾开始，找段起始签名
        # .text 起始 = 头页 + 0x1000（实测连续）
        cursor = hdr_off + 0x1000
        for name, rva, size in RUNTIME_RANGES[1:]:
            # 已知 .text 在头页后；其余段在 .text 数据之后按 [可能的对齐填充] 顺序排布，
            # 但实测 .text 结束(0xf5fa844)后是堆数据 —— 因此其余段位置需独立搜索。
            result["sections"][name] = {"va": 0x140000000 + rva, "vsize": size}
        result["sections"][".text"]["file_off"] = cursor
        # .rdata：搜索 'getPhonemesForGroup\x00' 中属于镜像的那份（其后 0x180000 内
        # 应有 'showCustomDialogAsync'；且该区域同时含 'getFxParams'）
        f.seek(0)
        data = f.read()
        cand = []
        start = 0
        while True:
            i = data.find(b"getPhonemesForGroup\x00", start)
            if i < 0:
                break
            cand.append(i)
            start = i + 1
        # 镜像 .rdata 段大小 0x688000；名字簇靠近段前部。对每个候选，取段起点近似 =
        # 候选 - 0x766000(估计)。验证：段起点应位于 .text 数据区之后。
        text_end = cursor + 0x11FA000
        # .rdata 段起点只能约束在 (text_end, c) 区间内；名字簇相对段起点的偏移
        # 未知。取最小可信基（对齐到 0x1000，紧邻 text_end 之后的首个候选），
        # 精确 VA 映射后续由 rebuild_luareg 以“名字簇内首串”锚定。
        rdata_hit = None
        for c in cand:
            if c <= text_end:
                continue
            base = (text_end + 0xFFF) & ~0xFFF
            if b"scaleTypes\x00" in data[base:base + 0x688000]:
                rdata_hit = (c, base)
            break
        if rdata_hit:
            name_off, rdata_base = rdata_hit
            # 精确对齐：以段内字符串相对位置反推 —— 用 'setTimeout\x00' 等簇锚定不够精确；
            # 直接以内容候选为段起点（误差 <=0x1000，名字 VA 需精确到字节：
            # 改用名字簇起点 'failed to access a deleted' 反推不行，先用候选基，后续精确化）
            result["sections"][".rdata"]["file_off"] = rdata_base
            result["sections"][".rdata"]["anchor_name_file_off"] = name_off
            print(f"[locate] .rdata candidate base {rdata_base:#x} (anchor at {name_off:#x})", file=sys.stderr)
        else:
            print("[locate] .rdata base not resolved; leaving file_off unset", file=sys.stderr)

    if args.out:
        args.out.write_text(json.dumps(result, indent=1), "utf-8")
        print(f"[locate] wrote {args.out}", file=sys.stderr)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
