"""测量伴奏的和声与节奏：每拍的音级和低音、起音、速度候选、与拍线的偏移，并可画成热图。不猜和弦名，也不判断强拍。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.backing_features INST.wav --groups G.json --range 24 40 --plot out.png
拍线来自 --groups 的工程速度图，或 --bpm 加 --downbeat。都不给时按半秒分段。字段说明见 docs/audio-analysis.md。
"""

import argparse
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from tools.audio.common import FLOOR, RATE, db, load, write
from tools.phrase_review import read
from tools.score import NAMES, Meter, blick_at, chart, current, offbeats

LOW_RATE = 24000
HOP = 480  # 和声每帧 20 ms
STEP = 120  # 起音每帧 5 ms
OCTAVES = 7  # 从 C1 起
UPPER = 24  # C3 起算上方音级，以下算低音
STRIKES = {"low": (30, 150, 1024), "mid": (150, 2500, 1024), "high": (5000, 11000, 512)}  # 频率范围与窗长
LEAD = 0.005  # 窗口先碰到起音，测得的时间固定偏早。用已知时间的鼓点测得
QUARTER = 705600000


class Grid:
    """工程秒与小节拍的换算。"""

    def __init__(self, doc: dict, downbeat: float | None):
        self.doc = doc
        self.meter = Meter(doc["meter"], doc["quarter"])
        if downbeat is not None:
            self.meter.align(blick_at(doc, downbeat))

    def seconds(self, blick: int) -> float:
        mark = [m for m in self.doc["tempo"] if m["position"] <= blick or m is self.doc["tempo"][0]][-1]
        return mark["positionSeconds"] + float(blick - mark["position"]) / self.doc["quarter"] * 60 / mark["bpm"]

    def place(self, seconds: float) -> tuple[int, float]:
        bar, beat, _ = self.meter.place(blick_at(self.doc, seconds))
        return bar, float(beat)

    def beats(self, start: float, end: float) -> list[dict[str, object]]:
        """与区间相交的各拍，首尾按区间截断。"""
        bar, beat, mark = self.meter.place(blick_at(self.doc, start))
        at = blick_at(self.doc, start) - (beat - int(beat)) * self.meter.unit(mark)
        rows = []
        while self.seconds(at) < end - 1e-6:
            # 半个最小刻度的余量避免取整后落回上一拍。
            bar, beat, mark = self.meter.place(round(at) + 1)
            following = at + self.meter.unit(mark)
            first, last = max(start, self.seconds(at)), min(end, self.seconds(following))
            if last - first > 0.02:
                rows.append({"bar": bar, "beat": int(beat), "blick": round(at), "seconds": [first, last]})
            at = following
        return rows

    def cut(self, beats: list[dict[str, object]], places: list[int]) -> list[dict[str, object]]:
        """在拍中间换和弦处切开。"""
        rows = []
        for row in beats:
            start, end = row["seconds"]
            edges = [(start, row["beat"], row["blick"])]
            for blick in places:
                if start + 0.02 < self.seconds(blick) < end - 0.02:
                    edges.append((self.seconds(blick), round(float(self.meter.place(blick)[1]), 2), blick))
            for (first, beat, blick), last in zip(edges, [e[0] for e in edges[1:]] + [end]):
                rows.append({**row, "beat": beat, "blick": blick, "seconds": [first, last]})
        return rows


def steady(bpm: float) -> dict[str, object]:
    """固定速度、4/4 拍的速度图。"""
    return {"quarter": QUARTER, "tempo": [{"position": 0, "positionSeconds": 0.0, "bpm": bpm}],
            "meter": [{"position": 0, "positionBlick": 0, "numerator": 4, "denominator": 4}]}


def constant_q(signal: np.ndarray, tuning: float) -> np.ndarray:
    """每 20 ms 的幅度谱，每半音三格，从 C1 下方一格开始，让每个半音居中。"""
    import librosa

    lowest = librosa.note_to_hz("C1") * 2 ** (-1 / 36)
    return np.abs(librosa.cqt(signal, sr=LOW_RATE, hop_length=HOP, fmin=lowest, n_bins=36 * OCTAVES,
                              bins_per_octave=36, tuning=3 * tuning, filter_scale=0.5))


