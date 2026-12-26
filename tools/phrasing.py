"""列出 .svp 里每条人声轨的断句与换气：连着唱多久、哪里没有断开、换气音放了多少、哪些音会被宿主丢掉、哪些句尾会被切断。只读文件。

  python -X utf8 -m tools.phrasing 我们的.svp --track 主唱

每条轨一行 JSON，时间都是工程秒。
"""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path
from statistics import median
from typing import NamedTuple

from tools.harmony import Note, after, sung
from tools.project_diff import Project

# 空隙不到 BREAK 秒的音算连着唱；换气音总会断开。连唱超过 LONG 秒的列出歌词。
BREAK = 0.1
LONG = 6.0
# 不到 TINY 秒的空隙听不出停顿，多半是取整或拖动留下的。不短于 REST 秒的空隙容得下一次换气。
TINY = 0.05
REST = 0.3
# 换气音之后 NEXT 秒内有音才算为下一句吸气，再远的是单独放的气声。
NEXT = 1.0
# 宿主按工程时间每 BLOCK 秒一块合成，分组结束后再过 MARGIN 秒所在的那一块是最后一块。
# 最后一个音收尾不到 TAIL 秒就到了这一块的末尾，会听出切断。实测见 docs/sv-lua-api.md。
BLOCK = 0.5
MARGIN = 0.05
TAIL = 0.17


class Breath(NamedTuple):
    start: float
    stop: float


def scan(project: Project, track: str) -> tuple[list[Breath], list[list]]:
    """换气音，以及同一组里互相重叠的音。跨组的重叠宿主照常合成，不列。"""
    breaths, dropped = [], []
    for ref, group in project.references(project.tracks[track]).values():
        if ref.get("mute") or ref["isInstrumental"]:
            continue
        last = None
        for n in sorted(group["notes"], key=lambda n: n["onset"]):
            onset = n["onset"] + ref["blickOffset"]
            end = onset + n["duration"]
            if n["lyrics"].strip() == "br":
                breaths.append(Breath(project.seconds(onset), project.seconds(end)))
            if last and onset < last[0]:
                over = project.seconds(min(last[0], end)) - project.seconds(onset)
                dropped.append([round(project.seconds(onset), 2), f"{last[1]}/{n['lyrics'].strip()}", round(1000 * over, 1)])
            if not last or end > last[0]:
                last = end, n["lyrics"].strip()
    return sorted(breaths), sorted(dropped)


def cut_tails(project: Project, track: str) -> list[list]:
    """宿主会切断的分组末尾：[切断处的秒, 最后一个字, 音结束后多少毫秒]。"""
    cuts = []
    for ref, group in project.references(project.tracks[track]).values():
        stop = ref["blickAbsoluteEnd"]
        if ref.get("mute") or ref["isInstrumental"] or stop < 0 or not group["notes"]:
            continue
        note = max(group["notes"], key=lambda n: n["onset"] + n["duration"])
        end = note["onset"] + note["duration"] + ref["blickOffset"]
        if stop < end:  # 分组比音符短，是有意截短的
            continue
        edge = BLOCK * math.ceil(after(project.seconds(stop) + MARGIN, 0) / BLOCK)
        if (left := after(edge, project.seconds(end))) < TAIL:
            cuts.append([edge, note["lyrics"].strip(), round(1000 * left)])
    return sorted(cuts)


def runs(notes: list[Note], breaths: list[Breath]) -> list[list[Note]]:
    """中间没有断开也没有换气音的一串音。"""
    found: list[list[Note]] = []
    stop = 0.0
    for note in notes:
        if (not found or after(note.start, stop) >= BREAK
                or any(after(b.start, found[-1][-1].start) > 0 and after(note.start, b.start) > 0 for b in breaths)):
            found.append([])
            stop = note.stop
        found[-1].append(note)
        stop = max(stop, note.stop)
    return found


def describe(notes: list[Note], breaths: list[Breath], dropped: list[list]) -> dict[str, object]:
    phrases = runs(notes, breaths)
    lengths = [max(n.stop for n in phrase) - phrase[0].start for phrase in phrases]
    ranked = sorted(lengths)
    long = [(phrase, length) for phrase, length in zip(phrases, lengths) if after(length, LONG) > 0]
    gaps = [(a, b, after(b.start, a.stop)) for a, b in pairwise(notes)]
    rests = [(a, b) for a, b, gap in gaps if gap >= REST]
    row: dict[str, object] = {
        "notes": len(notes),
        "runs": {"count": len(phrases), "median": round(median(ranked), 2), "p90": round(ranked[round(0.9 * (len(ranked) - 1))], 2),
                 "max": round(ranked[-1], 2)},
        "long": round(sum(length for _, length in long) / sum(lengths), 2),
        "longRuns": [[round(phrase[0].start, 2), round(length, 2), len(phrase), "".join(n.lyric for n in phrase)] for phrase, length in long],
        "tinyGaps": [[round(a.stop, 2), f"{a.lyric}/{b.lyric}", round(1000 * gap, 1)] for a, b, gap in gaps if 0 < gap < TINY],
        "breaths": {"count": len(breaths)},
        "dropped": dropped,
    }
    if breaths:
        following = [min(ahead) for b in breaths
                     if (ahead := [gap for n in notes if n.start > b.start and n.stop > b.stop and (gap := after(n.start, b.stop)) < NEXT])]
        filled = sum(any(b.start < after_.start and b.stop > before.stop for b in breaths) for before, after_ in rests)
        row["breaths"] = {"count": len(breaths), "median": round(median(b.stop - b.start for b in breaths), 2),
                          "beforeNext": round(1000 * median(following)) if following else None,
                          "rests": round(filled / len(rests), 2) if rests else None}
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path, metavar="SVP")
    parser.add_argument("--track", action="append", metavar="TRACK", help="只看这条轨，可重复；省略则列出所有会出声的人声轨")
    args = parser.parse_args()
    try:
        project = Project(args.project)
        for name in args.track or project.audible():
            if name not in project.tracks:
                raise ValueError(f"没有轨道 {name}，工程里有：{'、'.join(project.tracks)}")
            if notes := sung(project, [name]):
                print(json.dumps({"track": name} | describe(notes, *scan(project, name))
                                 | {"cutTails": cut_tails(project, name)}, ensure_ascii=False))
            elif args.track:
                raise ValueError(f"轨道 {name} 没有音符")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法读取：{exc}\n")


if __name__ == "__main__":
    main()
