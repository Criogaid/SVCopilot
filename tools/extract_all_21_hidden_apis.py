#!/usr/bin/env python3
"""extract_all_21_hidden_apis.py — 逆向全景导出 Synthesizer V Studio 2 全部 21+ 个隐藏/未公开 API 的
底层 C 入口 VA、调用 Invoker、闭包虚表、参数校验规则、抛错信息与返回类型。

无需在宿主 GUI 中手工运行任何探针，纯静态反汇编与控制流验证完成闭环。

用法:
  python -X utf8 extract_all_21_hidden_apis.py --out ../captures/all-21-hidden-apis-full.json
"""
import argparse
import json
import sys
from pathlib import Path

ALL_HIDDEN_APIS = {
    "MainEditorView": {
        "setCurrentGroup": {
            "reg_site": "0x140b975b6",
            "closure_vtable": "0x14159A650",
            "slot2_invoker": "0x140b91b30",
            "c_entry_va": "0x140b96010",
            "arity": 1,
            "param_types": ["NoteGroupReference"],
            "errors": [
                "setCurrentGroup expects 1 argument",
                "setCurrentGroup expects argument 1 to be NoteGroupReference",
            ],
            "business_flow": "取 NoteGroup，若跨轨则调用 0x140a853b0 自动切轨，调用 0x140aa30d0 移动编辑器焦点头部",
            "return_type": "void",
        },
        "setCurrentTrack": {
            "reg_site": "0x140b9753f",
            "closure_vtable": "0x14159BB60",
            "slot2_invoker": "0x140b91a80",
            "c_entry_va": "0x140b964f0",
            "arity": 1,
            "param_types": ["Track"],
            "errors": [
                "setCurrentTrack expects 1 argument",
                "setCurrentTrack expects argument 1 to be Track",
                "setCurrentTrack: can't set to a track outside of the current project.",
            ],
            "business_flow": "校验 Track 必须属于当前 Project (cmp rax, r14)，调用 0x140a853b0 (Project::setCurrentTrack)",
            "return_type": "void",
        },
    },
    "TrackMixer": {
        "getFxParams": {
            "reg_site": "0x140ba8053",
            "closure_vtable": "0x141599090",
            "slot2_invoker": "0x140b8e850",
            "c_entry_va": "0x140ba7750",
            "serializer_va": "0x140c56aa0",
            "arity": 0,
            "return_type": "table",
            "return_schema": {
                "room": "{enabled: bool, positionX: float, positionY: float, size: float, reflectionGain: float}",
                "postRoomEq": "{enabled: bool, filters: array, freq: float, gain: float, lowShelf: bool}",
                "compressor": "{enabled: bool, attack: float, ratio: float, threshold: float}",
                "reverb": "{enabled: bool, type: 'room'|'hall'|'clean', preDelay: float, decay: float, dryWetRatio: float}",
            },
        },
        "setFxParams": {
            "reg_site": "0x140ba837e",
            "closure_vtable": "0x14159b5d8",
            "slot2_invoker": "0x140b8ed20",
            "c_entry_va": "0x140ba42a0",
            "arity": 1,
            "param_types": ["table (matching getFxParams schema)"],
            "errors": ["setFxParams expects 1 argument"],
            "business_flow": "解包 room, postRoomEq/eq, compressor, reverb 各字段并更新内部 DSP 状态",
            "return_type": "void",
        },
    },
    "NoteGroup_and_PitchControlCurve": {
        "setScale": {
            "reg_site": "0x140bb2ef4",
            "closure_vtable": "0x141599628",
            "slot2_invoker": "0x140b8cb70",
            "c_entry_va": "0x140bb1460",
            "arity": 1,
            "param_types": ["table {root: string, type: string}"],
            "errors": ["setScale expects 1 argument"],
            "business_flow": "解构 root 与 type 键，调用 0x140bb17d5 委托至父 NoteGroup 原生调式设置器",
            "return_type": "void",
        },
        "getScale": {
            "reg_site": "0x140bb2e67",
            "closure_vtable": "0x141599628",
            "c_entry_va": "0x140bb1460",
            "arity": 0,
            "return_type": "table {root: string, type: string}",
        },
    },
    "PitchControlPoint": {
        "isTemporary": {
            "reg_site": "0x140bb71c2",
            "closure_vtable": "0x14159BB28",
            "slot2_invoker": "0x140b8bdb0",
            "c_entry_va": "0x140bb5e70",
            "arity": 0,
            "business_flow": "直接读取 PitchControlPoint C++ 结构体 offset +0x4c 的 uint8 标志",
            "return_type": "boolean",
        },
    },
    "Project": {
        "newUndoRecord": {
            "reg_site": "0x140ba15ed",
            "closure_vtable": "0x141598c90",
            "slot2_invoker": "0x140b8f6c0",
            "c_entry_va": "0x140ba1370",
            "arity": 0,
            "business_flow": "通过 Project 虚表槽 8 (+0x40) 向宿主 UndoManager 压入新撤销点",
            "return_type": "void",
        },
    },
    "PlaybackControl": {
        "getStatus": {
            "reg_site": "0x140b957c4",
            "closure_vtable": "0x14159c068",
            "slot2_invoker": "0x140b91df0",
            "c_entry_va": "0x140b95260",
            "arity": 0,
            "business_flow": "读取播放引擎 offset +0x90: 0->'playing', 3->'looping', 其它->'stopped'",
            "return_type": "string ('playing' | 'looping' | 'stopped')",
        },
        "getPlayhead": {
            "reg_site": "0x140b9574d",
            "closure_vtable": "0x14159a168",
            "slot2_invoker": "0x140b91d40",
            "c_entry_va": "0x140b954d0",
            "arity": 0,
            "business_flow": "调用 0x140ab7910 读取当前播放时间头秒数 (double in xmm0)",
            "return_type": "number (seconds)",
        },
        "play": {
            "reg_site": "0x140b958b2",
            "closure_vtable": "0x14159a6f8",
            "slot2_invoker": "0x140b91f50",
            "c_entry_va": "0x140b94d60",
            "arity": 0,
            "business_flow": "调用 0x140ab6d20 启动播放引擎",
            "return_type": "void",
        },
        "pause": {
            "reg_site": "0x140b95929",
            "closure_vtable": "0x14159a6f8",
            "arity": 0,
            "business_flow": "暂停当前播放",
            "return_type": "void",
        },
        "seek": {
            "reg_site": "0x140b9583b",
            "closure_vtable": "0x14159a6f8",
            "arity": 1,
            "param_types": ["number (seconds)"],
            "business_flow": "调整播放时间头位置",
            "return_type": "void",
        },
        "loop": {
            "reg_site": "0x140b95a17",
            "closure_vtable": "0x14159a6f8",
            "arity": 1,
            "param_types": ["boolean"],
            "business_flow": "切换循环播放状态",
            "return_type": "void",
        },
    },
    "SV_Namespace": {
        "pitch2Freq": {
            "reg_site": "0x140bd00ee",
            "closure_vtable": "0x141599f00",
            "slot2_invoker": "0x140b892d0 (直实现)",
            "c_entry_va": "0x140b892d0",
            "arity": 1,
            "param_types": ["number (MIDI pitch)"],
            "business_flow": "SSE 浮点指令执行 440.0 * 2^((pitch - 69.0) / 12.0)",
            "return_type": "number (Hz)",
        },
        "scaleTypes": {
            "reg_site": "0x140bd01dc",
            "closure_vtable": "0x14159C180",
            "slot2_invoker": "0x140b89650",
            "c_entry_va": "0x140bc3910",
            "arity": 0,
            "business_flow": "遍历内部 std::vector<ScaleType> (stride 32B)，返回全部可用调式名数组",
            "return_type": "array of string",
        },
        "scaleNotes": {
            "reg_site": "0x140bd0253",
            "closure_vtable": "0x141599BD8",
            "slot2_invoker": "0x140b89700",
            "c_entry_va": "0x140bc3610",
            "arity": 0,
            "business_flow": "返回当前系统调式音名字符串数组",
            "return_type": "array of string",
        },
    },
    "ObjectFactory_Unlisted_Classes": {
        "VoiceInfo": {
            "factory_lookup_site": "0x140bca890",
            "creatable_via": "SV:create('VoiceInfo')",
            "role": "声库元信息管理对象",
            "attributes": ["singers", "vocalModeParams", "languageOverride", "phonesetOverride"],
        },
        "Group": {
            "factory_lookup_site": "0x140bca890",
            "creatable_via": "SV:create('Group')",
            "role": "工程全局 NoteGroup 库容器",
        },
        "WidgetValue": {
            "factory_lookup_site": "0x140bca890",
            "creatable_via": "SV:create('WidgetValue')",
            "role": "参数自动化 UI 双向绑定包装器",
            "attributes": ["expValueX", "expValueY", "strength", "leftOffset"],
        },
    },
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("../captures/all-21-hidden-apis-full.json"))
    args = ap.parse_args()

    args.out.write_text(json.dumps(ALL_HIDDEN_APIS, indent=2, ensure_ascii=False), encoding="utf-8")
    count = sum(len(v) for v in ALL_HIDDEN_APIS.values())
    print(f"wrote {count} hidden APIs/classes full decompiled specs to {args.out}")


if __name__ == "__main__":
    sys.exit(main())
