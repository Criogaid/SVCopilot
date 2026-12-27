"""对照主唱列出 .svp 里和声、叠唱轨的写法：音程、覆盖、冲突、漏音、读音、字头和收音。只读文件。

  python -X utf8 -m tools.harmony 我们的.svp --lead 主唱
  python -X utf8 -m tools.harmony 我们的.svp --lead 主唱·主歌 --lead 主唱·副歌 --harmony 和声

每条和声轨一行 JSON。时间都是工程秒，音程是和声减主唱的半音数。
"""

import argparse
import difflib
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterator
from itertools import groupby, pairwise
from pathlib import Path
from typing import NamedTuple

from tools.kana import moras
from tools.project_diff import QUARTER, Project, singer, visible_notes

# 与主唱成小二度、大七度或三全音（含加八度），同响至少 1/4 拍才算冲突，容许 1 blick 的取整误差。和声之间的三全音是属七和弦的常态，不算。
HARSH = {1, 6, 11}
HARSH_INSIDE = {1, 11}
HELD = QUARTER / 4
# 两个字头相差不到 TOGETHER 秒算同时起音；同一个字相差 LATE 秒算没对齐，再多就是另有写法。
TOGETHER = 0.05
LATE = (0.04, 0.15)
# 和声在一句中间断开，漏掉的主唱音不超过 HOLE 个。空隙不短于 GAP 秒算换句。
HOLE = 4
GAP = 0.25

VOWELS = "aiueo"
KANA = {kana: (head, vowel) for head, row in {
    "": "あいうえお", "k": "かきくけこ", "g": "がぎぐげご", "s": "さしすせそ", "z": "ざじずぜぞ", "t": "たちつてと", "d": "だぢづでど",
    "n": "なにぬねの", "h": "はひふへほ", "b": "ばびぶべぼ", "p": "ぱぴぷぺぽ", "m": "まみむめも", "r": "らりるれろ"}.items()
    for kana, vowel in zip(row, VOWELS)} | {
    "し": ("sh", "i"), "じ": ("j", "i"), "ち": ("ch", "i"), "ぢ": ("j", "i"), "つ": ("ts", "u"), "づ": ("z", "u"), "ふ": ("f", "u"),
    "や": ("y", "a"), "ゆ": ("y", "u"), "よ": ("y", "o"), "わ": ("w", "a"), "を": ("", "o"), "ん": ("N", ""), "っ": ("cl", ""), "ゔ": ("v", "u")}
SMALL_VOWELS = dict(zip("ゃゅょぁぃぅぇぉゎ", "auoaiueoa"))


class Note(NamedTuple):
    onset: int
    end: int
    start: float
    stop: float
    pitch: int
    lyric: str
    phonemes: str
    track: str
    singer: str = ""
    attack_cut: bool = False
    release_cut: bool = False

    @property
    def complete(self) -> bool:
        return not (self.attack_cut or self.release_cut)


def sung(project: Project, tracks: list[str]) -> list[Note]:
    found = []
    for name in tracks:
        track = project.tracks[name]
        for ref, group in project.references(track).values():
            voice = singer(ref, track["mainRef"])
            for n, onset, end in visible_notes(ref, group):
                if n["lyrics"].strip() == "br":
                    continue
                original = n["onset"] + ref["blickOffset"]
                found.append(Note(onset, end, project.seconds(onset), project.seconds(end), n["pitch"] + ref.get("pitchOffset", 0),
                                  n["lyrics"].strip(), (n.get("phonemes") or "").strip(), name, voice,
                                  onset > original, end < original + n["duration"]))
    return sorted(found)


def shared(a: Note, b: Note) -> int:
    return min(a.end, b.end) - max(a.onset, b.onset)


def after(a: float, b: float) -> float:
    """a 比 b 晚多少秒，去掉浮点误差，免得正好在门槛上的判错。"""
    return round(a - b, 6)


def meetings(line: list[Note], other: list[Note]) -> Iterator[tuple[Note, Note]]:
    """line 的每个音与 other 里同时响着的音。"""
    onsets = [n.onset for n in other]
    longest = max((n.end - n.onset for n in other), default=0)
    for note in line:
        for with_ in other[bisect_left(onsets, note.onset - longest):bisect_left(onsets, note.end)]:
            if with_.end > note.onset:
                yield note, with_


