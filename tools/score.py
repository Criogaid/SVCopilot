"""从工程采集快照列出谱面事实：拍位、音程、和弦内外音、乐句与再现。不评价，也不从音频猜和弦。"""

import argparse
import difflib
import json
import re
import sys
from bisect import bisect_right
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path

from tools.phrase_review import read

LETTERS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
DEGREES = ("1", "b2", "2", "b3", "3", "4", "#4", "5", "b6", "6", "b7", "7")
MAJOR = frozenset((0, 2, 4, 5, 7, 9, 11))
MINOR = frozenset((0, 2, 3, 5, 7, 8, 10))
GAP = 0.25
STEP = 2
QUALITIES = {
    "": (0, 4, 7), "maj": (0, 4, 7), "M": (0, 4, 7), "m": (0, 3, 7), "min": (0, 3, 7), "-": (0, 3, 7),
    "5": (0, 7), "dim": (0, 3, 6), "o": (0, 3, 6), "aug": (0, 4, 8), "+": (0, 4, 8),
    "sus2": (0, 2, 7), "sus4": (0, 5, 7), "sus": (0, 5, 7), "7sus4": (0, 5, 7, 10), "9sus4": (0, 2, 5, 7, 10),
    "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "69": (0, 2, 4, 7, 9), "add9": (0, 2, 4, 7), "madd9": (0, 2, 3, 7),
    "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "M7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "min7": (0, 3, 7, 10),
    "mM7": (0, 3, 7, 11), "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10), "aug7": (0, 4, 8, 10), "augM7": (0, 4, 8, 11),
    "9": (0, 2, 4, 7, 10), "maj9": (0, 2, 4, 7, 11), "M9": (0, 2, 4, 7, 11), "m9": (0, 2, 3, 7, 10),
    "11": (0, 2, 5, 7, 10), "m11": (0, 2, 3, 5, 7, 10), "13": (0, 2, 4, 7, 9, 10), "m13": (0, 2, 3, 7, 9, 10),
}
ALTERED = {"b5": (7, 6), "#5": (7, 8), "b9": (None, 1), "#9": (None, 3), "#11": (None, 6), "b13": (None, 8)}


def pitch_class(name: str) -> int:
    value = LETTERS[name[0]]
    for mark in name[1:]:
        value += 1 if mark == "#" else -1
    return value % 12


@dataclass(frozen=True)
class Chord:
    name: str
    root: int | None
    tones: frozenset[int]

    def role(self, pitch: int) -> str | None:
        return None if self.root is None else DEGREES[(pitch - self.root) % 12]


def chord(name: str) -> Chord:
    if name.upper() in ("N.C.", "NC"):
        return Chord(name, None, frozenset())
    match = re.fullmatch(r"([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?", name)
    if not match:
        raise ValueError(f"认不出和弦 {name}")
    root, quality, bass = pitch_class(match[1]), match[2].replace("(", "").replace(")", ""), match[3]
    changes = []
    while quality not in QUALITIES:
        for suffix in ALTERED:
            if quality.endswith(suffix):
                changes.append(ALTERED[suffix])
                quality = quality[: -len(suffix)]
                break
        else:
            raise ValueError(f"认不出和弦 {name}")
    tones = set(QUALITIES[quality])
    for old, new in changes:
        tones.discard(old)
        tones.add(new)
    tones = {(root + t) % 12 for t in tones}
    if bass:
        tones.add(pitch_class(bass))
    return Chord(name, root, frozenset(tones))


def key(name: str) -> tuple[str, int, frozenset[int]]:
    match = re.fullmatch(r"([A-G][#b]?)(m?)", name)
    if not match:
        raise ValueError(f"认不出调 {name}，大调写 A，小调写 F#m")
    return name, pitch_class(match[1]), MINOR if match[2] else MAJOR


