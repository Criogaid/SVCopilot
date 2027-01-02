"""逐采样比较同一条音频的两版，列出哪些时间段变了、变了多少。不判断好坏，也不判断听不听得出。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.changes A.wav B.wav
"""

import argparse
from collections.abc import Iterable
from itertools import combinations
from pathlib import Path

import numpy as np

from tools.audio.common import FLOOR, RATE, Clip, Window, band_power, db, power, read_window, syllables, thirds_power, write
from tools.phrase_captions import Syllable
from tools.production_files import check_states, digest, file_states
from tools.project_clock import TIME_EPS, sample_index

HOP = RATE // 100


def spans(changed: np.ndarray, gap: float) -> list[tuple[int, int]]:
    """把相隔不超过 gap 秒的变化帧连成段，返回（首帧，末帧后一帧）。"""
    frames = np.flatnonzero(changed)
    if not len(frames):
        return []
    parts = np.split(frames, np.flatnonzero(np.diff(frames) - 1 > gap * RATE / HOP + 1e-6) + 1)
    return [(int(part[0]), int(part[-1]) + 1) for part in parts]


def compare(before: Clip, after: Clip, threshold: float, gap: float, lyrics: list[Syllable]) -> dict:
    return compare_windows(before, after, threshold, gap, lyrics, ())[0]


def compare_windows(before: Clip, after: Clip, threshold: float, gap: float, lyrics: list[Syllable],
                    windows: Iterable[tuple[float, float]]) -> tuple[dict, set[tuple[float, float]]]:
    """从 48 kHz 逐采样差找出超过门限的工程秒窗。仅展示用的变化段按 10 ms 分帧并合并静隙。"""
    count = min(len(before.samples), len(after.samples))
    a, b = before.samples[:count], after.samples[:count]
    difference = np.abs(b - a).max(axis=1)
    limit = 10 ** (threshold / 20)
    hits = set()
    for start, end in windows:
        first = sample_index(start, before.start, RATE)
        stop = first + 1 if start == end else sample_index(end, before.start, RATE)
        if difference[max(0, first):max(0, stop)].max(initial=0.) > limit:
            hits.add((start, end))

    peaks = np.maximum.reduceat(difference, np.arange(0, count, HOP))
    changed = peaks > limit
    rows, outside = [], np.ones(len(peaks), bool)
    duration = 0
    for first, last in spans(changed, gap):
        outside[first:last] = False
        x, y = (part[first * HOP:last * HOP] for part in (a, b))
        duration += len(x)
        start, end = before.start + first * HOP / RATE, before.start + min(last * HOP, count) / RATE
        old, new = band_power(x), band_power(y)
        rows.append({
            "start": round(start, 9), "end": round(end, 9),
            **({"text": "".join(s.lyric for s in lyrics if s.start < end and s.end > start)} if lyrics else {}),
            "differencePeakDb": db(float(peaks[first:last].max()) ** 2),
            "levelDb": {"A": db(power(x)), "B": db(power(y))},
            "bandsDeltaDb": {name: round(db(new[name]) - db(old[name]), 2) for name in old},
        })
    return {
        "seconds": {"A": [round(before.start, 9), round(before.end, 9)], "B": [round(after.start, 9), round(after.end, 9)]},
        "identical": len(before.samples) == len(after.samples) and not difference.any(),
        "changedSeconds": round(duration / RATE, 9),
        "outsidePeakDb": db(float(peaks[outside].max()) ** 2) if outside.any() else None,
        "changes": rows,
    }, hits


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


def _level(value: float, *, digits=2) -> float | None:
    return db(value, digits=digits) if value > FLOOR else None


def _peak(sums: np.ndarray, width: int, window: Window, begin: int) -> dict | None:
    if len(sums) <= width:
        return None
    levels = (sums[width:]-sums[:-width])/width
    strongest = float(levels.max())
    if strongest <= FLOOR:
        return None
    # At half the report resolution, a tie is not a unique accent.
    ties = np.flatnonzero(levels >= strongest * 10**(-.005/10))
    first, last = (window.origin+(window.first+begin+int(i))/window.rate for i in (ties[0], ties[-1]))
    return dict(start=round(first, 9), lastEquivalent=round(last, 9), rmsDb=db(strongest))

