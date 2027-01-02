"""测量每个音的音高动作：起音滑入、句尾滑落、音间滑动、过冲、预备和短促转音，可对比同窗的两版。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.pitch_gesture A.wav --groups G.json --phones P.json --track 名 --range 41 46
参数与 voice_features 相同，必须给出音符。字段说明见 docs/audio-analysis.md。
islands[].periodicitySummary 按原测周期性严格高于 0.55 和 0.60 计帧，未舍入。补测时另列 originalF0Coverage。
"""

from copy import copy
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path

import numpy as np

from tools import f0_gestures as f0
from tools.audio.common import captured_track, core, is_vowel, phone_symbol
from tools.audio.crepe_pitch import crepe_pitch
from tools.audio.voice_features import HOP, Voice, command, compare
from tools.pitch import crossing_times
from tools.project_clock import TIME_EPS
from tools.vocal_events import vowel_overhang

JOIN = 0.06  # 与前一个音的间隔不超过它时，视为连着唱
REACH = 0.25  # 在音头前后这么远的范围内找音间滑动
NO_VOWEL = "延音没有可归属的元音，仅列谱面区间"
# A periodic estimate cannot establish voicing across a closure or voiceless
# consonant. Avoid treating ambiguous symbols such as j, z or g alike in all languages.
INTERRUPTIONS = {"br", "cl", "pau", "sil", "k", "ky", "p", "py", "t", "ts", "ch", "s", "sh", "f", "h", "hy",
                 "q", "x", "c", "th", "hh"}
XSAMPA_INTERRUPTION_SYMBOLS = {"S", "T", "tS", "s\\", "ts\\", "s`", "ts`", "t`s`", "t`", "C", "?"}


@dataclass(frozen=True)
class Note:
    """含转音音符（-、+）。onset 是元音开始，score_only 时只定位谱面，不量音高。"""

    lyric: str
    phones: tuple
    start: float
    onset: float
    end: float
    pitch: float
    score: float
    attack_cut: bool = False
    release_cut: bool = False
    previous_end: float | None = None  # 上一个字可早于分析选区，供起音归属核对
    score_only: bool = False  # 无独立音素、也没有前字元音延入的延音符
    neighbours: tuple = (None, None)  # 仅限相邻有声段，用来复核被字界截断的选格台阶


def _carries(note: Note, boundary: float) -> bool:
    """A contiguous vowel (including a diphthong) must actually span the split."""
    edge = note.end
    if note.score_only or edge <= boundary + TIME_EPS:
        return False
    for symbol, start, end in reversed(note.phones):
        if start >= edge:
            continue
        if end < edge - TIME_EPS or not (symbol == "-" or is_vowel(symbol)):
            return False
        if start <= boundary + TIME_EPS:
            return True
        edge = start
    return False


def gather(groups: Path, phones: Path, track: str) -> list[Note]:
    doc, capture, items = captured_track(groups, phones, track)
    sung = {s.source.key: s for s in items.values()}
    rows = []
    for gi, group in enumerate(doc["groups"]):
        if group["track"] != track:
            continue
        limits = None
        if capture.clock and "first" in group and "last" in group:
            limits = capture.clock.seconds(group["first"]), capture.clock.seconds(group["last"])
        previous_end = None
        for span in sorted(capture.visible(gi), key=lambda s: s.onset):
            note = group["notes"][span.key.index - 1]
            pitch = note["pitch"] + note.get("detune", 0) / 100
            written, (first, last) = span.require_seconds()
            attack_cut, release_cut = span.visible[0] != span.onset, span.visible[1] != span.end
            item = sung.get(span.key)
            if item is not None:
                symbol, onset, _ = item.phones[core(item)]
                end = item.end
                # Keep the measured phones, including leading consonants. Only the
                # pitch-bearing interval must fit inside the reference.
                trim = vowel_overhang(onset, end, limits) if limits and is_vowel(symbol) else None
                if trim:
                    head, tail = trim
                    onset = min(limits[1], max(limits[0], onset))
                    end = max(onset, min(end, limits[1]))
                    attack_cut |= bool(head)
                    release_cut |= bool(tail)
                rows.append(Note(item.lyric, item.phones, item.start, onset, end, pitch, written[0],
                                 attack_cut or item.attack_cut, release_cut or item.release_cut))
            elif note["lyrics"] in ("-", "+"):
                carried = previous_end == span.onset and _carries(rows[-1], first)
                if carried:
                    # An extended vowel's terminal cut belongs to the last pitch.
                    prior = rows[-1]
                    last = prior.end
                    release_cut |= prior.release_cut
                    rows[-1] = replace(prior, end=first, release_cut=False)
                rows.append(Note(note["lyrics"], (("-", first, last),), first, first, last, pitch, written[0],
                                 attack_cut, release_cut, score_only=not carried))
            else:
                previous_end = None
                continue
            previous_end = span.end
    rows.sort(key=lambda n: n.onset)
    # Capture neighbours before the CLI slices the visible phrase.
    return [replace(note, previous_end=before.end if before else None,
                    neighbours=(_adjacent(before, -1), _adjacent(after, 0)))
            for before, note, after in zip([None, *rows], rows, [*rows[1:], None])]


