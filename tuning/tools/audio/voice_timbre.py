"""测量干声元音的音色：发声松紧、周期倍增、共振峰和频谱包络，可对比同窗的两版。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_timbre A.wav --range 41.4 41.8 --compare B.wav
参数与 voice_features 相同。字段说明见 docs/audio-analysis.md。
"""

import math

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import butter, find_peaks, resample_poly, sosfiltfilt

from tools.audio.common import FLOOR, RATE, core, spectrum
from tools.audio.voice_features import SLOW, Voice, command, compare, demodulate

PERIOD = 256  # 重采样后每个周期的点数
BLOCK = 12  # 每帧的周期数，使 1/2 和 1/3 阶都落在整数频点
GAP = 250.0  # 共振峰两侧谐波采样点的最大间距，Hz
TOP = 8000.0
ORDER = 40
CENTERS = (200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300)


def ratio(top: float, bottom: float) -> float:
    return round(10 * math.log10(max(top, FLOOR) / max(bottom, FLOOR)), 2)


def tracked(voice: Voice, tone: dict, start: float, end: float) -> tuple[np.ndarray, np.ndarray] | None:
    """按音高曲线重采样，使每个周期点数相同，谐波因此不随颤音和滑音模糊。

    返回（各帧功率谱，各帧基频）。频点间隔为 1/BLOCK 阶。不足一帧时返回 None。
    """
    slow = sosfiltfilt(butter(2, 20, fs=SLOW, output="sos"), tone["cents"])[tone["window"]]
    mono = voice.clip.cut(start, end).mean(axis=1)
    hz = 440 * 2 ** ((np.interp(np.arange(len(mono)) / RATE, np.arange(len(slow)) / SLOW, slow) - 6900) / 1200)
    phase = np.concatenate([[0], np.cumsum(hz)[:-1]]) / RATE
    size = BLOCK * PERIOD
    wanted = np.arange(0, phase[-1], 1 / PERIOD)
    if len(wanted) < size:
        return None
    at = np.interp(wanted, phase, np.arange(len(mono)))
    signal = CubicSpline(np.arange(2 * len(mono)) / 2, resample_poly(mono, 2, 1))(at)
    window = np.hanning(size + 1)[:-1]
    starts = np.arange(0, len(signal) - size + 1, size // 4)
    frames = np.stack([signal[i:i + size] for i in starts]) * window
    energy = np.abs(np.fft.rfft(frames, axis=1)) ** 2 / (size * np.sum(window ** 2)) * 2
    return energy, np.array([np.mean(np.interp(at[i:i + size], np.arange(len(hz)), hz)) for i in starts])


def harmonics(energy: np.ndarray, hz: np.ndarray, top: float) -> np.ndarray:
    """各帧第 1 到第 n 个谐波的功率，n 由最高的基频决定。"""
    count = max(2, int(top / hz.max()))
    centers = BLOCK * np.arange(1, count + 1)
    return sum(energy[:, centers + k] for k in (-1, 0, 1))


def subharmonic(energy: np.ndarray, hz: np.ndarray) -> dict[str, float]:
    """谐波之间 1/2 和 1/3 处的能量。声带隔一个或两个周期重复时才会在这里出现谱峰。"""
    count = max(2, int(4000 / hz.max()))
    total = float(harmonics(energy, hz, 4000).sum())
    base = BLOCK * np.arange(count)
    between = {k: float(energy[:, base + k].sum()) for k in (3, 4, 6, 8, 9)}
    third = between[4] + between[8]
    return {"halfDb": ratio(between[6] * 1.5, total), "halfAboveFloorDb": ratio(between[6], (between[3] + between[9]) / 2),
            "thirdDb": ratio(third * 1.5, total), "thirdAboveFloorDb": ratio(third / 2, between[6])}


def prominence(mono: np.ndarray, hz: float) -> float | None:
    """倒谱峰突出度：倒谱在一个周期处的峰高于回归线的分贝数，取各帧中位数。"""
    size, hop = 2048, RATE // 100
    if len(mono) < size:
        return None
    frames = np.stack([mono[i:i + size] for i in range(0, len(mono) - size + 1, hop)]) * np.hanning(size)
    level = 10 * np.log10(np.maximum(np.abs(np.fft.rfft(frames, axis=1)) ** 2, FLOOR))
    cepstrum = 20 * np.log10(np.maximum(np.abs(np.fft.irfft(level, axis=1)), 1e-9))
    lags = np.arange(round(0.001 * RATE), round(RATE / 60))
    line = np.polyfit(lags, cepstrum[:, lags].T, 1)
    near = np.arange(math.floor(RATE / hz * 0.92), math.ceil(RATE / hz * 1.08) + 1)
    peak = near[np.argmax(cepstrum[:, near], axis=1)]
    heights = cepstrum[np.arange(len(peak)), peak] - (line[0] * peak + line[1])
    return round(float(np.median(heights)), 2)


def envelope(power: np.ndarray, hz: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """用各帧谐波共同拟合一条平滑包络（带正则的离散倒谱），每帧另有一个增益。

    音高移动时各帧谐波落在不同频率，合起来的采样比单帧密。返回（频率，分贝，谐波采到的频率）。
    """
    count = power.shape[1]
    freq = (hz[:, None] * np.arange(1, count + 1)).ravel()
    level = 10 * np.log10(np.maximum(power, FLOOR)).ravel()
    frame = np.repeat(np.arange(len(hz)), count)
    m = np.arange(1, ORDER + 1)
    gains = np.zeros((len(freq), len(hz)))
    gains[np.arange(len(freq)), frame] = 1
    basis = np.hstack([gains, np.cos(np.pi * np.outer(freq, m) / TOP)])
    penalty = np.concatenate([np.zeros(len(hz)), m ** 2 * math.sqrt(5e-9 * len(freq))])
    rows = np.vstack([basis, np.diag(penalty)[len(hz):]])
    weights = np.linalg.lstsq(rows, np.concatenate([level, np.zeros(ORDER)]), rcond=None)[0][len(hz):]
    grid = np.arange(100.0, TOP, 10.0)
    return grid, np.cos(np.pi * np.outer(grid, m) / TOP) @ weights, np.sort(freq)


def resonances(grid: np.ndarray, curve: np.ndarray, sampled: np.ndarray) -> list[dict[str, float]]:
    """包络在 200–5000 Hz 的峰。gapHz 是峰两侧最近的谐波采样点之间的距离，真实位置可在其中任意处。

    距离超过 GAP 时谐波太稀，峰多半只是谐波本身，不列出。音高越高、越稳，能列出的越少。
    """
    result = []
    for at in find_peaks(curve, prominence=1.5)[0]:
        hz = float(grid[at])
        if max(200.0, sampled[0]) <= hz <= 5000:
            above = int(np.searchsorted(sampled, hz))
            gap = sampled[min(above, len(sampled) - 1)] - sampled[max(above - 1, 0)]
            if gap <= GAP:
                result.append({"hz": round(hz), "gapHz": round(float(gap)), "db": round(float(curve[at] - curve.max()), 1)})
    return result


def timbre(voice: Voice, start: float, end: float) -> dict[str, object]:
    row: dict[str, object] = {"seconds": [round(start, 3), round(end, 3)]}
    mono = voice.clip.cut(start, end)
    freq, energy = spectrum(mono)
    low, high = (float(energy[(freq >= a) & (freq < b)].sum()) for a, b in ((50, 1000), (1000, 5000)))
    row["alphaDb"] = ratio(high, low)
    tone = demodulate(voice, start, end)
    blocks = tracked(voice, tone, start, end) if tone else None
    if blocks is None:
        return {**row, "hz": None, "h1h2Db": None, "sprDb": None, "cppDb": None, "subharmonic": None,
                "resonances": [], "envelopeDb": None}
    energy, hz = blocks
    middle = float(np.median(hz))
    power = harmonics(energy, hz, TOP)
    typical = np.median(power, axis=0)
    at = middle * np.arange(1, len(typical) + 1)
    ring, body = typical[(at >= 2000) & (at <= 4000)], typical[at < 2000]
    grid, curve, sampled = envelope(power, hz)
    inside = (grid >= sampled[0]) & (grid <= 6300)
    curve = curve - curve[inside].mean()
    return {**row, "hz": round(middle, 1), "h1h2Db": ratio(typical[0], typical[1]),
            "sprDb": ratio(ring.max(), body.max()) if len(ring) and len(body) else None,
            "cppDb": prominence(mono.mean(axis=1), middle), "subharmonic": subharmonic(energy, hz),
            "resonances": resonances(grid, curve, sampled),
            "envelopeDb": {str(c): round(float(np.interp(c, grid, curve)), 1) if c >= 0.9 * sampled[0] else None
                           for c in CENTERS}}


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    if lines is None:
        return timbre(voice, start, end)
    rows = []
    for line in lines:
        notes = [{"lyric": s.lyric, "phones": [p[0] for p in s.phones], "vowel": timbre(voice, *s.phones[core(s)][1:])}
                 for s in line]
        rows.append({"text": "".join(s.lyric for s in line),
                     "seconds": [round(line[0].start, 3), round(max(s.end for s in line), 3)], "notes": notes})
    return {"phrases": rows}


def distance(before: dict, after: dict) -> float | None:
    """两条包络去掉整体电平后的均方根差，单位 dB。"""
    a, b = before["envelopeDb"], after["envelopeDb"]
    if a is None or b is None:
        return None
    gaps = [b[k] - a[k] for k in a if a[k] is not None and b[k] is not None]
    return round(float(np.std(gaps)), 2) if gaps else None


def contrast(before: dict, after: dict) -> dict:
    result = compare(before, after)
    for row in [n for p in result["phrases"] for n in p["notes"]] if "phrases" in result else [result]:
        pair = [row[k]["vowel"] if "phrases" in result else row[k] for k in ("A", "B")]
        row["distanceDb"] = distance(*pair)
    return result


if __name__ == "__main__":
    command(__doc__, analyze, contrast)
