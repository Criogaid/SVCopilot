#!/usr/bin/env python3
"""
extract_full_class_hierarchy.py - 全量 11 个类 C++ 原生方法入口与虚表逆向提取器
"""
import struct
import json
import capstone

BASE = 0x140000000
EXE_PATH = "captures/synthv-unpacked-fixed.exe"

CLASSES_AND_METHODS = {
    "Note": [
        "getPitch", "setPitch", "getOnset", "setOnset", "getDuration", "setDuration",
        "getLyrics", "setLyrics", "getPhonemes", "setPhonemes", "getAttributes", "setAttributes",
        "isDetached"
    ],
    "NoteGroup": [
        "getName", "setName", "getNumNotes", "getNote", "addNote", "removeNote",
        "setScale", "getScale"
    ],
    "NoteGroupReference": [
        "getTarget", "getParentTrack", "getTimeOffset", "setTimeOffset",
        "getPitchOffset", "setPitchOffset", "getVoice"
    ],
    "Track": [
        "getName", "setName", "getIndex", "getNumGroups", "getGroup", "addGroup",
        "removeGroup", "isBounced", "setBounced"
    ],
    "Automation": [
        "getPoints", "add", "remove", "get", "clone", "getType", "isInterpolated"
    ],
    "TimeAxis": [
        "getTempoMarkCount", "getTempoMark", "getMeterMarkCount", "getMeterMark",
        "addTempoMark", "removeTempoMark"
    ],
    "Project": [
        "getFileName", "getDuration", "getTimeAxis", "getTrackCount", "getTrack",
        "addTrack", "removeTrack", "newUndoRecord"
    ],
    "MainEditorView": [
        "setCurrentTrack", "setCurrentGroup", "getCurrentTrack", "getCurrentGroup"
    ],
    "TrackMixer": [
        "getGainDecibel", "setGainDecibel", "getPan", "setPan",
        "getFxParams", "setFxParams"
    ],
    "PlaybackControl": [
        "play", "pause", "seek", "loop", "getStatus", "getPlayhead"
    ]
}

def main():
    print("Loading unpacked PE binary...")
    with open(EXE_PATH, "rb") as f:
        data = f.read()

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True

    catalog = {}

    for cls_name, methods in CLASSES_AND_METHODS.items():
        catalog[cls_name] = {}
        for m_name in methods:
            target_str = m_name.encode("utf-8") + b"\x00"
            pos = 0
            found = False
            while True:
                pos = data.find(target_str, pos)
                if pos == -1: break
                str_va = BASE + pos
                pos += len(target_str)

                # 搜索在 .text 内对该字符串的 RIP-relative 引用
                for p in range(0x1000, 0x1200000, 1):
                    # 快速字节特征预判: 48 8d (lea)
                    if data[p-3:p] == b"\x48\x8d\x15" or data[p-3:p] == b"\x48\x8d\x05" or data[p-3:p] == b"\x4c\x8d\x05" or data[p-3:p] == b"\x4c\x8d\x15":
                        disp = struct.unpack("<i", data[p:p+4])[0]
                        next_ip = BASE + p + 4
                        if next_ip + disp == str_va:
                            # 找到了对名字字符串的引用位置 next_ip
                            # 在周围 0x80 字节内搜索 lea 到 0x1415... (closure vtable)
                            code_start = (next_ip - 0x20) - BASE
                            code = data[code_start:code_start + 0x80]
                            vtable_va = None
                            for insn in md.disasm(code, next_ip - 0x20):
                                if insn.mnemonic == "lea":
                                    op = insn.operands[1]
                                    if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                                        target = insn.address + insn.size + op.mem.disp
                                        if 0x141500000 <= target <= 0x141600000:
                                            vtable_va = target

                            if vtable_va:
                                off = vtable_va - BASE
                                slot2 = struct.unpack("<Q", data[off+16:off+24])[0]
                                inv_code = data[slot2 - BASE: slot2 - BASE + 0x40]
                                direct_c = None
                                for insn in md.disasm(inv_code, slot2):
                                    if insn.mnemonic == "call":
                                        direct_c = insn.op_str
                                        break
                                catalog[cls_name][m_name] = {
                                    "str_va": hex(str_va),
                                    "reg_site": hex(next_ip),
                                    "vtable_va": hex(vtable_va),
                                    "invoker_va": hex(slot2),
                                    "direct_c": direct_c
                                }
                                found = True
                                print(f"[{cls_name}] {m_name:20} -> vtable {hex(vtable_va)}, invoker {hex(slot2)}, C: {direct_c}")
                                break
                    if found: break
                if found: break

    out_file = "captures/full-native-methods-map.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2)
    print(f"\nDone! Extracted full native method catalog to {out_file}")

if __name__ == "__main__":
    main()
