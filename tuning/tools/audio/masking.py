"""估计人声放进伴奏后还剩多少响度，按句、按音符的辅音和元音、按频段列出，找出被盖住的地方。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.masking --vocal AVER.wav --backing INST.wav --groups G.json --phones P.json --track AVER
听觉模型为 Moore、Glasberg 与 Baer 1997 年的部分响度模型。字段说明见 docs/audio-analysis.md。
"""

import argparse
from pathlib import Path

import numpy as np

from tools.audio.common import FLOOR, RATE, Clip, core, phrases, syllables, write
from tools.audio.mix_features import loudness, mixed

SIZE, HOP = 2048, 960  # 43 ms 的窗，每 20 ms 一帧
REGIONS = {"50-250": (50, 250), "250-1k": (250, 1000), "1k-2k": (1000, 2000), "2k-4k": (2000, 4000),
           "4k-8k": (4000, 8000), "8k-14k": (8000, 14000)}
# 自由声场的听阈，dB SPL（ISO 389-7）。
QUIET = ((50, 44.0), (63, 37.5), (80, 31.5), (100, 26.5), (125, 22.1), (160, 17.9), (200, 14.4), (250, 11.4),
         (315, 8.6), (400, 6.2), (500, 4.4), (630, 3.0), (800, 2.2), (1000, 2.4), (1250, 3.5), (1600, 1.7),
         (2000, -1.3), (2500, -4.2), (3150, -6.0), (4000, -5.4), (5000, -1.5), (6300, 6.0), (8000, 12.6),
         (10000, 13.9), (12500, 12.3), (14000, 18.0))
# 1997 模型随频率变化的参数：频率、听阈处的兴奋（dB）、刚好听见所需的信噪比 K（dB）、A、α。500 Hz 以上除 K 外不变。
FACTORS = ((50, 28.2, 13.3, 8.80, 0.2670), (100, 13.4, 5.3, 6.40, 0.2240), (200, 6.7, 0.4, 5.10, 0.2060),
           (500, 3.73, -2.4, 4.72, 0.2000), (1000, 3.73, -3.0, 4.72, 0.2000))
SCALE = 0.046871
EASE = 10.0  # 原模型高估音乐中的遮蔽，K 降低 10 dB 后与听音实验最接近（Ma、Reiss 与 Black 2014）


def cams(hz: np.ndarray) -> np.ndarray:
    """频率对应的听觉滤波器序号（ERB 数）。"""
    return 21.366 * np.log10(0.004368 * hz + 1)


def width(hz: np.ndarray) -> np.ndarray:
    return 24.673 * (0.004368 * hz + 1)