def _detail(window: Window, start: float, end: float, f0, phones) -> dict:
    """Use the actual sample grid for evidence, even when the full comparison resamples."""
    rate = window.rate
    begin, stop = (sample_index(t, window.origin, rate) - window.first for t in (start, end))
    if not 0 <= begin < stop <= window.count:
        raise ValueError("每个 --focus 窗口必须完整落在所有版本和选区中，且至少有一个采样")
    data = window.samples[begin:stop]
    parts = thirds_power(data, rate)
    level = _level(power(data), digits=None)
    # Compare an attack with sustained energy. Neither peak identifies a phone
    # or semantic stress. Sum channel powers, including in opposite polarity.
    center = pulse = body = None
    short = max(1, sample_index(.005, 0, rate))
    if len(data) >= short:
        energy = np.einsum("ij,ij->i", data, data) / data.shape[1]
        sums = np.cumsum(np.r_[0., energy])
        pulse = _peak(sums, short, window, begin)
        body = _peak(sums, max(1, sample_index(.060, 0, rate)), window, begin)
        if level is not None:
            # First moment at sample centres. Reuse the cumulative energy
            # instead of constructing a second full-length array of times.
            frames = len(data) - .5 - float(sums[1:-1].sum()) / float(sums[-1])
            center = round(1000 * frames / rate, 3)
    high = None
    if rate >= 10000 and len(data) >= round(rate*.01):
        bands = band_power(data, size=round(rate*.01), rate=rate)
        high = _level(bands["2k-5k"], digits=None)
    result = dict(rmsDb=level, highDb=high, strongest5ms=pulse, strongest60ms=body,
                  energyCenterMs=center, thirdsDb=[_level(x) for x in parts] if parts else None)
    if phones is not None:
        result["phones"] = [[s.onset, s.lyric, p, a, b] for s in phones for p, a, b in s.phones
                            if sample_index(a, window.origin, rate) < stop+window.first
                            and sample_index(b, window.origin, rate) > begin+window.first and b > a]
    if f0 is not None:
        # All timestamps rounding onto samples [begin, stop) belong here,
        # even when the requested decimal seconds are between samples.
        lo, hi = (window.origin+(window.first+i-.5)/rate for i in (begin, stop))
        ids = f0.cut(lo, hi)
        points = []
        for i in ids:
            t = f0.times[i]
            # A fixed 10 ms support interval starts at the frame. Do not
            # borrow energy from the previous vowel or shorten a final cell.
            first = sample_index(t+TIME_EPS, window.origin, rate) - window.first
            last = sample_index(t+.01+TIME_EPS, window.origin, rate) - window.first
            full = begin <= first < last <= stop
            measured = _level(power(window.samples[first:last])) if full else None
            midi = f0.midi[i] if measured is not None else None
            points.append([t, midi, f0.periodicity[i], measured])
        result["pitch"] = dict(expected=f0.expected(lo, hi), valid=sum(p[1] is not None for p in points),
                               energyWindowMs=[0, 10], frames=points)
    return result


def _delta(left, right):
    return round(right-left, 2) if None not in (left, right) else None