def refill(voice: Voice, start: float, end: float) -> None:
    """补测元音内 30–300 ms 的无音高段。默认解码每帧最多移动约 240 音分，会漏掉翻音那样的突跳。"""
    inside = np.flatnonzero((voice.times >= start-TIME_EPS) & (voice.times < end-TIME_EPS))
    missing = inside[np.isnan(voice.midi[inside])]
    for run in np.split(missing, np.flatnonzero(np.diff(missing) > 1) + 1):
        if not 3 <= len(run) <= 30 or run[0] == inside[0] or run[-1] == inside[-1]:
            continue
        begin = max(voice.origin, voice.times[run[0]] - 0.05) - voice.origin
        rows = crepe_pitch(voice.path, begin, voice.times[run[-1]] + 0.06 - voice.origin,
                           leaps=True, window=voice.window)
        known = np.array([r for r in rows if r[1] is not None], dtype=float)
        for i in run:
            near = np.abs(known[:, 0] + voice.origin - voice.times[i]) < HOP / 2-TIME_EPS if len(known) else []
            if np.any(near):
                voice.midi[i] = known[near][0][1]


def _runs(times, values):
    return f0.frame_runs(times, [HOP]*len(times), np.flatnonzero(np.isfinite(values)))


def _interruptions(note: Note):
    def interrupts(label):
        symbol = phone_symbol(label)
        if label.startswith("xsampa:"):
            # Aspiration preserves the closure of an already known stop or affricate.
            symbol = symbol.removesuffix("_h")
            return symbol in INTERRUPTIONS or symbol in XSAMPA_INTERRUPTION_SYMBOLS
        return symbol in INTERRUPTIONS

    # A blank in the phone table cannot establish continuous voicing, even
    # when both adjacent vowels have pitch and no F0 sample falls in the gap.
    breaks, covered = [], note.start
    for a, b, label in sorted((a, b, label) for label, a, b in note.phones if b > a):
        if a > covered + TIME_EPS:
            breaks.append((covered, a))
        if interrupts(label):
            breaks.append((a, b))
        covered = max(covered, b)
    if covered < note.end - TIME_EPS:
        breaks.append((covered, note.end))
    return breaks


def _sections(note: Note, limit: float):
    """Separate voiced regions even when a brief closure falls between F0 timestamps."""
    if note.score_only:
        return
    start = note.onset
    for a, b in _interruptions(note):
        if a >= limit:
            break
        if start < a:
            yield start, a
        start = max(start, b)
    if start < limit:
        yield start, limit


def _adjacent(note: Note | None, edge: int):
    if note is None:
        return None
    sections = list(_sections(note, note.end))
    if not sections or (note.release_cut if edge else note.attack_cut):
        return ()
    return sections[edge]


def _bins(voice: Voice, times: np.ndarray):
    """Only use the original decoder path on its own uninterrupted frames."""
    path = getattr(voice, "viterbi_bins", None)
    if path is not None and len(path) == len(voice.times):
        bins = [path[i] for i in np.searchsorted(voice.times, times)]
        if None not in bins:
            return bins


