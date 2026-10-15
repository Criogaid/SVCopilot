#!/usr/bin/env python3
"""list_installed_singers.py — 扫描与解析当前系统上全部可用 Synthesizer V 声库（Singers）元数据。

读取路径:
  %APPDATA%\Dreamtonics\Synthesizer V Studio 2\databases\meta\*.json

供 Native MCP Server 的 sv_list_available_singers 工具使用。

用法:
  python list_installed_singers.py [--out ../captures/available-singers.json]
"""
import argparse
import glob
import json
import os
import sys
from pathlib import Path


def scan_singers():
    meta_dir = os.path.expandvars(r"%APPDATA%\Dreamtonics\Synthesizer V Studio 2\databases\meta")
    pattern = os.path.join(meta_dir, "*.json")
    files = glob.glob(pattern)

    singers = []
    seen_names = set()

    for fpath in files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                d = json.load(f)
            name = d.get("name")
            if not name or name in seen_names:
                continue
            seen_names.add(name)
            singers.append({
                "name": name,
                "vendor": d.get("vendor", "Unknown"),
                "languages": d.get("languages", []),
                "pitchRange": d.get("pitchRange", "Unknown"),
                "genres": d.get("genres", []),
                "isTrialable": d.get("isTrialable", False),
                "isDownloadAvailable": d.get("isDownloadAvailable", False),
                "meta_uuid": Path(fpath).stem,
            })
        except Exception as e:
            continue

    singers.sort(key=lambda s: s["name"].lower())
    return singers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("../captures/available-singers.json"))
    args = ap.parse_args()

    singers = scan_singers()
    print(f"Scanned {len(singers)} unique voicebanks/singers from metadata cache:")
    for s in singers[:15]:
        langs = "/".join(s["languages"])
        print(f"  - {s['name']:<18} ({s['vendor']}) - {langs} [{s['pitchRange']}]")
    if len(singers) > 15:
        print(f"  ... and {len(singers) - 15} more.")

    args.out.write_text(json.dumps(singers, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote full catalog to {args.out}")


if __name__ == "__main__":
    sys.exit(main())
