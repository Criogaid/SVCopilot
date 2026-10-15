#!/usr/bin/env python3
"""Resolve runtime vtables of Lua closure payloads by heap-scanning the full memory dump.

The 24-byte binding entries stored on the Lua heap are {qword vtable, qword payload, ...}.
Given a static closure vtable VA (e.g. 0x14159b9d8 for SV:finish), scan the dump for that
qword, treat the FOLLOWING qword as the shared environment-object pointer, dereference the
environment object's own vtable (valid .rdata VA inside the unpacked image), and dump the
requested vtable slots as function VAs resolved against the unpacked PE.

Usage:
  python -X utf8 tools/resolve_env_vtable.py --vtable 0x14159b9d8 --slots 0x30,0x38,0x40
"""
import argparse
import json
import struct

DUMP = "captures/memdump/synthv-full.dmp"
BASE = 0x140000000


def build_va_map(dump_path):
    with open(dump_path, "rb") as f:
        hdr = f.read(32)
        signature, version, n_streams, rva_streams = struct.unpack("<IIII", hdr[:16])
        f.seek(rva_streams)
        dirs = f.read(n_streams * 12)
    streams = []
    for i in range(n_streams):
        vt, sz, rva = struct.unpack("<III", dirs[i * 12 : i * 12 + 12])
        streams.append((vt, rva, sz))
    mem64 = next((rva for vt, rva, sz in streams if vt == 9), None)
    va_map = []
    with open(dump_path, "rb") as f:
        f.seek(mem64)
        rngs, rva_base = struct.unpack("<QQ", f.read(16))
        desc = f.read(rngs * 16)
        off = rva_base
        for i in range(rngs):
            start_va, size = struct.unpack("<QQ", desc[i * 16 : i * 16 + 16])
            va_map.append((start_va, size, off))
            off += size
    return va_map


def va_to_off(va_map, va):
    for start_va, size, off in va_map:
        if start_va <= va < start_va + size:
            return off + (va - start_va)
    return None


def read_at(f, va_map, va, n):
    off = va_to_off(va_map, va)
    if off is None:
        return None
    f.seek(off)
    return f.read(n)


def read_qword(f, va_map, va):
    b = read_at(f, va_map, va, 8)
    return struct.unpack("<Q", b)[0] if b and len(b) == 8 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vtable", required=True, help="static closure vtable VA, hex")
    ap.add_argument("--slots", default="0x30,0x38,0x40", help="payload vtable slots to resolve")
    ap.add_argument("--dump", default=DUMP)
    ap.add_argument("--out", default="captures/env-vtable-resolve.json")
    args = ap.parse_args()

    vt = int(args.vtable, 16)
    slots = [int(s, 16) for s in args.slots.split(",")]
    needle = struct.pack("<Q", vt)

    va_map = build_va_map(args.dump)
    f = open(args.dump, "rb")

    payloads = []
    chunk_sz = 1 << 24
    overlap = 8
    pos = 0
    prev_tail = b""
    while True:
        chunk = f.read(chunk_sz)
        if not chunk:
            break
        buf = prev_tail + chunk
        start = 0
        while True:
            i = buf.find(needle, start)
            if i < 0:
                break
            if i + 16 <= len(buf):
                payload = struct.unpack("<Q", buf[i + 8 : i + 16])[0]
                payloads.append((pos - len(prev_tail) + i, payload))
            start = i + 1
        pos += len(chunk)
        prev_tail = chunk[-overlap:]
    print(f"found {len(payloads)} raw occurrences of {hex(vt)}")

    results = {}
    seen = set()
    for off, payload in payloads:
        if payload in seen or payload < 0x10000 or payload & 7:
            continue
        seen.add(payload)
        pv = read_qword(f, va_map, payload)
        if pv is None or not (0x141000000 <= pv < 0x141c00000):
            continue
        entry = {"payload": hex(payload), "payload_vtable": hex(pv), "slots": {}}
        for s in slots:
            fn = read_qword(f, va_map, pv + s)
            if fn and 0x140000000 <= fn < 0x142000000:
                entry["slots"][hex(s)] = hex(fn)
        results.setdefault(entry["payload_vtable"], entry)

    json.dump(results, open(args.out, "w"), indent=1)
    for pv, entry in results.items():
        print(f"payload {entry['payload']} vtable {pv} slots: {entry['slots']}")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