class Meter:
    """拍位换算。小节和拍都从 1 数，拍以拍号的分母为单位。shift 是歌曲小节线比工程小节线晚的 blick。"""

    def __init__(self, marks: list[dict], quarter: int, shift: int = 0):
        self.shift = shift
        self.marks = sorted(marks, key=lambda m: m["positionBlick"])
        self.starts = [m["positionBlick"] for m in self.marks]
        self.quarter = quarter

    def unit(self, mark: dict) -> Fraction:
        return Fraction(self.quarter * 4, mark["denominator"])

    def align(self, downbeat: int) -> None:
        """把最近的一条小节线移到 downbeat。"""
        _, beat, mark = self.place(downbeat)
        late = beat - 1
        self.shift = round((late if late * 2 <= mark["numerator"] else late - mark["numerator"]) * self.unit(mark))

    def place(self, blick: int) -> tuple[int, Fraction, dict]:
        blick -= self.shift
        mark = self.marks[max(0, bisect_right(self.starts, blick) - 1)]
        beats = (blick - mark["positionBlick"]) / self.unit(mark)
        bar, beat = divmod(beats, mark["numerator"])
        return mark["position"] + int(bar) + 1, beat + 1, mark

    def blick(self, bar: int, beat: Fraction) -> int:
        mark = [m for m in self.marks if m["position"] < bar or m is self.marks[0]][-1]
        if not 1 <= beat < mark["numerator"] + 1:
            raise ValueError(f"第 {bar} 小节没有第 {beat} 拍")
        beats = (bar - 1 - mark["position"]) * mark["numerator"] + beat - 1
        return round(mark["positionBlick"] + beats * self.unit(mark)) + self.shift

    def level(self, blick: int) -> int:
        """3 小节首，2 次强拍，1 其他拍，0 拍间。"""
        _, beat, mark = self.place(blick)
        beat -= 1
        # 量化不准的录入音符按最近的 1/12 拍算。
        beat = Fraction(round(beat * 12), 12)
        size = mark["numerator"]
        if beat % size == 0:
            return 3
        if beat.denominator != 1:
            return 0
        group = 3 if mark["denominator"] >= 8 and size % 3 == 0 and size > 3 else 2 if size == 4 else size
        return 2 if beat % group == 0 else 1

    def crossed(self, start: int, end: int) -> int | None:
        """音符内部（不含起点）最强的一拍；同强取最早。"""
        found = None
        bar, beat, mark = self.place(start)
        at = self.blick(bar, Fraction(int(beat)))
        while True:
            at = round(at + self.unit(self.place(at)[2]))
            if at >= end:
                return found
            if at > start and (found is None or self.level(at) > self.level(found)):
                found = at


@dataclass
class Note:
    track: str
    onset: int
    end: int
    seconds: tuple[float, float]
    lyric: str
    pitch: int
    bar: int = 0
    beat: float = 0.0
    beats: float = 0.0
    level: int | None = 0
    leap: int | None = None
    early: bool = False
    degree: str | None = None
    diatonic: bool | None = None
    chord: str | None = None
    role: str | None = None
    kind: str | None = None
    later: list[str] = field(default_factory=list)


def chart(path: Path, meter: Meter):
    """每行“小节:拍 和弦”或“小节:拍 key 调”，# 开头或“空格 #”后是注释。"""
    chords, keys = [], []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        text = re.sub(r"(^|\s)#.*", "", line).strip()
        if not text:
            continue
        match = re.fullmatch(r"(\d+)(?::(\d+(?:\.\d+)?))?\s+(key\s+)?(\S+)", text)
        try:
            if not match:
                raise ValueError("应为“小节:拍 和弦”或“小节:拍 key 调”")
            at = meter.blick(int(match[1]), Fraction(match[2] or 1))
            rows = keys if match[3] else chords
            if any(at == other for other, _ in rows):
                raise ValueError("同一位置写了两次")
            rows.append((at, key(match[4]) if match[3] else chord(match[4])))
        except ValueError as error:
            raise ValueError(f"{path.name} 第 {number} 行：{error}") from None
    for rows in (chords, keys):
        rows.sort(key=lambda row: row[0])
    return chords, keys


def current(rows, blick: int):
    index = bisect_right(rows, blick, key=lambda row: row[0]) - 1
    return rows[index][1] if index >= 0 else None


def blick_at(doc: dict, seconds: float) -> int:
    mark = [m for m in doc["tempo"] if m["positionSeconds"] <= seconds or m is doc["tempo"][0]][-1]
    return round(mark["position"] + (seconds - mark["positionSeconds"]) * mark["bpm"] / 60 * doc["quarter"])


