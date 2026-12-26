"""逐采样比较同一条音频的两版，列出哪些时间段变了、变了多少。不判断好坏，也不判断听不听得出。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.changes A.wav B.wav
"""

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

from tools.audio.common import RATE, Clip, band_power, db, load, power, syllables, write
from tools.phrase_captions import Syllable

HOP = RATE // 100


def spans(changed: np.ndarray, gap: float) -> list[tuple[int, int]]:
    """把相隔不超过 gap 秒的变化帧连成段，返回（首帧，末帧后一帧）。"""
    frames = np.flatnonzero(changed)
    if not len(frames):
        return []
    parts = np.split(frames, np.flatnonzero(np.diff(frames) - 1 > gap * RATE / HOP + 1e-6) + 1)
    return [(int(part[0]), int(part[-1]) + 1) for part in parts]


def compare(before: Clip, after: Clip, threshold: float, gap: float, lyrics: list[Syllable]) -> dict:
    count = min(len(before.samples), len(after.samples))
    a, b = before.samples[:count], after.samples[:count]
    difference = np.abs(b - a).max(axis=1)
    peaks = np.maximum.reduceat(difference, np.arange(0, count, HOP))
    changed = peaks > 10 ** (threshold / 20)
    rows, outside = [], np.ones(len(peaks), bool)
    for first, last in spans(changed, gap):
        outside[first:last] = False
        x, y = (part[first * HOP:last * HOP] for part in (a, b))
        start, end = before.start + first * HOP / RATE, before.start + min(last * HOP, count) / RATE
        old, new = band_power(x), band_power(y)
        rows.append({
            "start": round(start, 3), "end": round(end, 3),
            **({"text": "".join(s.lyric for s in lyrics if s.start < end and s.end > start)} if lyrics else {}),
            "differencePeakDb": db(float(peaks[first:last].max()) ** 2),
            "levelDb": {"A": db(power(x)), "B": db(power(y))},
            "bandsDeltaDb": {name: round(db(new[name]) - db(old[name]), 2) for name in old},
        })
    return {
        "seconds": {"A": [round(before.start, 3), round(before.end, 3)], "B": [round(after.start, 3), round(after.end, 3)]},
        "identical": len(before.samples) == len(after.samples) and not difference.any(),
        "changedSeconds": round(sum(r["end"] - r["start"] for r in rows), 3),
        "outsidePeakDb": db(float(peaks[outside].max()) ** 2) if outside.any() else None,
        "changes": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path, help="A 版")
    parser.add_argument("after", type=Path, help="B 版，须与 A 从同一工程秒开始")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则比较整个文件")
    parser.add_argument("--origin", type=float, default=0.0, help="两份音频开头对应的工程秒")
    parser.add_argument("--threshold", type=float, default=-80.0, help="差异峰值超过多少 dBFS 才算变化")
    parser.add_argument("--gap", type=float, default=0.25, help="相隔不超过多少秒的变化合成一段")
    parser.add_argument("--groups", type=Path, help="capture.lua 的分组表")
    parser.add_argument("--phones", type=Path, help="同版的音素表")
    parser.add_argument("--track", help="用哪条轨的歌词标注各段")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    timed = (args.groups, args.phones, args.track)
    if any(timed) and not all(timed):
        parser.error("--groups、--phones 和 --track 需要一起给出")
    if args.gap < 0 or (args.range and not args.range[0] < args.range[1]):
        parser.error("--gap 不能为负，--range 的终点必须晚于起点")
    try:
        rates = [sf.info(path).samplerate for path in (args.before, args.after)]
        if rates[0] != rates[1]:
            raise ValueError(f"两份音频的采样率不同（{rates[0]} 和 {rates[1]}），无法逐采样比较")
        before, after = (load(path, args.origin, *(args.range or (None, None))) for path in (args.before, args.after))
        lyrics = syllables(*timed) if all(timed) else []
        write(compare(before, after, args.threshold, args.gap, lyrics), args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
