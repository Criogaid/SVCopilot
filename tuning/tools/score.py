"""从工程采集快照列出谱面事实：拍位、音程、和弦内外音、乐句与再现。不评价，也不从音频猜和弦。"""

import argparse
import difflib
import json
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path
from statistics import median

from tools.capture import Capture, NoteSpan
from tools.json_records import read
from tools.project_clock import TIME_EPS, ProjectClock

LETTERS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
DEGREES = ("1", "b2", "2", "b3", "3", "4", "#4", "5", "b6", "6", "b7", "7")
MAJOR = frozenset((0, 2, 4, 5, 7, 9, 11))
MINOR = frozenset((0, 2, 3, 5, 7, 8, 10))
GAP = 0.25
# 两遍之间起音位置差到这么多拍才列出，小于半个十六分音符的多是有意的松动
LATE = 0.12
# 反拍位置的中间一半宽过这个比例时，几种节奏混在一起，中位数没有意义
MIXED = 0.1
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
    source: NoteSpan | None = field(default=None, repr=False, compare=False)

    @property
    def sounding(self):
        return self.source.sounding if self.source else self.seconds

    @property
    def bounds(self):
        return self.source.visible if self.source else (self.onset, self.end)

    @classmethod
    def from_span(cls, span: NoteSpan, raw: dict):
        seconds, _ = span.require_seconds()
        return cls(span.key.track, span.onset, span.end, seconds, raw["lyrics"],
                   round(raw["pitch"] + raw.get("detune", 0) / 100), source=span)

    def report(self):
        row = asdict(self)
        del row["source"]
        if self.source and self.bounds != (self.onset, self.end):
            row.update(visible=self.bounds, sounding=self.sounding)
        return row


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
    return ProjectClock.from_doc(doc).blick(seconds)


def offgrid(notes: list[Note], meter: Meter) -> bool:
    """不到三成音头落在拍或半拍上，说明工程小节线多半没对上歌曲。"""
    halves = [float(meter.place(n.onset)[1]) * 2 for n in notes]
    return sum(abs(h - round(h)) < 0.1 for h in halves) < 0.3 * len(halves)


def _parts(doc: dict, tracks: list[str] | None):
    capture = Capture.from_doc(doc)
    found, breaths = defaultdict(list), defaultdict(list)
    for gi, group in enumerate(doc["groups"]):
        track = group["track"]
        if tracks and track not in tracks:
            continue
        for span in capture.visible(gi):
            n = group["notes"][span.key.index - 1]
            if n["lyrics"].strip() == "br":
                _, sounding = span.require_seconds()
                breaths[track].append(sounding[0])
            elif n["type"] == "sing":
                found[track].append(Note.from_span(span, n))
    missing = set(tracks or ()) - set(found)
    if missing:
        raise ValueError(f"快照里没有这些轨道的音符：{'、'.join(sorted(missing))}")
    return {name: sorted(notes, key=lambda n: n.bounds) for name, notes in found.items()}, breaths


def load(doc: dict, tracks: list[str] | None) -> dict[str, list[Note]]:
    return _parts(doc, tracks)[0]


def phrases(notes: list[Note], breaths: list[float], gap: float = GAP) -> list[list[Note]]:
    """在换气音符或不短于 gap 秒的空隙处分句。"""
    result = []
    for note in notes:
        last = result[-1][-1] if result else None
        if last is None or note.sounding[0] - last.sounding[1] >= gap-TIME_EPS or any(
                last.sounding[0] < b < note.sounding[0] + 1e-6 for b in breaths):
            result.append([])
        result[-1].append(note)
    return result


def run(line: list[Note], i: int, chords) -> tuple[int, int]:
    """同一和弦下连续同音的首尾下标。一音多字时整组一起进入和离开。"""
    def same(a: Note, b: Note) -> bool:
        return a.pitch == b.pitch and current(chords, a.bounds[0]) is current(chords, b.bounds[0])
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
    old = current(chords, before.bounds[0]) if before else None
    now = current(chords, heard)
    if into == 0 and old and old is not now and note.pitch % 12 in old.tones:
        return "挂留（重唱）" if out and abs(out) <= STEP else "挂留（未级进解决）"
    if out == 0:
        following = current(chords, after.bounds[0])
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
    return sum(a.bounds[1] - b.bounds[0] > quarter / 16 for a, b in zip(notes, notes[1:]))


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
        start, end = note.bounds
        cross = meter.crossed(start, end)
        # 剪出来的边界不是抢拍音头，也不能提前取得已被裁掉的和弦。
        note.early = (start == note.onset and cross is not None and meter.level(cross) > note.level
                      and cross - start < meter.quarter and end - cross >= cross - start)
        heard = cross if note.early else start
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
            if heard < at < end and following.root is not None:
                inside = "" if note.pitch % 12 in following.tones else "，外音"
                note.later.append(f"{following.name} {following.role(note.pitch)}{inside}")


