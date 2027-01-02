"""测量咬字：每个音素听起来像不像它自己，以及元音听感起点相对谱面的时间，可对比同窗的两版。只输出数值。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.diction A.wav --groups G.json --phones P.json --track 名 --range 41 46
参数与 voice_features 相同，必须给出音符。只支持日语音素。字段说明见 docs/audio-analysis.md。
"""

import math
from functools import cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from tools.audio.common import FLOOR, RATE, core, is_vowel, load, phone_symbol
from tools.audio.pitch_gesture import Note, gather
from tools.audio.reference_prep import VOICELESS, Recognizer, cuts, plain
from tools.audio.voice_features import command, compare
from tools.project_clock import sample_index

MARGIN = 0.3  # 句子两端多读的秒数
BAND = butter(2, (500, 1500), "bandpass", fs=RATE, output="sos")  # 听感起点主要取决于这一带的能量上升


class Sound:
    """一份干声，不测音高。"""

    def __init__(self, path: Path, origin: float, start: float, end: float):
        self.clip = load(path, origin, max(origin, start - MARGIN), end + MARGIN)


@cache
def recognizer() -> tuple[Recognizer, list[str], np.ndarray]:
    """识别模型、合并后的音素表，以及把模型符号并入它的矩阵。第 0 列是空白，静音并入空白，清化元音并入原元音。"""
    model = Recognizer()
    names = sorted({VOICELESS.get(s, s) for s in model.names.values()})
    merge = np.zeros((max(model.names) + 1, len(names) + 1))
    for i, name in model.names.items():
        merge[i, 1 + names.index(VOICELESS.get(name, name))] = 1
    merge[merge.sum(axis=1) == 0, 0] = 1
    return model, names, merge


