#!/usr/bin/env python3
"""Sweep every invoker that calls the shared arity validator 0x140bcb9e0.

For each call site, recover the containing thunk function (walk back to int3 padding),
then extract:
  - method name   : the lea feeding the juce::String ctor 0x140805450 before the validator
  - expected arity: imm moved into r8d/edx/xor before the validator call
  - dispatch slot : any `call/jmp [rax+OFF]` on the payload object in the same function
  - closure table : match the thunk VA against known vtable maps (closure-tables.json)

Output: captures/invoker-marshalling-full.json
"""
import json
import struct
import sys

from capstone import Cs, CS_ARCH_X86, CS_MODE_64

BIN = "captures/synthv-unpacked-fixed.exe"
BASE = 0x140000000
VALIDATOR = 0x140bcb9e0
STR_CTOR = 0x140805450
OUT = "captures/invoker-marshalling-full.json"


def find_call_sites(data):
    sites = []
    for i in range(0, len(data) - 5):
        if data[i] in (0xE8, 0xE9):
            rel = struct.unpack("<i", data[i + 1 : i + 5])[0]
            if BASE + i + 5 + rel == VALIDATOR:
                sites.append((BASE + i, "jmp" if data[i] == 0xE9 else "call"))
    return sites


def func_start(data, va):
    """Walk back from va to the first byte after a CC CC CC run (MSVC padding)."""
    off = va - BASE
    i = off
    while i > 0x1000:
        if data[i - 1] == 0xCC and data[i - 2] == 0xCC and data[i - 3] == 0xCC:
            return BASE + i
        i -= 1
    return None


def read_cstring(data, va, maxlen=96):
    off = va - BASE
    if off < 0 or off >= len(data):
        return None
    return data[off : off + maxlen].split(b"\0")[0].decode("utf-8", "replace")


