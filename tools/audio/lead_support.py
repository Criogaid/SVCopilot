"""分离主唱与拆分前人声的电平旁证。合唱或和声独自出现也会标记。"""

import numpy as np

from tools.audio.common import FLOOR, db, power


def _limit(samples, rate):
    width = max(1, round(.02 * rate))
    count = len(samples) // width
    if not count:
        return None
    # 取整段中至少 200 ms 支持的高电平作参照，忽略单个尖峰和末尾填充。
    # 按通道平均功率，不用相加波形，以免反相抵消。
    blocks = samples[:count * width].reshape(count, -1)
    levels = np.einsum("ij,ij->i", blocks, blocks, dtype=np.float64) / blocks.shape[1]
    top = np.partition(levels, -10)[-10] if count >= 10 else levels.max()
    return float(top) * 1e-4


def low_level_limit(samples, rate):
    """低于本文件参照 40 dB 暂缓比较。少于 200 ms 不推断整轨强弱。"""
    if len(samples) < 10 * round(.02 * rate):
        return None
    return db(_limit(samples, rate))


# An exactly -18 dB ratio may differ by a few ulps after summation.
RATIO = 10**(-18/10) * (1 + 1e-9)


def _borderline(vocals, lead, rate, floor, start):
    """59 ms on the coarse grid can be 60 ms off-grid. Check native samples."""
    count, step = round(.060*rate), round(.001*rate)
    left, right = max(0, start-step), min(len(vocals)-count, start)
    if right < left:
        return None
    candidates = np.arange(left, right+1) - left
    def levels(data):
        x = data[left:right+count]
        sums = np.cumsum(np.r_[0., np.einsum("ij,ij->i", x, x, dtype=np.float64) / x.shape[1]])
        edges = np.rint(np.arange(61)*rate/1000).astype(int)
        def mean(i,j):
            return (sums[candidates+j]-sums[candidates+i])/(j-i)
        return np.array([mean(i,j) for i,j in zip(edges,edges[20:])])

    full, solo = levels(vocals), levels(lead)
    valid = np.flatnonzero(np.all((full >= floor) & (solo <= full*RATIO), axis=0))
    if valid.size:
        a = left + int(valid[0])
        return a, a+count


def weak_lead(vocals: np.ndarray, lead: np.ndarray, rate: int, first: int) -> list[dict[str, object]]:
    """Input-clock windows in seconds. Keep the decision relative to the vocals' own gain."""
    length = len(vocals)
    if length != len(lead) or not length:
        raise ValueError("分离前后须为等长的非空声部")
    if length < .06 * rate:
        return []
    # 20 ms sliding windows on a 1 ms grid. An offset of 1 ms must not hide
    # three consecutive 20 ms of weak lead. Round both edges from file time.
    if rate < 1000:
        raise ValueError("分离输入采样率须至少 1 kHz")
    # Integer form of nearest-sample rounding, ties towards the next sample.
    edges = (np.arange(1 + length * 1000 // rate) * rate + 500) // 1000
    floor = max(FLOOR, _limit(vocals, rate))

    def energy(samples):
        frame = np.einsum("ij,ij->i", samples, samples, dtype=np.float64) / samples.shape[1]
        return np.add.reduceat(frame[:edges[-1]], edges[:-1])

    blocks = energy(vocals)
    active = blocks >= floor * np.diff(edges)
    full, solo = (np.convolve(x, np.ones(20), "valid") for x in (blocks, energy(lead)))
    low = (full >= floor * (edges[20:] - edges[:-20])) & (solo <= full * RATIO)
    bounds = np.flatnonzero(np.diff(low, prepend=False, append=False))
    spans = []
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
            precise = _borderline(vocals, lead, rate, floor, a)
            if not precise:
                continue
            a,b = precise
        interval = [round((first + k) / rate, 6) for k in (a, b)]
        part = power(lead[a:b])
        spans.append({"range": interval, "inputDb": db(power(vocals[a:b])),
                      "leadDb": db(part) if part else None})
    return spans