def templates(tuning: float) -> np.ndarray:
    """各半音在 constant_q 里的样子，每列一个音。泛音逐个减到六成，用来把低音的泛音归还给低音。"""
    count, size = 12 * OCTAVES, 2 * LOW_RATE
    seconds = np.arange(size) / LOW_RATE
    tones = []
    for note in range(count):
        base = 440 * 2 ** ((note + 24 - 69 + tuning) / 12)
        tones.append(sum(0.6 ** k * np.sin(2 * np.pi * base * (k + 1) * seconds)
                         for k in range(8) if base * (k + 1) < 0.45 * LOW_RATE))
    shape = constant_q(np.concatenate(tones), tuning)
    middle = ((np.arange(count) + 0.5) * size / HOP).astype(int)
    return np.array([shape[:, m - 5:m + 6].mean(axis=1) for m in middle]).T


def held(mono: np.ndarray) -> tuple[np.ndarray, float]:
    """去掉鼓点等短促成分后的幅度谱，以及相对 A4=440 Hz 的调音偏差（半音）。"""
    import librosa

    spectrum = librosa.stft(mono, n_fft=2048, hop_length=512)
    harmonic = librosa.istft(librosa.decompose.hpss(spectrum)[0], hop_length=512, length=len(mono))
    tuning = float(librosa.estimate_tuning(y=harmonic, sr=LOW_RATE))
    return constant_q(harmonic, tuning), tuning


def named(values: np.ndarray, least: float) -> dict[str, int]:
    """不弱于最强音级三成的音级，最强为 100。整体太弱时为空。"""
    top = float(values.max())
    if top <= least:
        return {}
    return {NAMES[i]: round(100 * float(values[i]) / top) for i in np.argsort(-values) if values[i] >= 0.3 * top}


