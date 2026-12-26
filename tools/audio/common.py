"""tools/audio 各脚本共用的读取、分窗和频段计算。只读本地文件。"""

import json
import math
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from tools.capture import Capture
from tools.json_records import read
from tools.phrase_captions import Syllable, captions
from tools.project_clock import sample_index

RATE = 48000
FLOOR = 1e-12
BANDS = {"80-500": (80, 500), "500-2k": (500, 2000), "2k-5k": (2000, 5000), "5k-12k": (5000, 12000)}
# 元音和拨音以这些字符开头，覆盖日语、英语音素及常见的 X-SAMPA 元音。
VOWELS = tuple("aeiouAEIOUN@7y")


@dataclass(frozen=True)
class Clip:
    """双声道片段。start 是第一个采样对应的工程秒。"""

    samples: np.ndarray
    start: float

    @property
    def end(self) -> float:
        return self.start + len(self.samples) / RATE

    def cut(self, start: float, end: float) -> np.ndarray:
        first, last = (sample_index(t, self.start, RATE) for t in (start, end))
        return self.samples[max(0, first):max(0, last)]


def load(path: Path, origin: float = 0.0, start: float | None = None, end: float | None = None) -> Clip:
    """读取工程秒 start 到 end 的部分，统一成 48 kHz 双声道。超出文件的部分不补零。"""
    with sf.SoundFile(path) as stream:
        rate, frames = stream.samplerate, stream.frames
        first = 0 if start is None else max(0, sample_index(start, origin, rate))
        last = frames if end is None else min(frames, sample_index(end, origin, rate))
        if last <= first:
            raise ValueError(f"{path} 不含指定的工程区间，请核对 --origin 和 --range")
        stream.seek(first)
        samples = stream.read(last - first, always_2d=True)
    if not np.isfinite(samples).all():
        raise ValueError(f"{path} 含有非有限的采样值")
    if samples.shape[1] > 2:
        raise ValueError(f"{path} 需要单声道或双声道音频")
    if samples.shape[1] == 1:
        samples = np.repeat(samples, 2, axis=1)
    if rate != RATE:
        common = math.gcd(rate, RATE)
        samples = resample_poly(samples, RATE // common, rate // common, axis=0)
    return Clip(samples, origin + first / rate)


def db(power: float) -> float:
    return round(10 * math.log10(max(power, FLOOR)), 2)


def power(samples: np.ndarray) -> float:
    return float(np.mean(samples ** 2)) if samples.size else 0.0


def spectrum(samples: np.ndarray, size: int = 2048) -> tuple[np.ndarray, np.ndarray]:
    """各帧功率谱的平均值，声道取平均。返回（频率，功率），各频点功率之和等于采样的均方。"""
    channels = samples if samples.ndim == 2 else samples[:, None]
    if len(channels) < size:
        channels = np.pad(channels, ((0, size - len(channels)), (0, 0)))
    window = np.hanning(size)
    starts = np.arange(0, len(channels) - size + 1, size // 2)
    total = np.zeros(size // 2 + 1)
    for first in starts:
        total += (np.abs(np.fft.rfft(channels[first:first + size] * window[:, None], axis=0)) ** 2).mean(axis=1)
    total[1:-1] *= 2
    return np.fft.rfftfreq(size, 1 / RATE), total / (len(starts) * size * np.sum(window ** 2))


def band_power(samples: np.ndarray) -> dict[str, float]:
    freq, energy = spectrum(samples)
    return {name: float(energy[(freq >= low) & (freq < high)].sum()) for name, (low, high) in BANDS.items()}


def band_shares(samples: np.ndarray) -> dict[str, float]:
    """各频段占总能量的分贝数。"""
    freq, energy = spectrum(samples)
    total = max(float(energy.sum()), FLOOR)
    return {name: db(float(energy[(freq >= low) & (freq < high)].sum()) / total) for name, (low, high) in BANDS.items()}


def core(syllable: Syllable) -> int:
    """音节里承载音高的音素下标：第一个元音或拨音，没有时取最长的音素。元音前的 y（やゆよ、you）是半元音，不算。"""
    symbols = [p[0] for p in syllable.phones]
    for i, symbol in enumerate(symbols):
        if symbol.startswith(VOWELS) and not (symbol == "y" and "".join(symbols[i + 1:i + 2]).startswith(VOWELS)):
            return i
    return max(range(len(syllable.phones)), key=lambda i: syllable.phones[i][2] - syllable.phones[i][1])


def captured_track(groups: Path, phones: Path, track: str):
    doc = read(groups)
    capture = Capture.from_doc(doc)
    tracks = captions(doc, read(phones), capture=capture)
    if track not in tracks:
        raise ValueError(f"音素表里没有轨道 {track!r}，可选：{', '.join(sorted(tracks)) or '无'}")
    return doc, capture, tracks[track]


def syllables(groups: Path, phones: Path, track: str) -> list[Syllable]:
    _, _, items = captured_track(groups, phones, track)
    return sorted(items.values(), key=lambda s: s.start)


def phrases(items: Iterable[Syllable], gap: float = 0.25) -> list[list[Syllable]]:
    """按音素之间的停顿分句，换气音符（br）总是另起一句。"""
    result: list[list[Syllable]] = []
    for item in items:
        breath = item.phones[0][0] == "br"
        if result and not breath and item.start - max(s.end for s in result[-1]) < gap:
            result[-1].append(item)
        else:
            result.append([item])
    return result


def delta(before: object, after: object) -> object:
    """两份同结构结果的数值差（后减前）。任一边缺值时为 null，文字和列表不比较。"""
    if isinstance(before, dict) and isinstance(after, dict):
        rows = {k: delta(before[k], after[k]) for k in before if k in after}
        return {k: v for k, v in rows.items() if v is not None} or None
    if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (before, after)):
        return round(after - before, 3)
    return None


def write(result: object, output: Path | None) -> None:
    text = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=1)
    # 纯数字的列表写成一行，便于直接阅读。
    text = re.sub(r"\[\n\s*([-+.\deE,\s]+?)\n\s*\]", lambda m: "[" + " ".join(m[1].split()) + "]", text)
    if output is None:
        sys.stdout.write(text + "\n")
        return
    with output.open("x", encoding="utf-8") as stream:
        stream.write(text)
