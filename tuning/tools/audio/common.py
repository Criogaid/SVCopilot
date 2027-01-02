"""tools/audio 各脚本共用的读取、分窗和频段计算。只读本地文件。"""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from tools.audio.report import write as write
from tools.capture import Capture
from tools.json_records import read
from tools.phrase_captions import Syllable, captions
from tools.production_files import file_state as _identity
from tools.project_clock import TIME_EPS, sample_index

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


@dataclass(frozen=True)
class Window:
    """一次分析持有的原采样率 float64 PCM。无进程级文件缓存，另一次分析重新读取。"""

    identity: tuple
    origin: float
    rate: int
    frames: int
    first: int
    count: int
    _data: np.ndarray

    @property
    def samples(self) -> np.ndarray:
        """原声道和工程区间，不含为音高重采样多读的尾帧。"""
        return self._data[:self.count]

    def clip(self) -> Clip:
        samples = self.samples
        if samples.shape[1] == 1:
            samples = np.repeat(samples, 2, axis=1)
        if self.rate != RATE:
            factor = math.gcd(self.rate, RATE)
            samples = resample_poly(samples, RATE // factor, self.rate // factor, axis=0)
        samples.flags.writeable = False
        return Clip(samples, self.origin + self.first / self.rate)

    def file_slice(self, path: Path, start: float, end: float | None) -> np.ndarray | None:
        """CREPE 使用文件秒，仍按原来的 round 分别取两端，不截取已重采样的 Clip。"""
        if self.identity != _identity(Path(path)):
            raise ValueError(f"{path} 与分析窗口的音源不符或已改变，请重新读取")
        first = round(start * self.rate)
        last = self.frames if end is None else min(self.frames, round(end * self.rate))
        if not self.first <= first < last <= self.first + len(self._data):
            return None
        return self._data[first - self.first:last - self.first]


def read_window(path: Path, origin: float = 0.0, start: float | None = None, end: float | None = None,
                *, pitch: bool = False) -> Window:
    """同一音源只解码一次。工程秒到原采样位置使用共享时钟，不补零。"""
    path = Path(path)
    identity = _identity(path)
    with sf.SoundFile(path) as stream:
        rate, frames = stream.samplerate, stream.frames
        first = 0 if start is None else max(0, sample_index(start, origin, rate))
        last = frames if end is None else min(frames, sample_index(end, origin, rate))
        if last <= first:
            raise ValueError(f"{path} 不含指定的工程区间，请核对 --origin 和 --range")
        if stream.channels not in (1, 2):
            raise ValueError(f"{path} 需要单声道或双声道音频")
        # resample_poly 向上取整到 48 kHz 的整帧。再以 Clip.end 定位原文件时，
        # CREPE 可能还要读不足一个 48 kHz 采样周期的尾音；绝不把它送进 Clip 滤波。
        extra = math.ceil(rate / RATE) if pitch and rate != RATE else 0
        stream.seek(first)
        samples = stream.read(min(frames, last + extra) - first, always_2d=True)
    if identity != _identity(path):
        raise ValueError(f"{path} 在读取中改变，请重新读取")
    if not np.isfinite(samples[:last - first]).all():
        raise ValueError(f"{path} 含有非有限的采样值")
    samples.flags.writeable = False
    return Window(identity, origin, rate, frames, first, last - first, samples)


def load(path: Path, origin: float = 0.0, start: float | None = None, end: float | None = None) -> Clip:
    """读取工程秒 start 到 end 的部分，统一成 48 kHz 双声道。超出文件的部分不补零。"""
    return read_window(path, origin, start, end).clip()


def db(power: float, *, digits: int | None = 2) -> float:
    value = 10 * math.log10(max(power, FLOOR))
    return round(value, digits) if digits is not None else value


def power(samples: np.ndarray) -> float:
    return float(np.mean(samples ** 2)) if samples.size else 0.0


def thirds_power(samples: np.ndarray, rate: int = RATE) -> tuple[float, float, float] | None:
    """Equal outer thirds. Keep any remaining samples in the middle. At least 20 ms per part."""
    third = len(samples) // 3
    if third * 50 < rate:
        return None
    return power(samples[:third]), power(samples[third:-third]), power(samples[-third:])


def _spectral_frames(channels: np.ndarray, size: int, steady: bool) -> Iterable[tuple[np.ndarray, float]]:
    """每帧及其窗权平方和。相邻两帧在同一块采样上交叉渐变。"""
    n = len(channels)
    if n < 2:
        yield channels, n
        return
    # 均分成至多半窗的块，避免最后只剩几个采样。全程最多两种块长。
    count = max(2, math.ceil(n / (size // 2)))
    width, extra = divmod(n, count)
    first = 0
    previous = channels[:0]
    for i in range(count):
        if i == 0 or i == extra:
            length = width + (i < extra)
            # 互补的半 Hann 窗，归一化后每个采样的权重平方和为 1。
            half = np.sin((np.arange(length) + .5) * (np.pi / (2 * length))) ** 2
            rise = (half / np.hypot(half, half[::-1]))[:, None]
        data = channels[first:first + length]
        falling = data * rise[::-1]
        if i:
            yield np.concatenate((previous, falling)), (len(previous) + length) / 2
        elif not steady:
            # 首尾各自镜像，不能把相隔很远的字头和字尾拼进同一帧。
            yield np.concatenate((falling[::-1], falling)) / math.sqrt(2), length / 2
        previous = data * rise
        first += length
    if not steady:
        yield np.concatenate((previous, previous[::-1])) / math.sqrt(2), len(previous) / 2


def spectrum(samples: np.ndarray, size: int = 2048, *, rate: int = RATE,
             steady: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """单边功率谱，声道取平均。默认首尾等权，总功率等于整个选区的均方。

    仅测稳态音色时，steady 让边界渐弱，避免镜像处的斜率变化污染弱谐波。
    """
    if size < 3:
        raise ValueError("频谱窗过短")
    channels = samples if samples.ndim == 2 else samples[:, None]
    total = np.zeros(size // 2 + 1)
    weight = 0.
    for frame, mass in _spectral_frames(channels, size, steady):
        total += (np.abs(np.fft.rfft(frame, n=size, axis=0)) ** 2).mean(axis=1)
        weight += mass
    total[1:(size+1)//2] *= 2
    return np.fft.rfftfreq(size, 1 / rate), total / (max(weight, 1) * size)


def band_power(samples: np.ndarray, *, size: int = 2048, rate: int = RATE) -> dict[str, float]:
    freq, energy = spectrum(samples, size, rate=rate)
    return {name: float(energy[(freq >= low) & (freq < high)].sum()) for name, (low, high) in BANDS.items()}


def band_shares(samples: np.ndarray) -> dict[str, float]:
    """各频段占总能量的分贝数。"""
    freq, energy = spectrum(samples)
    total = max(float(energy.sum()), FLOOR)
    return {name: db(float(energy[(freq >= low) & (freq < high)].sum()) / total) for name, (low, high) in BANDS.items()}


def phone_symbol(label: str) -> str:
    """仅在判读时去掉宿主的 X-SAMPA 前缀。大小写与采集原串都保留。"""
    return label.removeprefix("xsampa:")


def is_vowel(label: str) -> bool:
    """声学检查的元音与拨音候选。此判断不代表识别模型支持该符号。"""
    symbol = phone_symbol(label)
    # A trailing colon can mark length. A foreign namespace cannot name a vowel.
    return ":" not in symbol.rstrip(":") and symbol.startswith(VOWELS)


def core(syllable: Syllable) -> int:
    """音节里承载音高的音素下标：第一个元音或拨音，没有时取最长的音素。元音前的 y（やゆよ、you）是半元音，不算。"""
    phones = syllable.phones
    for i, (symbol, _, _) in enumerate(phones):
        glide = symbol == "y" and i+1 < len(phones) and is_vowel(phones[i+1][0])
        if is_vowel(symbol) and not glide:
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
        if result and not breath and item.start - max(s.end for s in result[-1]) < gap-TIME_EPS:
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
