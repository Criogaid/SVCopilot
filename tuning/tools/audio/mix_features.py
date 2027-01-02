"""测量总混的响度、真峰值和左右声道，并比较人声与伴奏在各句、各频段的强弱。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.mix_features MixDown.wav --vocal AVER.wav --backing INST.wav --step 5
响度按 ITU-R BS.1770-4 计算。字段说明见 docs/audio-analysis.md。
分轨比较按共同采样区间 commonSeconds 取 frames50ms 个完整帧。尾部未计入的时长见 tailMs。
active 只描述完整帧。人声活动帧内没有可测伴奏时，相对电平留空。
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import lfilter, resample_poly

from tools.audio.common import (BANDS, FLOOR, RATE, Clip, Window, band_power, db, phrases, power,
                                read_window, syllables, write)
from tools.project_clock import TIME_EPS, sample_index

# BS.1770-4 给出的 48 kHz K 加权系数：高频搁架与高通。
SHELF = ((1.53512485958697, -2.69169618940638, 1.19839281085285), (1.0, -1.69065929318241, 0.73248077421585))
HIGHPASS = ((1.0, -2.0, 1.0), (1.0, -1.99004745483398, 0.99007225036621))


def weighted(samples: np.ndarray) -> np.ndarray:
    return lfilter(*HIGHPASS, lfilter(*SHELF, samples, axis=0), axis=0)


def blocks(samples: np.ndarray, seconds: float, hop: float) -> np.ndarray:
    """K 加权后各块的能量（两声道之和）。"""
    size, step = round(seconds * RATE), round(hop * RATE)
    total = np.concatenate([[0.0], np.cumsum((samples ** 2).sum(axis=1))])
    starts = np.arange(0, len(samples) - size + 1, step)
    return np.maximum((total[starts + size] - total[starts]) / size, 0)


def lufs(energy: float) -> float | None:
    return round(-0.691 + 10 * float(np.log10(energy)), 2) if energy > 1e-10 else None


def gated(energy: np.ndarray, relative: float) -> np.ndarray:
    """先去掉 -70 LUFS 以下的块，再去掉比剩余平均值低 relative LU 以上的块。"""
    loud = energy[energy > 10 ** ((-70 + 0.691) / 10)]
    return loud[loud > loud.mean() * 10 ** (-relative / 10)] if len(loud) else loud


def loudness(samples: np.ndarray) -> dict[str, float | None]:
    signal = weighted(samples)
    momentary, short = blocks(signal, 0.4, 0.1), blocks(signal, 3.0, 0.1)
    kept, spread = gated(momentary, 10), gated(short, 20)
    levels = 10 * np.log10(spread) if len(spread) else np.zeros(0)
    return {"integratedLufs": lufs(float(kept.mean())) if len(kept) else None,
            "maxMomentaryLufs": lufs(float(momentary.max())) if len(momentary) else None,
            "maxShortTermLufs": lufs(float(short.max())) if len(short) else None,
            "rangeLu": round(float(np.percentile(levels, 95) - np.percentile(levels, 10)), 2) if len(levels) else None}


def peaks(clip: Clip, *, rate: int = RATE) -> dict[str, object]:
    """采样峰值与 4 倍过采样的真峰值。overs 为达到或超过满刻度的采样数。"""
    return _peaks(clip.samples, clip.start, rate)


def _peaks(samples: np.ndarray, start: float, rate: int) -> dict[str, object]:
    size, pad, best, at = 10 * rate, 256, 0.0, start
    for first in range(0, len(samples), size):
        begin = max(0, first - pad)
        over = np.abs(resample_poly(samples[begin:first + size + pad], 4, 1, axis=0)).max(axis=1)
        over = over[4 * (first - begin):][:4 * size]
        index = int(np.argmax(over))
        if over[index] > best:
            best, at = float(over[index]), start + (first + index / 4) / rate
    return {"samplePeakDb": db(float(np.max(samples ** 2, initial=0))), "truePeakDb": db(best ** 2),
            "seconds": round(at, 3), "overs": int(np.sum(np.abs(samples) >= 1))}


def stereo(samples: np.ndarray) -> dict[str, float | None]:
    """两声道的相关系数，以及左右之差相对左右之和的能量（dB）。单声道时后者为 null。"""
    left, right = samples.T
    scale = float(np.sqrt(np.mean(left ** 2) * np.mean(right ** 2)))
    side, mid = power(left - right), power(left + right)
    return {"correlation": round(float(np.mean(left * right)) / scale, 3) if scale > FLOOR else None,
            "sideToMidDb": db(side / mid) if side > FLOOR and mid > FLOOR else None,
            "balanceDb": round(db(power(right)) - db(power(left)), 2)}


def meter(window: Window) -> dict[str, object]:
    """从同一原采样窗测量。响度使用 48 kHz，峰值保留原始声道数及采样率。"""
    native = window.samples
    clip = window.clip()
    # 重采样会向上取整。最后不足一帧的时间不能凑成完整的响度分析块。
    complete = window.count * RATE // window.rate
    return {"meterRate": RATE, "peakRate": window.rate,
            "loudness": loudness(clip.samples[:complete]),
            "peak": _peaks(native, clip.start, window.rate),
            "stereo": stereo(np.broadcast_to(native, (len(native), 2)))}


@dataclass(frozen=True)
class _Stems(Clip):
    # 各原文件的工程原点、采样率、首帧和末帧后一帧。只留边界，不保留第二份 PCM。
    sources: tuple[tuple[float, int, int, int], ...]
    gaps: tuple[np.ndarray, ...] = ()


def _silent_spans(source: Window) -> np.ndarray:
    """重采样也会产生余响。只保留原文件中可能覆盖整帧的数字静音区间。"""
    silent = source.samples[:, 0] == 0
    if source.samples.shape[1] == 2:
        silent &= source.samples[:, 1] == 0
    edges = np.flatnonzero(np.diff(silent, prepend=False, append=False)).reshape(-1, 2)
    return edges[edges[:, 1] - edges[:, 0] >= source.rate // 20] + source.first


def mixed(paths: list[Path], origin: float, start: float | None, end: float | None, *,
          keep_missing: bool = False) -> Clip:
    """把多条分轨按采样相加，长度取最短的一条。"""
    clips, sources, gaps = [], [], []
    for path in paths:
        try:
            source = read_window(path, origin, start, end)
        except ValueError:
            if not keep_missing or start is None or end is None:
                raise
            # 只查文件头，确认区间落在文件外或小于一个原采样。格式、空文件和采样错误照常报告。
            info = sf.info(path)
            a, b = (sample_index(t, origin, info.samplerate) for t in (start, end))
            if not info.frames or info.channels not in (1, 2) or max(a, 0) < min(b, info.frames):
                raise
            edge = min(max(a, 0), info.frames)
            sources.append((origin, info.samplerate, edge, edge))
            continue
        sources.append((origin, source.rate, source.first, source.first + source.count))
        if source.rate != RATE or len(paths) > 1:
            gaps.append(_silent_spans(source))
        clips.append(source.clip())
    if len(clips) != len(paths):
        return _Stems(np.empty((0, 2)), origin, tuple(sources))
    if len(clips) == 1:
        return _Stems(clips[0].samples, clips[0].start, tuple(sources), tuple(gaps))
    left = max(c.start for c in clips)
    data = [c.cut(left, c.end) for c in clips]
    size = min(map(len, data))
    if max(map(len, data)) - size > RATE // 10:
        raise ValueError("分轨长度相差超过 0.1 秒，请确认它们来自同一次导出")
    return _Stems(np.sum([x[:size] for x in data], axis=0), left, tuple(sources), tuple(gaps))


def _common_span(vocal: Clip, backing: Clip, start: float, end: float) -> tuple[float, float] | None:
    """先按各源的采样时钟核对覆盖，再取共同的工程秒。不借重采样向上取整的末帧。"""
    left, right = -math.inf, math.inf
    for clip in (vocal, backing):
        sources = clip.sources if isinstance(clip, _Stems) else ((clip.start, RATE, 0, len(clip.samples)),)
        for origin, rate, first, last in sources:
            a, b = (sample_index(t, origin, rate) for t in (start, end))
            if a < first or b > last:
                return None
            left, right = max(left, origin + a / rate), min(right, origin + b / rate)
    return left, right


def _frame_power(clip: Clip, start: float, raw: np.ndarray, filtered: np.ndarray) -> np.ndarray:
    """K 加权功率只用于实际有信号的帧，不能把前一字的滤波尾巴当作下一字。"""
    count, hop, channels = raw.shape
    energy = (filtered[:count * hop].reshape(count, -1) ** 2).mean(axis=1)
    energy[np.einsum("ijk,ijk->i", raw, raw) <= FLOOR * hop * channels] = 0
    if isinstance(clip, _Stems) and clip.gaps:
        silent = np.ones(count, dtype=bool)
        for (origin, rate, _, _), spans in zip(clip.sources, clip.gaps, strict=True):
            if not len(spans):
                return energy  # 至少一条分轨没有这么长的静音。
            edges = np.array([sample_index(start + i * hop / RATE, origin, rate) for i in range(count + 1)])
            j = np.searchsorted(spans[:, 0], edges[:-1], side="right") - 1
            silent &= (j >= 0) & (edges[1:] <= spans[j, 1])
        energy[silent] = 0
    return energy


def balance(vocal: Clip, backing: Clip, windows: list[tuple[str | None, float, float]], *,
            require_backing: bool = False) -> list[dict[str, object]]:
    """只统计共同区间内的完整 50 ms 帧。tailMs 是末尾未计入的余长，不补零。"""
    voice_k, back_k = (Clip(weighted(c.samples), c.start) for c in (vocal, backing))
    hop = RATE // 20
    rows = []
    for text, start, end in windows:
        row: dict[str, object] = {"text": text} if text is not None else {}
        row.update(seconds=[round(start, 3), round(end, 3)], commonSeconds=None, frames50ms=None,
                   tailMs=None, active=None, differenceLu=None, bandsDb=None, backingLouderShare=None)
        rows.append(row)
        span = _common_span(vocal, backing, start, end)
        if span is None:
            row["issue"] = "人声或伴奏未覆盖该窗"
            continue
        parts = [c.cut(*span) for c in (voice_k, back_k)]
        duration = max(0., span[1] - span[0])
        available = math.floor((duration + TIME_EPS) * RATE / hop)
        count = min(min(map(len, parts)) // hop, available)
        row.update(commonSeconds=[round(t, 9) for t in span] if duration else None, frames50ms=count,
                   tailMs=round(1000 * max(0., duration - count * hop / RATE), 6))
        if count <= 0:
            row["issue"] = "共同区间不足 50 ms"
            continue
        raw = [c.cut(*span)[:count * hop].reshape(count, hop, 2) for c in (vocal, backing)]
        energy = _frame_power(vocal, span[0], raw[0], parts[0])
        active = energy > max(energy.max(initial=0) * 1e-3, 1e-7)
        row["active"] = round(float(active.mean()), 3)
        if not active.any():
            continue
        ours = energy[active]
        theirs = _frame_power(backing, span[0], raw[1], parts[1])[active]
        raw = [r[active] for r in raw]
        raw[1][theirs == 0] = 0  # 静音帧也不向频带统计贡献重采样余响。
        if theirs.mean() <= FLOOR or (require_backing and power(raw[1]) <= FLOOR):
            row["issue"] = "人声活动帧内无可测伴奏"
            continue
        ours_bands, theirs_bands = (band_power(r.reshape(-1, 2)) for r in raw)
        row.update(differenceLu=round(db(float(ours.mean())) - db(float(theirs.mean())), 2),
                   bandsDb={k: round(db(ours_bands[k]) - db(theirs_bands[k]), 2) for k in BANDS},
                   backingLouderShare=round(float(np.mean(ours < theirs)), 3))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mix", type=Path, help="总混")
    parser.add_argument("--vocal", type=Path, nargs="+", default=[], help="要与伴奏比较的人声分轨，多条会相加")
    parser.add_argument("--backing", type=Path, nargs="+", default=[], help="伴奏分轨，多条会相加")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则测整个文件")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--step", type=float, default=5.0, help="没有音素表时，每段比较的秒数")
    parser.add_argument("--groups", type=Path, help="capture.lua 的分组表")
    parser.add_argument("--phones", type=Path, help="同版的音素表")
    parser.add_argument("--track", help="用哪条轨的歌词分句")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    timed = (args.groups, args.phones, args.track)
    if any(timed) and not all(timed):
        parser.error("--groups、--phones 和 --track 需要一起给出")
    if bool(args.vocal) != bool(args.backing):
        parser.error("--vocal 和 --backing 需要一起给出")
    if any(timed) and not args.vocal:
        parser.error("分句比较需要 --vocal 和 --backing")
    if not all(map(math.isfinite, (args.origin, args.step, *(args.range or ())))):
        parser.error("--origin、--step 和 --range 需要有限的工程秒")
    if args.step <= 0 or (args.range and not args.range[0] < args.range[1]):
        parser.error("--step 必须为正数，--range 的终点必须晚于起点")
    try:
        start, end = args.range or (None, None)
        window = read_window(args.mix, args.origin, start, end)
        if args.range and (sample_index(start, args.origin, window.rate) < 0
                           or sample_index(end, args.origin, window.rate) > window.frames):
            raise ValueError("音频没有覆盖指定的工程区间，请核对 --origin 和 --range")
        rate = window.rate
        bounds = [window.first, window.first + window.count]
        first, last = (window.origin + i / rate for i in bounds)
        result = {"seconds": [round(first, 3), round(last, 3)], "origin": window.origin, "sourceRange": bounds,
                  "channels": window.samples.shape[1], **meter(window)}
        del window  # 处理分轨时不再占用总混的原采样数据。
        if args.vocal:
            if all(timed):
                lines = phrases(syllables(args.groups, args.phones, args.track))
                windows = [("".join(s.lyric for s in line), line[0].start, max(s.end for s in line)) for line in lines]
                windows = [w for w in windows if sample_index(w[1], args.origin, rate) >= bounds[0]
                           and sample_index(w[2], args.origin, rate) <= bounds[1]]
                if not windows:
                    raise ValueError("区间内没有完整的乐句")
            else:
                begin, stop = args.range or (first, last)
                if args.step * rate < 1:
                    raise ValueError("--step 至少需要一个总混采样帧")
                edges = (begin + i * args.step for i in range(math.ceil((stop - begin) / args.step)))
                windows = [(None, a, min(a + args.step, stop)) for a in edges
                           if sample_index(a, args.origin, rate) < bounds[1]]
            vocal, backing = (mixed(p, args.origin, start, end, keep_missing=True)
                              for p in (args.vocal, args.backing))
            result["vocalMinusBacking"] = balance(vocal, backing, windows)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
