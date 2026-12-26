"""按工程秒和指定分轨测量同一句两版录音的差异。只读本地文件，只输出数值。"""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

# 旧入口继续导出采集、时间与记录工具；新调用方直接从各自的模块导入。
from tools.capture import Capture
from tools.json_records import fields, read, unique
from tools.phrase_audio import SR, clip, difference, frame, rms
from tools.phrase_captions import Group, Note, Phone, Syllable, TimedNote, captions, group_keys
from tools.project_clock import finite_seconds, sample_index, seconds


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
