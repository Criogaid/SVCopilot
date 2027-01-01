"""离线核对选定 SVP、逐句改动和同版混音的实听范围。默认只读。"""

import argparse
import hashlib
import json
import math
import sys
import wave
from bisect import bisect_right
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from tools.phrase_audio import SR
from tools.phrase_review import fields, frame, read, seconds, unique


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    require(isinstance(value, str) and value.strip(), "需要非空文本")
    return value


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def key(value):
    data = json.dumps(value, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def window(pair):
    require(isinstance(pair, list) and len(pair) == 2, "需要起止工程秒")
    start, stop = (frame(seconds(x)) for x in pair)
    require(start < stop, "空白或倒序的时间窗")
    return start, stop


def clock(tempo):
    """SV1 的音符和组内控制点用 blick，试听覆盖按工程起点的采样帧比较。"""
    marks, times, rates = [], [], []
    for mark in tempo:
        tick, bpm = mark["position"], seconds(mark["bpm"])
        require(type(tick) is int and (tick > marks[-1] if marks else tick == 0) and bpm > 0, "无效速度图")
        times.append(times[-1] + (tick - marks[-1]) * rates[-1] if marks else 0)
        marks.append(tick)
        rates.append(60 / bpm / 705600000)
    require(marks, "缺少速度图")

    def at(tick):
        i = max(0, bisect_right(marks, tick) - 1)
        return frame(times[i] + (tick - marks[i]) * rates[i])

    return at


def score(path, track):
    data = json.loads(path.read_bytes().rstrip(b"\0").decode("utf-8-sig"), object_pairs_hook=unique)
    at = clock(data["time"]["tempo"])
    matches = [row for row in data["tracks"] if row["name"] == track]
    require(len(matches) == 1 and not matches[0]["mainRef"]["isInstrumental"], "需要唯一的人声轨道")
    row = matches[0]
    groups = [row["mainGroup"], *data["library"]]
    by_id = {g["uuid"]: g for g in groups}
    require(len(by_id) == len(groups), "音符组 UUID 重复")
    notes, knots, bindings = {}, {}, {}
    for index, ref in enumerate([row["mainRef"], *row["groups"]]):
        group = by_id[ref["groupID"]]
        offset = ref["blickOffset"]
        occurrence = (group["uuid"], offset)
        require(occurrence not in bindings, "同轨同位置的重复引用无法区分")
        bindings[occurrence] = ref["database"]
        for i, note in enumerate(group["notes"]):
            start = offset + note["onset"]
            notes[occurrence, i] = dict(
                start=at(start), stop=at(start + note["duration"]),
                pitch=note["pitch"] + ref["pitchOffset"], lyrics=note["lyrics"],
                phonemes=note.get("phonemes", ""), attributes=note.get("attributes", {}),
            )
        for field in ("parameters", "vocalModes"):
            if field == "vocalModes" and index and ref["voice"]["vocalModeInherited"]:
                continue
            for name, curve in group.get(field, {}).items():
                lane = "vocalMode_" + name if field == "vocalModes" else name
                pts = curve["points"]
                require(isinstance(pts, list), "控制点需要数组")
                for tick, value in zip(pts[::2], pts[1::2], strict=True):
                    require(type(tick) is int and type(value) in (int, float) and math.isfinite(value), "无效控制点")
                    k = occurrence, lane, tick
                    require(k not in knots, "同一曲线有重复的控制点")
                    knots[k] = (at(offset + tick), value)
    return data["time"], bindings, notes, knots


def compare(before, after, start, stop):
    old, new = before[2], after[2]
    changes, boundary = set(), set()
    for k in old:
        a, b = old[k], new[k]
        if any(n["start"] < stop and n["stop"] > start for n in (a, b)):
            if (a["start"], a["stop"]) != (b["start"], b["stop"]):
                changes.add("timing")
            changes.update(f for f in ("pitch", "lyrics", "phonemes", "attributes") if a[f] != b[f])
    a, b = before[3], after[3]
    for k in a.keys() | b.keys():
        tick, value = a.get(k) or b[k]
        if a.get(k) == b.get(k) or not start <= tick < stop:
            continue
        # 前一句的音高曲线在下句起点回零。单列空曲线一侧的零锚点，勿计作下句精调。
        if tick == start and k[1] == "pitchDelta" and value == 0 and (k not in a or k not in b):
            other = a if k not in a else b
            if not any(x[:2] == k[:2] for x in other):
                boundary.add(k[1])
                continue
        changes.add(k[1])
    return sorted(changes), sorted(boundary - changes)


def anchors(items, notes):
    seen = {"lyrics": set(), "pitch": set()}
    conflicts = []
    require(isinstance(items, list), "音符依据需要数组")
    for item in items:
        fields(item, ("note",), ("lyrics", "pitch"))
        i = item["note"]
        require(type(i) is int and 1 <= i <= len(notes) and len(item) > 1, "核对句内音符序号和依据")
        for field in sorted(seen.keys() & item.keys()):
            value = item[field]
            if field == "lyrics":
                text(value)
            else:
                require(type(value) is int and 0 <= value <= 127, "需要实际 MIDI 音高")
            require(i not in seen[field], "同一音符的依据重复")
            seen[field].add(i)
            if notes[i-1][field] != value:
                conflicts.append(dict(note=i, field=field, expected=value, actual=notes[i-1][field]))
    return dict(notes=len(notes), uncovered={f: len(notes)-len(ids) for f, ids in seen.items()},
                conflicts=conflicts)


def heard_ranges(entries, revision, length):
    windows = []
    for entry in entries:
        fields(entry, ("key", "window", "heard"))
        require(entry["key"] == revision, "试听记录属于其他版本，请保留旧记录并复听当前文件")
        text(entry["heard"])
        start, stop = window(entry["window"])
        require(stop <= length, "试听超出混音")
        windows.append((start, stop))
    spans = []
    for start, stop in sorted(windows):
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], stop)
        else:
            spans.append([start, stop])
    return spans


