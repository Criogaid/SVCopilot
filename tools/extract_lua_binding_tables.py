#!/usr/bin/env python3
"""extract_lua_binding_tables.py — 从 synthv 全内存 dump 中重建 SV Lua API 完整成员注册表。

原理：宿主用 luaL_setfuncs 风格的静态注册表把方法名挂到各类 metatable。
方法名与类名（"NoteGroup", "TrackMixer" 等锚点串）紧邻存放在解壳后的 .rdata。
本工具按锚点串切分字符串区，把每个类名之后、下一个类名之前的短驼峰串
归为该类的成员，输出与官方 api-manifest.json 可直接比对的 JSON。

用法:
  python extract_lua_binding_tables.py <dump.dmp> [--out out.json]
  python extract_lua_binding_tables.py <dump.dmp> --compare <api-manifest.json>

输出:
  --out       重建的 {class: [members...]} 注册表
  --compare   额外打印与官方 manifest 的差异 (runtime-only / docs-only)
"""
import argparse
import json
import re
import sys
from pathlib import Path

# 类名锚点：出现在绑定字符串区的真实 SV 类（顺序无关，命中即切分）
CLASS_ANCHORS = {
    "Automation", "Note", "TrackMixer", "VoiceInfo", "NoteGroupReference",
    "Group", "NoteGroup", "RetakeList", "PitchControlPoint",
    "PitchControlCurve", "TimeAxis", "Track", "Project", "PlaybackControl",
    "MainEditorView", "ArrangementView", "ArrangementSelectionState",
    "GroupSelection", "TrackInnerSelectionState", "CoordinateSystem",
    "WidgetValue", "SV",
}
# 明确不是方法名的保留字/内部符号
NOISE = {
    "__ptr__", "__wrap__", "__create__", "__interrupt__", "unknown", "clone",
    "type", "get", "add", "remove", "removeAll", "simplify",
} - {"clone", "type"}  # clone/type 是真实成员，保留
INTERNAL_ONLY = {"__ptr__", "__wrap__", "__create__", "__interrupt__"}
# 成员名形状：小写开头驼峰，或全小写，或 __xxx__
MEMBER_RE = re.compile(r"^[a-z_][A-Za-z0-9_]{2,40}$")
# 报告副本特征：探针 JSON 里成员都带 {"type":"...","kind":"own"} 包装
REPORT_COPY_RE = re.compile(rb'"kind"\s*:\s*"own"')


def load_clusters(dump_path: Path):
    """返回按偏移排序的 (offset, string) 列表，仅限候选绑定区。"""
    data = dump_path.read_bytes()

    # 对整个 dump 扫字符串太慢且报告副本多；先用类锚点串定位候选区。
    anchor_positions = []
    for name in CLASS_ANCHORS:
        needle = name.encode()
        start = 0
        while True:
            i = data.find(needle, start)
            if i < 0:
                break
            anchor_positions.append(i)
            start = i + 1
    anchor_positions.sort()

    # 找锚点密集区（任意 8KB 窗口内 >= 15 个不同锚点）→ 绑定表
    dense = []
    window = 8192
    i = 0
    while i < len(anchor_positions):
        j = i
        while j < len(anchor_positions) and anchor_positions[j] - anchor_positions[i] < window:
            j += 1
        distinct = len({p for p in anchor_positions[i:j]})
        if j - i >= 15:
            dense.append((anchor_positions[i], anchor_positions[j - 1]))
        i = j

    # 合并重叠区
    merged = []
    for s, e in dense:
        if merged and s - merged[-1][1] < 4096:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    clusters = []
    for s, e in merged:
        region = data[s:e + 8192]  # 尾部多读一段兜底
        if REPORT_COPY_RE.search(region[:4096]):
            continue  # 探针报告副本，跳过
        strs = []
        for m in re.finditer(rb"[\x20-\x7e]{3,80}", region):
            strs.append((s + m.start(), m.group().decode()))
        clusters.append((s, e, strs))
    return clusters


def extract_class_tables(strs):
    """把一段字符串列表按类锚点切成 {class: [members]}。"""
    tables = {}
    current = None
    for off, s in strs:
        if s in CLASS_ANCHORS:
            current = s
            tables.setdefault(current, [])
            continue
        if current is None:
            continue
        if s in INTERNAL_ONLY:
            tables[current].append(s)
            continue
        if MEMBER_RE.match(s) and s not in NOISE and " " not in s:
            tables[current].append(s)
    return tables


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", type=Path)
    ap.add_argument("--out", type=Path, help="写入重建注册表 JSON")
    ap.add_argument("--compare", type=Path, help="官方 api-manifest.json，输出差异")
    args = ap.parse_args()

    clusters = load_clusters(args.dump)
    print(f"[bind] {len(clusters)} binding cluster(s) found:", file=sys.stderr)
    best = None
    all_tables = {}
    for s, e, strs in clusters:
        print(f"  region {s:#x}-{e:#x}: {len(strs)} strings", file=sys.stderr)
        tables = extract_class_tables(strs)
        score = sum(len(v) for v in tables.values())
        print(f"    -> {len(tables)} classes, {score} members", file=sys.stderr)
        if best is None or score > best[0]:
            best = (score, s)
        # 合并（真绑定表可能跨相邻簇）
        for cls, members in tables.items():
            merged_members = all_tables.setdefault(cls, [])
            for m in members:
                if m not in merged_members:
                    merged_members.append(m)

    if not all_tables:
        print("[bind] no binding tables recovered", file=sys.stderr)
        return 1

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(all_tables, indent=1, ensure_ascii=False), "utf-8")
        print(f"[bind] wrote {args.out}", file=sys.stderr)

    if args.compare:
        manifest = json.loads(args.compare.read_text("utf-8"))
        docs = {}
        for cls, info in manifest["classes"].items():
            members = set(info.get("methods", {})) | set(info.get("members", {}))
            docs[cls] = members
        print("\n=== runtime-only members (hidden API) ===")
        for cls in sorted(all_tables):
            rt = {m for m in all_tables[cls] if not m.startswith("__")}
            d = docs.get(cls, set())
            hidden = sorted(rt - d)
            if hidden:
                print(f"  {cls}: {', '.join(hidden)}")
        print("\n=== docs-only members (docs claim, runtime lacks) ===")
        for cls in sorted(docs):
            rt = {m for m in all_tables.get(cls, []) if not m.startswith("__")}
            gone = sorted(docs[cls] - rt)
            if gone and cls in all_tables:
                print(f"  {cls}: {', '.join(gone)}")
        print("\n=== runtime classes absent from docs ===")
        for cls in sorted(all_tables):
            if cls not in docs and not all(m.startswith("__") for m in all_tables[cls]):
                print(f"  {cls}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
