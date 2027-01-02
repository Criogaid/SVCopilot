"""整首检查每个字有没有唱出来：元音没声或中途断掉的字、元音极短的字，以及日语音素听起来像不像它自己。
给出旧版时，再列出比旧版变差的字。只列位置和数值，是否真有问题要听了才知道。

在 tuning/ 里用 .venv 运行：
  .venv/Scripts/python.exe -X utf8 -m tools.audio.words A.wav --groups G.json --phones P.json --track 名
  加 --old 旧.wav 旧.groups.json 旧.phones.json   与旧版逐字比较，两版的时值和音素可以不同
字段说明见 docs/audio-analysis.md。
"""

from __future__ import annotations

import argparse
from difflib import SequenceMatcher
from functools import cache
from itertools import groupby
from pathlib import Path
from typing import TYPE_CHECKING

from tools.audio.report import write
from tools.phrase_captions import Syllable
from tools.project_clock import sample_index

if TYPE_CHECKING:
    import numpy as np

    from tools.audio.common import Clip

GRID_RATE = 200
STEP = 1 / GRID_RATE
NEAR = 3.0  # 与前后几秒内的元音比电平
DEPTH = 20.0  # 比附近的元音低这么多 dB，就当作没有声音
LOST = 0.04  # 元音里没有声音的部分至少这么长才列出
BRIEF = 0.02  # 短于它的元音单独列出
CHANGE = 0.5  # 清晰度至少变化这么多才算变好或变差
MOVED = 0.5  # 新旧两版同一个字的起点最多相差的秒数


class Take:
    """一版干声和它的音符。"""

    def __init__(self, audio: Path, groups: Path, phones: Path, track: str, origin: float, span: list[float] | None):
        from tools.audio.common import load, phrases, syllables

        # 先用整轨事件分句。选区末尾、识别模型跳过的字都不能制造句尾，短 br 也能断句。
        self.phrases = phrases(syllables(groups, phones, track))
        self.words = [s for line in self.phrases for s in line
                      if s.phones[0][0] != "br" and (not span or (s.start >= span[0] and s.end <= span[1]))]
        if not self.words:
            raise ValueError(f"{audio.name} 的区间内没有完整的音符")
        first, last = self.words[0].start, max(s.end for s in self.words)
        self.clip = load(audio, origin, max(origin, first - 0.3), last + 0.3)
        if self.clip.start > first or self.clip.end < last - 1e-3:
            raise ValueError(f"{audio.name} 没有覆盖这些音符，请核对 --origin")
        self.clarity, self.lines, self.skipped = self._listen()

    def _listen(self) -> tuple[dict[Syllable, list[dict]], list[list[Syllable]], int]:
        """逐句测清晰度。识别模型只认日语，含其他音素的字跳过，两侧的字分开测。"""
        from tools.audio.diction import clarity, recognizer
        from tools.audio.reference_prep import plain

        names, heard, lines = recognizer()[1], {}, []
        selected = set(self.words)

        def recognizable(s: Syllable) -> bool:
            return s in selected and all(p in names for p in plain([p[0] for p in s.phones]))

        for line in self.phrases:
            for known, run in groupby(line, recognizable):
                if known:
                    lines.append(list(run))
                    heard.update(clarity(self, lines[-1]))
        return heard, lines, len(self.words) - len(heard)

    def summary(self) -> dict[str, object]:
        import numpy as np

        values = np.array([p["clarity"] for row in self.clarity.values() for p in row])
        return {"phones": len(values), "mean": round(float(values.mean()), 3) if len(values) else None,
                "below0.2": int((values < 0.2).sum()), "skippedWords": self.skipped}


@cache
def _band() -> np.ndarray:
    from scipy.signal import butter

    from tools.audio.common import RATE

    return butter(4, (100, 4000), "bandpass", fs=RATE, output="sos")


def __getattr__(name: str):
    # 兼容直接读取 words.BAND 的调用方，不为 --help 构造滤波器。
    if name == "BAND":
        return _band()
    raise AttributeError(name)


def envelope(clip: Clip) -> np.ndarray:
    """每 5 ms 的 100–4000 Hz 电平。分声道滤波，只合并功率，避免反相抵消。"""
    import numpy as np
    from scipy.signal import sosfiltfilt

    from tools.audio.common import FLOOR, RATE

    size = RATE // GRID_RATE
    count = len(clip.samples) // size
    power = np.zeros(count)
    if not count:
        return power
    for channel in clip.samples.T:
        signal = sosfiltfilt(_band(), channel)
        frames = signal[:count * size].reshape(count, size)
        power += (frames ** 2).mean(axis=1)
    power /= clip.samples.shape[1]
    return 10 * np.log10(np.convolve(power, np.ones(3) / 3)[1:-1] + FLOOR)


def silent(take: Take) -> list[dict[str, object]]:
    """元音明显低于附近元音的字。句尾自然收弱的不列。"""
    checked, _ = _silence(take)
    return [row for row in checked.values() if row is not None]