def _motions(voice: Voice, note: Note, limit: float, coverage=None, neighbours=None):
    """Keep the original grid until gaps and independent gestures are accounted for."""
    result = []
    for start, end in _sections(note, limit):
        times, midi = voice.pitched(start-TIME_EPS, end-TIME_EPS)
        cents = 100 * np.where(np.isfinite(midi) & (midi > 0), midi, np.nan)
        for indices in _runs(times, cents):
            t, y = times[indices], cents[indices] - 100*note.pitch
            shape, windows = f0.contour_windows(t.tolist(), y.tolist(), decoded=True, bins=_bins(voice, t))
            left, right = neighbours or note.neighbours
            f0.check_adjacent_steps(shape, voice, (start, end),
                                    (() if note.attack_cut or start > note.start+TIME_EPS else left,
                                     () if note.release_cut or end < note.end-TIME_EPS else right))
            # Only f0.observe can certify a complete-vowel firstNearScore.
            shape.pop("firstNearScore")
            # The last sample's cell may be shorter than a hop before a closure.
            support = []
            if platform := shape["platform"]:
                first, last = platform["window"]
                platform["audioWindow"] = [max(first, start), min(last + HOP, end)]
                away = np.abs(y-platform["centerCents"])
                support = [(i, j) for i, j, steady in windows if steady and max(away[i:j+1]) <= 25+1e-9]
            result.append((t, y, shape, support))
    if coverage is not None:
        phase = float(voice.times[0]) if len(voice.times) else note.onset
        begin = f0.grid_index(note.onset, phase, HOP)
        stop = f0.grid_index(limit, phase, HOP)
        total = 0 if note.score_only else max(0, stop-begin)
        valid = sum(len(run[0]) for run in result)
        head = tail = total
        if valid:
            head = f0.grid_index(result[0][2]["window"][0], phase, HOP)-begin
            tail = stop-f0.grid_index(result[-1][2]["window"][1], phase, HOP)-1
        coverage.update(frames=total, voiced=valid, headMissing=head, tailMissing=tail)
    return result


def _longest(runs):
    return max(runs, key=lambda run: len(run[0]), default=None)


def main_motion(voice: Voice, note: Note, limit: float, coverage=None):
    """Longest uninterrupted movement, earliest in a tie. Never search across missing frames."""
    main = _longest(_motions(voice, note, limit, coverage))
    return main[:3] if main else None


def periodicity_summary(voice: Voice, times: np.ndarray) -> dict | None:
    """只数原测连续段中严格高于 0.55、0.60 的帧，使用未舍入的周期性，不重算音高。"""
    values = getattr(voice, "periodicity", None)
    threshold = getattr(voice, "periodicity_threshold", None)
    if values is None or threshold is None or len(values) != len(voice.times) or not len(times):
        return None
    # These are exact members of the original time grid, before report rounding.
    q = values[np.searchsorted(voice.times, times)]
    if not np.all(np.isfinite(q) & (q > threshold) & (q <= 1)):
        return None
    return dict(decoder="viterbi", threshold=threshold, frames=len(q),
                minimum=float(q.min()), above055=int(np.count_nonzero(q > .55)),
                above060=int(np.count_nonzero(q > .60)))


def _ms(seconds):
    return round(round(1000*float(seconds), 6))


def bends(times: np.ndarray, away: np.ndarray) -> list[dict[str, float]]:
    """只在两侧都有稳定返回时检查。不能用待测折返本身抬高门限。"""
    level, result, first = 60., [], 0
    outside = np.abs(away) >= 20.-1e-9
    while first < len(away):
        if not outside[first]:
            first += 1
            continue
        last = first
        while last + 1 < len(away) and outside[last + 1] and np.sign(away[last + 1]) == np.sign(away[first]):
            last += 1
        peak = first + int(np.argmax(np.abs(away[first:last + 1])))
        width = float(times[last] - times[first]) + HOP
        if (first > 0 and last + 1 < len(away) and abs(away[peak]) >= level
                and 0.03-TIME_EPS <= width <= 0.3+TIME_EPS):
            result.append({"seconds": round(float(times[peak]), 3), "cents": round(float(away[peak])),
                           "ms": _ms(width)})
        first = last + 1
    return result


