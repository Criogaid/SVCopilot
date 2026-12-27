"""测量总混的响度、真峰值和左右声道，并比较人声与伴奏在各句、各频段的强弱。只输出数值。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.mix_features MixDown.wav --vocal AVER.wav --backing INST.wav --step 5
响度按 ITU-R BS.1770-4 计算。字段说明见 docs/audio-analysis.md。
"""

import argparse
from pathlib import Path

import numpy as np
from scipy.signal import lfilter, resample_poly

from tools.audio.common import BANDS, FLOOR, RATE, Clip, band_power, db, load, phrases, power, syllables, write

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
    samples = clip.samples
    size, pad, best, at = 10 * rate, 256, 0.0, 0.0
    for first in range(0, len(samples), size):
        begin = max(0, first - pad)
        over = np.abs(resample_poly(samples[begin:first + size + pad], 4, 1, axis=0)).max(axis=1)
        over = over[4 * (first - begin):][:4 * size]
        index = int(np.argmax(over))
        if over[index] > best:
            best, at = float(over[index]), clip.start + (first + index / 4) / rate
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


def mixed(paths: list[Path], origin: float, start: float | None, end: float | None) -> Clip:
    """把多条分轨按采样相加，长度取最短的一条。"""
    clips = [load(p, origin, start, end) for p in paths]
    size = min(len(c.samples) for c in clips)
    if max(len(c.samples) for c in clips) - size > RATE // 10:
        raise ValueError("分轨长度相差超过 0.1 秒，请确认它们来自同一次导出")
    return Clip(np.sum([c.samples[:size] for c in clips], axis=0), clips[0].start)


def balance(vocal: Clip, backing: Clip, windows: list[tuple[str | None, float, float]], *,
            require_backing: bool = False) -> list[dict[str, object]]:
    """人声减伴奏的电平。只统计人声真正出声的 50 ms 帧，避免句内停顿拉低人声。"""
    voice_k, back_k = (Clip(weighted(c.samples), c.start) for c in (vocal, backing))
    hop = RATE // 20
    rows = []
    for text, start, end in windows:
        row: dict[str, object] = {"text": text} if text is not None else {}
        row["seconds"] = [round(start, 3), round(end, 3)]
        parts = [c.cut(start, end) for c in (voice_k, back_k)]
        count = min(map(len, parts)) // hop
        voice, back = (p[:count * hop].reshape(count, -1) for p in parts)
        energy = (voice ** 2).mean(axis=1)
        active = energy > max(energy.max(initial=0) * 1e-3, 1e-7)
        if not active.any():
            rows.append({**row, "active": 0.0, "differenceLu": None, "bandsDb": None, "backingLouderShare": None})
            continue
        ours, theirs = energy[active], (back ** 2).mean(axis=1)[active]
        raw = [c.cut(start, end)[:count * hop].reshape(count, hop, 2)[active].reshape(-1, 2) for c in (vocal, backing)]
        if require_backing and (theirs.mean() <= FLOOR or power(raw[1]) <= FLOOR):
            # An exposed call has no measurable bed. Also exclude ringing from earlier frames.
            rows.append({**row, "active": round(float(active.mean()), 3), "differenceLu": None,
                         "bandsDb": None, "backingLouderShare": None})
            continue
        ours_bands, theirs_bands = (band_power(r) for r in raw)
        rows.append({**row, "active": round(float(active.mean()), 3),
                     "differenceLu": round(db(float(ours.mean())) - db(float(theirs.mean())), 2),
                     "bandsDb": {k: round(db(ours_bands[k]) - db(theirs_bands[k]), 2) for k in BANDS},
                     "backingLouderShare": round(float(np.mean(ours < theirs)), 3)})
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
    if args.step <= 0 or (args.range and not args.range[0] < args.range[1]):
        parser.error("--step 必须为正数，--range 的终点必须晚于起点")
    try:
        start, end = args.range or (None, None)
        clip = load(args.mix, args.origin, start, end)
        if args.range and (clip.start > start + 1e-3 or clip.end < end - 1e-3):
            raise ValueError("音频没有覆盖指定的工程区间，请核对 --origin 和 --range")
        result = {"seconds": [round(clip.start, 3), round(clip.end, 3)], "loudness": loudness(clip.samples),
                  "peak": peaks(clip), "stereo": stereo(clip.samples)}
        if args.vocal:
            vocal, backing = (mixed(p, args.origin, start, end) for p in (args.vocal, args.backing))
            stop = min(vocal.end, backing.end)
            if all(timed):
                lines = phrases(syllables(args.groups, args.phones, args.track))
                windows = [("".join(s.lyric for s in line), line[0].start, max(s.end for s in line)) for line in lines]
                windows = [w for w in windows if w[1] >= vocal.start - 1e-3 and w[2] <= stop + 1e-3]
                if not windows:
                    raise ValueError("区间内没有完整的乐句")
            else:
                edges = np.arange(vocal.start, stop, args.step)
                windows = [(None, float(a), min(float(a) + args.step, stop)) for a in edges if stop - a >= 0.1]
            result["vocalMinusBacking"] = balance(vocal, backing, windows)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