def offgrid(notes: list[Note], meter: Meter) -> bool:
    """不到三成音头落在拍或半拍上，说明工程小节线多半没对上歌曲。"""
    halves = [float(meter.place(n.onset)[1]) * 2 for n in notes]
    return sum(abs(h - round(h)) < 0.1 for h in halves) < 0.3 * len(halves)


def load(doc: dict, tracks: list[str] | None) -> dict[str, list[Note]]:
    found = defaultdict(list)
    for group in doc["groups"]:
        if group.get("muted") or (tracks and group["track"] not in tracks):
            continue
        for n in group["notes"]:
            if n["type"] != "sing" or n["lyrics"].strip() == "br":
                continue
            found[group["track"]].append(Note(
                group["track"], n["onset"], n["onset"] + n["duration"], (n["startSeconds"], n["endSeconds"]),
                n["lyrics"], round(n["pitch"] + n["detune"] / 100)))
    missing = set(tracks or ()) - set(found)
    if missing:
        raise ValueError(f"快照里没有这些轨道的音符：{'、'.join(sorted(missing))}")
    return {name: sorted(notes, key=lambda n: (n.onset, n.end)) for name, notes in found.items()}


def phrases(notes: list[Note], breaths: list[float], gap: float = GAP) -> list[list[Note]]:
    """在换气音符或不短于 gap 秒的空隙处分句。"""
    result = []
    for note in notes:
        last = result[-1][-1] if result else None
        if last is None or note.seconds[0] - last.seconds[1] >= gap or any(
                last.seconds[0] < b < note.seconds[0] + 1e-6 for b in breaths):
            result.append([])
        result[-1].append(note)
    return result


def run(line: list[Note], i: int, chords) -> tuple[int, int]:
    """同一和弦下连续同音的首尾下标。一音多字时整组一起进入和离开。"""
    def same(a: Note, b: Note) -> bool:
        return a.pitch == b.pitch and current(chords, a.onset) is current(chords, b.onset)
    first = last = i
    while first and same(line[first - 1], line[i]):
        first -= 1
    while last + 1 < len(line) and same(line[last + 1], line[i]):
        last += 1
    return first, last


def kind(before: Note | None, note: Note, after: Note | None, chords, heard: int, level: int) -> str:
    """和弦外音按进入、离开与拍位分类。heard 是判断所用的时刻，level 是同音组里最强的拍位。"""
    into = None if before is None else note.pitch - before.pitch
    out = None if after is None else after.pitch - note.pitch
    old = current(chords, before.onset) if before else None
    now = current(chords, heard)
    if into == 0 and old and old is not now and note.pitch % 12 in old.tones:
        return "挂留（重唱）" if out and abs(out) <= STEP else "挂留（未级进解决）"
    if out == 0:
        following = current(chords, after.onset)
        if following and following is not now and note.pitch % 12 in following.tones:
            return "先现"
    if not out or abs(out) > STEP:
        return "级进进入后跳离" if into and out and abs(into) <= STEP else "未级进解决"
    if after.level < level:
        return "强位，级进离开（倚音类）"
    if into and abs(into) <= STEP:
        return "经过" if into * out > 0 else "辅助"
    return "弱位，级进离开"


def overlaps(notes: list[Note], quarter: int) -> int:
    """与前一音重叠超过 1/16 拍的音符数。连奏时的轻微交叠不算。"""
    return sum(a.end - b.onset > quarter / 16 for a, b in zip(notes, notes[1:]))