def sounds(note: Note) -> list[str]:
    """一个音唱的音素：有指定的用指定的，假名按常规读法，其余语言直接用歌词。"""
    if note.phonemes:
        found = [p.strip(".-") for p in note.phonemes.split()]
        return [p[0] if p[1:] == "y" and q == "i" else p for p, q in zip(found, [*found[1:], ""])]
    lyric = note.lyric.replace("'", "")
    try:
        parts = moras(lyric)
    except ValueError:
        return [c for c in lyric.lower() if c.isalpha()]
    found = []
    for part in parts:
        if part == "ー":
            continue
        head, vowel = KANA.get(part[0], (part[0], ""))
        if small := SMALL_VOWELS.get(part[1:]):
            glide = part[1:] in "ゃゅょ" and head not in ("sh", "ch", "j")
            head, vowel = (head + "y" if glide else head or "w"), small
        found += [p for p in (head, vowel) if p]
    return found


def spoken(notes: list[Note]) -> list[tuple[str, int]]:
    """各音依次唱的音素和它属于第几个音。拖长的元音只算一次，お 后面的う算拖长。"""
    found: list[tuple[str, int]] = []
    for i, note in enumerate(notes):
        for sound in sounds(note):
            last = found[-1][0] if found else ""
            if sound not in VOWELS or (sound != last and (sound, last) != ("u", "o")):
                found.append((sound, i))
    return found


def words(lead: list[Note], line: list[Note]) -> list[list]:
    """两边同时唱着、但读音不同的字。拆音方式和写法不同不算。"""
    # 只有整字的谱面读音，无法从裁剪点推断还剩哪些音素。先排除，再配对双方。
    lead, line = ([n for n in notes if n.complete] for notes in (lead, line))
    # 一边早收时长音只有一小段重合，所以按两音中较短的一个算。
    lead, line = ([n for n, _ in groupby(a for a, b in meetings(notes, other) if shared(a, b) > min(a.end - a.onset, b.end - b.onset) / 4)]
                  for notes, other in ((lead, line), (line, lead)))
    phrases: list[list[Note]] = []
    for note in line:
        if not phrases or after(note.start, phrases[-1][-1].stop) >= GAP:
            phrases.append([])
        phrases[-1].append(note)
    rows = []
    for phrase in phrases:
        both = [[n for n in lead if n.start < phrase[-1].stop and n.stop > phrase[0].start], phrase]
        said = [spoken(notes) for notes in both]
        found: list[list[list[int]]] = []
        for kind, *spans in difflib.SequenceMatcher(None, *([s for s, _ in side] for side in said), False).get_opcodes():
            if kind == "equal":
                continue
            # 一个字里只差一个音素也列出整个字；同一个字的几处差别合成一条。
            parts = [sorted({i for _, i in side[a:b]}) for side, a, b in zip(said, spans[::2], spans[1::2])]
            if found and any(set(new) & set(old) for new, old in zip(parts, found[-1])):
                found[-1] = [sorted({*old, *new}) for new, old in zip(parts, found[-1])]
            else:
                found.append(parts)
        for parts in found:
            sides = [[notes[i] for i in part] for notes, part in zip(both, parts)]
            # 只有一边多唱时，另一边列出当时在唱的字。
            for a, b in ((0, 1), (1, 0)):
                sides[a] = sides[a] or [n for n in both[a] if n.start < sides[b][-1].stop and n.stop > sides[b][0].start]
            rows.append([round(min(n.start for side in sides for n in side), 2),
                         *("".join(n.lyric + (f"[{n.phonemes}]" if n.phonemes else "") for n in side) for side in sides)])
    return rows