def _silence(take: Take) -> tuple[dict[Syllable, dict[str, object] | None], dict[str, int]]:
    """按实际检查过的元音索引，值为空表示未发现弱段。未检查的字不能替旧版作证。"""
    import numpy as np

    from tools.audio.common import core, is_vowel

    level = envelope(take.clip)
    final = {line[-1] for line in take.phrases if not line[-1].release_cut}
    vowels = []
    too_short = 0
    for word in take.words:
        symbol, start, end = word.phones[core(word)]
        if not is_vowel(symbol):
            continue
        first, last = (sample_index(t, take.clip.start, GRID_RATE) for t in (start, end))
        inside = level[max(0, first):max(0, last)]
        if len(inside) * STEP < LOST:
            too_short += 1
            continue
        grid = take.clip.start + max(0, first) * STEP
        vowels.append((word, start, end, inside, float(np.percentile(inside, 80)), grid))
    # 工程秒相减时，恰好 50 ms 的参照元音可能少几个浮点末位。
    references = [(word, start, own) for word, start, end, _, own, _ in vowels if end - start >= 0.05 - 1e-9]
    checked: dict[Syllable, dict[str, object] | None] = {}
    for word, start, end, inside, own, grid in vowels:
        others = sorted((abs(t - start), value) for other, t, value in references if other is not word)
        near = [value for gap, value in others if gap < NEAR]
        near = near if len(near) >= 3 else [value for _, value in others[:5]]
        if len(near) < 3:
            continue
        checked[word] = None
        usual = float(np.median(near))
        missing = np.flatnonzero(inside <= usual - DEPTH)
        spans = [run for run in np.split(missing, np.flatnonzero(np.diff(missing) > 1) + 1) if len(run)]
        fading = len(spans) == 1 and spans[0][-1] == len(inside) - 1 and len(missing) < len(inside) / 4
        if len(missing) * STEP < LOST - 1e-9 or (fading and word in final):
            continue
        checked[word] = {
            "lyric": word.lyric, "phones": " ".join(p[0] for p in word.phones), "start": round(word.start, 3),
            "vowelMs": round(1000 * (end - start)), "silentMs": round(1000 * STEP * len(missing)),
            "silent": [[round(grid + STEP * int(run[0]), 3), round(grid + STEP * (int(run[-1]) + 1), 3)] for run in spans],
            "belowNearbyDb": round(usual - own, 1)}
    return checked, {"checked": len(checked), "tooShort": too_short, "insufficientNeighbors": len(vowels) - len(checked)}


def brief(take: Take) -> list[dict[str, object]]:
    from tools.audio.common import core, is_vowel

    rows = []
    for word in take.words:
        symbol, start, end = word.phones[core(word)]
        if is_vowel(symbol) and end - start < BRIEF - 1e-6:
            rows.append({"lyric": word.lyric, "phones": " ".join(p[0] for p in word.phones), "start": round(word.start, 3),
                         "vowelMs": round(1000 * (end - start))})
    return rows


def pairs(old: Take, new: Take) -> list[tuple[Syllable, Syllable]]:
    match = SequenceMatcher(None, [s.lyric for s in old.words], [s.lyric for s in new.words], autojunk=False)
    return [(a, b) for i, j, n in match.get_matching_blocks()
            for a, b in zip(old.words[i:i + n], new.words[j:j + n]) if abs(a.start - b.start) <= MOVED]


def _isolated(words: list[Syllable]) -> set[Syllable]:
    """两端完整且没有被同轨另一字占用的音节。输入已按首音素排序。"""
    clear = set()
    end = -float("inf")
    for i, word in enumerate(words):
        if (not word.attack_cut and not word.release_cut and word.start >= end
                and (i + 1 == len(words) or word.end <= words[i + 1].start)):
            clear.add(word)
        end = max(end, word.end)
    return clear