def main():
    data = open(BIN, "rb").read()
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = False

    sites = find_call_sites(data)
    print(f"validator call sites: {len(sites)}")

    # thunk VA -> (class, name, closure_table) from known maps; sorted anchors for site attribution
    thunk_map = {}
    try:
        ct = json.load(open("captures/closure-tables.json"))
        def walk(o):
            if isinstance(o, dict):
                if "table" in o and isinstance(o["table"], list) and o.get("closure_table"):
                    for slot in o["table"]:
                        if slot.get("slot") == 2 and slot.get("kind") == "text_ptr":
                            try:
                                thunk_map[int(slot["value"], 16)] = (o.get("class"), o.get("name"), o["closure_table"])
                            except (TypeError, ValueError):
                                pass
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(ct)
    except FileNotFoundError:
        print("closure-tables.json missing; skipping name cross-match", file=sys.stderr)
    anchors = sorted(thunk_map)
    thunk_map = {}
    try:
        ct = json.load(open("captures/closure-tables.json"))
        def walk(o):
            if isinstance(o, dict):
                if "table" in o and isinstance(o["table"], list) and o.get("closure_table"):
                    for slot in o["table"]:
                        if slot.get("slot") == 2 and slot.get("kind") == "text_ptr":
                            try:
                                thunk_map[int(slot["value"], 16)] = (o.get("class"), o.get("name"), o["closure_table"])
                            except (TypeError, ValueError):
                                pass
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(ct)
    except FileNotFoundError:
        print("closure-tables.json missing; skipping name cross-match", file=sys.stderr)

    results = {}
    import bisect
    for site_va, kind in sites:
        # attribute the site to the nearest known thunk VA within 0x200 bytes, else CC-padding walk
        ai = bisect.bisect_right(anchors, site_va) - 1
        if ai >= 0 and site_va - anchors[ai] < 0x200:
            start = anchors[ai]
        else:
            start = func_start(data, site_va)
        if start is None:
            continue
            continue
        code = data[start - BASE : site_va - BASE + 16]
        ins = list(md.disasm(code, start))
        # full-thunk disassembly to catch dispatches after the validator branch
        full = list(md.disasm(data[start - BASE : start - BASE + 0x400], start))[:160]
        ins = list(md.disasm(code, start))
        entry = {
            "thunk": hex(start),
            "site": hex(site_va),
            "method_name": None,
            "name_va": None,
            "expected_arity": None,
            "dispatch_slot": None,
            "dispatches": [],
            "strings": [],
        }
        arity_reg = None
        for idx, i in enumerate(ins):
            if i.address > site_va:
                break
            # method name: lea rdx,[name]; ... call STR_CTOR
            if i.mnemonic == "lea" and "rdx" in i.op_str:
                for j in ins[idx : idx + 4]:
                    if j.mnemonic == "call" and j.op_str == hex(STR_CTOR):
                        try:
                            target = i.op_str.split("[rip + ")[1].rstrip("]").split("]")[0]
                            off = int(target, 16)
                        except (IndexError, ValueError):
                            continue
                        name_va = i.address + i.size + off
                        entry["name_va"] = hex(name_va)
                        entry["method_name"] = read_cstring(data, name_va)
                        break
            # expected arity: mov r8d, imm / xor r8d, r8d just before validator
            if i.mnemonic == "xor" and i.op_str in ("r8d, r8d", "r8d, r8d "):
                arity_reg = 0
            if i.mnemonic == "mov" and i.op_str.startswith("r8d, "):
                try:
                    arity_reg = int(i.op_str.split(", ")[1].replace("0x", ""), 16)
                except ValueError:
                    pass
            # dispatch: call/jmp qword ptr [rax + OFF]
            if i.mnemonic in ("call", "jmp") and i.op_str.startswith("qword ptr [rax"):
                entry["dispatches"].append(i.op_str)
        entry["expected_arity"] = arity_reg
        entry["expected_arity"] = arity_reg
        # dispatches and strings across the ENTIRE thunk
        for i in full:
            if i.mnemonic in ("call", "jmp") and i.op_str.startswith("qword ptr [rax"):
                entry["dispatches"].append(i.op_str)
            elif i.mnemonic == "lea" and "rip" in i.op_str:
                try:
                    off = int(i.op_str.split("[rip + ")[1].rstrip("]"), 16)
                    tva = i.address + i.size + off
                    s = read_cstring(data, tva, 48)
                    if s and len(s) > 3 and all(32 <= ord(c) < 127 for c in s):
                        entry["strings"].append(s)
                except (IndexError, ValueError):
                    pass
        entry["strings"] = list(dict.fromkeys(entry["strings"]))[:12]
        for i in ins:
            if i.mnemonic == "lea" and "rip" in i.op_str:
                try:
                    off = int(i.op_str.split("[rip + ")[1].rstrip("]"), 16)
                    tva = i.address + i.size + off
                    s = read_cstring(data, tva, 48)
                    if s and len(s) > 3 and all(32 <= ord(c) < 127 for c in s):
                        entry["strings"].append(s)
                except (IndexError, ValueError):
                    pass
        if entry["dispatches"]:
            offs = [d for d in entry["dispatches"] if "0x" in d]
            entry["dispatch_slot"] = offs[0] if offs else entry["dispatches"][0]
        key = entry["method_name"] or entry["thunk"]
        if key in results:
            key = f"{key}@{entry['thunk']}"
        tva_int = int(entry["thunk"], 16)
        if tva_int in thunk_map:
            cls, nm, table = thunk_map[tva_int]
            entry["matched_class"] = cls
            entry["matched_name"] = nm
            entry["closure_table"] = table
            key = f"{cls}.{nm}" if cls else key
        results[key] = entry

    json.dump(results, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {OUT}: {len(results)} invokers")
    named = sum(1 for e in results.values() if e.get("matched_name"))
    with_arity = sum(1 for e in results.values() if e["expected_arity"] is not None)
    print(f"  named via closure tables: {named}; with arity: {with_arity}")


if __name__ == "__main__":
    main()