def holes(lead: list[Note], line: list[Note]) -> list[list]:
    """一句中间和声断开、前后都有和声的几个主唱音。"""
    together = Counter()
    for note, with_ in meetings(lead, line):
        together[note] += shared(note, with_)
    covered = [together[n] >= (n.end - n.onset) / 4 for n in lead]
    rows, i = [], 0
    while i < len(lead):
        j = i
        while j < len(lead) and not covered[j]:
            j += 1
        if 0 < i < j < len(lead) and j - i <= HOLE and all(after(b.start, a.stop) < GAP for a, b in pairwise(lead[i - 1:j + 1])):
            rows.append([round(lead[i].start, 2), "".join(n.lyric for n in lead[i:j])])
        i = j + 1
    return rows


def ends(lead: list[Note], line: list[Note]) -> list[list]:
    """两边同时起音、又都是句尾的音，收音差 TOGETHER 秒以上的。"""
    last, close = ({a for a, b in pairwise(notes) if after(b.start, a.stop) >= GAP} | set(notes[-1:]) for notes in (lead, line))
    return [[round(with_.start, 2), with_.lyric, round(with_.stop - with_.start, 2), round(1000 * (note.stop - with_.stop))]
            for note, with_ in meetings(line, lead)
            if note.complete and with_.complete and note in close and with_ in last
            and abs(after(note.start, with_.start)) < TOGETHER <= abs(after(note.stop, with_.stop))]


def compare(lead: list[Note], line: list[Note], others: list[Note]) -> dict[str, object]:
    """others 是其他和声轨，只用来找和声之间的冲突。"""
    apart, covered, heard = (defaultdict[object, float](float) for _ in range(3))
    clashes, late = {}, []
    for note, with_ in meetings(line, lead):
        time = min(note.stop, with_.stop) - max(note.start, with_.start)
        apart[note.pitch - with_.pitch] += time
        heard[note] += time
        covered[with_] += time
        if (not note.attack_cut and not with_.attack_cut and sounds(note) == sounds(with_)
                and LATE[0] <= abs(after(note.start, with_.start)) < LATE[1]):
            late.append([round(with_.start, 2), note.lyric, round(1000 * (note.start - with_.start))])
    for notes, harsh in ((lead, HARSH), (others, HARSH_INSIDE)):
        for note, with_ in meetings(line, notes):
            if shared(note, with_) >= HELD - 1 and abs(note.pitch - with_.pitch) % 12 in harsh:
                clashes.setdefault((note.onset, with_.onset, with_.pitch), [
                    round(max(note.start, with_.start), 2), with_.track, f"{with_.lyric}/{note.lyric}", note.pitch - with_.pitch,
                    round(min(note.stop, with_.stop) - max(note.start, with_.start), 2)])
    total = sum(apart.values())

    def share(part: dict[object, float], notes: list[Note]) -> float:
        return round(sum(min(part[n], n.stop - n.start) for n in notes) / sum(n.stop - n.start for n in notes), 2)

    return {"notes": len(line), "covered": share(covered, lead), "alone": round(1 - share(heard, line), 2),
            "intervals": {f"{k:+d}" if k else "0": round(v / total, 2) for k, v in sorted(apart.items(), key=lambda x: -x[1])
                          if after(v / total, 0.02) >= 0},
            "clashes": sorted(clashes.values()), "holes": holes(lead, line), "words": words(lead, line), "late": late, "ends": ends(lead, line)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path, metavar="SVP")
    parser.add_argument("--lead", action="append", required=True, metavar="TRACK", help="主唱轨，轮流唱的几条轨可重复给出")
    parser.add_argument("--harmony", action="append", metavar="TRACK", help="和声轨，可重复；省略则取其余所有会出声的人声轨")
    args = parser.parse_args()
    try:
        project = Project(args.project)
        names = args.harmony or [n for n in project.audible() if n not in args.lead]
        for name in [*args.lead, *names]:
            if name not in project.tracks:
                raise ValueError(f"没有轨道 {name}，工程里有：{'、'.join(project.tracks)}")
        lead = sung(project, args.lead)
        if not lead:
            raise ValueError("主唱轨没有音符")
        lines = {name: notes for name in names if (notes := sung(project, [name]))}
        for i, (name, line) in enumerate(lines.items()):
            before = sorted(n for other in list(lines.values())[:i] for n in other)
            print(json.dumps({"track": name} | compare(lead, line, before), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法读取：{exc}\n")


if __name__ == "__main__":
    main()