def sustain_drops(old: Take, new: Take, matched: list[tuple[Syllable, Syllable]]) -> tuple[int, list[dict]]:
    """同字同音素的持音中段相对衰减。只报能量，是否有意收声要对照音高与唱法。"""
    import numpy as np

    from tools.audio.common import FLOOR, RATE, core, db, is_vowel, phone_symbol

    ready_a, ready_b = _isolated(old.words), _isolated(new.words)
    width = RATE // 50
    count, rows = 0, []
    for a, b in matched:
        if a not in ready_a or b not in ready_b or [p[0] for p in a.phones] != [p[0] for p in b.phones]:
            continue
        i = core(a)
        symbol, left, right = a.phones[i]
        if not is_vowel(symbol) and not (len(a.phones) == 1 and phone_symbol(symbol) in {"n", "m", "ng", "-N"}):
            continue
        _, other_left, other_right = b.phones[i]
        start, stop = max(left, other_left) + .03, min(right, other_right) - .03
        # 不能把错开很远的起音当作同一发声基准。尾部长度可以不同，只取公共内段。
        if stop <= start or abs(left - other_left) > .02 + 1e-9:
            continue
        if any(sample_index(start, t.clip.start, RATE) < 0 or
               sample_index(stop, t.clip.start, RATE) > len(t.clip.samples) for t in (old, new)):
            continue
        pair = [take.clip.cut(start, stop) for take in (old, new)]
        frames = min(map(len, pair)) // width
        if frames < 9:
            continue
        # 同窗、双声道先求功率，防止反相信号抵消。用头五窗作各自的参照。
        power = np.array([np.mean(x[:frames * width].reshape(frames, width, 2) ** 2, axis=(1, 2))
                          for x in pair])
        levels = 10 * np.log10(np.maximum(power, FLOOR))
        head = np.median(levels[:, :5], axis=1)
        if np.min(head) < -55:
            continue
        count += 1
        difference = (levels[0] - head[0]) - (levels[1] - head[1])
        # float32 音频恰低 20 dB 时，功率与对数舍入可造成数微分贝的误差。
        quiet = (difference >= DEPTH - 1e-5) & (levels[0] >= -60)
        quiet[:5] = False
        indices = np.flatnonzero(quiet)
        for run in np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1):
            if len(run) < 4:
                continue
            rows.append({"lyric": b.lyric, "phone": symbol, "start": round(start + int(run[0]) * .02, 4),
                         "end": round(start + (int(run[-1]) + 1) * .02, 4), "ms": 20 * len(run),
                         "oldDb": db(float(power[0, run].mean())), "newDb": db(float(power[1, run].mean())),
                         "dropDb": round(float(np.median(difference[run])), 2)})
    return count, rows


def versus(old: Take, new: Take, matched: list[tuple[Syllable, Syllable]]) -> dict[str, object]:
    """两版都有的字，清晰度变化够大的音素。音素改过的字比较各自最不清楚的一个。"""
    worse, better, compared = [], 0, 0
    for a, b in matched:
        if a not in old.clarity or b not in new.clarity:
            continue
        compared += 1
        before, after = old.clarity[a], new.clarity[b]
        if [p["symbol"] for p in before] != [p["symbol"] for p in after]:
            before, after = ([min(row, key=lambda p: p["clarity"])] for row in (before, after))
        for x, y in zip(before, after):
            change = round(y["clarity"] - x["clarity"], 3)
            better += change >= CHANGE
            if change <= -CHANGE:
                worse.append({"lyric": b.lyric, "phone": y["symbol"], "start": round(b.start, 3),
                              "old": x["clarity"], "new": y["clarity"], "heardAs": y["rival"]})
    sustained, drops = sustain_drops(old, new, matched)
    return {"old": old.summary(), "comparedWords": compared, "better": better, "worse": worse,
            "sustainPairs": sustained, "sustainDrops": drops}


def survey(new: Take, old: Take | None) -> dict[str, object]:
    import numpy as np

    ranked = sorted(((float(np.mean([p["clarity"] for s in line for p in new.clarity[s]])), line)
                     for line in new.lines if sum(len(new.clarity[s]) for s in line) >= 6), key=lambda row: row[0])[:5]
    checked, coverage = _silence(new)
    report: dict[str, object] = {
        "words": len(new.words), "silentVowels": [row for row in checked.values() if row is not None],
        "silentCoverage": coverage, "briefVowels": brief(new),
        "clarity": {**new.summary(), "lowestLines": [
            {"text": "".join(s.lyric for s in line), "seconds": [round(line[0].start, 3), round(line[-1].end, 3)],
             "mean": round(mean, 3)} for mean, line in ranked]}}
    if old:
        matched = pairs(old, new)
        previous, old_coverage = _silence(old)
        before = {b: previous[a] is not None for a, b in matched if a in previous}
        for word, row in checked.items():
            if row is not None:
                row["alsoInOld"] = before.get(word)
        report["versusOld"] = {**versus(old, new, matched), "silentCoverage": old_coverage}
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path, help="干声分轨")
    parser.add_argument("--groups", type=Path, required=True, help="capture.lua 的分组表")
    parser.add_argument("--phones", type=Path, required=True, help="同版的音素表")
    parser.add_argument("--track", required=True, help="分组表里的轨名")
    parser.add_argument("--old", type=Path, nargs=3, metavar=("WAV", "GROUPS", "PHONES"), help="旧版的干声、分组表和音素表，轨名相同")
    parser.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒，省略则检查整条")
    parser.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    if args.range and not args.range[0] < args.range[1]:
        parser.error("--range 的终点必须晚于起点")
    try:
        new, *old = (Take(*paths, args.track, args.origin, args.range)
                     for paths in ((args.audio, args.groups, args.phones), args.old) if paths)
        write(survey(new, old[0] if old else None), args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