def flux(mono: np.ndarray) -> np.ndarray:
    """每 5 ms 各频段的能量上升量，各频段分别以自己的 99.5 百分位为 1。"""
    rows = []
    for low, high, size in STRIKES.values():
        frames = np.lib.stride_tricks.sliding_window_view(np.pad(mono, size // 2), size)[::STEP]
        freq = np.fft.rfftfreq(2 * size, 1 / LOW_RATE)
        chosen = (freq >= low) & (freq < high)
        band = np.concatenate([(np.abs(np.fft.rfft(part * np.hanning(size), 2 * size, axis=1)[:, chosen]) ** 2).sum(axis=1)
                               for part in np.array_split(frames, len(frames) // 4000 + 1)])
        # 比强音低 25 dB 以上的起伏不算起音。
        level = np.log10(band + 3e-3 * max(float(np.percentile(band, 99.5)), FLOOR))
        rise = np.zeros(len(level))
        rise[2:-2] = np.maximum(level[4:] - level[:-4], 0)
        rows.append(rise / max(float(np.percentile(rise, 99.5)), 1e-6))
    return np.array(rows)


def strikes(rise: np.ndarray, start: float) -> list[dict[str, float]]:
    """起音的时间和各频段强度。"""
    import librosa

    total = rise.mean(axis=0)
    if total.max() <= 0:
        return []
    # 默认只与之前的帧比较，选中的未必是峰顶，因此前后各看 30 ms。
    found = librosa.onset.onset_detect(onset_envelope=total, sr=LOW_RATE, hop_length=STEP, pre_max=6, post_max=7)
    rows = []
    for at in map(int, found):
        near = rise[:, max(0, at - 2):at + 3].max(axis=1)
        shift = 0.0
        if 0 < at < len(total) - 1 and (bend := total[at - 1] - 2 * total[at] + total[at + 1]) < 0:
            shift = float((total[at - 1] - total[at + 1]) / (2 * bend))
        rows.append({"seconds": round(start + (at + shift) * STEP / LOW_RATE + LEAD, 4),
                     **{k: round(float(v), 2) for k, v in zip(STRIKES, near)}})
    return rows


def weight(row: dict[str, float]) -> float:
    return sum(row[k] for k in STRIKES)


def tempo(rise: np.ndarray, onsets: list[dict[str, float]]) -> list[dict[str, float]]:
    """起音自相关最强的几个速度。倍速和半速通常一起出现，不作取舍。"""
    total = rise.mean(axis=0) - rise.mean()
    slowest = round(60 / 50 * LOW_RATE / STEP)
    if len(total) < 3 * slowest or len(onsets) < 8:
        return []
    size = 2 * len(total)
    matched = np.fft.irfft(np.abs(np.fft.rfft(total, size)) ** 2)[:slowest + 1]
    matched = matched / max(float(matched[0]), FLOOR)
    fastest = round(60 / 240 * LOW_RATE / STEP)
    peaks = [i for i in range(fastest, slowest) if matched[i] > 0.05 and matched[i] == matched[max(0, i - 6):i + 7].max()]
    times, weights = np.array([o["seconds"] for o in onsets]), np.array([weight(o) for o in onsets])
    rows = []
    for lag in sorted(peaks, key=lambda i: -matched[i])[:4]:
        guess = 60 * LOW_RATE / STEP / lag
        # 帧精度不够区分零点几 BPM，用全部起音在各速度下的聚集程度细化。
        trial = guess * np.linspace(0.98, 1.02, 801)
        score = sum(np.abs(np.exp(-2j * np.pi * k * np.outer(trial / 60, times)) @ weights) ** 2 for k in (1, 2, 4))
        rows.append({"bpm": round(float(trial[int(np.argmax(score))]), 2), "strength": round(float(matched[lag]), 3)})
    return rows


def drift(grid: Grid, onsets: list[dict[str, float]], beats: list[dict]) -> dict[str, object] | None:
    """起音在一拍之内的分布，以及最集中处在各段相对拍线的偏移。"""
    if len(onsets) < 8:
        return None
    times, weights = np.array([o["seconds"] for o in onsets]), np.array([weight(o) for o in onsets])
    phase = np.array([grid.place(t)[1] % 1 for t in times])
    fine = np.zeros(120)
    np.add.at(fine, np.round(phase * 120).astype(int) % 120, weights)
    kernel = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2)

    def peak(chosen: np.ndarray) -> float:
        count = np.zeros(120)
        np.add.at(count, np.round(phase[chosen] * 120).astype(int) % 120, weights[chosen])
        return int(np.argmax(np.convolve(np.concatenate([count[-6:], count, count[:6]]), kernel, "valid"))) / 120

    rows = []
    near = None
    for first in range(0, len(beats), 16):
        part = beats[first:first + 16]
        start, end = part[0]["seconds"][0], part[-1]["seconds"][1]
        beat = float(np.median([b["seconds"][1] - b["seconds"][0] for b in part]))
        inside = (times >= start) & (times < end)
        # 从第一段最集中处起逐段跟随，累计漂移超过十分之一拍也不会跟丢。
        if near is None and inside.sum() >= 8:
            near = peak(inside)
        away = np.zeros(0) if near is None else (phase[inside] - near + 0.5) % 1 - 0.5
        close = np.abs(away) <= 0.1
        row = {"seconds": [round(start, 3), round(end, 3)], "offsetMs": None, "onsets": int(close.sum())}
        if close.sum() >= 4:
            order = np.argsort(away[close])
            total = np.cumsum(weights[inside][close][order])
            near += float(away[close][order][np.searchsorted(total, total[-1] / 2)])
            row["offsetMs"] = round(1000 * ((near + 0.5) % 1 - 0.5) * beat, 1)
        rows.append(row)
    share = np.array([fine[np.arange(i * 10 - 5, i * 10 + 5) % 120].sum() for i in range(12)])
    return {"peakBeat": round(peak(np.ones(len(times), dtype=bool)), 3), "phaseShare": [round(float(s), 3) for s in share / share.sum()], "segments": rows}


def harmony(windows: list[dict], level: np.ndarray, shape: np.ndarray, start: float, chords) -> list[dict[str, object]]:
    """每拍的上方音级和低音。有和弦表时列出和弦音占上方强度的比例。"""
    from scipy.optimize import nnls

    for window in windows:
        first, last = ((t - start) * LOW_RATE / HOP for t in window["seconds"])
        # 避开拍首的过渡，前一和弦的余音会盖住新和弦。
        cut = slice(round(first + 0.2 * (last - first)), max(round(last), round(first) + 1))
        notes = nnls(shape, np.median(level[:, cut], axis=1))[0] if level[:, cut].size else np.zeros(12 * OCTAVES)
        window["high"] = notes[UPPER:].reshape(-1, 12).sum(axis=0)
        window["low"] = notes[:UPPER].reshape(-1, 12).sum(axis=0)
    top = {k: max(float(w[k].max()) for w in windows) for k in ("high", "low")}
    # 上方音的泛音模板对不准时，会剩下约百分之二的假低音。
    quiet = {"high": 0.05 * top["high"] + 1e-6, "low": max(0.05 * top["low"], 0.03 * top["high"]) + 1e-6}
    rows = []
    for window in windows:
        row: dict[str, object] = {k: window[k] for k in ("bar", "beat") if k in window}
        row["seconds"] = [round(t, 3) for t in window["seconds"]]
        row["tones"], row["bass"] = (named(window[k], quiet[k]) for k in ("high", "low"))
        now = current(chords, window["blick"]) if chords else None
        if now:
            row["chord"] = now.name
        if now and now.root is not None and row["tones"]:
            row["inChord"] = round(float(window["high"][sorted(now.tones)].sum() / window["high"].sum()), 2)
        rows.append(row)
    return rows


# 单色由浅到深，取自已核对过的顺序色阶，最浅端等于底色。
SHADES = ("#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e")
INK, FAINT = "#191919", "#666666"


def draw(path: Path, title: str, start: float, end: float, level: np.ndarray, rise: np.ndarray,
         windows: list[dict], rows: list[dict], gridded: bool) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    plt.rcParams.update({"font.family": ["Microsoft YaHei", "DejaVu Sans"], "font.size": 10, "text.color": INK,
                         "axes.edgecolor": "#cccccc", "axes.labelcolor": INK, "xtick.color": FAINT, "ytick.color": FAINT})
    shades = LinearSegmentedColormap.from_list("blue", SHADES)
    figure, axes = plt.subplots(6, 2, figsize=(16, 12), sharex="col", layout="constrained",
                                gridspec_kw={"height_ratios": [5, 2.4, 2.4, 0.8, 0.8, 0.8], "width_ratios": [80, 1]})
    figure.suptitle(title, x=0.01, ha="left", fontsize=13)
    plots, bars = axes[:, 0], axes[:, 1]
    for spare in bars[3:]:
        spare.set_axis_off()

    shown = 20 * np.log10(np.maximum(level / max(float(level.max()), FLOOR), 1e-6))
    edges = start + (np.arange(level.shape[1] + 1) - 0.5) * HOP / LOW_RATE
    mesh = plots[0].pcolormesh(edges, (np.arange(len(level) + 1) - 1.5) / 3, shown, cmap=shades, vmin=-50, vmax=0, rasterized=True)
    plots[0].set_yticks(range(0, 12 * OCTAVES, 12), [f"C{i + 1}" for i in range(OCTAVES)])
    plots[0].set_ylabel("和声部分的半音")
    figure.colorbar(mesh, cax=bars[0], label="相对最强处 dB")

    limits = [w["seconds"][0] for w in windows] + [windows[-1]["seconds"][1]]
    for axis, bar, name, label in ((plots[1], bars[1], "high", "C3 以上的音级"), (plots[2], bars[2], "low", "低音的音级")):
        table = np.array([w[name] for w in windows]).T
        top = np.percentile(table.max(axis=0), 99)
        # 每拍各自归一化会把静音放大，因此弱于全段很多的拍保持浅色。
        table = table / np.maximum(table.max(axis=0), 0.1 * max(float(top), FLOOR))
        mesh = axis.pcolormesh(limits, np.arange(13) - 0.5, table, cmap=shades, vmin=0, vmax=1)
        axis.set_yticks(range(12), NAMES, fontsize=8)
        axis.set_ylabel(label)
        figure.colorbar(mesh, cax=bar, label="相对该段最强音级")
    before = None
    for row in rows:
        if row.get("chord") not in (None, before):
            plots[1].annotate(row["chord"], (row["seconds"][0], 1), xycoords=("data", "axes fraction"),
                              xytext=(2, 2), textcoords="offset points", fontsize=9)
        before = row.get("chord", before)

    times = start + np.arange(rise.shape[1]) * STEP / LOW_RATE + LEAD
    for axis, band, name in zip(plots[3:], rise, ("低 30–150 Hz", "中 150–2500 Hz", "高 5–11 kHz")):
        axis.fill_between(times, np.minimum(band, 1.2), color="#257de0", linewidth=0)
        axis.set_ylim(0, 1.2)
        axis.set_yticks([])
        axis.set_ylabel(name, rotation=0, ha="right", va="center", fontsize=9)
    if gridded:
        firsts = [w for w in windows if w["beat"] == 1]
        for axis in plots:
            for window in windows:
                strong = window["beat"] == 1
                axis.axvline(window["seconds"][0], color=INK, linewidth=0.9 if strong else 0.4, alpha=0.6 if strong else 0.25)
        every = max(1, len(firsts) // 24)
        top = plots[0].secondary_xaxis("top")
        top.set_xticks([w["seconds"][0] for w in firsts[::every]], [str(w["bar"]) for w in firsts[::every]])
        top.set_xlabel("小节", fontsize=9)
    plots[-1].set_xlim(start, end)
    plots[-1].set_xlabel("工程秒。下方三行是各频段的能量上升量")
    with path.open("xb") as stream:
        figure.savefig(stream, format="png", dpi=100, facecolor="white")
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path, help="伴奏，不含人声时最准")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则测整个文件")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--groups", type=Path, help="capture.lua 的分组表，用其中的速度图和拍号画拍线")
    parser.add_argument("--bpm", type=float, help="没有分组表时的固定速度，按 4/4 拍，须同时给出 --downbeat")
    parser.add_argument("--downbeat", type=float, metavar="SECOND", help="歌曲任一小节首的工程秒")
    parser.add_argument("--chords", type=Path, help="和弦表，格式见 docs/score-analysis.md")
    parser.add_argument("--plot", type=Path, help="新 PNG 文件")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    if args.groups and args.bpm:
        parser.error("--groups 和 --bpm 只能给一个")
    if args.bpm is not None and (not 20 <= args.bpm <= 400 or args.downbeat is None):
        parser.error("--bpm 应在 20 到 400 之间，并同时给出 --downbeat")
    if (args.downbeat is not None or args.chords) and not (args.groups or args.bpm):
        parser.error("--downbeat 和 --chords 需要 --groups 或 --bpm")
    if args.range and not args.range[0] < args.range[1]:
        parser.error("--range 的终点必须晚于起点")
    if args.plot and args.plot.suffix.lower() != ".png":
        parser.error("--plot 需要以 .png 结尾")
    try:
        for target in (args.plot, args.output):
            if target and target.exists():
                raise ValueError(f"{target} 已存在，不会覆盖")
        start, end = args.range or (None, None)
        # 两端多读一点，避免边缘的起音和低音缺少上下文。
        clip = load(args.audio, args.origin, *((start - 1, end + 1) if args.range else (None, None)))
        if args.range and (clip.start > start + 1e-3 or clip.end < end - 1e-3):
            raise ValueError("音频没有覆盖指定的工程区间，请核对 --origin 和 --range")
        if not args.range:
            start, end = clip.start, clip.end
        if end - start < 1:
            raise ValueError("区间至少需要 1 秒")
        mono = resample_poly(clip.samples.mean(axis=1), 1, RATE // LOW_RATE)
        if db(float(np.mean(clip.cut(start, end) ** 2))) < -90:
            raise ValueError("这段音频近乎静音")
        level, tuning = held(mono)
        rise = flux(mono)
        onsets = [o for o in strikes(rise, clip.start) if start <= o["seconds"] < end]
        grid = chords = None
        if args.groups or args.bpm:
            grid = Grid(read(args.groups) if args.groups else steady(args.bpm), args.downbeat)
            chords = chart(args.chords, grid.meter)[0] if args.chords else None
            beats = grid.beats(start, end)
            windows = grid.cut(beats, [at for at, _ in chords or ()])
        else:
            windows = [{"seconds": [float(a), min(float(a) + 0.5, end)]} for a in np.arange(start, end - 0.05, 0.5)]
        first, last = (round((t - clip.start) * LOW_RATE / STEP) for t in (start, end))
        rows = harmony(windows, level, templates(tuning), clip.start, chords)
        result = {"seconds": [round(start, 3), round(end, 3)], "tuningCents": round(100 * tuning, 1),
                  "tempo": tempo(rise[:, first:last], onsets)}
        if grid:
            result["grid"] = drift(grid, onsets, beats)
            if result["grid"]:
                # 弱起音里混有装饰音和误检，只取够响的。
                clear = [o for o in onsets if o["mid"] + o["high"] >= 0.15]
                result["grid"]["offbeats"] = offbeats([blick_at(grid.doc, o["seconds"]) for o in clear], grid.meter, [weight(o) for o in clear])
            for row in onsets:
                bar, beat = grid.place(row["seconds"])
                row.update(bar=bar, beat=round(beat, 2))
        result |= {"harmony": rows, "onsets": onsets}
        if args.plot:
            draw(args.plot, f"{args.audio.name}   {start:g}–{end:g} 秒", start, end,
                 level[:, round((start - clip.start) * LOW_RATE / HOP):round((end - clip.start) * LOW_RATE / HOP) + 1],
                 rise[:, first:last], windows, rows, grid is not None)
        write(result, args.output)
    except (IndexError, KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
