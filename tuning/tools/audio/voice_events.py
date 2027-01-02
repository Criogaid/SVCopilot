"""扫描整条干声，列出咔嗒声、突然断掉的地方、削顶和换气的位置，不需要音符。只列位置和数值，是否真有问题要听了才知道。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_events AVER.wav --range 0 60
字段说明见 docs/audio-analysis.md。
"""

import argparse
from pathlib import Path

import numpy as np
from scipy.linalg import solve_toeplitz
from scipy.signal import lfilter

from tools.audio.common import RATE, Clip, captured_track, db, load, power, write
from tools.phrase_captions import Syllable
from tools.project_clock import sample_index

ORDER, BLOCK = 32, 2048
NEAR, FAR = RATE * 3 // 10000, RATE * 15 // 1000  # 咔嗒声不超过 0.3 ms；15 ms 内至少有一次声门脉冲可作比较
CLICK = 5.0  # 预测误差至少是两侧最大值的几倍
HOP, SIZE = RATE // 100, 2048


def surprise(signal: np.ndarray) -> np.ndarray:
    """线性预测的误差：声道的共鸣被去掉，留下声门脉冲、噪声和波形上的突变。"""
    result = np.zeros(len(signal))
    window = np.hanning(2 * BLOCK)
    padded = np.pad(signal, (BLOCK, 2 * BLOCK))
    for first in range(0, len(signal), BLOCK):
        # padded 比 signal 多出开头的 BLOCK，因此这一帧以要处理的块为中心。
        frame = padded[first + BLOCK // 2:first + BLOCK // 2 + 2 * BLOCK] * window
        spectrum = np.abs(np.fft.rfft(frame, 4 * BLOCK)) ** 2
        lags = np.fft.irfft(spectrum)[:ORDER + 1]
        if lags[0] < 1e-6:
            continue
        lags[0] *= 1 + 1e-6
        coefficients = np.concatenate([[1.0], -solve_toeplitz(lags[:-1], lags[1:])])
        begin = first + BLOCK - ORDER
        block = lfilter(coefficients, 1, padded[begin:first + 2 * BLOCK])[ORDER:]
        result[first:first + BLOCK] = block[:len(signal) - first]
    return result


def clicks(clip: Clip) -> list[dict[str, float]]:
    """预测误差中孤立的尖峰。元音的声门脉冲会按周期重复，辅音的爆破会持续几毫秒，都不孤立。"""
    from scipy.ndimage import maximum_filter1d

    found: dict[int, float] = {}
    sides = clip.samples.T if np.any(clip.samples[:, 0] != clip.samples[:, 1]) else clip.samples.T[:1]
    for signal in sides:
        error = np.abs(surprise(signal))
        # 两侧各取 0.3 到 15 ms 之间的最大值。
        span = FAR - NEAR
        around = maximum_filter1d(error, span, mode="constant")
        shift = NEAR + span // 2
        beside = np.maximum(np.pad(around, (shift, 0))[:len(error)], np.pad(around, (0, shift))[shift:])
        at = np.flatnonzero((error > CLICK * np.maximum(beside, 1e-6)) & (error > 3e-4))
        for i in at[(at >= FAR) & (at < len(error) - FAR)]:  # 选区切口本身就是突变，两侧不全时不判断
            ratio = error[i] / max(beside[i], 1e-6)
            close = next((k for k in found if abs(k - i) < FAR), None)
            if close is None or ratio > found[close]:
                found.pop(close, None)
                found[int(i)] = float(ratio)
    return [{"seconds": round(clip.start + i / RATE, 4), "aboveDb": round(min(60.0, 20 * float(np.log10(found[i]))), 1)}
            for i in sorted(found)]


def runs(flags: np.ndarray, least: int) -> np.ndarray:
    """连续为真且不短于 least 的各段 [起, 止)。"""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], flags.astype(np.int8), [0]]))).reshape(-1, 2)
    return edges[edges[:, 1] - edges[:, 0] >= least]


