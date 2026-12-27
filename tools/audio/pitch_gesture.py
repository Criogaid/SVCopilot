"""测量每个音的音高动作：起音滑入、句尾滑落、音间滑动、过冲、预备和短促转音，可对比同窗的两版。只输出数值。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.pitch_gesture A.wav --groups G.json --phones P.json --track 名 --range 41 46
参数与 voice_features 相同，必须给出音符。字段说明见 docs/audio-analysis.md。
"""

from copy import copy
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path

import numpy as np

from tools import f0_gestures as f0
from tools.audio.common import captured_track, core
from tools.audio.crepe_pitch import crepe_pitch
from tools.audio.voice_features import HOP, Voice, command, compare
from tools.pitch import TIME_EPS, crossing_times

JOIN = 0.06  # 与前一个音的间隔不超过它时，视为连着唱
REACH = 0.25  # 在音头前后这么远的范围内找音间滑动
# Even a periodic estimate across a known closure/fricative is not a voiced bridge.
INTERRUPTIONS = {"br", "cl", "pau", "sil", "k", "ky", "p", "py", "t", "ts", "ch", "s", "sh", "f", "h", "hy"}


@dataclass(frozen=True)
class Note:
    """一个发声的音，含没有歌词的转音音符（-、+）。onset 是元音开始，没有音素时取谱面起点。"""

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


def gather(groups: Path, phones: Path, track: str) -> list[Note]:
    doc, capture, items = captured_track(groups, phones, track)
    sung = {s.source.key: s for s in items.values()}
    rows = []
    for gi, group in enumerate(doc["groups"]):
        if group["track"] != track:
            continue
        for span in capture.visible(gi):
            note = group["notes"][span.key.index - 1]
            pitch = note["pitch"] + note.get("detune", 0) / 100
            written, (first, last) = span.require_seconds()
            item = sung.get(span.key)
            if item is not None:
                rows.append(Note(item.lyric, item.phones, item.start, item.phones[core(item)][1], item.end,
                                 pitch, written[0], item.attack_cut, item.release_cut))
            elif note["lyrics"] in ("-", "+"):
                rows.append(Note(note["lyrics"], (("-", first, last),), first, first, last, pitch, written[0],
                                 first != written[0], last != written[1]))
    rows.sort(key=lambda n: n.onset)
    # Capture neighbours before the CLI slices the visible phrase.
    return [replace(note, previous_end=rows[i - 1].end) if i else note for i, note in enumerate(rows)]


