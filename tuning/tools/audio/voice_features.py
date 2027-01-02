"""测量干声的频段、齿音、粗糙度、颤音、气声和元音中的断声，可对比同窗的两版。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_features A.wav --range 41.4 41.8 --compare B.wav
加 --groups、--phones 和 --track 时按句和音符输出，否则把 --range 当成一个持续的音来量。字段说明见 docs/audio-analysis.md。
"""

import argparse
import math
from pathlib import Path

import numpy as np
from scipy.signal import butter, hilbert, resample_poly, sosfiltfilt

from tools.audio.common import (BANDS, RATE, Clip, band_shares, core, db, delta, phrases, power, read_window,
                                syllables, write)
from tools.audio.crepe_pitch import DEFAULT_THRESHOLD, crepe_pitch
from tools.audio.mix_features import mixed

CONTEXT = 0.25  # 滤波和音高估计需要的前后文
HOP = 0.01
SLOW = 1000  # 起伏分析的采样率
ROUGH = (25.0, 150.0)
VIBRATO = np.arange(3.0, 9.01, 0.1)


def rounded(value: float | None, digits: int = 2) -> float | None:
    return None if value is None or not math.isfinite(value) else round(float(value), digits)


class Voice:
    """原测的工程秒、MIDI 和周期性同格。MIDI 保留三位小数，缺测为 NaN，周期性不舍入。"""

    def __init__(self, path: Path, origin: float, start: float, end: float):
        self.path, self.origin = path, origin
        self.window = read_window(path, origin, max(origin, start - CONTEXT), end + CONTEXT, pitch=True)
        self.clip = self.window.clip()
        np.random.seed(0)
        rows = crepe_pitch(path, self.clip.start - origin, self.clip.end - origin, window=self.window)
        self.times = np.array([r[0] for r in rows]) + origin
        self.midi = np.array([np.nan if r[1] is None else r[1] for r in rows])
        self.viterbi_bins = getattr(rows, "viterbi_bins", None)
        self.periodicity: np.ndarray | None = np.array([r[2] if len(r) > 2 else np.nan for r in rows], dtype=float)
        self.periodicity_threshold = DEFAULT_THRESHOLD

    def pitched(self, start: float, end: float) -> tuple[np.ndarray, np.ndarray]:
        inside = (self.times >= start) & (self.times < end)
        return self.times[inside], self.midi[inside]


def levels(clip: Clip, start: float, end: float) -> dict[str, object]:
    samples = clip.cut(start, end)
    return {"rmsDb": db(power(samples)), "peakDb": db(float(np.max(samples ** 2, initial=0))),
            "bandsDb": band_shares(samples)}


def sibilance(clip: Clip, start: float, end: float) -> dict[str, float]:
    """5–12 kHz 最强的 20 ms，相对整段均方根电平。"""
    low, high = BANDS["5k-12k"]
    first, size = max(start - 0.05, clip.start), RATE // 50
    band = sosfiltfilt(butter(4, (low, high), "bandpass", fs=RATE, output="sos"), clip.cut(first, end + 0.05), axis=0)
    band = band[round((start - first) * RATE):][:round((end - start) * RATE)]
    energy = np.convolve((band ** 2).mean(axis=1), np.ones(size) / size, "valid") if len(band) >= size else np.zeros(1)
    peak = int(np.argmax(energy))
    return {"peakDb": db(float(energy[peak])), "relativeDb": round(db(float(energy[peak])) - db(power(clip.cut(start, end))), 2),
            "seconds": round(start + (peak + size / 2) / RATE, 3)}


def dip(samples: np.ndarray, start: float) -> dict[str, float] | None:
    """元音中间最深的一次电平塌陷：低于其前、其后最高电平中较小者的分贝数。"""
    size, hop = RATE // 50, RATE // 200
    if len(samples) < 3 * size:
        return None
    level = np.array([db(power(samples[i:i + size])) for i in range(0, len(samples) - size + 1, hop)])
    depth = np.minimum(np.maximum.accumulate(level), np.maximum.accumulate(level[::-1])[::-1]) - level
    at = int(np.argmax(depth))
    return {"depthDb": round(float(depth[at]), 2), "seconds": round(start + (at * hop + size / 2) / RATE, 3)}


def band(signal: np.ndarray, low: float, high: float, rate: int) -> np.ndarray:
    return sosfiltfilt(butter(3, (low, high), "bandpass", fs=rate, output="sos"), signal)