def forward(odds: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """CTC 前向算法。odds 是对数概率，labels 是空白与音素相间的序列；返回每帧停在各状态的对数概率。"""
    skip = np.full(len(labels), -np.inf)
    skip[2:][(labels[2:] != 0) & (labels[2:] != labels[:-2])] = 0
    result = np.full((len(odds), len(labels)), -np.inf)
    result[0, :2] = odds[0, labels[:2]]
    for i in range(1, len(odds)):
        moved = result[i - 1].copy()
        moved[1:] = np.logaddexp(moved[1:], result[i - 1, :-1])
        moved[2:] = np.logaddexp(moved[2:], result[i - 1, :-2] + skip[2:])
        result[i] = moved + odds[i, labels]
    return result


def judge(odds: np.ndarray, wanted: list[int], symbols: int) -> list[tuple[float, int]]:
    """各音素换成其他音素或去掉时，原序列所占的对数概率，以及最像的替代（0 为没有这个音）。

    做法取自 Cao 等的 GOP-SF（arXiv 2507.16838）：不切分音频，整句的概率对所有可能的切分求和。
    只换一个音素时，它前面和后面的部分不变，因此各算一遍前向和后向，再接上换掉的那个音素。
    """
    with np.errstate(divide="ignore"):
        odds = np.log(odds)
    count, base = len(wanted), np.array(wanted)
    labels = np.zeros(2 * count + 1, dtype=int)
    labels[1::2] = base
    before = forward(odds, labels)
    after = forward(odds[::-1], labels[::-1])[::-1, ::-1]
    # 第 i 个音素前后的空白是状态 2i 与 2i + 2，相邻音素是 2i - 1 与 2i + 3；首尾缺的音素补 -inf。
    edge = np.full((len(odds), 1), -np.inf)
    blank_in, blank_out = before[:, :-1:2], after[:, 2::2]
    phone_in, phone_out = np.hstack((edge, before[:, 1:-2:2])), np.hstack((after[:, 3::2], edge))

    others = np.arange(1, symbols + 1)
    left, right = np.zeros((2, count, symbols))  # 与相邻音素相同时，中间必须有空白
    left[1:][base[:-1, None] == others] = -np.inf
    right[:-1][base[1:, None] == others] = -np.inf
    held = np.full((count, symbols), -np.inf)
    held[0] = odds[0, others]
    total = np.full((count, symbols), -np.inf)
    for i in range(1, len(odds)):
        leave = np.logaddexp(blank_out[i][:, None], phone_out[i][:, None] + right)
        total = np.logaddexp(total, held + leave)
        enter = np.logaddexp(blank_in[i - 1][:, None], phone_in[i - 1][:, None] + left)
        held = np.logaddexp(held, enter) + odds[i, others]
    total[-1] = np.logaddexp(total[-1], held[-1])

    apart = np.zeros(count)
    apart[1:-1][base[:-2] == base[2:]] = -np.inf
    gone = np.logaddexp.reduce(np.logaddexp(blank_in[:-1], phone_in[:-1] + apart) + phone_out[1:], axis=0)
    gone[0] = np.logaddexp(gone[0], phone_out[0, 0])
    gone[-1] = np.logaddexp(blank_in[-1, -1], phone_in[-1, -1])

    result = []
    for own, row in zip(wanted, np.column_stack((gone, total))):
        share = float(row[own] - np.logaddexp.reduce(row)) if row[own] > -np.inf else -math.inf  # 帧数不够放下整句
        row[own] = -np.inf
        result.append((share, int(row.argmax())))
    return result


def clarity(sound: Sound, line: list[Note]) -> dict[Note, list[dict[str, object]]]:
    model, names, merge = recognizer()
    items = [(n, p) for n in line for p in n.phones if p[0] not in ("br", "-")]
    wanted = plain([p[0] for _, p in items])
    if not items or any(w not in names for w in wanted):
        unknown = sorted({w for w in wanted if w not in names})
        if unknown:
            raise ValueError(f"识别模型没有这些音素：{' '.join(unknown)}")
        return {}
    start, end = items[0][1][1], max(p[2] for _, p in items)
    best: list[tuple[float, int]] = [(-math.inf, 0)] * len(items)
    # 模型偶尔漏掉长句里的一整段，换个切法又能听到，因此每个音素取三种切法里最清楚的一次。
    for pieces in cuts([n for n in line if n.phones[0][0] not in ("br", "-")], start, end + 0.035):
        for first, last in pieces:
            inside = [i for i, (n, _) in enumerate(items) if first <= n.start < last or (first == pieces[0][0] and n.start < first)]
            samples = sound.clip.cut(max(first, sound.clip.start), last)
            if not inside or not len(samples):
                continue
            odds = model.odds(samples)
            merged = odds[:, :len(merge)] @ merge
            merged[:, 0] += odds[:, len(merge):].sum(axis=1)
            for i, found in zip(inside, judge(merged, [1 + names.index(wanted[i]) for i in inside], len(names))):
                best[i] = max(best[i], found)
    result: dict[Note, list[dict[str, object]]] = {}
    for (note, phone), (share, other) in zip(items, best):
        result.setdefault(note, []).append({"symbol": phone[0], "clarity": round(math.exp(share), 3),
                                            "rival": names[other - 1] if other else ""})
    return result


def _attack_top(level: np.ndarray, low: int, top: int, width: int) -> int:
    """字腹再增强前若已站稳一整窗，半幅和升幅都以第一次站稳为准。"""
    if top - low <= width:
        return top
    # 每毫秒检查一窗。窗内波动相对已升和待升两段都须小，避免截短慢起音。
    hop = RATE // 1000
    curve = level[low:top + 1:hop]
    windows = np.lib.stride_tricks.sliding_window_view(curve, width // hop + 1)
    bottom, peak = windows.min(axis=1), windows.max(axis=1)
    margin = np.minimum(bottom - level[low], level[top] - peak)
    # 忽略未到一成的底噪，之后又跌去一半的短峰也不能建立平台。
    held = np.minimum.accumulate(curve[::-1])[::-1][width // hop:]
    stable = np.flatnonzero((margin > 0) & (bottom >= level[top] * 0.1) & (held >= bottom / 2)
                            & (peak - bottom <= margin * 0.1))
    if not len(stable):
        return top
    first = low + int(stable[0]) * hop
    return first + int(level[first:first + width + 1].argmax())


def rise(sound: Sound, note: Note, previous_end: float = -math.inf) -> dict[str, float] | None:
    """元音能量上升的半幅时点和一成到九成的用时。升幅不足 6 dB 或归属不清时留空。"""
    symbol, _, end = note.phones[core(note)]
    if note.attack_cut or not (is_vowel(symbol) or phone_symbol(symbol) in {"n", "m", "ng", "-N"}):
        return None
    # 留足滤波上下文。只在本字元音里找峰，低谷可回到本字辅音，孤立元音前留一窗余量。
    first, last = note.onset - 0.15, min(end, note.onset + 0.15)
    clip = sound.clip
    samples = clip.cut(first - 0.05, last + 0.05)
    if len(samples) < RATE // 10:
        return None
    window = np.hanning(RATE // 50)
    power = (sosfiltfilt(BAND, samples, axis=0) ** 2).mean(axis=1)
    level = np.sqrt(np.maximum(np.convolve(power, window / window.sum(), "same"), FLOOR))
    edge = len(window) / RATE
    begin = max(0, sample_index(first - 0.05, clip.start, RATE))
    times = clip.start + (begin + np.arange(len(level))) / RATE
    after = np.flatnonzero((times >= note.onset) & (times < last))
    if not len(after):
        return None
    top = int(after[level[after].argmax()])
    first = max(first, min(note.start, note.onset - edge))
    early = np.flatnonzero((times >= first) & (times <= times[top]))
    low = int(early[level[early].argmin()])
    top = _attack_top(level, low, top, len(window))
    level = np.maximum(level, level[top] / 1000)  # 再低就是静音，起伏没有意义
    if level[top] < 2 * level[low]:
        return None
    if note.previous_end is not None:
        previous_end = max(previous_end, note.previous_end)
    # 前字仍占用搜索窗左端，且窗外已在上升。截下来的最低点不能作为第二次起音的谷底。
    if low > 0 and low == early[0] and times[low] < previous_end:
        prior = level[max(0, low - len(window)):low]
        if np.median(prior) < 0.9 * level[low]:
            return None
    share = (level[low:top + 1] - level[low]) / (level[top] - level[low])
    at = {k: float(times[low + int(np.flatnonzero(share < k)[-1])]) for k in (0.1, 0.5, 0.9)}
    # 上升已在前字完成，或半幅窗跨入韵尾、下一字，均不能定位本字起音。
    if at[0.9] < previous_end or at[0.5] + edge / 2 > end:
        return None
    # 元音已响时，只有先收弱至少 6 dB 才能把后一次上升解释成独立再起。
    if at[0.1] > note.onset + edge and level[after[0]] > level[top] * 0.1:
        if level[early[0]:low + 1].max() < 2 * level[low]:
            return None
    return {"halfMs": round(1000 * (at[0.5] - note.score)), "riseMs": round(1000 * (at[0.9] - at[0.1])),
            "riseDb": round(20 * math.log10(level[top] / level[low]), 1)}


def analyze(sound: Sound, start: float, end: float, lines) -> dict[str, object]:
    rows = []
    previous_end = -math.inf
    for line in lines:
        heard = clarity(sound, line)
        rows.append({"text": "".join(n.lyric for n in line),
                     "seconds": [round(line[0].start, 3), round(max(n.end for n in line), 3)],
                     "notes": [{"lyric": n.lyric, "phones": [p[0] for p in n.phones],
                                "consonantMs": None if n.attack_cut else round(1000 * (n.onset - n.start)),
                                "scoreOffsetMs": None if n.attack_cut else round(1000 * (n.onset - n.score)),
                                "onset": rise(sound, n, line[i - 1].end if i else previous_end),
                                "clarity": {f"{i + 1} {p['symbol']}": p["clarity"] for i, p in enumerate(heard[n])},
                                "rivals": [p["rival"] for p in heard[n]]}
                               for i, n in enumerate(line) if n in heard]})
        previous_end = line[-1].end
    return {"phrases": rows}


if __name__ == "__main__":
    command(__doc__, analyze, compare, gather, whole=False, reader=Sound)
