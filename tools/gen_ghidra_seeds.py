#!/usr/bin/env python3
"""gen_ghidra_seeds.py — 生成 REA_GHIDRA_SEED_FILE 种子文件（函数定义种子）。

混淆二进制里 helper/注册器/闭包 thunk 只被间接引用，Ghidra 自动分析发现不了
（"No procedure exists"）。种子在 REA 导入前用 ReaGhidraApplySeeds.java 强制建函数。
行格式：0x<VA>\tfunction\t<name>

来源：
  1. 手工定位的核心函数（helpers/注册原语/闭包链/注册器）
  2. captures/vtable-map.json 中可信的命名绑定（形态 A slot0 自指 + 名字匹配）
  3. captures/closure-tables.json 中各表的 .text 槽指针（thunk/impl）

用法:
  python -X utf8 gen_ghidra_seeds.py --out ../captures/ghidra-seeds.txt
"""
import argparse
import json
import sys
from pathlib import Path

# 会话 1/2 手工定位的核心函数（VA 均为运行时基址 0x140000000 空间）
CORE = {
    0x140EEE270: "rea_helper_objfactory",
    0x140805450: "rea_helper_view_intern",
    0x140F43900: "rea_register_primitive",
    0x140F2DC40: "rea_binding_vector_push",
    0x140F360E0: "rea_userdata_ctor",
    0x140F08AF0: "rea_static_init_getter",
    0x1409E5710: "rea_userdata_alloc",
    0x1407E7090: "rea_vector_grow",
    0x140B972F0: "rea_reg_maineditorview",
    0x140BA7DD0: "rea_reg_trackmixer",
    0x140BB2B40: "rea_reg_pitchcurve",
    0x140BCA890: "rea_reg_objectfactory",
    0x140BCF0B0: "rea_reg_sv_namespace",
    0x140761330: "rea_shared_construct_dispatch",
    0x140B824F0: "rea_formb_impl_b824f0",
    0x140B96010: "rea_formb_impl_b96010",
    0x140B91AF0: "rea_scg_slot0",
    0x140B91B10: "rea_scg_slot1",
    0x140B91B30: "rea_scg_slot2",
    0x140B91B60: "rea_scg_slot3",
    0x140B91B80: "rea_scg_slot4",
    0x140B91B70: "rea_scg_slot5",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vtable-map", type=Path, default=Path("../captures/vtable-map.json"))
    ap.add_argument("--closure", type=Path, default=Path("../captures/closure-tables.json"))
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    seeds = dict(CORE)
    # vtable-map 的命名绑定（仅形态 A + slot0 自指的可信子集）
    if args.vtable_map.exists():
        vm = json.loads(args.vtable_map.read_text(encoding="utf-8"))
        named = vm.get("named_bindings") if isinstance(vm, dict) else None
        if isinstance(named, dict):
            for key, rec in named.items():
                if isinstance(rec, dict) and rec.get("slot0") and rec.get("name"):
                    try:
                        seeds.setdefault(int(rec["slot0"], 16), f"lua_{rec['class']}_{rec['name']}").replace(".", "_")
                    except (ValueError, KeyError):
                        pass
    # 闭包表全部 .text 槽
    if args.closure.exists():
        ct = json.loads(args.closure.read_text(encoding="utf-8"))
        for cls, members in ct.items():
            for name, e in members.items():
                for t in e.get("table", []):
                    if t.get("kind") == "text_ptr":
                        try:
                            va = int(t["value"], 16)
                        except ValueError:
                            continue
                        seeds.setdefault(va, f"lua_{cls}_{name}_slot{t['slot']}").replace(".", "_")
                if "form_b_impl" in e:
                    seeds.setdefault(int(e["form_b_impl"], 16), f"lua_{cls}_{name}_impl").replace(".", "_")
    lines = [f"0x{va:x}\tfunction\t{name}" for va, name in sorted(seeds.items())]
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} function seeds -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