def gaps(clip: Clip) -> list[dict[str, float]]:
    """声音正响着突然变成静音：静音前或静音后的 2 ms 仍有 -50 dBFS 以上。"""
    side = RATE // 500
    rows = []
    for first, last in runs(np.abs(clip.samples).max(axis=1) < 1e-5, RATE // 2000):
        before, after = (db(power(p)) if len(p) else -120.0
                         for p in (clip.samples[max(0, first - side):first], clip.samples[last:last + side]))
        if max(before, after) > -50:
            rows.append({"seconds": round(clip.start + first / RATE, 4), "ms": round(1000 * (last - first) / RATE, 1),
                         "beforeDb": before, "afterDb": after})
    return rows


def release_rises(clip: Clip, items: list[Syllable], breaths: list[dict],
                  occupied: tuple[tuple[float, float], ...] = ()) -> list[dict]:
    """在同轨两字之间找独立的能量回升。按两声道功率计算，不能据此认定有人再唱。"""
    width = RATE // 200  # 5 ms，两个相邻帧不借用对方或下一声母的采样
    rows = []
    sounding_until = -np.inf
    for prev, nxt in zip(items, items[1:]):
        left, right = prev.end, nxt.start
        sounding_until = max(sounding_until, left)
        if (left < sounding_until or right <= left or prev.release_cut or nxt.attack_cut
                or prev.phones[-1][0] == "br" or nxt.phones[0][0] == "br"):
            continue
        start = max(prev.start, left - .06)
        if (sample_index(start, clip.start, RATE) < 0 or sample_index(right, clip.start, RATE) > len(clip.samples)
                or any(a < right and b > left for a, b in occupied)):
            continue
        before = db(power(clip.cut(start, left)))
        if before < -60:
            continue
        gap = clip.cut(left, right)
        if len(gap) < 10 * width:  # 至少 4 帧低谷、4 帧回升、2 帧回落
            continue
        frames = gap[:len(gap) // width * width].reshape(-1, width, 2)
        energy = np.mean(frames ** 2, axis=(1, 2))
        loud = energy >= 1.e-6
        # 两帧低电平才划出一段空隙。一个周期的起伏不能将下一声母拆成两段。
        pauses = runs(~loud, 2)
        for (lo, hi), (j, _) in zip(pauses, pauses[1:]):
            if hi - lo < 4 or j - hi < 4:
                continue
            low = runs(energy[lo:hi] <= 10 ** -6.5, 4)
            high = runs(loud[hi:j], 4)
            if not len(low) or not len(high):
                continue
            a, b = low[-1] + lo
            i = high[0, 0] + hi
            floor = db(float(energy[a:b].mean()))
            level = db(float(energy[i:j].mean()))
            first, last = left + int(i) / 200, left + int(j) / 200
            if level - floor < 10 or any(v["seconds"] < last and v["seconds"] + v["ms"] / 1000 > first
                                          for v in breaths):
                continue
            rows.append({"seconds": round(first, 4), "ms": int(j - i) * 5, "levelDb": level,
                         "gap": [round(left, 4), round(right, 4)], "after": prev.lyric, "before": nxt.lyric,
                         "quietStart": round(left + int(a) / 200, 4), "quietMs": int(b - a) * 5,
                         "quietDb": floor, "belowPreviousDb": round(before - level, 2)})
    return rows


def flats(clip: Clip) -> list[dict[str, float]]:
    """波峰被削平：连续 3 个以上采样停在同一个高电平。相距 50 ms 以内的合成一处。"""
    rows: list[dict[str, float]] = []
    for signal in clip.samples.T:
        level = np.abs(signal)
        same = np.concatenate([[False], (np.abs(np.diff(signal)) < 1e-6) & (level[1:] > 0.1)])
        for first, last in runs(same, 2):
            at = clip.start + first / RATE
            close = next((r for r in rows if abs(r["seconds"] - at) < 0.05), None)
            if close:
                close["count"] += 1
            else:
                rows.append({"seconds": round(at, 4), "levelDb": db(float(level[first]) ** 2), "count": 1})
    return sorted(rows, key=lambda r: r["seconds"])


def breaths(clip: Clip) -> list[dict[str, float]]:
    """换气：没有周期、能量集中在 1 到 5 kHz、持续 90 ms 以上的气流声。"""
    mono = np.pad(clip.samples.mean(axis=1), SIZE // 2)
    frames = np.lib.stride_tricks.sliding_window_view(mono, SIZE)[::HOP]
    window, freq = np.hanning(SIZE), np.fft.rfftfreq(2 * SIZE, 1 / RATE)
    own = np.fft.irfft(np.abs(np.fft.rfft(window, 2 * SIZE)) ** 2)
    lags = slice(RATE // 1100, RATE // 75)
    level, flags = [], []
    for first in range(0, len(frames), 2000):
        energy = np.abs(np.fft.rfft(frames[first:first + 2000] * window, 2 * SIZE, axis=1)) ** 2
        low, middle, high = (energy[:, (freq >= a) & (freq < b)].sum(axis=1) + 1e-12
                             for a, b in ((100, 1000), (1000, 5000), (5000, 16000)))
        repeat = np.fft.irfft(np.where((freq > 80) & (freq < 4000), energy, 0), axis=1)
        periodic = (repeat[:, lags] / own[lags]).max(axis=1) / (repeat[:, 0] / own[0] + 1e-12)
        level.append((low + middle + high) / (SIZE * np.sum(window ** 2)))
        flags.append((periodic < 0.6) & (low < middle) & (high < middle))
    level = np.concatenate(level)
    loud = float(np.percentile(level[level > 1e-7], 75)) if np.any(level > 1e-7) else 1.0
    flags = np.concatenate(flags) & (level > max(loud * 1e-4, 1e-7))
    # 分析窗长 43 ms，会把短促的声音拉长，所以每帧正中的 10 ms 里也要有声音。
    middle = mono[(SIZE - HOP) // 2:][:len(level) * HOP]
    middle = np.pad(middle, (0, len(level) * HOP - len(middle))).reshape(-1, HOP)
    flags &= (middle ** 2).mean(axis=1) > 0.1 * level
    rows = []
    for first, last in runs(flags, 9):
        own_db = db(float(level[first:last].mean()))
        next_db = db(float(level[last:last + 100].max(initial=0)))
        rows.append({"seconds": round(clip.start + first * HOP / RATE, 2), "ms": int(1000 * (last - first) * HOP / RATE),
                     "levelDb": own_db, "belowNextDb": round(next_db - own_db, 1) if next_db > own_db else None})
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path, help="干声分轨")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则扫描整个文件")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--groups", type=Path, help="可选，配合同版音素表与轨名检查字间能量再起")
    parser.add_argument("--phones", type=Path, help="同版的音素表")
    parser.add_argument("--track", help="与干声对应的轨名")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    timed = (args.groups, args.phones, args.track)
    if any(v is not None for v in timed) and not all(timed):
        parser.error("--groups、--phones、--track 必须一起提供")
    if args.range and not args.range[0] < args.range[1]:
        parser.error("--range 的终点必须晚于起点")
    try:
        clip = load(args.audio, args.origin, *(args.range or (None, None)))
        data = {"seconds": [round(clip.start, 3), round(clip.end, 3)], "clicks": clicks(clip), "gaps": gaps(clip),
                "flats": flats(clip), "breaths": breaths(clip)}
        if all(timed):
            _, capture, notes = captured_track(*timed)
            items = sorted(notes.values(), key=lambda s: s.start)
            # 空音素表没有独立起音，不能把它占用的谱面时间当成两字间的静音。
            paired = {s.source.key for s in items if s.source is not None}
            occupied = tuple(n.require_seconds()[1] for spans in capture.groups for n in spans
                             if n.key.track == args.track and n.visible is not None and n.key not in paired)
            data["releaseRises"] = release_rises(clip, items, data["breaths"], occupied)
        write(data, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