def flutter(signal: np.ndarray, top: float) -> dict[str, float]:
    """起伏的峰值幅度、最强的频率，以及集中在该频率附近的能量比例（1 为完全规则）。"""
    size = 8192
    energy = np.abs(np.fft.rfft(signal * np.hanning(len(signal)), size)) ** 2
    freq = np.fft.rfftfreq(size, 1 / SLOW)
    inside = (freq >= ROUGH[0]) & (freq <= top)
    rate = float(freq[inside][np.argmax(energy[inside])])
    near = inside & (np.abs(freq - rate) <= max(0.1 * rate, 2 * SLOW / len(signal)))
    return {"depth": round(math.sqrt(2) * float(np.sqrt(np.mean(signal ** 2))), 3), "rateHz": round(rate, 1),
            "regularity": round(float(energy[near].sum() / max(energy[inside].sum(), 1e-30)), 3)}


def demodulate(voice: Voice, start: float, end: float) -> dict[str, object] | None:
    """以 CREPE 音高为载波解调出基频，每 1 ms 一点。CREPE 自身会平滑快速起伏，并带约 5 音分抖动。

    频率上限不超过基频的 0.7 倍，避免混入相邻谐波。音高不足一半时返回 None。
    """
    times, midi = voice.pitched(start - CONTEXT, end + CONTEXT)
    own = voice.pitched(start, end)[1]
    if end - start < 0.08 or not len(own) or np.isfinite(own).mean() < 0.5:
        return None
    known = np.isfinite(midi)
    hz = 440 * 2 ** ((midi[known] - 69) / 12)
    inside = (times[known] >= start) & (times[known] < end)
    top = min(ROUGH[1], 0.7 * float(np.min(hz[inside])))
    first = max(start - CONTEXT, voice.clip.start)
    mono = voice.clip.cut(first, end + CONTEXT).mean(axis=1)
    analytic = hilbert(sosfiltfilt(butter(2, 70, "highpass", fs=RATE, output="sos"), mono))
    step = RATE // SLOW
    # 用平滑后的音高曲线把基频移到零频，剩下的相位变化就是音高相对该曲线的偏移。
    smooth = np.convolve(np.pad(hz, 4, mode="edge"), np.ones(9) / 9, "valid")
    carrier = np.interp(first + np.arange(len(mono)) / RATE, times[known], smooth)
    base = analytic * np.exp(-2j * np.pi * np.cumsum(carrier) / RATE)
    lowpass = butter(4, top, fs=RATE, output="sos")
    base = (sosfiltfilt(lowpass, base.real) + 1j * sosfiltfilt(lowpass, base.imag))[::step]
    offset = np.gradient(np.unwrap(np.angle(base))) * SLOW / (2 * np.pi)
    carrier = carrier[::step]
    cents = 1200 * np.log2(np.maximum(carrier + offset, carrier / 4) / 440) + 6900
    window = slice(round((start - first) * SLOW), round((end - first) * SLOW))
    return {"top": top, "envelope": np.maximum(resample_poly(np.abs(analytic), 1, step), 0), "cents": cents,
            "strength": np.abs(base), "window": window}


def roughness(tone: dict | None) -> dict[str, object] | None:
    """25–150 Hz 的快速起伏。amplitude 的 depth 为相对平均振幅的比例，pitch 的 depth 单位是音分。"""
    if tone is None or tone["top"] < 2 * ROUGH[0]:
        return None
    top, window = tone["top"], tone["window"]
    slow = sosfiltfilt(butter(2, 20, fs=SLOW, output="sos"), tone["envelope"])
    slow = np.maximum(slow, max(float(np.max(slow[window])) * 0.05, 1e-9))
    amplitude = (band(tone["envelope"], ROUGH[0], top, SLOW) / slow)[window]
    pitch = band(tone["cents"], ROUGH[0], top, SLOW)[window]
    strong = tone["strength"][window]
    # 基频几乎消失的瞬间相位没有意义。
    pitch = np.where(strong > 0.1 * np.median(strong), pitch, 0)
    return {"topHz": round(top, 1), "amplitude": flutter(amplitude, top), "pitch": flutter(pitch, top)}


