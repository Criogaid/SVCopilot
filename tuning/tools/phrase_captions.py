"""按原始组和音符索引配对谱面与音素，保留实际可见的发音边界。"""

import math
from collections import Counter
from dataclasses import dataclass, field
from typing import NotRequired, TypedDict

from tools.capture import Capture, NoteSpan
from tools.project_clock import finite_seconds


class Note(TypedDict):
    onset: int
    duration: int
    lyrics: str
    phonemes: NotRequired[str]
    startSeconds: NotRequired[float]
    endSeconds: NotRequired[float]
    attr: NotRequired[dict[str, object]]


class Group(TypedDict):
    track: str
    name: str
    id: str
    offset: int
    notes: list[Note]


class Phone(TypedDict):
    symbol: str
    start: float
    end: float


class TimedNote(TypedDict):
    onset: int
    duration: int
    phonemes: list[Phone] | None
    start: NotRequired[float]
    end: NotRequired[float]
    scoreStart: NotRequired[float]
    scoreEnd: NotRequired[float]


@dataclass(frozen=True)
class Syllable:
    onset: int
    lyric: str
    phones: tuple[tuple[str, float, float], ...]
    source: NoteSpan | None = field(default=None, compare=False, repr=False)
    original: tuple[tuple[str, float, float], ...] | None = field(default=None, compare=False, repr=False)

    @property
    def attack_cut(self):
        return self.original is not None and self.original[0][1] != self.start

    @property
    def release_cut(self):
        return self.original is not None and self.original[-1][2] != self.end

    @property
    def start(self):
        return self.phones[0][1]

    @property
    def end(self):
        return self.phones[-1][2]


def group_keys(groups: list[Group]):
    """唯一组名可直接读取已有的时间表。重名时沿用 read.lua 的 UUID 和引用偏移。"""
    counts = Counter(g["name"] for g in groups)
    keys = [g["name"] if counts[g["name"]] == 1 else f'{g["id"]}:{g["offset"]}' for g in groups]
    if len(set(keys)) != len(keys):
        raise ValueError("无法区分重复的组引用，请分别采集")
    return keys


def captions(groups: dict[str, list[Group]], phones: dict[str, list[TimedNote]], *, capture=None):
    """匹配 read_groups 的全局音符和 sv_phoneme_timing 的组内音符。拒绝同名错配。"""
    if not isinstance(phones, dict) or not isinstance(groups["groups"], list):
        raise ValueError("phones 需要按组名索引，groups 文件需要 read_groups 的 groups 数组")
    by_track: dict[str, dict[int, Syllable]] = {}
    rows = groups["groups"]
    capture = capture or Capture.from_doc(groups)
    keys = group_keys(rows)
    sampled = {g["track"] for key, g in zip(keys, rows) if key in phones}
    for gi, (key, group) in enumerate(zip(keys, rows)):
        name = group["name"]
        if not isinstance(name, str) or not isinstance(group["track"], str):
            raise ValueError("采集结果中的组名和轨名必须为字符串")
        if group["track"] in sampled and key not in phones and any(capture.visible(gi)):
            raise ValueError(f"音素表只覆盖了该轨的一部分，缺少 {name}")
        if key not in phones:
            continue
        track = by_track.setdefault(group["track"], {})
        # 先按原数组配对，不能先删裁掉的音再套用旧音素下标。
        for span, note, timed in zip(capture.groups[gi], group["notes"], phones[key], strict=True):
            if span.visible is None:
                continue
            onset = note["onset"]
            if (timed["onset"] + group["offset"], timed["duration"]) != (onset, note["duration"]):
                raise ValueError(f"音素表与音符的时间不匹配：{name} / {onset}")
            if "startSeconds" in note or "endSeconds" in note or "scoreStart" in timed or "scoreEnd" in timed:
                # 两次独立读取谱面时间。合成结果的 start、end 落在合成帧上。
                start, stop = span.seconds or (None, None)
                edges = ((start, timed.get("scoreStart")), (stop, timed.get("scoreEnd")))
                if any(x is None or y is None for x, y in edges):
                    raise ValueError(f"缺少谱面工程秒，请用同一版重新采集：{name} / {onset}")
                if any(abs(finite_seconds(x) - finite_seconds(y)) > 1e-6 for x, y in edges):
                    raise ValueError(f"音素表与音符的工程秒不匹配，请核对速度图：{name} / {onset}")
            if timed["phonemes"] is None:
                raise ValueError(f"音素尚未合成：{name} / {onset}")
            # 第一拍起唱时，辅音可能完整地落在工程零点之前。
            parts = tuple(
                (p["symbol"], finite_seconds(p["start"]), finite_seconds(p["end"])) for p in timed["phonemes"]
            )
            if "phonemes" in note and (not isinstance(note["phonemes"], str)
                                       or note["phonemes"].split() != [s for s, _, _ in parts]):
                raise ValueError(f"音素表与采集到的发音不匹配：{name} / {onset}")
            if not parts:  # 连音延长符等不单独起音。
                continue
            if not isinstance(note["lyrics"], str) or any(not isinstance(s, str) or not s or a > b
                                                       for s, a, b in parts):
                raise ValueError(f"音素符号或时间无效：{name} / {onset}")
            original = parts
            if span.visible != (span.onset, span.end):
                # 仅截去引用实际切过的一侧。正常抢在谱面音头前的辅音仍保留，包括负秒。
                _, (start, stop) = span.require_seconds()
                lo = start if span.visible[0] > span.onset else -math.inf
                hi = stop if span.visible[1] < span.end else math.inf
                parts = tuple((s, max(a, lo), min(b, hi)) for s, a, b in parts if a < hi and b > lo)
                if not parts:
                    continue
            if onset in track:
                raise ValueError(f"同轨起点重叠，无法唯一配对：{name} / {onset}")
            track[onset] = Syllable(onset, note["lyrics"], parts, span, original)
    unknown = phones.keys() - set(keys)
    if unknown:
        raise ValueError(f"采集结果缺少音素表中的组：{sorted(unknown)}")
    return by_track