def transition(voice: Voice, onset: float, before: float, after: float, first: float,
               stop: float) -> dict[str, float] | None:
    """从前一个音滑到这个音，只看 first 到 stop（两音的范围）。中心相差不到 80 音分，或中间有无声段时返回 None。"""
    step = after - before
    if abs(step) < 80:
        return None
    times, midi = voice.pitched(max(first, onset-REACH)-TIME_EPS, min(stop, onset+REACH)-TIME_EPS)
    if len(times) < 10 or not np.all(np.isfinite(midi) & (midi > 0)) or len(_runs(times, midi)) != 1:
        return None
    moved = (100*midi-before) / step
    try:
        leave, mid, reach = crossing_times(times, moved)
    except ValueError:
        return None
    if f0.unresolved_step(times, midi, leave, reach, bins=_bins(voice, times)):
        return None
    prior = moved[(times >= leave-.15-TIME_EPS) & (times <= leave+TIME_EPS)]
    past = moved[(times >= reach-TIME_EPS) & (times <= reach+.15+TIME_EPS)]
    return {"fromCents": round(-step), "glideMs": _ms(reach-leave), "midpointMs": _ms(mid-onset),
            "overshootCents": round(max(0.0, float(past.max()) - 1) * abs(step)),
            "preparationCents": round(max(0.0, -float(prior.min())) * abs(step))}


def _anchor(run, *, incoming):
    """Bound both the crossing and its excursions by the nearest vibrato."""
    times, _, shape, support = run
    if len(times) < 8 or not support:
        return None
    edge = times[-1]+HOP if incoming else times[0]
    if vib := shape["vibrato"]:
        start, end = vib["window"]
        if incoming:
            if times[support[0][1]] >= start-TIME_EPS:
                return None
            edge = start
        else:
            if times[support[-1][0]] <= end+TIME_EPS:
                return None
            edge = end+HOP
    return shape["platform"]["centerCents"], float(edge)


def _boundary_transition(voice: Voice, before: Note, note: Note, runs, limit: float):
    """Both centres and the crossing must belong to the unbroken contact."""
    if note.attack_cut or before.release_cut or abs(note.start-before.end) > 1e-6:
        return None
    # A later, longer vowel can carry the note's main pitch but cannot anchor its arrival.
    stop = min((a for a, _ in _interruptions(note)), default=limit)
    right = [r for r in runs if r[0][0] < stop-TIME_EPS]
    if not right or _longest(right) is not right[0]:
        return None
    target = _anchor(right[0], incoming=True)
    if not target:
        return None
    start = max((b for _, b in _interruptions(before)), default=before.onset)
    previous = _motions(voice, before, min(before.end, note.start))
    left = [r for r in previous if r[0][-1] >= start-TIME_EPS]
    if not left or _longest(left) is not left[-1]:
        return None
    source = _anchor(left[-1], incoming=False)
    if not source:
        return None
    return transition(voice, note.onset, 100*before.pitch+source[0], 100*note.pitch+target[0],
                      source[1], min(stop, limit, target[1]))