def harmonicity(signal: np.ndarray, start: float, times: np.ndarray, midi: np.ndarray) -> float | None:
    """谐波与噪声之比（dB）的中位数：一个周期之外的归一化自相关，按窗函数修正。"""
    size = round(0.04 * RATE)
    window = np.hanning(size)
    nfft = 2 * size
    reference = np.fft.irfft(np.abs(np.fft.rfft(window, nfft)) ** 2)
    ratios = []
    for t, note in zip(times, midi):
        first = round((t - start) * RATE) - size // 2
        if not math.isfinite(note) or first < 0 or first + size > len(signal):
            continue
        frame = signal[first:first + size]
        frame = (frame - frame.mean()) * window
        auto = np.fft.irfft(np.abs(np.fft.rfft(frame, nfft)) ** 2)
        if auto[0] <= 1e-12:
            continue
        auto = auto[:size // 2 + size // 4] / auto[0] / (reference[:size // 2 + size // 4] / reference[0])
        lag = RATE / (440 * 2 ** ((note - 69) / 12))
        low, high = int(lag * 0.9), min(int(lag * 1.1) + 2, len(auto) - 1)
        if high - low < 2:
            continue
        at = low + int(np.argmax(auto[low:high]))
        a, b, c = auto[at - 1:at + 2]
        curve = a - 2 * b + c
        best = b - (a - c) ** 2 / (8 * curve) if curve < 0 else b
        best = min(max(float(best), 1e-3), 0.9999)
        ratios.append(10 * math.log10(best / (1 - best)))
    return round(float(np.median(ratios)), 2) if len(ratios) >= 3 else None


def breath(voice: Voice, start: float, end: float) -> dict[str, float | None]:
    times, midi = voice.pitched(start, end)
    first = max(start - 0.05, voice.clip.start)
    mono = voice.clip.cut(first, end + 0.05).mean(axis=1)
    if len(mono) < RATE // 20:
        return {"hnrDb": None, "hnr2k6kDb": None}
    high = sosfiltfilt(butter(4, (2000, 6000), "bandpass", fs=RATE, output="sos"), mono)
    return {"hnrDb": harmonicity(mono, first, times, midi), "hnr2k6kDb": harmonicity(high, first, times, midi)}


def fit_vibrato(times: np.ndarray, midi: np.ndarray) -> tuple[float, float, float]:
    """在二次趋势之外拟合一个正弦，返回（频率，幅度音分，解释掉的剩余方差比例）。"""
    t = times - times.mean()
    trend = np.stack([np.ones_like(t), t, t * t], axis=1)
    rest = midi - trend @ np.linalg.lstsq(trend, midi, rcond=None)[0]
    spread = float(np.sum(rest ** 2))
    best = (float(VIBRATO[0]), 0.0, 0.0)
    if spread <= 1e-12:
        return best
    for rate in VIBRATO:
        basis = np.column_stack([trend, np.sin(2 * np.pi * rate * t), np.cos(2 * np.pi * rate * t)])
        weights = np.linalg.lstsq(basis, midi, rcond=None)[0]
        explained = 1 - float(np.sum((midi - basis @ weights) ** 2)) / spread
        if explained > best[2]:
            best = float(rate), 100 * float(np.hypot(*weights[3:])), explained
    return best


def vibrato(voice: Voice, tone: dict | None, start: float, end: float) -> dict[str, float] | None:
    """逐个 0.5 秒窗口拟合，取幅度乘拟合度最大的窗口。onset 是最早达到其一半幅度的窗口起点。"""
    if tone is None:
        return None
    times, midi = voice.pitched(start, end)
    valid = np.isfinite(midi)
    slow = sosfiltfilt(butter(2, 20, fs=SLOW, output="sos"), tone["cents"])[tone["window"]]
    midi = np.interp(times, start + np.arange(len(slow)) / SLOW, slow) / 100
    size = round(0.5 / HOP)
    rows = []
    for first in range(0, len(midi) - size + 1, 5):
        part = slice(first, first + size)
        if valid[part].mean() >= 0.95:
            use = valid[part]
            rows.append((float(times[first]), *fit_vibrato(times[part][use], midi[part][use])))
    if not rows:
        return None
    best = max(rows, key=lambda r: r[2] * r[3])
    onset = next(r[0] for r in rows if r[2] >= best[2] / 2 and r[3] >= best[3] / 2)
    return {"rateHz": round(best[1], 1), "depthCents": round(best[2], 1), "fit": round(best[3], 3),
            "onsetSeconds": round(onset, 3)}


def sustained(voice: Voice, start: float, end: float) -> dict[str, object]:
    """一个持续元音的全部测量。"""
    midi = voice.pitched(start, end)[1]
    known = midi[np.isfinite(midi)]
    tone = demodulate(voice, start, end)
    return {"seconds": [round(start, 3), round(end, 3)], **levels(voice.clip, start, end),
            "midi": rounded(np.median(known) if len(known) else None),
            "voiced": rounded(len(known) / len(midi) if len(midi) else 0),
            "dip": dip(voice.clip.cut(start, end), start), "roughness": roughness(tone),
            "vibrato": vibrato(voice, tone, start, end), "breath": breath(voice, start, end)}


def note(voice: Voice, item) -> dict[str, object]:
    at = core(item)
    _, start, end = item.phones[at]
    vowel = sustained(voice, start, end)
    result = {"lyric": item.lyric, "phones": [p[0] for p in item.phones], "vowel": vowel}
    if at:
        first = item.phones[0][1]
        lead = levels(voice.clip, first, start)
        result["consonant"] = {"seconds": [round(first, 3), round(start, 3)], **lead,
                               "relativeToVowelDb": round(lead["rmsDb"] - vowel["rmsDb"], 2)}
    return result


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    if lines is None:
        return {**sustained(voice, start, end), "sibilance": sibilance(voice.clip, start, end)}
    rows = []
    for line in lines:
        first, last = line[0].start, max(s.end for s in line)
        rows.append({"text": "".join(s.lyric for s in line), "seconds": [round(first, 3), round(last, 3)],
                     **levels(voice.clip, first, last), "sibilance": sibilance(voice.clip, first, last),
                     "notes": [note(voice, s) for s in line]})
    return {"phrases": rows}


def compare(before: dict, after: dict) -> dict:
    if "phrases" not in before:
        return {"A": before, "B": after, "delta": delta(before, after)}
    rows = []
    for a, b in zip(before["phrases"], after["phrases"], strict=True):
        notes = [{"lyric": x["lyric"], "phones": x["phones"],
                  **{name: {k: v for k, v in row.items() if k not in ("lyric", "phones")} for name, row in (("A", x), ("B", y))},
                  "delta": delta(x, y)}
                 for x, y in zip(a["notes"], b["notes"], strict=True)]
        a, b = ({k: v for k, v in row.items() if k not in ("text", "notes")} for row in (a, b))
        text = before["phrases"][len(rows)]["text"]
        rows.append({"text": text, "A": a, "B": b, "delta": delta(a, b), "notes": notes})
    return {"phrases": rows}


def command(description: str, analyze, compare, gather=syllables, whole: bool = True, reader=Voice,
            backing: bool = False) -> None:
    """按音符或按区间测量干声的命令行，同目录的其他干声脚本也用它。

    gather 读取音符，reader 读取音频。whole 为假时必须给出音符，不能把区间当成一个音来量。
    backing 为真时要求给出伴奏，读入后放在 voice.backing。
    """
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path, help="干声分轨")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--compare", type=Path, metavar="B", help="同一起点的另一版干声")
    if backing:
        parser.add_argument("--backing", type=Path, nargs="+", required=True, help="同一起点的伴奏分轨，多条会相加")
    parser.add_argument("--groups", type=Path, help="capture.lua 的分组表")
    parser.add_argument("--phones", type=Path, help="同版的音素表")
    parser.add_argument("--track", help="分组表里的轨名")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    timed = (args.groups, args.phones, args.track)
    if any(timed) and not all(timed):
        parser.error("--groups、--phones 和 --track 需要一起给出")
    if not whole and not all(timed):
        parser.error("需要 --groups、--phones 和 --track")
    if not any(timed) and not args.range:
        parser.error("没有音素表时需要 --range")
    if args.range and not args.range[0] < args.range[1]:
        parser.error("--range 的终点必须晚于起点")
    try:
        lines = None
        if all(timed):
            items = gather(args.groups, args.phones, args.track)
            if args.range:
                items = [s for s in items if s.start >= args.range[0] and s.end <= args.range[1]]
            if not items:
                raise ValueError("区间内没有完整的音符")
            lines = phrases(items)
        start, end = args.range or (lines[0][0].start, max(s.end for s in lines[-1]))
        voices = [reader(p, args.origin, start, end) for p in (args.audio, args.compare) if p]
        if any(v.clip.start > start + 1e-3 or v.clip.end < end - 1e-3 for v in voices):
            raise ValueError("音频没有覆盖指定的工程区间，请核对 --origin 和 --range")
        if backing:
            under = mixed(args.backing, args.origin, start, end)
            if under.start > start + 1e-3 or under.end < end - 1e-3:
                raise ValueError("伴奏没有覆盖指定的工程区间")
            for v in voices:
                v.backing = under
        results = [analyze(v, start, end, lines) for v in voices]
        write(results[0] if len(results) == 1 else compare(*results), args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


def main() -> None:
    command(__doc__, analyze, compare)


if __name__ == "__main__":
    main()
