"""按工程秒、指定分轨和演唱意图核对同一句的录音。只读本地文件。"""

import argparse
import json
import math
import wave
from collections import Counter
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import NotRequired, TypedDict

from tools.phrase_audio import SCALE, SR, Syllable, clip, decode_pcm, difference, rms

# 以同一版的实测波动为基准，留出一倍余量；邻近噪底的结果交给复查。
MARGIN = 2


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


def frame(t: float) -> int:
    return math.floor(t * SR + .5)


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
    """唯一组名可直接读取已有的时间表。重名时沿用 UUID 和引用偏移。"""
    counts = Counter(g["name"] for g in groups)
    keys = [g["name"] if counts[g["name"]] == 1 else f'{g["id"]}:{g["offset"]}' for g in groups]
    if len(set(keys)) != len(keys):
        raise ValueError("无法区分重复的组引用，请分别采集")
    return keys


def captions(groups: dict[str, list[Group]], phones: dict[str, list[TimedNote]]):
    """匹配 groups.json 的全局音符和 sv_phoneme_timing 的组内音符。拒绝同名错配。"""
    if not isinstance(phones, dict) or not isinstance(groups["groups"], list):
        raise ValueError("phones 需要按组名索引，groups 文件需要包含 groups 数组")
    by_track: dict[str, dict[int, Syllable]] = {}
    rows = groups["groups"]
    keys = group_keys(rows)
    sampled = {g["track"] for key, g in zip(keys, rows) if key in phones}
    for key, group in zip(keys, rows):
        name = group["name"]
        if not isinstance(name, str) or not isinstance(group["track"], str):
            raise ValueError("采集结果中的组名和轨名必须为字符串")
        if group["track"] in sampled and key not in phones and group["notes"]:
            raise ValueError(f"音素表只覆盖了该轨的一部分，缺少 {name}")
        if key not in phones:
            continue
        track = by_track.setdefault(group["track"], {})
        for note, timed in zip(group["notes"], phones[key], strict=True):
            onset = note["onset"]
            if (timed["onset"] + group["offset"], timed["duration"]) != (onset, note["duration"]):
                raise ValueError(f"音素表与音符的时间不匹配：{name} / {onset}")
            if "startSeconds" in note or "endSeconds" in note:
                # 两次独立读取谱面时间。合成结果的 start、end 落在合成帧上。
                edges = (
                    (note.get("startSeconds"), timed.get("scoreStart")),
                    (note.get("endSeconds"), timed.get("scoreEnd")),
                )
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
            if onset in track:
                raise ValueError(f"同轨起点重叠，无法唯一配对：{name} / {onset}")
            track[onset] = Syllable(onset, note["lyrics"], parts)
    unknown = phones.keys() - set(keys)
    if unknown:
        raise ValueError(f"采集结果缺少音素表中的组：{sorted(unknown)}")
    return by_track


def timing(rule, notes: dict[str, dict[int, Syllable]], start: float, end: float):
    fields(rule, ("lead", "part"), ("maxMs",))
    lead, part = rule["lead"], rule["part"]
    if lead == part:
        raise ValueError("lead 和 part 需要两个不同的声部")
    limit = seconds(rule["maxMs"]) if "maxMs" in rule else None
    left, right = notes[lead], notes[part]
    shifts: list[dict[str, float | str]] = []
    unmatched: list[int] = []
    worst: float | None = None
    for onset in sorted(left.keys() | right.keys()):
        a, b = left.get(onset), right.get(onset)
        if not any(n and start <= n.start < end for n in (a, b)):
            continue
        if not a or not b or (a.lyric, a.phones[0][0]) != (b.lyric, b.phones[0][0]):
            unmatched.append(onset)
            continue
        delta = round(1000 * (b.start - a.start), 6)
        shifts.append({"at": a.start, "lyric": a.lyric, "symbol": a.phones[0][0], "deltaMs": delta})
        worst = abs(delta) if worst is None else max(worst, abs(delta))
    if limit is not None and worst is not None and worst > limit:
        status = "block"
    elif unmatched:
        status = "review"
    elif not shifts:
        status = "not_applicable"
    else:
        status = "observed" if limit is None else "pass"
    return {**rule, "status": status, "maxAbsMs": worst, "unmatchedOnsets": unmatched, "attacks": shifts}