def annotate(line: list[Note], meter: Meter, chords, keys, known: bool) -> None:
    """known 为假时小节线不可信，不给强弱。"""
    for before, note in zip([None, *line], line):
        note.leap = note.pitch - before.pitch if before else None
        note.bar, beat, _ = meter.place(note.onset)
        note.beat = round(float(beat), 2)
        note.beats = round((note.end - note.onset) / meter.quarter, 2)
        note.level = meter.level(note.onset)
    if not known:
        for note in line:
            note.level = None
        return
    for i, note in enumerate(line):
        first, last = run(line, i, chords)
        before, after = line[first - 1] if first else None, line[last + 1] if last + 1 < len(line) else None
        level = max(n.level for n in line[first:last + 1])
        # 比所跨强拍弱，且拍后部分不短于拍前部分，视为该拍提前。
        cross = meter.crossed(note.onset, note.end)
        note.early = (cross is not None and meter.level(cross) > note.level
                      and cross - note.onset < meter.quarter and note.end - cross >= cross - note.onset)
        heard = cross if note.early else note.onset
        now = current(keys, heard)
        if now:
            note.degree = DEGREES[(note.pitch - now[1]) % 12]
            note.diatonic = (note.pitch - now[1]) % 12 in now[2]
        harmony = current(chords, heard)
        if harmony is None or harmony.root is None:
            continue
        note.chord, note.role = harmony.name, harmony.role(note.pitch)
        note.kind = "和弦音" if note.pitch % 12 in harmony.tones else kind(before, note, after, chords, heard, level)
        for at, following in chords:
            if heard < at < note.end and following.root is not None:
                inside = "" if note.pitch % 12 in following.tones else "，外音"
                note.later.append(f"{following.name} {following.role(note.pitch)}{inside}")


def shape(line: list[Note], quarter: int) -> list[tuple[int, int]]:
    """相对句首的音高与十六分位置，移调后仍可比较。"""
    return [(n.pitch - line[0].pitch, round((n.onset - line[0].onset) * 4 / quarter)) for n in line]


def summary(lines: list[list[Note]], quarter: int) -> list[dict]:
    rows = []
    shapes = [shape(line, quarter) for line in lines]
    for i, line in enumerate(lines):
        top = max(n.pitch for n in line)
        leap = max(line[1:], key=lambda n: abs(n.leap), default=None)
        row = {
            "phrase": i + 1, "start": line[0].seconds[0], "end": line[-1].seconds[1],
            "text": "".join(n.lyric for n in line), "low": min(n.pitch for n in line), "high": top,
            "highest": [line.index(n) + 1 for n in line if n.pitch == top],
            "longest": line.index(max(line, key=lambda n: n.end - n.onset)) + 1,
            "largestLeap": None if leap is None else {"note": line.index(leap) + 1, "semitones": leap.leap},
            "gapAfter": round(lines[i + 1][0].seconds[0] - line[-1].seconds[1], 3) if i + 1 < len(lines) else None,
        }
        best = max(range(i), key=lambda j: difflib.SequenceMatcher(None, shapes[j], shapes[i], False).ratio(),
                   default=None) if len(line) >= 4 else None
        if best is not None:
            ratio = difflib.SequenceMatcher(None, shapes[best], shapes[i], False).ratio()
            if ratio >= 0.7:
                other = lines[best]
                row["repeats"] = {
                    "phrase": best + 1, "similarity": round(ratio, 2), "transposed": line[0].pitch - other[0].pitch,
                    "sameText": row["text"] == rows[best]["text"],
                    "sameChords": [n.chord for n in line] == [n.chord for n in other] if line[0].chord else None}
        rows.append(row)
    return rows


def scales(notes: list[Note]) -> list[dict]:
    """各自然音阶容纳的音符时长占比。只说明音级，不能分辨关系大小调。"""
    weight = [0] * 12
    for n in notes:
        weight[n.pitch % 12] += n.end - n.onset
    rows = [{"scale": f"{NAMES[r]} 大调 / {NAMES[(r + 9) % 12]} 小调",
             "share": round(sum(weight[(r + d) % 12] for d in MAJOR) / sum(weight), 3)} for r in range(12)]
    return sorted(rows, key=lambda row: -row["share"])[:3]


def name(pitch: int) -> str:
    return f"{NAMES[pitch % 12]}{pitch // 12 - 1}"


