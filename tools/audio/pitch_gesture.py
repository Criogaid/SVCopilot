"""测量每个音的音高动作：起音滑入、句尾滑落、音间滑动、过冲、预备和短促转音，可对比同窗的两版。只输出数值。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.pitch_gesture A.wav --groups G.json --phones P.json --track 名 --range 41 46
参数与 voice_features 相同，必须给出音符。字段说明见 docs/audio-analysis.md。
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tools.audio.common import captured_track, core
from tools.audio.crepe_pitch import crepe_pitch
from tools.audio.voice_features import HOP, Voice, command, compare, rounded

JOIN = 0.06  # 与前一个音的间隔不超过它时，视为连着唱
REACH = 0.25  # 在音头前后这么远的范围内找音间滑动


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
    return sorted(rows, key=lambda n: n.onset)


def middle(cents: np.ndarray) -> tuple[float, float]:
    """音的中心和容差。取中段中位数，颤音因此不影响中心，只放宽容差。"""
    part = cents[len(cents) // 4:max(len(cents) // 4 + 3, round(len(cents) * 0.85))]
    center = float(np.median(part))
    return center, max(40.0, 2 * 1.4826 * float(np.median(np.abs(part - center))))


def refill(voice: Voice, start: float, end: float) -> None:
    """补测元音内 30–300 ms 的无音高段。默认解码每帧最多移动约 240 音分，会漏掉翻音那样的突跳。"""
    inside = np.flatnonzero((voice.times >= start) & (voice.times < end))
    missing = inside[np.isnan(voice.midi[inside])]
    for run in np.split(missing, np.flatnonzero(np.diff(missing) > 1) + 1):
        if not 3 <= len(run) <= 30 or run[0] == inside[0] or run[-1] == inside[-1]:
            continue
        begin = max(voice.origin, voice.times[run[0]] - 0.05) - voice.origin
        rows = crepe_pitch(voice.path, begin, voice.times[run[-1]] + 0.06 - voice.origin,
                           leaps=True, window=voice.window)
        known = np.array([r for r in rows if r[1] is not None], dtype=float)
        for i in run:
            near = np.abs(known[:, 0] + voice.origin - voice.times[i]) <= HOP / 2 if len(known) else []
            if np.any(near):
                voice.midi[i] = known[near][0][1]


def contour(voice: Voice, note: Note, limit: float, *, coverage=None) -> tuple[np.ndarray, np.ndarray] | None:
    times, midi = voice.pitched(note.onset, limit)
    known = np.isfinite(midi)
    valid = int(known.sum())
    if coverage is not None:
        coverage.update(frames=len(times), voiced=valid,
                        headMissing=int(known.argmax()) if valid else len(times),
                        tailMissing=int(known[::-1].argmax()) if valid else len(times))
    return (times[known], 100 * midi[known]) if valid >= 8 else None


def bends(times: np.ndarray, away: np.ndarray, margin: float) -> list[dict[str, float]]:
    """音中间离开又回到中心的短促动作。规则颤音会放宽容差，因而不算在内。"""
    level, result, first = max(60.0, 1.5 * margin), [], 0
    outside = np.abs(away) >= margin / 2
    while first < len(away):
        if not outside[first]:
            first += 1
            continue
        last = first
        while last + 1 < len(away) and outside[last + 1] and np.sign(away[last + 1]) == np.sign(away[first]):
            last += 1
        peak = first + int(np.argmax(np.abs(away[first:last + 1])))
        width = float(times[last] - times[first]) + HOP
        if first > 0 and last + 1 < len(away) and abs(away[peak]) >= level and 0.03 <= width <= 0.3:
            result.append({"seconds": round(float(times[peak]), 3), "cents": round(float(away[peak])),
                           "ms": round(1000 * width)})
        first = last + 1
    return result


def transition(voice: Voice, onset: float, before: float, after: float, first: float,
               stop: float) -> dict[str, float] | None:
    """从前一个音滑到这个音，只看 first 到 stop（两音的范围）。中心相差不到 80 音分，或中间有无声段时返回 None。"""
    step = after - before
    if abs(step) < 80:
        return None
    times, midi = voice.pitched(max(first, onset - REACH), min(stop, onset + REACH))
    known = np.isfinite(midi)
    if known.sum() < 10:
        return None
    times, moved = times[known], (100 * midi[known] - before) / step
    crossings = np.flatnonzero((moved[:-1] < 0.5) & (moved[1:] >= 0.5))
    if not len(crossings):
        return None
    at = int(crossings[np.argmin(np.abs(times[crossings] - onset))])
    left = np.flatnonzero(moved[:at + 1] <= 0.1)
    right = at + 1 + np.flatnonzero(moved[at + 1:] >= 0.9)
    if not len(left) or not len(right) or np.diff(times[left[-1]:right[0] + 1]).max() > 0.03:
        return None
    leave, reach = int(left[-1]), int(right[0])
    share = (0.5 - moved[at]) / (moved[at + 1] - moved[at])
    prior = moved[(times >= times[leave] - 0.15) & (times <= times[leave])]
    past = moved[(times >= times[reach]) & (times <= times[reach] + 0.15)]
    return {"fromCents": round(-step), "glideMs": round(1000 * float(times[reach] - times[leave])),
            "midpointMs": round(1000 * (float(times[at]) + share * float(times[at + 1] - times[at]) - onset)),
            "overshootCents": round(max(0.0, float(past.max()) - 1) * abs(step)),
            "preparationCents": round(max(0.0, -float(prior.min())) * abs(step))}


def gesture(voice: Voice, note: Note, before: Note | None, after: Note | None) -> dict[str, object]:
    limit = min(note.end, after.start) if after else note.end
    row: dict[str, object] = {"lyric": note.lyric, "phones": [p[0] for p in note.phones],
                              "seconds": [round(note.onset, 3), round(limit, 3)],
                              "scoreOffsetMs": None if note.attack_cut else round(1000 * (note.onset - note.score))}
    coverage: dict[str, int] = {}
    curve = contour(voice, note, limit, coverage=coverage)
    row["f0Coverage"] = coverage
    if curve is None:
        return {**row, "centerCents": None}
    times, cents = curve
    center, margin = middle(cents)
    away = cents - center
    inside = np.abs(away) <= margin
    held = np.flatnonzero(np.convolve(inside, np.ones(5), "valid") == 5)
    settled = int(held[0]) if len(held) else None
    left = int(held[-1]) + 4 if len(held) else None
    row |= {"centerCents": round(center - 100 * note.pitch, 1), "startCents": round(float(away[:3].mean())),
            "settleMs": None if settled is None else round(1000 * float(times[settled] - times[0])),
            "endCents": round(float(away[-3:].mean())),
            "leaveMs": None if left is None else round(1000 * float(times[-1] - times[left])),
            "joined": bool(after and after.start - note.end <= JOIN),
            "bends": bends(times[settled:left + 1], away[settled:left + 1], margin) if held.size else []}
    # An edge gap long enough to need a second pass cannot be refilled from a single side.
    if note.attack_cut or coverage["headMissing"] >= 3:
        row["startCents"] = row["settleMs"] = None
    if note.release_cut or coverage["tailMissing"] >= 3:
        row["endCents"] = row["leaveMs"] = None
    if before and not before.release_cut and not note.attack_cut and note.start - before.end <= JOIN:
        earlier = contour(voice, before, min(before.end, note.start))
        if earlier:
            row["transition"] = transition(voice, note.onset, middle(earlier[1])[0], center, before.onset, limit)
    return row


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    items = [n for line in lines for n in line]
    for n in items:
        refill(voice, n.onset, n.end)
    around = {n: (a, b) for a, n, b in zip([None, *items], items, [*items[1:], None])}
    return {"phrases": [{"text": "".join(n.lyric for n in line),
                         "seconds": [round(line[0].start, 3), round(max(n.end for n in line), 3)],
                         "notes": [gesture(voice, n, *around[n]) for n in line if n.phones[0][0] != "br"]}
                        for line in lines]}


if __name__ == "__main__":
    command(__doc__, analyze, compare, gather, whole=False)