def check_track(expect: str, before: Sequence[int], after: Sequence[int],
                repeat: Sequence[int] | None, active: bool | None):
    if expect not in ("change", "keep"):
        raise ValueError("tracks 的值必须为 change 或 keep")
    delta = difference(before, after)
    noise = second = None
    unstable = False
    if repeat is not None:
        noise = difference(before, repeat)
        second = difference(repeat, after)
        unstable = noise["rms"] > 0 and noise["rms"] >= min(rms(before), rms(repeat))
    result = {"expect": expect, "difference": delta, "repeatDifference": noise, "fromRepeat": second}
    a, b = any(before), any(after)
    if not a and not b:
        if active is None:
            status, why = "review", "双静音，缺少该轨音素时间，无法确认是否应当发声"
        elif active:
            status, why = "block", "音素表显示应当发声，但两版均静音"
        else:
            status, why = "not_applicable", "本句该轨无发声，且两版均静音"
    elif not b:
        status, why = "block", "原本有声的目标轨变为静音"
    elif not a:
        status, why = ("block" if expect == "keep" else "review"), "基线静音，需确认声部和静音设置"
    elif unstable:
        status, why = "review", "两次基线的差异已达到信号本身的电平，先核对渲染条件"
    elif not delta["peak"]:
        status, why = ("pass" if expect == "keep" else "review"), "所选声道的采样完全一致"
    elif noise is None or second is None:
        status, why = "review", "已有波形差异，缺少可用的同版重复渲染"
    elif any(all(d[k] <= noise[k] for k in d) for d in (delta, second)):
        status, why = ("pass" if expect == "keep" else "review"), "与至少一份基线的差异未超出同版重复波动"
    elif all(d["peak"] > 1 / SCALE and all(d[k] > MARGIN * noise[k] for k in d)
             for d in (delta, second)):
        status, why = ("pass" if expect == "change" else "block"), "峰值差和均方根差均明显超出重复波动"
    else:
        status, why = "review", "差异接近重复波动或两个量不一致"
    return {**result, "status": status, "reason": why}


