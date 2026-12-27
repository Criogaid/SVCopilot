"""列出 .svp 里每条人声轨的断句与换气：连着唱多久、哪里没有断开、换气音放了多少、哪些音会被宿主丢掉、哪些句尾会被切断。只读文件。

  python -X utf8 -m tools.phrasing 我们的.svp --track 主唱

每条轨一行 JSON，时间都是工程秒。同轨混用多位歌手时列出 singers，连唱和换气先按歌手名分开判断。
"""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path
from statistics import median
from typing import NamedTuple

from tools.harmony import Note, after, sung
from tools.project_diff import Project, singer, visible_notes

# 空隙不到 BREAK 秒的音算连着唱；换气音总会断开。连唱超过 LONG 秒的列出歌词。
BREAK = 0.1
LONG = 6.0
# 不到 TINY 秒的空隙听不出停顿，多半是取整或拖动留下的。不短于 REST 秒的空隙容得下一次换气。
TINY = 0.05
REST = 0.3
# 换气音之后 NEXT 秒内有音才算为下一句吸气，再远的是单独放的气声。
NEXT = 1.0
# 宿主按工程时间每 BLOCK 秒一块合成，分组结束后再过 MARGIN 秒所在的那一块是最后一块。
# 最后一个音收尾不到 TAIL 秒就到了这一块的末尾，可能听出切断。实测见 docs/sv-lua-api.md。
BLOCK = 0.5
MARGIN = 0.05
TAIL = 0.2


class Breath(NamedTuple):
    start: float
    stop: float
    singer: str = ""


def scan(project: Project, track: str) -> tuple[list[Breath], list[list]]:
    """换气音，以及同一组里互相重叠的音。跨组的重叠宿主照常合成，不列。"""
    breaths, dropped = [], []
    source = project.tracks[track]
    for ref, group in project.references(source).values():
        last = None
        for n, onset, end in sorted(visible_notes(ref, group), key=lambda row: row[0]["onset"]):
            if n["lyrics"].strip() == "br":
                breaths.append(Breath(project.seconds(onset), project.seconds(end), singer(ref, source["mainRef"])))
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
        stop = ref.get("blickAbsoluteEnd", -1)
        if stop < 0:
            continue
        # 用原始末音时值识别专门裁短的引用，不能把裁剪后贴着边界的音当完整收尾。
        note = max((n for n, _, _ in visible_notes(ref, group)),
                   key=lambda n: n["onset"] + n["duration"], default=None)
        if note is None:
            continue
        end = note["onset"] + note["duration"] + ref["blickOffset"]
        if stop < end:  # 分组比音符短，是有意截短的
            continue
        edge = BLOCK * math.ceil(after(project.seconds(stop) + MARGIN, 0) / BLOCK)
        if (left := after(edge, project.seconds(end))) < TAIL:
            cuts.append([edge, note["lyrics"].strip(), round(1000 * left)])
    return sorted(cuts)


def runs(notes: list[Note], breaths: list[Breath]) -> list[list[Note]]:
    """同一位歌手中间没有断开也没有换气音的一串音。允许同轨另一人穿插。"""
    found: list[list[Note]] = []
    current: dict[str, list[Note]] = {}
    stop: dict[str, float] = {}
    for note in notes:
        voice = note.singer
        if (voice not in current or after(note.start, stop[voice]) >= BREAK
                or any(b.singer == voice and after(b.start, current[voice][-1].start) > 0
                       and after(note.start, b.start) > 0 for b in breaths)):
            current[voice] = []
            found.append(current[voice])
            stop[voice] = note.stop
        current[voice].append(note)
        stop[voice] = max(stop[voice], note.stop)
    return found


def describe(notes: list[Note], breaths: list[Breath], dropped: list[list]) -> dict[str, object]:
    phrases = runs(notes, breaths)
    lengths = [max(n.stop for n in phrase) - phrase[0].start for phrase in phrases]
    ranked = sorted(lengths)
    long = [(phrase, length) for phrase, length in zip(phrases, lengths) if after(length, LONG) > 0]
    lines: dict[str, list[Note]] = {}
    for n in notes:
        lines.setdefault(n.singer, []).append(n)
    gaps = sorted((a, b, after(b.start, a.stop)) for line in lines.values() for a, b in pairwise(line))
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
    singers = list(dict.fromkeys(n.singer for n in sorted([*notes, *breaths], key=lambda n: n.start)))
    if len(singers) > 1:
        row["singers"] = singers
    if breaths:
        following = [min(ahead) for b in breaths
                     if (ahead := [gap for n in lines.get(b.singer, []) if n.start > b.start and n.stop > b.stop
                                   and (gap := after(n.start, b.stop)) < NEXT])]
        filled = sum(any(b.singer == before.singer and b.start < after_.start and b.stop > before.stop
                         for b in breaths) for before, after_ in rests)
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
