"""列出或删除歌曲目录里用过的试唱导出。默认只列清单，加 --apply 才删除。

  python -X utf8 -m tools.clean_renders output/歌名
  python -X utf8 -m tools.clean_renders output/歌名 --days 7 --ignore 'checked-*.json' --apply

只考虑调用日志（*.jsonl）里 sv_render 导出过的目录与文件名前缀对得上的 WAV，它们能从工程重新导出。导入的伴奏、参考和来源不明的音频不列入。
以下情况保留：
  - 最近 --days 天内改过
  - 所在目录名含交付、成品、定稿、对照、试听、deliver、final、public
  - 文件名出现在同一歌曲目录的任何 .svp、.json、.md 或 .txt 里（工程素材、交付与制作记录）。
    *.files.json 和 *.output.json 只是导出清单，不算。heldBy 列出留住文件最多的记录，
    看过确认只是清单的，用 --ignore 按文件名排除
"""

import argparse
import json
import os
import re
import time
from collections import Counter, defaultdict
from fnmatch import fnmatch
from pathlib import Path

from tools.session import export_label

KEEP_FOLDERS = ("交付", "成品", "定稿", "对照", "试听", "deliver", "final", "public")
RECORDS = {".svp", ".json", ".md", ".txt"}
# 导出时顺手存下的文件清单，只说明导出过，不算引用。
RECEIPTS = (".files.json", ".output.json")
NAME_CHARS = 1000


def names_in(text: str, stops: str) -> set[str]:
    """每个 .wav 往前取到 stops 里的字符为止。逐个定位，几百 MB 的采集表也只扫一遍。"""
    found = set()
    for match in re.finditer(r"\.wav", text, re.IGNORECASE):
        head = text[max(0, match.start() - NAME_CHARS):match.end()]
        found.add(head[max(head.rfind(c, 0, -4) for c in stops) + 1:])
    return found


def key(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def after_output(path: str) -> str | None:
    """分层前的日志写着仓库根下的 output，现在同一文件在 tuning/output 下，所以只取 output 之后的部分。"""
    parts = re.split(r"[\\/]+", path)
    places = [i for i, part in enumerate(parts) if part.casefold() == "output"]
    return key("/".join(parts[places[0] + 1:])) if places else None


def exports(folder: Path) -> set[tuple[str, str]]:
    """日志里每次成功导出的（相对 output/ 的目录，文件名前缀）。回执过长时会被截断，所以看请求。"""
    found = set()
    for log in folder.rglob("*.jsonl"):
        with log.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if '"sv_render"' not in line or '"start"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                request = event.get("args")
                if event.get("tool") != "sv_render" or "result" not in event or not isinstance(request, dict):
                    continue
                if request.get("action") == "start" and request.get("filename"):
                    place = after_output(str(request.get("destination", "")))
                    if place:
                        found.add((place, export_label(request["filename"]) + "_"))
    return found


def mentioned(folder: Path, ignore: list[str]) -> dict[str, list[str]]:
    """{工程和记录里出现过的 WAV 文件名: 提到它的记录}。宁可多留。"""
    names = defaultdict(list)
    skip = ["*" + end for end in RECEIPTS] + ignore
    for path in folder.rglob("*"):
        if path.suffix.lower() in RECORDS and not any(fnmatch(path.name, p) for p in skip) and path.is_file():
            text = path.read_text(encoding="utf-8-sig", errors="replace")
            if "\\u" in text:
                text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
            for name in {n.strip().casefold() for n in names_in(text, '"\\/<>|:*?`\n\r')}:
                names[name].append(str(path.relative_to(folder)))
    return names


def survey(folder: Path, days: float, ignore: list[str]) -> tuple[list[Path], dict[str, list[Path]], Counter]:
    folder = folder.resolve(strict=True)
    root = next((p for p in (folder, *folder.parents) if p.name.casefold() == "output"), None)
    if root is None or root == folder:
        raise ValueError(f"{folder} 需要是 output/ 下的歌曲目录")
    written, names = defaultdict(list), mentioned(folder, ignore)
    for place, prefix in exports(folder):
        written[place].append(prefix)
    limit = time.time() - days * 86400
    remove, keep, held = [], defaultdict(list), Counter()
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() != ".wav" or path.is_symlink() or not path.is_file():
            continue
        inner = path.relative_to(folder)
        if not any(export_label(path.stem).startswith(prefix)
                   for prefix in written.get(key(str(path.relative_to(root).parent)), ())):
            keep["不是日志里的导出"].append(path)
        elif any(word in part.casefold() for part in inner.parts[:-1] for word in KEEP_FOLDERS):
            keep["交付或对照目录"].append(path)
        elif path.name.casefold() in names:
            keep["工程或记录提到"].append(path)
            held.update(names[path.name.casefold()])
        elif path.stat().st_mtime > limit:
            keep["最近改过"].append(path)
        else:
            remove.append(path)
    return remove, keep, held


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--days", type=float, default=3, help="保留最近几天内的导出，默认 3")
    parser.add_argument("--ignore", action="append", default=[], metavar="GLOB", help="不算引用的记录文件名，可重复")
    parser.add_argument("--apply", action="store_true", help="删除清单里的文件，不进回收站")
    args = parser.parse_args()
    try:
        if not args.days >= 0:
            raise ValueError("--days 不能为负")
        remove, keep, held = survey(args.folder, args.days, args.ignore)

        def gigabytes(paths):
            return round(sum(p.stat().st_size for p in paths) / 2 ** 30, 2)

        total = gigabytes(remove)
        for path in remove:
            print(path)
        print(json.dumps({"applied": args.apply, "files": len(remove), "GB": total,
                          "kept": {why: {"files": len(p), "GB": gigabytes(p)} for why, p in keep.items()}, "heldBy": dict(held.most_common(8))},
                         ensure_ascii=False))
        if args.apply:
            for path in remove:
                path.unlink()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"清理未完成：{exc}\n")


if __name__ == "__main__":
    main()