def protected_audio(paths: dict[str, Path], edit: tuple[int, int] | None, end: int):
    """Scan all protected frames, including gaps and distant phrases. Do not align away timing changes."""
    with ExitStack() as stack:
        files = [stack.enter_context(wave.open(str(paths[k]), "rb")) for k in ("before", "repeat", "after")]
        length = files[0].getnframes()
        if length < end or any(w.getparams()[:4] != (2, 3, SR, length) for w in files):
            raise ValueError("保护区间需要等长、覆盖试听窗的 48 kHz、24 位 PCM 双声道导出")
        ranges = [(0, length)] if edit is None else [(0, edit[0]), (edit[1], length)]
        count = sum(last - first for first, last in ranges)
        if not count:
            raise ValueError("允许变化的区间覆盖了整轨，未留下保护区间")
        findings = []
        varying = 0
        status = "pass"
        for first, last in ranges:
            if first == last:
                continue
            for w in files:
                w.setpos(first)
            while first < last:
                # Short blocks retain a lost consonant. Identical PCM needs no sample conversion.
                stop = min(first + SR // 50, last)
                raw = [w.readframes(stop - first) for w in files]
                if any(len(data) != 6 * (stop - first) for data in raw):
                    raise ValueError("保护区间的 PCM 不完整")
                if raw[0] != raw[1]:
                    varying += 1
                if not raw[0] == raw[1] == raw[2]:
                    a, repeat, b = map(decode_pcm, raw)
                    state = check_track("keep", a, b, repeat, None)["status"]
                    if state != "pass":
                        if status != "block":
                            status = state
                        if findings and findings[-1]["status"] == state and findings[-1]["range"][1] == first / SR:
                            findings[-1]["range"][1] = stop / SR
                        else:
                            findings.append({"status": state, "range": [first / SR, stop / SR]})
                first = stop
    return {"status": status, "checkedFrames": count, "repeatDiffBlocks": varying, "windows": findings}


def file_stamp(path: Path):
    s = path.stat()
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def review(path: Path, plot: tuple[str, Path] | None = None, *, protect_outside=None):
    job = fields(read(path), ("intent", "range"), ("audio", "groups", "phones", "timing"))
    if not isinstance(job["intent"], str) or not job["intent"].strip():
        raise ValueError("intent 需要一句演唱意图")
    if not isinstance(job["range"], list) or len(job["range"]) != 2:
        raise ValueError("range 需要 [开始秒, 结束秒]")
    start, end = map(seconds, job["range"])
    if frame(end) <= frame(start):
        raise ValueError("range 需要递增且至少相差一帧的工程秒数")
    outside = {}
    stamps = {}
    edit = None
    if protect_outside is not None:
        first, last = (frame(seconds(t)) for t in protect_outside)
        if not frame(start) <= first < last <= frame(end):
            raise ValueError("允许变化的部分必须落在试听窗内")
        if "audio" not in job or "repeat" not in job["audio"]:
            raise ValueError("核对窗外声音需要三次独立导出")
        edit = (first, last)
        stamps[path] = file_stamp(path)
    root = path.parent
    notes: dict[str, dict[int, Syllable]] = {}
    if "groups" in job or "phones" in job:
        if edit:
            for k in ("groups", "phones"):
                stamps[root / job[k]] = file_stamp(root / job[k])
        notes = captions(read(root / job["groups"]), read(root / job["phones"]))
    active = sorted(k for k, ns in notes.items() if any(n.start < end and n.end > start for n in ns.values()))
    rules = job.get("timing", [])
    if not isinstance(rules, list):
        raise ValueError("timing 需要声部配对数组")
    offsets = [timing(rule, notes, start, end) for rule in rules]
    checks = {}
    selected = None
    if "audio" in job:
        spec = fields(job["audio"], ("tracks", "before", "after"), ("repeat", "origin"))
        origin = frame(seconds(spec.get("origin", 0)))
        if edit and spec.get("origin", 0) != 0:
            raise ValueError("保护区间需要从工程零点开始的完整导出")
        if not isinstance(spec["tracks"], dict) or not spec["tracks"]:
            raise ValueError("audio.tracks 至少要指定一条分轨")
        manifests: dict[str, dict[str, Path]] = {}
        for role in ("before", "after", "repeat"):
            if role in spec:
                manifest = root / spec[role]
                if edit:
                    stamps[manifest] = file_stamp(manifest)
                files = read(manifest)
                if not isinstance(files, dict) or not all(isinstance(k, str) and k and isinstance(v, str)
                                                          for k, v in files.items()):
                    raise ValueError(f"{manifest} 需要按轨名索引的文件路径")
                manifests[role] = {k: manifest.parent / files[k] for k in spec["tracks"]}
        if edit:
            seen = set()
            for files in manifests.values():
                for audio in files.values():
                    stamp = file_stamp(audio)
                    if stamp[:2] in seen:
                        raise ValueError("每条轨道和每次导出都需要独立文件")
                    seen.add(stamp[:2])
                    stamps[audio] = stamp
        for name, expect in spec["tracks"].items():
            paths = {k: v[name] for k, v in manifests.items()}
            if paths["before"].samefile(paths["after"]):
                raise ValueError("before 和 after 不能指向同一份音频")
            if "repeat" in paths and any(paths["repeat"].samefile(paths[k]) for k in ("before", "after")):
                raise ValueError("repeat 需要独立渲染的文件，不能复用待比较文件")
            samples = {k: clip(p, frame(start) - origin, frame(end) - origin) for k, p in paths.items()}
            if plot and name == plot[0]:
                selected = samples["before"], samples["after"]
            checks[name] = check_track(expect, samples["before"], samples["after"], samples.get("repeat"),
                                       name in active if name in notes else None)
            if edit:
                outside[name] = protected_audio(paths, edit if expect == "change" else None, frame(end))
    if edit and (any(file_stamp(p) != stamp for p, stamp in stamps.items()) or read(path) != job):
        raise ValueError("核对期间输入发生变化，请等导出完成再重试")
    statuses = [row["status"] for row in [*checks.values(), *offsets]]
    # A clean protected region cannot turn a silent or unverified target into a pass.
    statuses.extend(r["status"] for r in outside.values() if r["status"] != "pass")
    if not statuses:
        raise ValueError("至少需要 audio 或一项 timing")
    if "block" in statuses:
        status = "block"
    elif "review" in statuses:
        status = "review"
    elif all(s == "not_applicable" for s in statuses):
        status = "not_applicable"
    elif (any(q["status"] == "not_applicable" and q["expect"] == "change" for q in checks.values())
          or any(q["status"] == "not_applicable" and "maxMs" in q for q in offsets)):
        status = "review"
    elif "pass" in statuses:
        status = "pass"
    else:
        status = "observed"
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
        draw(destination, name, job["intent"], start, end, words, selected)
    return {"intent": job["intent"], "range": [start, end], "status": status,
            "activeTracks": active if notes else None,
            "audio": checks, "timing": offsets, **({"outside": outside} if outside else {})}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="乐句、轨道和预期的 JSON 声明")
    parser.add_argument("--plot", nargs=2, metavar=("TRACK", "FILE"), help="指定核验轨名和新 .svg 或 .png 文件")
    parser.add_argument("--protect-outside", type=float, nargs=2, metavar=("START", "END"),
                        help="以工程秒限定可变范围，分段核对 change 轨窗外和 keep 轨全长")
    args = parser.parse_args()
    try:
        result = review(args.job, (args.plot[0], Path(args.plot[1])) if args.plot else None,
                        protect_outside=args.protect_outside)
    except (KeyError, TypeError, ValueError, OSError, EOFError, wave.Error, OverflowError) as exc:
        parser.exit(2, f"核验输入无效：{exc}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    raise SystemExit(0 if result["status"] in ("pass", "observed") else 1)
