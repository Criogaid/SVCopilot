"""逐采样比较同一条音频的两版，列出哪些时间段变了、变了多少。不判断好坏，也不判断听不听得出。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.changes A.wav B.wav
"""

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np

from tools.audio.common import RATE, Clip, Window, band_power, db, power, read_window, syllables, write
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


def repeat_windows(a: Window, b: Window, again: Window, threshold: float, lyrics: list[Syllable]) -> dict:
    """Pairwise evidence on original samples, before resampling or gap merging."""
    rate = a.rate
    origin = a.origin + a.first/rate
    lengths = {"A": len(a.samples), "A2": len(again.samples), "B": len(b.samples)}
    count = min(lengths.values())
    limit = 10 ** (threshold / 20)
    pairs = (("A/B", a, b), ("A/A2", a, again), ("A2/B", again, b))

    # A threshold is not transitive. Test each pair on each channel before
    # reducing: three peaks in one frame need not coincide at one sample.
    flags = np.zeros_like(a.samples[:count], dtype=np.uint8)
    for i, (_, left, right) in enumerate(pairs):
        flags[np.abs(left.samples[:count] - right.samples[:count]) > limit] |= 1 << i
    # A native rate may have a fractional number of samples per 10 ms.
    # Start each bin at its first sample rather than rounding every hop.
    hz = min(100, rate)
    bins = np.arange((count-1)*hz//rate + 1, dtype=np.int64)
    ticks = (bins*rate + hz-1)//hz
    codes = np.bitwise_or.reduceat(np.bitwise_or.reduce(flags, axis=1), ticks)
    joint = np.add.reduceat((flags == 7).any(axis=1), ticks)
    codes[joint > 0] |= 8  # Split runs when same-channel coincidence starts or stops.

    edges = np.flatnonzero(np.diff(codes, prepend=0, append=0))
    boundaries = np.append(ticks, count)
    runs = []
    for first, last in zip(edges, edges[1:]):
        code = int(codes[first])
        if not code:
            continue
        start = origin + int(boundaries[first])/rate
        end = origin + int(boundaries[last])/rate
        row = {"start": round(start, 9), "end": round(end, 9),
               "pairs": [name for i, (name, _, _) in enumerate(pairs) if code & (1 << i)],
               "sameSampleTimes": int(joint[first:last].sum())}
        if lyrics:
            row["text"] = "".join(s.lyric for s in lyrics if s.start < end and s.end > start)
        runs.append(row)
    return {"range": [round(origin, 9), round(origin + count/rate, 9)], "sampleRate": rate,
            "tailSamples": {name: n-count for name, n in lengths.items()}, "runs": runs}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path, help="A 版")
    parser.add_argument("after", type=Path, help="B 版，须与 A 从同一工程秒开始")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则比较整个文件")
    parser.add_argument("--repeat", type=Path, help="A 版同设置独立重导 A2，另列三对同时窗差异，不抵消变化")
    parser.add_argument("--origin", type=float, default=0.0, help="各份音频开头对应的工程秒")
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
    if not np.isfinite([args.gap, args.threshold, args.origin, *(args.range or [])]).all():
        parser.error("比较参数必须为有限数")
    if args.gap < 0 or (args.range and not args.range[0] < args.range[1]):
        parser.error("--gap 不能为负，--range 的终点必须晚于起点")
    try:
        paths = [args.before, args.after]
        if args.repeat:
            paths.append(args.repeat)
            if any(x.samefile(y) for x, y in combinations(paths, 2)):
                raise ValueError("--repeat 需要三份独立导出的文件")
        files = [read_window(path, args.origin, *(args.range or (None, None))) for path in paths]
        if len({x.rate for x in files}) != 1:
            raise ValueError(f"音频采样率不同（{'、'.join(str(x.rate) for x in files)}），无法逐采样比较")
        if args.repeat and len({x.samples.shape[1] for x in files}) != 1:
            raise ValueError("--repeat 需要三份音频的声道数相同")
        before, after, *repeat = files
        lyrics = syllables(*timed) if all(timed) else []
        result = compare(before.clip(), after.clip(), args.threshold, args.gap, lyrics)
        if repeat:
            result["repeat"] = repeat_windows(before, after, repeat[0], args.threshold, lyrics)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError, OverflowError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