def gesture(voice: Voice, note: Note, before: Note | None, after: Note | None) -> dict[str, object]:
    limit = min(note.end, after.start) if after else note.end
    coverage: dict[str, int] = {}
    left, right = note.neighbours
    runs = _motions(voice, note, limit, coverage, (_adjacent(before, -1) if left is None else left,
                                                  _adjacent(after, 0) if right is None else right))
    for times, _, shape, _ in runs:
        shape["periodicitySummary"] = periodicity_summary(voice, times)
    row: dict[str, object] = {"lyric": note.lyric, "phones": [p[0] for p in note.phones],
                              "seconds": [round(note.onset, 3), round(limit, 3)],
                              "scoreOffsetMs": None if note.attack_cut or note.score_only else _ms(note.onset - note.score),
                              "f0Coverage": coverage, "used": 0, "islands": [r[2] for r in runs],
                              "middleCents": None, "centerCents": None, "startCents": None, "settleMs": None,
                              "endCents": None, "leaveMs": None, "transition": None, "bends": [],
                              "joined": bool(after and not (note.score_only or after.score_only)
                                             and after.phones[0][0] != "br" and after.start-note.end <= JOIN+TIME_EPS)}
    if not runs:
        return {**row, "issue": NO_VOWEL if note.score_only else "无有效帧"}
    if before and coverage["headMissing"] < 3:
        row["transition"] = _boundary_transition(voice, before, note, runs, limit)
    # A note can contain several islands. Never use another island's attack,
    # release or pitch to describe the longest one. Equal lengths keep the first.
    main = _longest(runs)
    times, cents, shape, support = main
    row["used"] = len(times)
    if len(times) < 8:
        return {**row, "issue": "连续有效帧不足 8 帧"}
    mid = cents[len(cents) // 4:max(len(cents) // 4 + 3, round(len(cents) * 0.85))]
    row["middleCents"] = round(float(np.median(mid)), 1)
    if not shape["platform"]:
        return {**row, "issue": f0.platform_issue(shape)}
    center = shape["platform"]["centerCents"]
    row["centerCents"] = round(center, 1)
    away = cents-center
    # A bend can separate two steady windows at the same level. Do not count
    # the bend as a very late attack or the beginning of the release.
    vib = shape["vibrato"]
    settled, left = support[0][0], support[-1][1]
    # Even a short undulation can cross the centre many times without
    # settling. Separate bends need separate returns to steady tone.
    for (a, b), (c, d) in pairwise(support):
        if c > b and not (vib and times[b] < vib["window"][1] and times[c] > vib["window"][0]):
            candidates = bends(times[a:d+1], away[a:d+1])
            if len(candidates) == 1:
                row["bends"].extend(candidates)
    if (main is runs[-1] and not note.release_cut and coverage["tailMissing"] < 3
            and (not vib or times[-1]-vib["window"][1] >= .06-TIME_EPS)):
        row["endCents"] = round(float(away[-3:].mean()))
        if not vib:
            row["leaveMs"] = _ms(times[-1]-times[left])
    if (main is not runs[0] or note.attack_cut or coverage["headMissing"] >= 3
            or vib and vib["window"][0] < times[settled]):
        return row
    row["startCents"] = round(float(away[:3].mean()))
    row["settleMs"] = _ms(times[settled]-times[0])
    return row


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    items = [n for line in lines for n in line]
    alternate = copy(voice)
    alternate.midi = voice.midi.copy()
    alternate.periodicity = None  # A leaps trial cannot borrow the Viterbi decoder's evidence.
    alternate.viterbi_bins = None
    for n in items:
        for first, last in _sections(n, n.end):
            refill(alternate, first, last)
    around = {n: (a, b) for a, n, b in zip([None, *items], items, [*items[1:], None])}
    recovered = voice.times[np.isnan(voice.midi) & np.isfinite(alternate.midi)]

    def observed(n):
        before, after = around[n]
        row = gesture(voice, n, before, after)
        limit = min(n.end, after.start) if after else n.end
        count = int(np.sum((recovered >= n.onset-TIME_EPS) & (recovered < limit-TIME_EPS)))
        if count and not n.score_only:
            # Keep post-refill coverage for old consumers. The alternate decoder
            # can support a bend but never a new plateau, release or transition.
            trial = gesture(alternate, n, None, after)
            row.update(refilledFrames=count, originalF0Coverage=row["f0Coverage"], f0Coverage=trial["f0Coverage"])
            for bend in trial["bends"]:
                if not any(abs(x["seconds"]-bend["seconds"]) <= HOP+TIME_EPS for x in row["bends"]):
                    row["bends"].append(dict(bend, source="leaps"))
        return row

    return {"phrases": [{"text": "".join(n.lyric for n in line),
                         "seconds": [round(line[0].start, 3), round(max(n.end for n in line), 3)],
                         "notes": [observed(n) for n in line if n.phones[0][0] != "br"]}
                        for line in lines]}


if __name__ == "__main__":
    command(__doc__, analyze, compare, gather, whole=False)