def shape(line: list[Note], quarter: int) -> list[tuple[int, int]]:
    """相对句首的音高与十六分位置，移调后仍可比较。"""
    return [(n.pitch - line[0].pitch, round((n.onset - line[0].onset) * 4 / quarter)) for n in line]


def spans(before: list[Note], line: list[Note], meter: Meter) -> list[dict]:
    """与同旋律的另一句相比，小节内起音位置差 LATE 拍以上的音。位置差相同的连续几个音合并。"""
    matcher = difflib.SequenceMatcher(None, *([n.pitch - x[0].pitch for n in x] for x in (before, line)), False)
    pairs = [(b.a + k, b.b + k) for b in matcher.get_matching_blocks() for k in range(b.size)]
    size = meter.place(line[0].onset)[2]["numerator"]
    late = [float(meter.place(line[i].onset)[1] - meter.place(before[j].onset)[1]) for j, i in pairs]
    # 整句挪了整数拍是段落写法不同，先扣掉。
    whole = Counter(round(x) % size for x in late).most_common(1)[0][0]
    rows = []
    for (_, i), x in zip(pairs, late):
        x = (x - whole + size / 2) % size - size / 2
        # 先筛再合并，否则不到门槛的音会把后面超过门槛的音一起带走。
        if abs(x) < LATE - 1e-9:
            continue
        x = round(x, 2)
        if rows and rows[-1]["notes"][1] == i and abs(rows[-1]["beats"] - x) < LATE / 2:
            rows[-1]["notes"][1] = i + 1
        else:
            rows.append({"notes": [i + 1, i + 1], "start": line[i].seconds[0], "beats": x})
    return rows


def rhythm(lines: list[list[Note]], i: int, meter: Meter) -> dict | None:
    """在前面的句子里找旋律最像的一句，列出起音位置不同的音。"""
    line = lines[i]
    if len(line) < 4:
        return None
    found = []
    for j, other in enumerate(lines[:i]):
        if len(other) < 4 or meter.place(other[0].onset)[2]["numerator"] != meter.place(line[0].onset)[2]["numerator"]:
            continue
        alike = difflib.SequenceMatcher(None, *([n.pitch - x[0].pitch for n in x] for x in (other, line)), False).ratio()
        if alike >= 0.8:
            rows = spans(other, line, meter)
            found.append((-round(alike, 2), len(rows), -j, rows))
    if not found:
        return None
    alike, _, j, rows = min(found, key=lambda row: row[:3])
    return {"phrase": 1 - j, "samePitches": -alike, "different": rows}