def show(track: str, lines: list[list[Note]], rows: list[dict], fits: list[dict], known: bool, aligned: bool, crowded: int,
         first: float, last: float) -> None:
    marks = ("拍间", "拍", "次强", "强")
    print(f"# {track}\n音阶容纳时长：" + "，".join(f"{f['scale']} {f['share']:.0%}" for f in fits))
    if crowded:
        print(f"有 {crowded} 个音符与前一音重叠：这条轨不是单声部，或引用重复，音程与内外音分类不可信。")
    if not known:
        print("音头多半不在拍或半拍上：工程小节线没有对上歌曲，下列小节与拍只是工程坐标。"
              "用 --downbeat 给出一个小节首的工程秒，才能判断强弱与和弦内外音。")
    elif not aligned:
        print("按给定的小节首，音头仍多半不在拍或半拍上。若这首歌不是有意这样写，请核对 --downbeat。")
    for line, row in zip(lines, rows, strict=True):
        if row["end"] <= first or row["start"] >= last:
            continue
        print(f"\n## 句 {row['phrase']}  {row['start']:.2f}–{row['end']:.2f} s  {row['text']}")
        facts = [f"音域 {name(row['low'])}–{name(row['high'])}", f"最高音 #{'、#'.join(map(str, row['highest']))}",
                 f"最长音 #{row['longest']}"]
        if row["largestLeap"]:
            facts.append(f"最大音程 #{row['largestLeap']['note']} {row['largestLeap']['semitones']:+d}")
        if row["gapAfter"] is not None:
            facts.append(f"句后空隙 {row['gapAfter']:.2f} s")
        print("；".join(facts))
        if again := row.get("repeats"):
            same = {True: "同", False: "不同", None: "未知"}
            print(f"与句 {again['phrase']} 旋律相似 {again['similarity']:.0%}，移调 {again['transposed']:+d}，"
                  f"歌词{same[again['sameText']]}，和弦{same[again['sameChords']]}")
        for i, n in enumerate(line, 1):
            cells = [f"#{i}", f"{n.bar}:{n.beat:g}", "" if n.level is None else marks[n.level] + ("→提前" if n.early else ""), n.lyric, name(n.pitch),
                     f"{n.beats:g} 拍", "" if n.leap is None else f"{n.leap:+d}"]
            if n.degree:
                cells.append(f"调内 {n.degree}" + ("" if n.diatonic else "（调外）"))
            if n.chord:
                cells.append(f"{n.chord} {n.role} {n.kind}" + "".join(f" → {x}" for x in n.later))
            print("  " + " | ".join(cells))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="capture 产生的 .groups.json")
    parser.add_argument("--track", action="append", help="只看这条轨道，可重复")
    parser.add_argument("--chords", type=Path, help="和弦表：每行“小节:拍 和弦”或“小节:拍 key 调”")
    parser.add_argument("--downbeat", type=float, metavar="SECOND", help="歌曲任一小节首的工程秒，小节线没对上时必填")
    parser.add_argument("--gap", type=float, default=GAP, help="分句的最短空隙，秒，默认 %(default)s")
    parser.add_argument("--range", nargs=2, type=float, default=(0, float("inf")), metavar=("START", "END"),
                        help="只列与该工程秒区间相交的乐句，分析仍用全部音符")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    doc = read(args.groups)
    meter = Meter(doc["meter"], doc["quarter"])
    if args.downbeat is not None:
        meter.align(blick_at(doc, args.downbeat))
    chords, keys = chart(args.chords, meter) if args.chords else ([], [])
    result = {}
    for track, notes in load(doc, args.track).items():
        breaths = [n["startSeconds"] for g in doc["groups"] if g["track"] == track and not g.get("muted")
                   for n in g["notes"] if n["lyrics"].strip() == "br"]
        lines = phrases(notes, breaths, args.gap)
        aligned = not offgrid(notes, meter)
        crowded = overlaps(notes, doc["quarter"])
        known = args.downbeat is not None or aligned
        for line in lines:
            annotate(line, meter, chords, keys, known)
        rows, fits = summary(lines, doc["quarter"]), scales(notes)
        if args.json:
            result[track] = {"gridAligned": aligned, "overlaps": crowded, "scales": fits, "phrases": [
                row | {"notes": [asdict(n) for n in line]} for line, row in zip(lines, rows, strict=True)
                if row["end"] > args.range[0] and row["start"] < args.range[1]]}
        else:
            show(track, lines, rows, fits, known, aligned, crowded, *args.range)
    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=1, allow_nan=False)


if __name__ == "__main__":
    try:
        main()
    except KeyError as error:
        sys.exit(f"谱面分析失败：快照缺少字段 {error}，请用当前的 tools/lua/capture.lua 重新采集")
    except (OSError, ValueError) as error:
        sys.exit(f"谱面分析失败：{error}")