def focus(paths, windows, options, lyrics) -> dict:
    """One pass over the materials. No classification of cause from one repeat."""
    from tools.f0_gestures import dry
    from tools.pitch_frames import frames

    if options.f0 and len(options.f0) != len(paths):
        raise ValueError("--f0 要按 A、B、A2（如有）各给一份对应的单声部文件")
    names = ("A", "B", "A2")[:len(windows)]
    sources, pitches, tables = {}, {}, {}
    for index, (name, path) in enumerate(zip(names, paths, strict=True)):
        source = sources[name] = dict(file=str(path))
        if options.f0:
            trace = options.f0[index]
            rows, binding = frames(trace, path, full_hop=True)
            if not binding["matched"] or not rows:
                raise ValueError("--f0 需要含音源摘要的非空 F0 文件，请用 crepe_pitch --bound")
            source.update(sha256=binding["audioSha256"], f0=str(trace), f0Sha256=digest(trace),
                          f0Coverage=binding["coverage"])
            pitches[name] = dry(rows, options.origin, .01, .55)
        else:
            source.update(sha256=digest(path))
    if options.groups:
        tables["A"] = lyrics
        for name, pair in (("A", (options.groups, options.phones)), ("B", options.b_timing)):
            if not pair:
                continue
            groups, timing = pair
            sources[name]["labels"] = dict(track=options.track, groups=str(groups), phones=str(timing),
                                            groupsSha256=digest(groups), phonesSha256=digest(timing))
            if name == "B":
                tables[name] = syllables(groups, timing, options.track)
    result = []
    for a, b in options.focus:
        if not np.isfinite([a, b]).all() or not a < b:
            raise ValueError("--focus 需要递增的两个有限工程秒")
        views = {key: _detail(w, a, b, pitches.get(key), tables.get(key))
                 for key, w in zip(names, windows, strict=True)}
        deltas = {}
        for earlier, later in (("A", "B"), ("A", "A2"), ("A2", "B")):
            if earlier in views and later in views:
                deltas[f"{later}-{earlier}"] = {
                    k: _delta(views[earlier][k], views[later][k]) for k in ("rmsDb", "highDb")}
        # Only round *after* computing signed differences.
        for view in views.values():
            for key in ("rmsDb", "highDb"):
                if view[key] is not None:
                    view[key] = round(view[key], 2)
        row = dict(seconds=[a, b], views=views, deltaDb=deltas)
        if pitches:
            grids = [tuple(x[0] for x in v["pitch"]["frames"]) for v in views.values()]
            row["samePitchGrid"] = bool(grids[0]) and len(set(grids)) == 1
        result.append(row)
    return dict(origin=options.origin, sampleRate=windows[0].rate, sources=sources,
                repeatKind=options.repeat_kind or ("unspecified" if options.repeat else None),
                windows=result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("before", type=Path, help="A 版")
    parser.add_argument("after", type=Path, help="B 版，须与 A 从同一工程秒开始")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则比较整个文件")
    parser.add_argument("--repeat", type=Path, help="A 版同设置独立重导 A2，另列三对同时窗差异，不抵消变化")
    parser.add_argument("--focus", nargs=2, action="append", type=float, metavar=("START", "END"),
                        help="补查同一工程短窗内的电平、字内强弱和频带，可重复")
    parser.add_argument("--repeat-kind", choices=("export", "resynthesis"),
                        help="标明 A2 是重复导出还是独立重合成，来自调用者的说明")
    parser.add_argument("--b-timing", nargs=2, type=Path, metavar=("GROUPS", "PHONES"),
                        help="B 版同轨两表，仅标注 --focus，不能用 A 表代替")
    parser.add_argument("--f0", nargs="+", type=Path, help="按 A、B、A2（如有）顺序加 --bound 单声部 F0")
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
    if (args.repeat_kind or args.b_timing or args.f0) and not args.focus:
        parser.error("--repeat-kind、--b-timing、--f0 只在 --focus 下有效")
    if args.repeat_kind and not args.repeat:
        parser.error("--repeat-kind 需要 --repeat")
    if args.b_timing and not all(timed):
        parser.error("--b-timing 需要 --groups、--phones 和 --track")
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
        states = file_states([*paths, args.groups, args.phones, *(args.b_timing or ()), *(args.f0 or ())])
        files = [read_window(path, args.origin, *(args.range or (None, None))) for path in paths]
        if len({x.rate for x in files}) != 1:
            raise ValueError(f"音频采样率不同（{'、'.join(str(x.rate) for x in files)}），无法逐采样比较")
        if args.repeat and len({x.samples.shape[1] for x in files}) != 1:
            raise ValueError("--repeat 需要三份音频的声道数相同")
        before, after, *repeat = files
        lyrics = syllables(*timed) if all(timed) else []
        result = compare(before.clip(), after.clip(), args.threshold, args.gap, lyrics)
        result["identical"] = np.array_equal(before.samples, after.samples)
        if repeat:
            result["repeat"] = repeat_windows(before, after, repeat[0], args.threshold, lyrics)
        if args.focus:
            result["focus"] = focus(paths, files, args, lyrics)
        check_states(states)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError, OverflowError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
