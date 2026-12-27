"""分离主唱与拆分前人声的电平旁证。合唱或和声独自出现也会标记。"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from tools.audio.common import FLOOR, db, power, read_window


def _levels(samples, width):
    count = len(samples) // width
    if not count:
        return np.empty(0)
    # 按通道平均功率，不用相加波形，以免反相抵消。
    blocks = samples[:count * width].reshape(count, -1)
    return np.einsum("ij,ij->i", blocks, blocks, dtype=np.float64) / blocks.shape[1]


def _limit(levels):
    # 取整段中至少 200 ms 支持的高电平作参照，忽略单个尖峰和末尾填充。
    top = np.partition(levels, -10)[-10] if len(levels) >= 10 else levels.max(initial=0.)
    return float(top) * 1e-4


def _limit_db(levels):
    """低于本文件参照 40 dB 暂缓比较。少于 200 ms 不推断整轨强弱。"""
    return db(_limit(levels)) if len(levels) >= 10 else None


def low_level_limit(samples, rate):
    return _limit_db(_levels(samples, max(1, round(.02*rate))))


def _edges(length, rate):
    if rate < 1000:
        raise ValueError("分离输入采样率须至少 1 kHz")
    # Integer form of nearest-sample rounding, ties towards the next sample.
    return (np.arange(1 + length * 1000 // rate) * rate + 500) // 1000


def _energy(samples, rate):
    edges = _edges(len(samples), rate)
    frame = np.einsum("ij,ij->i", samples, samples, dtype=np.float64) / samples.shape[1]
    return np.add.reduceat(frame[:edges[-1]], edges[:-1])


@dataclass(eq=False)
class Track:
    path: Path
    rate: int
    frames: int
    channels: int
    levels: np.ndarray
    energy: np.ndarray | None

    @property
    def limit_db(self):
        return _limit_db(self.levels)

    def same_samples(self, other):
        # 逐窗电平不同即可排除。仅在完全相符时再核对原采样，避免把反相信号认作副本。
        if ((self.rate, self.frames, self.channels) != (other.rate, other.frames, other.channels)
                or not np.array_equal(self.levels, other.levels)):
            return False
        with sf.SoundFile(self.path) as a, sf.SoundFile(other.path) as b:
            return all(np.array_equal(x, y) for x, y in zip(a.blocks(4*self.rate), b.blocks(4*self.rate), strict=True))


def scan(path, *, split=False):
    """全曲门限只需 20 ms 窗。核对分离时再保留每毫秒的功率和。"""
    levels, energy = [], []
    with sf.SoundFile(path) as stream:
        rate, length, channels = stream.samplerate, stream.frames, stream.channels
        if not length or channels not in (1, 2):
            raise ValueError(f"{path} 需要非空单声道或双声道音频")
        width = max(1, round(.02*rate))
        tail, count = None, 0
        # 整秒分块保持每毫秒的量化相位。11025 Hz 等的 20 ms 整帧窗另留余数。
        for data in stream.blocks(blocksize=4*rate, always_2d=True):
            if not np.isfinite(data).all():
                raise ValueError(f"{path} 含有非有限的采样值")
            count += len(data)
            if split:
                energy.append(_energy(data, rate))
            if tail is not None:
                data = np.concatenate((tail, data))
            levels.append(_levels(data, width))
            extra = len(data) % width
            tail = data[-extra:].copy() if extra else None
        if count != length:
            raise ValueError(f"{path} 采样不完整")
    return Track(path, rate, length, channels, np.concatenate(levels), np.concatenate(energy) if split else None)


# An exactly -18 dB ratio may differ by a few ulps after summation.
RATIO = 10**(-18/10) * (1 + 1e-9)


def _borderline(read, length, rate, floor, start):
    """59 ms on the coarse grid can be 60 ms off-grid. Check native samples."""
    count, step = round(.060*rate), round(.001*rate)
    left, right = max(0, start-step), min(length-count, start)
    if right < left:
        return None
    candidates = np.arange(left, right+1) - left
    def levels(x):
        sums = np.cumsum(np.r_[0., np.einsum("ij,ij->i", x, x, dtype=np.float64) / x.shape[1]])
        edges = np.rint(np.arange(61)*rate/1000).astype(int)
        def mean(i,j):
            return (sums[candidates+j]-sums[candidates+i])/(j-i)
        return np.array([mean(i,j) for i,j in zip(edges,edges[20:])])

    full, solo = map(levels, read(left, right+count))
    valid = np.flatnonzero(np.all((full >= floor) & (solo <= full*RATIO), axis=0))
    if valid.size:
        a = left + int(valid[0])
        return a, a+count


def _ranges(blocks, lead, length, rate, floor, read):
    if length < .06 * rate:
        return
    # 20 ms sliding windows on a 1 ms grid. An offset of 1 ms must not hide
    # three consecutive 20 ms of weak lead. Round both edges from file time.
    edges = _edges(length, rate)
    active = blocks >= floor * np.diff(edges)
    full, solo = (np.convolve(x, np.ones(20), "valid") for x in (blocks, lead))
    low = (full >= floor * (edges[20:] - edges[:-20])) & (solo <= full * RATIO)
    bounds = np.flatnonzero(np.diff(low, prepend=False, append=False))
    for i, j in bounds.reshape(-1, 2):
        if j-i < 40:
            continue
        # A strong onset in the last millisecond of a window does not make
        # the preceding 19 ms of digital silence part of a weak lead.
        present = np.flatnonzero(active[i:j+19])
        if not len(present) or present[-1] - present[0] < 58:
            continue
        a, b = int(edges[i+present[0]]), int(edges[i+present[-1]+1])
        if b-a < round(.06*rate):
            precise = _borderline(read, length, rate, floor, a)
            if not precise:
                continue
            a, b = precise
        yield a, b


def file_ranges(vocals: Track, lead: Track):
    """返回未舍入的文件秒，与 weak_lead 同一判据。仅临界候选回读约 61 ms 的原采样。"""
    if (vocals.rate, vocals.frames) != (lead.rate, lead.frames):
        raise ValueError("合并人声与分离主唱须同起点、采样率和长度")
    if vocals.energy is None or lead.energy is None:
        raise ValueError("核对分离需要两条声部的逐毫秒功率")
    rate = vocals.rate

    def read(i, j):
        return (read_window(track.path, 0., i/rate, j/rate).samples for track in (vocals, lead))

    floor = max(FLOOR, _limit(vocals.levels))
    for a, b in _ranges(vocals.energy, lead.energy, vocals.frames, rate, floor, read):
        yield a/rate, b/rate


def weak_lead(vocals: np.ndarray, lead: np.ndarray, rate: int, first: int) -> list[dict[str, object]]:
    """Input-clock windows in seconds. Keep the decision relative to the vocals' own gain."""
    length = len(vocals)
    if length != len(lead) or not length:
        raise ValueError("分离前后须为等长的非空声部")
    if length < .06 * rate:
        return []
    floor = max(FLOOR, _limit(_levels(vocals, max(1, round(.02*rate)))))
    spans = []
    for a, b in _ranges(_energy(vocals, rate), _energy(lead, rate), length, rate, floor,
                        lambda i, j: (vocals[i:j], lead[i:j])):
        interval = [round((first + k) / rate, 6) for k in (a, b)]
        part = power(lead[a:b])
        spans.append({"range": interval, "inputDb": db(power(vocals[a:b])),
                      "leadDb": db(part) if part else None})
    return spans
