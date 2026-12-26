"""按工程秒和指定分轨测量同一句两版录音的差异。只读本地文件，只输出数值。"""

import argparse
import json
import math
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import NotRequired, TypedDict

from tools.capture import Capture
from tools.phrase_audio import SR, Syllable, clip, difference, rms
from tools.project_clock import sample_index


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"JSON 重复字段 {k}")
        obj[k] = v
    return obj


def fields(obj: object, required: tuple[str, ...], optional: tuple[str, ...] = ()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f"需要字段 {', '.join(required)}，可选字段 {', '.join(optional) or '无'}")
    return obj


def finite_seconds(value: object) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"时间或容差必须为有限数值，实际为 {value!r}")
    return value


def seconds(value: object) -> float:
    value = finite_seconds(value)
    if value < 0:
        raise ValueError(f"时间或容差必须为非负有限数值，实际为 {value!r}")
    return value


def frame(t: float, origin: float = 0.0) -> int:
    return sample_index(t, origin, SR)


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


def timing(rule, notes: dict[str, dict[int, Syllable]], start: float, end: float):
    fields(rule, ("lead", "part"))
    lead, part = rule["lead"], rule["part"]
    if lead == part:
        raise ValueError("lead 和 part 需要两个不同的声部")
    left, right = notes[lead], notes[part]
    shifts: list[dict[str, float | str]] = []
    unmatched: list[int] = []
    worst: float | None = None
    for onset in sorted(left.keys() | right.keys()):
        a, b = left.get(onset), right.get(onset)
        if not any(n and start <= n.start < end for n in (a, b)):
            continue
        if not a or not b or a.attack_cut or b.attack_cut or (a.lyric, a.phones[0][0]) != (b.lyric, b.phones[0][0]):
            unmatched.append(onset)
            continue
        delta = round(1000 * (b.start - a.start), 6)
        shifts.append({"at": a.start, "lyric": a.lyric, "symbol": a.phones[0][0], "deltaMs": delta})
        worst = abs(delta) if worst is None else max(worst, abs(delta))
    return {**rule, "maxAbsMs": worst, "unmatchedOnsets": unmatched, "attacks": shifts}


def measure_track(before: Sequence[float], after: Sequence[float], repeat: Sequence[float] | None, active: bool | None):
    """各版电平与两两差异，满刻度为 1。active 为该轨在区间内是否有音素，没有音素表时为空。"""
    return {
        "active": active,
        "rms": {"before": rms(before), "after": rms(after), "repeat": None if repeat is None else rms(repeat)},
        "difference": difference(before, after),
        "repeatDifference": None if repeat is None else difference(before, repeat),
        "fromRepeat": None if repeat is None else difference(repeat, after),
    }


def review(path: Path, plot: tuple[str, Path] | None = None):
    job = fields(read(path), ("range",), ("audio", "groups", "phones", "timing"))
    if not isinstance(job["range"], list) or len(job["range"]) != 2:
        raise ValueError("range 需要 [开始秒, 结束秒]")
    start, end = map(seconds, job["range"])
    if frame(end) <= frame(start):
        raise ValueError("range 需要递增且至少相差一帧的工程秒数")
    root = path.parent
    notes: dict[str, dict[int, Syllable]] = {}
    if "groups" in job or "phones" in job:
        notes = captions(read(root / job["groups"]), read(root / job["phones"]))
    active = sorted(k for k, ns in notes.items() if any(n.start < end and n.end > start for n in ns.values()))
    rules = job.get("timing", [])
    if not isinstance(rules, list):
        raise ValueError("timing 需要声部配对数组")
    if "audio" not in job and not rules:
        raise ValueError("至少需要 audio 或一项 timing")
    offsets = [timing(rule, notes, start, end) for rule in rules]
    measured = {}
    selected = None
    if "audio" in job:
        spec = fields(job["audio"], ("tracks", "before", "after"), ("repeat", "origin"))
        origin = seconds(spec.get("origin", 0))
        first, stop = frame(start, origin), frame(end, origin)
        if stop <= first:
            raise ValueError("range 在文件原点上不足一帧")
        tracks = spec["tracks"]
        if (not isinstance(tracks, list) or not tracks or not all(isinstance(k, str) and k for k in tracks)
                or len(set(tracks)) != len(tracks)):
            raise ValueError("audio.tracks 需要不重复的轨名数组，至少一条分轨")
        manifests: dict[str, dict[str, Path]] = {}
        for role in ("before", "after", "repeat"):
            if role in spec:
                manifest = root / spec[role]
                files = read(manifest)
                if not isinstance(files, dict) or not all(isinstance(k, str) and k and isinstance(v, str)
                                                          for k, v in files.items()):
                    raise ValueError(f"{manifest} 需要按轨名索引的文件路径")
                manifests[role] = {k: manifest.parent / files[k] for k in tracks}
        for name in tracks:
            paths = {k: v[name] for k, v in manifests.items()}
            if paths["before"].samefile(paths["after"]):
                raise ValueError("before 和 after 不能指向同一份音频")
            if "repeat" in paths and any(paths["repeat"].samefile(paths[k]) for k in ("before", "after")):
                raise ValueError("repeat 需要独立渲染的文件，不能复用待比较文件")
            samples = {k: clip(p, first, stop) for k, p in paths.items()}
            if plot and name == plot[0]:
                selected = samples["before"], samples["after"]
            measured[name] = measure_track(samples["before"], samples["after"], samples.get("repeat"),
                                           name in active if name in notes else None)
    if plot:
        from tools.phrase_plot import draw

        name, destination = plot
        if selected is None:
            raise ValueError("--plot 的轨名必须出现在 audio.tracks 中")
        labels = {rule["lead"] for rule in rules} if name == "mix" else {name}
        if not labels <= notes.keys():
            raise ValueError(f"缺少出图声部的音素时间：{name}")
        words = sorted((n for k in labels for n in notes[k].values() if n.start < end and n.end > start),
                       key=lambda n: (n.start, n.onset, n.lyric))
        if not words:
            raise ValueError("出图需要该轨的歌词和音素时间，混音请通过 timing 指明主唱")
        draw(destination, name, start, end, words, selected)
    return {"range": [start, end], "activeTracks": active if notes else None, "audio": measured, "timing": offsets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="区间、轨道和音频路径的 JSON 声明")
    parser.add_argument("--plot", nargs=2, metavar=("TRACK", "FILE"), help="指定出图轨名和新 .svg 或 .png 文件")
    args = parser.parse_args()
    try:
        result = review(args.job, (args.plot[0], Path(args.plot[1])) if args.plot else None)
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