def middle(cents: np.ndarray) -> tuple[float, float]:
    """中段中位数与分散程度。两者都不用于确认已稳或折返。"""
    part = cents[len(cents) // 4:max(len(cents) // 4 + 3, round(len(cents) * 0.85))]
    center = float(np.median(part))
    return center, max(40.0, 2 * 1.4826 * float(np.median(np.abs(part - center))))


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


def contour(voice: Voice, note: Note, limit: float, *, coverage=None,
            keep_grid=False) -> tuple[np.ndarray, np.ndarray] | None:
    """blend 只取中段统计。动作分析保留原网格，先分连续段再看音高。"""
    times, midi = voice.pitched(note.onset-TIME_EPS, limit-TIME_EPS)
    known = np.isfinite(midi) & (midi > 0)
    valid = int(known.sum())
    if coverage is not None:
        phase = float(voice.times[0]) if len(voice.times) else note.onset
        begin = f0.grid_index(note.onset, phase, HOP)
        stop = f0.grid_index(limit, phase, HOP)
        total = max(0, stop-begin)
        first, last = times[known][[0, -1]] if valid else (None, None)
        coverage.update(frames=total, voiced=valid,
                        headMissing=f0.grid_index(first, phase, HOP)-begin if valid else total,
                        tailMissing=stop-f0.grid_index(last, phase, HOP)-1 if valid else total)
    if keep_grid:
        return times, 100 * np.where(known, midi, np.nan)
    return (times[known], 100 * midi[known]) if valid >= 8 else None


def _runs(times, values):
    return f0.frame_runs(times, [HOP]*len(times), np.flatnonzero(np.isfinite(values)))


def _motions(voice: Voice, note: Note, limit: float, coverage: dict) -> list[tuple[np.ndarray, np.ndarray, dict]]:
    curve = contour(voice, note, limit, coverage=coverage, keep_grid=True)
    if curve is None:
        return []
    times, cents = curve
    result = []
    for indices in _runs(times, cents):
        t, y = times[indices], cents[indices] - 100*note.pitch
        shape = f0.contour(t.tolist(), y.tolist())
        # The audio interval may include a final consonant or a partial
        # vowel. Only f0.observe can certify a complete-vowel firstNearScore.
        shape.pop("firstNearScore")
        result.append((t, y, shape))
    return result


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
    prior = moved[(times >= leave-.15-TIME_EPS) & (times <= leave+TIME_EPS)]
    past = moved[(times >= reach-TIME_EPS) & (times <= reach+.15+TIME_EPS)]
    return {"fromCents": round(-step), "glideMs": _ms(reach-leave), "midpointMs": _ms(mid-onset),
            "overshootCents": round(max(0.0, float(past.max()) - 1) * abs(step)),
            "preparationCents": round(max(0.0, -float(prior.min())) * abs(step))}


def gesture(voice: Voice, note: Note, before: Note | None, after: Note | None) -> dict[str, object]:
    limit = min(note.end, after.start) if after else note.end
    coverage: dict[str, int] = {}
    runs = _motions(voice, note, limit, coverage)
    row: dict[str, object] = {"lyric": note.lyric, "phones": [p[0] for p in note.phones],
                              "seconds": [round(note.onset, 3), round(limit, 3)],
                              "scoreOffsetMs": None if note.attack_cut else _ms(note.onset - note.score),
                              "f0Coverage": coverage, "used": 0, "islands": [r[2] for r in runs],
                              "middleCents": None, "centerCents": None, "startCents": None, "settleMs": None,
                              "endCents": None, "leaveMs": None, "transition": None, "bends": [],
                              "joined": bool(after and after.phones[0][0] != "br" and after.start-note.end <= JOIN+TIME_EPS)}
    if not runs:
        return {**row, "issue": "无有效帧"}
    # A note can contain several islands. Never use another island's attack,
    # release or pitch to describe the longest one. Equal lengths keep the first.
    main = max(runs, key=lambda r: len(r[0]))
    times, cents, shape = main
    row["used"] = len(times)
    if len(times) < 8:
        return {**row, "issue": "连续有效帧不足 8 帧"}
    mid, _ = middle(cents)
    row["middleCents"] = round(mid, 1)
    if not shape["platform"]:
        return {**row, "issue": "未确认稳定平台"}
    center = shape["platform"]["centerCents"]
    row["centerCents"] = round(center, 1)
    away = cents-center
    # A bend can separate two steady windows at the same level. Do not count
    # the bend as a very late attack or the beginning of the release.
    vib = shape["vibrato"]
    support = [(i, j) for i, j, steady in f0.steady_windows(times, away, vib)
               if steady and max(abs(away[i:j+1])) <= 25+1e-9]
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
    if (before and not before.release_cut and abs(note.start-before.end) <= 1e-6
            and not any(p in INTERRUPTIONS and end > start for p, start, end in
                        (*before.phones[-1:], *note.phones[:core(note)+1]))):
        previous = _motions(voice, before, min(before.end, note.start), {})
        if previous and max(previous, key=lambda r: len(r[0])) is previous[-1]:
            t, _, earlier = previous[-1]
            if len(t) >= 8 and earlier["platform"]:
                source = 100*before.pitch + earlier["platform"]["centerCents"]
                row["transition"] = transition(voice, note.onset, source, 100*note.pitch+center,
                                               float(t[0]), min(limit, float(times[-1])+HOP))
    return row


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    items = [n for line in lines for n in line]
    alternate = copy(voice)
    alternate.midi = voice.midi.copy()
    for n in items:
        if n.phones[0][0] != "br":
            refill(alternate, n.onset, n.end)
    around = {n: (a, b) for a, n, b in zip([None, *items], items, [*items[1:], None])}
    recovered = voice.times[np.isnan(voice.midi) & np.isfinite(alternate.midi)]

    def observed(n):
        before, after = around[n]
        row = gesture(voice, n, before, after)
        limit = min(n.end, after.start) if after else n.end
        count = int(np.sum((recovered >= n.onset-TIME_EPS) & (recovered < limit-TIME_EPS)))
        if count:
            # Keep post-refill coverage for old consumers. The alternate decoder
            # can support a bend but never a new plateau, release or transition.
            trial = gesture(alternate, n, None, after)
            row.update(refilledFrames=count, f0Coverage=trial["f0Coverage"])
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