def offbeats(onsets: list[int], meter: Meter, weights: list[float] | None = None) -> dict[str, dict | None]:
    """反拍起音落在前后两个正拍之间的位置：0.5 为平直，0.667 为三连音。先扣除正拍整体的偏移，只看以四分音符为拍的部分。

    weights 是各起音的强度，用来认出正拍。
    """
    placed = [(float(beat), weight) for (_, beat, mark), weight in zip(map(meter.place, onsets), weights or [1.0] * len(onsets), strict=True)
              if mark["denominator"] == 4]
    beats = [beat for beat, _ in placed]
    result: dict[str, dict | None] = {"eighth": None, "sixteenth": None}
    near = [(p, weight) for p, weight in (((beat + 0.5) % 1 - 0.5, weight) for beat, weight in placed) if abs(p) <= 0.15]
    if not near:
        return result
    # 音最密、最强的一处当正拍。差不多时取离拍线近的，另一处多半是十六分音。
    whole = sum(weight for _, weight in near)
    dense = max((p for p, _ in near), key=lambda p: sum(weight for q, weight in near if abs(p - q) <= 0.03) - abs(p) * whole)
    late = median(p for p, _ in near if abs(p - dense) <= 0.03)
    # 十六分摇摆时后一个十六分在 0.75 拍以后，不会混进八分反拍。
    for kind, parts, highest in (("eighth", 1, 0.72), ("sixteenth", 2, 0.8)):
        off = sorted(p for p in ((beat - late) * parts % 1 for beat in beats) if 0.42 <= p <= highest)
        if len(off) < 8:
            continue
        place, low, high = median(off), off[len(off) // 4], off[len(off) * 3 // 4]
        result[kind] = {"place": round(place, 3) if high - low <= MIXED + 1e-9 else None,
                        "middleHalf": [round(low, 3), round(high, 3)], "count": len(off)}
        # 八分本身是三连音时，三连音的第二个音会被当成摇摆的十六分。
        if kind == "eighth" and place > 0.58:
            break
    return result


def summary(lines: list[list[Note]], quarter: int) -> list[dict]:
    rows = []
    shapes = [shape(line, quarter) for line in lines]
    for i, line in enumerate(lines):
        top = max(n.pitch for n in line)
        leap = max(line[1:], key=lambda n: abs(n.leap), default=None)
        row = {
            "phrase": i + 1, "start": line[0].sounding[0], "end": line[-1].sounding[1],
            "text": "".join(n.lyric for n in line), "low": min(n.pitch for n in line), "high": top,
            "highest": [line.index(n) + 1 for n in line if n.pitch == top],
            "longest": line.index(max(line, key=lambda n: n.bounds[1] - n.bounds[0])) + 1,
            "largestLeap": None if leap is None else {"note": line.index(leap) + 1, "semitones": leap.leap},
            "gapAfter": round(lines[i + 1][0].sounding[0] - line[-1].sounding[1], 3) if i + 1 < len(lines) else None,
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
        weight[n.pitch % 12] += n.bounds[1] - n.bounds[0]
    rows = [{"scale": f"{NAMES[r]} 大调 / {NAMES[(r + 9) % 12]} 小调",
             "share": round(sum(weight[(r + d) % 12] for d in MAJOR) / sum(weight), 3)} for r in range(12)]
    return sorted(rows, key=lambda row: -row["share"])[:3]


def name(pitch: int) -> str:
    return f"{NAMES[pitch % 12]}{pitch // 12 - 1}"


def show(track: str, lines: list[list[Note]], rows: list[dict], fits: list[dict], swing: dict | None, known: bool, aligned: bool,
         crowded: int, first: float, last: float) -> None:
    marks = ("拍间", "拍", "次强", "强")
    print(f"# {track}\n音阶容纳时长：" + "，".join(f"{f['scale']} {f['share']:.0%}" for f in fits))
    for label, found in (("八分", swing["eighth"]), ("十六分", swing["sixteenth"])) if swing else ():
        if found:
            low, high = found["middleHalf"]
            where = "没有固定位置" if found["place"] is None else f"落在两个正拍之间的 {found['place']:.0%} 处"
            print(f"{label}反拍{where}，中间一半的音在 {low:.0%}–{high:.0%}，共 {found['count']} 个")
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
        if (again := row.get("rhythm")) and again["different"]:
            print(f"与句 {again['phrase']} 同旋律但起音位置不同：" + "，".join(
                (f"#{a}" if a == b else f"#{a}–#{b}") + f" {'晚' if d['beats'] > 0 else '早'} {abs(d['beats']):g} 拍"
                for d in again["different"] for a, b in [d["notes"]]))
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
    parts, breaths = _parts(doc, args.track)
    for track, notes in parts.items():
        lines = phrases(notes, breaths[track], args.gap)
        aligned = not offgrid(notes, meter)
        crowded = overlaps(notes, doc["quarter"])
        known = args.downbeat is not None or aligned
        for line in lines:
            annotate(line, meter, chords, keys, known)
        rows, fits = summary(lines, doc["quarter"]), scales(notes)
        for i, row in enumerate(rows):
            if known and (again := rhythm(lines, i, meter)):
                row["rhythm"] = again
        swing = offbeats([n.onset for n in notes], meter) if known else None
        if args.json:
            result[track] = {"gridAligned": aligned, "overlaps": crowded, "offbeats": swing, "scales": fits, "phrases": [
                row | {"notes": [n.report() for n in line]} for line, row in zip(lines, rows, strict=True)
                if row["end"] > args.range[0] and row["start"] < args.range[1]]}
        else:
            show(track, lines, rows, fits, swing, known, aligned, crowded, *args.range)
    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=1, allow_nan=False)


if __name__ == "__main__":
    try:
        main()
    except KeyError as error:
        sys.exit(f"谱面分析失败：快照缺少字段 {error}，请用当前的 tools/lua/capture.lua 重新采集")
    except (OSError, ValueError) as error:
        sys.exit(f"谱面分析失败：{error}")