class Ear:
    """各听觉滤波器的参数，以及把频谱并成约八分之一 ERB 一格的索引。"""

    def __init__(self) -> None:
        number = np.arange(2.0, 39.0, 0.5)
        self.centers = (10 ** (number / 21.366) - 1) / 0.004368
        self.centers = self.centers[(self.centers >= 50) & (self.centers <= 14000)]
        points, still, ratio, slope, power = np.array(FACTORS).T
        spot = np.log(self.centers)
        quiet, ratio, self.a, self.alpha = (np.interp(spot, np.log(points), v) for v in (still, ratio, slope, power))
        self.quiet, self.k, self.gain = 10 ** (quiet / 10), 10 ** ((ratio - EASE) / 10), 10 ** ((3.73 - quiet) / 10)
        freq = np.fft.rfftfreq(SIZE, 1 / RATE)
        self.chosen = (freq >= 40) & (freq <= 15000)
        freq = freq[self.chosen]
        self.first = np.unique(np.round(cams(freq) * 8), return_index=True)[1]
        self.hz = np.add.reduceat(freq, self.first) / np.diff(np.append(self.first, len(freq)))
        heard, level = np.array(QUIET).T
        # 听阈强度的纯音在自己的滤波器里正好产生听阈兴奋，由此得到外耳与中耳的传递。
        entry = np.interp(np.log(self.hz), np.log(points), still) - np.interp(np.log(self.hz), np.log(heard), level)
        self.entry = 10 ** (entry / 10)

    def spectra(self, samples: np.ndarray, gain: float) -> np.ndarray:
        """每帧各格进入耳蜗的能量，两声道相加。gain 把满刻度能量换算成声压级对应的能量。"""
        padded = np.pad(samples, ((SIZE // 2, SIZE // 2), (0, 0)))
        frames = np.lib.stride_tricks.sliding_window_view(padded, SIZE, axis=0)[::HOP]
        window = np.hanning(SIZE)
        energy = 2 * (np.abs(np.fft.rfft(frames * window, axis=2)) ** 2).sum(axis=1) / (SIZE * np.sum(window ** 2))
        return np.add.reduceat(energy[:, self.chosen], self.first, axis=1) * self.entry * gain

    def excite(self, total: np.ndarray, parts: list[np.ndarray]) -> list[np.ndarray]:
        """各声音在每个滤波器里的兴奋。滤波器低频侧随总声级变宽，所有声音共用同一形状，因此可以相加。"""
        near = np.abs(self.hz[:, None] - self.hz) <= width(self.hz) / 2
        level = 10 * np.log10(np.maximum(total @ near, 1e-3))
        base = 4 * self.centers / width(self.centers)
        away = (self.hz[:, None] - self.centers) / self.centers
        results = [np.empty((len(total), len(self.centers))) for _ in parts]
        reference = 4 * 1000 / width(np.array(1000.0))
        for i, row in enumerate(level):
            lower = np.maximum(base * (1 - 0.35 / reference * (row[:, None] - 51)), 0.1 * base)
            slope = np.where(away < 0, lower, base) * np.abs(away)
            shape = (1 + slope) * np.exp(-slope)
            for result, part in zip(results, parts):
                result[i] = part[i] @ shape
        return results

    def specific(self, ours: np.ndarray, theirs: np.ndarray) -> np.ndarray:
        """各滤波器的部分响度（宋每 ERB）。theirs 为零时就是单独听的响度。"""

        def grow(value: np.ndarray) -> np.ndarray:
            return (value * self.gain + self.a) ** self.alpha - self.a ** self.alpha

        ours = np.maximum(ours, 1e-10)
        limit = self.k * theirs + self.quiet
        above = grow(ours + theirs) - (grow(theirs + limit) - grow(self.quiet)) * (limit / ours) ** 0.3
        below = ((2 * ours / (ours + limit)) ** 1.5 * grow(self.quiet) * (grow(ours + theirs) - grow(theirs))
                 / (grow(limit + theirs) - grow(theirs)))
        return SCALE * np.maximum(np.where(ours >= limit, above, below), 0)


def loss(alone: float, inside: float) -> float | None:
    """响度减少了多少方。响度每减半约为 10 方，最多记 60。"""
    return round(min(60.0, 10 * float(np.log2(alone / max(inside, FLOOR)))), 1) if alone > 0.02 else None


def measure(ear: Ear, vocal: Clip, backing: Clip, gain: float, start: float, end: float) -> dict[str, np.ndarray]:
    ours, theirs = (ear.spectra(c.cut(start, end), gain) for c in (vocal, backing))
    size = min(len(ours), len(theirs))
    ours, theirs = ear.excite(ours[:size] + theirs[:size], [ours[:size], theirs[:size]])
    return {"times": start + np.arange(size) * HOP / RATE, "alone": ear.specific(ours, np.zeros_like(theirs)),
            "inside": ear.specific(ours, theirs)}


def summary(ear: Ear, found: dict[str, np.ndarray], start: float, end: float, bands: bool) -> dict[str, object]:
    # 相邻滤波器相隔半个 ERB，两耳相同，因此总响度为各滤波器之和乘以 0.5 再乘以 2。
    chosen = (found["times"] >= start) & (found["times"] < end)
    if not chosen.any():
        chosen = np.arange(len(found["times"])) == np.argmin(np.abs(found["times"] - (start + end) / 2))
    alone, inside = found["alone"][chosen], found["inside"][chosen]
    # 只算人声真正出声的帧，句内停顿不拉低平均。
    active = alone.sum(axis=1) > 0.1 * alone.sum(axis=1).max(initial=0)
    alone, inside = (v[active].mean(axis=0) if active.any() else np.zeros(len(ear.centers)) for v in (alone, inside))
    row: dict[str, object] = {"sones": round(float(alone.sum()), 1), "lostPhon": loss(float(alone.sum()), float(inside.sum()))}
    if bands:
        row["bandsLostPhon"] = {name: loss(float(alone[near].sum()), float(inside[near].sum()))
                                for name, (low, high) in REGIONS.items()
                                for near in [(ear.centers >= low) & (ear.centers < high)]}
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vocal", type=Path, nargs="+", required=True, help="要听清的人声分轨，多条会相加")
    parser.add_argument("--backing", type=Path, nargs="+", required=True, help="同时响起的其他分轨，多条会相加")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则测整个文件")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--level", type=float, default=75.0, help="播放音量：整体响度对应的声压级 dB SPL")
    parser.add_argument("--step", type=float, default=5.0, help="没有音素表时，每段的秒数")
    parser.add_argument("--groups", type=Path, help="capture.lua 的分组表")
    parser.add_argument("--phones", type=Path, help="同版的音素表")
    parser.add_argument("--track", help="用哪条轨的歌词分句")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    timed = (args.groups, args.phones, args.track)
    if any(timed) and not all(timed):
        parser.error("--groups、--phones 和 --track 需要一起给出")
    if args.step < 0.1 or not 40 <= args.level <= 100 or (args.range and not args.range[0] < args.range[1]):
        parser.error("--step 至少 0.1，--level 应在 40 到 100 之间，--range 的终点必须晚于起点")
    try:
        start, end = args.range or (None, None)
        vocal, backing = (mixed(p, args.origin, start, end) for p in (args.vocal, args.backing))
        stop = min(vocal.end, backing.end)
        if args.range and (vocal.start > start + 1e-3 or stop < end - 1e-3):
            raise ValueError("音频没有覆盖指定的工程区间，请核对 --origin 和 --range")
        size = min(len(vocal.samples), len(backing.samples))
        whole = loudness(vocal.samples[:size] + backing.samples[:size])["integratedLufs"]
        if whole is None:
            raise ValueError("这段音频近乎静音")
        ear, gain = Ear(), 10 ** ((args.level - whole) / 10)
        rows = []
        if all(timed):
            lines = [line for line in phrases(syllables(args.groups, args.phones, args.track))
                     if line[0].start >= vocal.start - 1e-3 and max(s.end for s in line) <= stop + 1e-3]
            if not lines:
                raise ValueError("区间内没有完整的乐句")
            for line in lines:
                first, last = line[0].start, max(s.end for s in line)
                found = measure(ear, vocal, backing, gain, first, last)
                notes = []
                for item in line:
                    at = item.phones[core(item)]
                    row = {"lyric": item.lyric, "vowelLostPhon": summary(ear, found, at[1], at[2], False)["lostPhon"]}
                    if at[1] - item.start >= 0.02:
                        row["consonantLostPhon"] = summary(ear, found, item.start, at[1], False)["lostPhon"]
                    notes.append(row)
                rows.append({"text": "".join(s.lyric for s in line), "seconds": [round(first, 3), round(last, 3)],
                             **summary(ear, found, first, last, True), "notes": notes})
        else:
            for first in np.arange(vocal.start, stop - 0.1, args.step):
                last = min(float(first) + args.step, stop)
                found = measure(ear, vocal, backing, gain, float(first), last)
                rows.append({"seconds": [round(float(first), 3), round(last, 3)], **summary(ear, found, float(first), last, True)})
        write({"mixLufs": whole, "levelDbSpl": args.level, "phrases": rows}, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
