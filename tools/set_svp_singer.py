#!/usr/bin/env python3
"""set_svp_singer.py — 离线/批量修改 Synthesizer V .svp 工程文件中的音轨歌手（Voicebank Database）。

Synthesizer V 的 Lua 脚本沙箱未导出运行时 setSinger API。
在自动化工作流（如 SVCopilot）中，修改歌手的最高效确定性方案为直接重写 .svp 工程文件。

用法:
  python set_svp_singer.py <project.svp> --track 0 --singer "SOLARIA" --lang "english" --phoneset "arpabet" --out modified.svp
"""
import argparse
import json
import sys
from pathlib import Path


def update_singer(svp_path: Path, track_idx: int, singer_name: str, language: str = None, phoneset: str = None, out_path: Path = None):
    with open(svp_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    tracks = data.get("tracks", [])
    if track_idx < 0 or track_idx >= len(tracks):
        print(f"Error: track index {track_idx} out of range (total tracks: {len(tracks)})")
        return False

    target_track = tracks[track_idx]
    main_ref = target_track.setdefault("mainRef", {})
    db = main_ref.setdefault("database", {})

    old_singer = db.get("name", "(None)")
    db["name"] = singer_name
    if language:
        db["language"] = language
    if phoneset:
        db["phoneset"] = phoneset

    # 同时更新该轨道下所有非 main 的组引用（如果存在）
    for gref in target_track.get("groups", []):
        gdb = gref.setdefault("database", {})
        gdb["name"] = singer_name
        if language:
            gdb["language"] = language
        if phoneset:
            gdb["phoneset"] = phoneset

    out = out_path or svp_path
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Track [{track_idx}] '{target_track.get('name')}': Singer '{old_singer}' -> '{singer_name}'")
    print(f"Saved to {out}")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("svp", type=Path, help=".svp 工程文件路径")
    ap.add_argument("--track", type=int, default=0, help="目标音轨索引 (0-based)")
    ap.add_argument("--singer", type=str, required=True, help="目标歌手名称 (如 'SOLARIA', 'Kevin', 'Mai')")
    ap.add_argument("--lang", type=str, default=None, help="目标语种 (如 'english', 'japanese', 'mandarin')")
    ap.add_argument("--phoneset", type=str, default=None, help="音素表 (如 'arpabet', 'romaji')")
    ap.add_argument("--out", type=Path, default=None, help="输出文件路径 (缺省则覆盖源文件)")
    args = ap.parse_args()

    if not args.svp.exists():
        print(f"File not found: {args.svp}")
        return 1

    success = update_singer(args.svp, args.track, args.singer, args.lang, args.phoneset, args.out)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