def inspect(path):
    job = read(path)
    fields(job, ("baseline", "project", "mix", "track", "scope"), ("listening",))
    track = text(job["track"])
    paths = {k: (path.parent / text(job[k])).resolve(strict=True) for k in ("baseline", "project", "mix")}
    require(paths["mix"].suffix.lower() == ".wav" and
            all(paths[k].suffix.lower() == ".svp" for k in ("baseline", "project")), "需要 SVP 与 WAV")
    stamps = {k: digest(p) for k, p in paths.items()}
    before, after = (score(paths[k], track) for k in ("baseline", "project"))
    require(before[:2] == after[:2] and before[2].keys() == after[2].keys(),
            "速度图、歌手、组引用或音符数量有变化，请核对手改并重建比较基线")
    require(isinstance(job["scope"], list) and job["scope"], "缺少乐句范围")
    require(isinstance(job.get("listening", []), list), "听审记录需要数组")
    revision = key([stamps, track, [[p["id"], p["window"]] for p in job["scope"]]])
    with wave.open(str(paths["mix"]), "rb") as wav:
        require(wav.getparams()[:3] == (2, 3, SR), "需要 48 kHz、24 位双声道 PCM")
        length = wav.getnframes()
        require(length > 0, "混音为空")
        wav.setpos(length-1)
        require(len(wav.readframes(1)) == 6, "混音被截断")
    spans = heard_ranges(job.get("listening", []), revision, length)
    rows, counts = {}, Counter(dict(designed=0, adopted=0, kept=0, written=0, heard=0))
    last = 0
    for part in job["scope"]:
        fields(part, ("id", "window"), ("intent", "choice", "reason", "anchors"))
        pid = text(part["id"])
        start, stop = window(part["window"])
        require(pid not in rows and last <= start and stop <= length, "乐句重复、重叠或超出混音")
        last = stop
        notes = sorted((n for n in after[2].values() if n["start"] < stop and n["stop"] > start),
                       key=lambda n: n["start"])
        require(notes and all(a["stop"] <= b["start"] for a, b in zip(notes, notes[1:])),
                f"{pid} 窗内无音符或同轨重叠")
        if "intent" in part:
            text(part["intent"])
            counts["designed"] += 1
        choice = part.get("choice")
        if "choice" in part or "reason" in part:
            require("intent" in part and choice in ("adopted", "kept"), f"{pid} 需注明意图和取舍")
            text(part.get("reason"))
            counts[choice] += 1
        written, boundary = compare(before, after, start, stop)
        heard = any(a <= start and stop <= b for a, b in spans)
        counts["written"] += bool(written)
        counts["heard"] += heard
        rows[pid] = dict(choice=choice, written=written, boundary=boundary, heard=heard,
                         anchors=anchors(part.get("anchors", []), notes))
    require(stamps == {k: digest(p) for k, p in paths.items()} and read(path) == job,
            "检查时文件发生变化，请等导出完成再核对")
    return dict(key=revision, files=stamps, counts=dict(scoped=len(rows), **counts), phrases=rows,
                full_mix_heard=spans == [[0, length]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.job), ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError, EOFError, wave.Error) as exc:
        parser.error(str(exc))
