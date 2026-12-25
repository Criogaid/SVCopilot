"""列出两份 .svp 之间改了什么：音符、参数曲线、音高控件、声线、混音和伴奏文件，附工程秒。只读文件。

  python -X utf8 -m tools.project_diff 旧.svp 新.svp

fields 的每一项是 [起, 止] 列表。曲线改了一个点，影响到两侧最近的未改动点为止。
"""

import argparse
import json
import math
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

QUARTER = 705600000
Span = tuple[float, float]
# 宿主重开或另存时自己改写，或只影响显示与导出面板的字段。
IGNORED = {"uuid", "id", "groupID", "timestampLMR", "timestampLRSR", "display"}


class Project:
    def __init__(self, path: Path):
        self.path = Path(path).resolve(strict=True)
        self.data = json.loads(self.path.read_text(encoding="utf-8-sig").rstrip("\0"))
        if not isinstance(self.data, dict) or not {"library", "tracks", "time"} <= self.data.keys():
            raise ValueError(f"{path} 不是 Synthesizer V Studio 2 工程")
        self.tracks = {t["name"]: t for t in self.data["tracks"]}
        if len(self.tracks) != len(self.data["tracks"]):
            raise ValueError(f"{path} 有同名轨道，无法按名字对应")
        self.library = {g["uuid"]: g for g in self.data["library"]}
        self.tempo = sorted((m["position"], m["bpm"]) for m in self.data["time"]["tempo"])

    def seconds(self, blick: float) -> float:
        total = 0.0
        for i, (start, bpm) in enumerate(self.tempo):
            end = self.tempo[i + 1][0] if i + 1 < len(self.tempo) else math.inf
            if i and blick <= start:
                break
            total += (min(blick, end) - start) / QUARTER * 60 / bpm
        return total

    def references(self, track: dict) -> dict[tuple[str, int], tuple[dict, dict]]:
        """{(组 ID 或 "main", 第几次引用): (引用, 组)}。主组的 ID 每次打开都会变。"""
        seen: Counter[str] = Counter()
        result = {("main", 1): (track["mainRef"], track["mainGroup"])}
        for ref in track["groups"]:
            seen[ref["groupID"]] += 1
            result[ref["groupID"], seen[ref["groupID"]]] = (ref, self.library[ref["groupID"]])
        return result

    def audio(self, ref: dict) -> dict:
        """伴奏信息，文件名换成绝对路径：另存到别处时宿主会改写相对路径。"""
        audio = ref.get("audio") or {}
        name = audio.get("filename")
        return {**audio, "filename": str((self.path.parent / name).resolve())} if name else audio

    def audible(self) -> list[str]:
        """会出声的轨道：有音符或音频，并且没有被静音或被别的独奏轨盖掉。"""
        solo = any(t["mixer"]["solo"] for t in self.data["tracks"])
        return [name for name, t in self.tracks.items()
                if (t["mixer"]["solo"] if solo else not t["mixer"]["mute"])
                and (t["mainRef"]["isInstrumental"] or any(g["notes"] for _, g in self.references(t).values()))]


def merge(spans: Iterable[Span]) -> list[Span]:
    result: list[Span] = []
    for start, end in sorted(spans):
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def extent(group: dict) -> Span | None:
    notes = group["notes"]
    return (min(n["onset"] for n in notes), max(n["onset"] + n["duration"] for n in notes)) if notes else None


def changed_keys(old: dict, new: dict, skip: Iterable[str] = ()) -> list[str]:
    return sorted(k for k in (old.keys() | new.keys()) - IGNORED - set(skip) if old.get(k) != new.get(k))


def curve_spans(old: dict, new: dict, whole: Span) -> list[Span]:
    """两条曲线不同的组内区间。没有点的曲线和不存在的曲线等价。"""
    a, b = (dict(zip(c.get("points", [])[::2], c.get("points", [])[1::2], strict=True)) for c in (old, new))
    if a and b and old.get("mode") != new.get("mode"):
        return [whole]
    same = sorted(p for p in a.keys() & b.keys() if a[p] == b[p])
    result = []
    for point in sorted((a.keys() | b.keys()) - set(same)):
        start = max((p for p in same if p < point), default=min(whole[0], point))
        end = min((p for p in same if p > point), default=max(whole[1], point))
        result.append((start, end))
    return merge(result)


def note_pairs(old: list[dict], new: list[dict]) -> Iterator[tuple[dict | None, dict | None]]:
    """先按 uuid 配对，余下的按起点和音高配对，配不上的是新增或删除。"""
    rest = {n["uuid"]: n for n in new}
    left = []
    for note in old:
        match = rest.pop(note["uuid"], None)
        if match is None:
            left.append(note)
        else:
            yield note, match
    places = {(n["onset"], n["pitch"]): n for n in rest.values()}
    for note in left:
        match = places.pop((note["onset"], note["pitch"]), None)
        if match is not None:
            del rest[match["uuid"]]
        yield note, match
    for note in rest.values():
        yield None, note


def control_span(control: dict) -> Span:
    points = control.get("points", [])[::2] or [0]
    return control["pos"] + min(points), control["pos"] + max(points)


def group_fields(old: dict, new: dict) -> dict[str, list[Span]]:
    """组内容的变化：{字段: 组内 blick 区间}。"""
    extents = [e for e in (extent(old), extent(new)) if e]
    whole = (min(e[0] for e in extents), max(e[1] for e in extents)) if extents else (0, 0)
    fields: dict[str, list[Span]] = {}
    for a, b in note_pairs(old["notes"], new["notes"]):
        spans = [(n["onset"], n["onset"] + n["duration"]) for n in (a, b) if n]
        names = changed_keys(a, b) if a and b else ["removed" if a else "added"]
        for name in names:
            fields.setdefault(f"notes.{name}", []).extend(spans)
    for kind, prefix in (("parameters", ""), ("vocalModes", "vocalMode_")):
        a, b = old.get(kind) or {}, new.get(kind) or {}
        for name in sorted(a.keys() | b.keys()):
            if spans := curve_spans(a.get(name) or {}, b.get(name) or {}, whole):
                fields[prefix + name] = spans
    a, b = ([{k: v for k, v in c.items() if k != "id"} for c in g.get("pitchControls") or []] for g in (old, new))
    if spans := [control_span(c) for x, y in ((a, b), (b, a)) for c in x if c not in y]:
        fields["pitchControls"] = spans
    known = {"notes", "parameters", "vocalModes", "pitchControls"}
    fields.update({name: [whole] for name in changed_keys(old, new, known)})
    return {name: merge(spans) for name, spans in fields.items()}


def diff(old: Project, new: Project) -> dict[str, object]:
    """两份工程的差异。edits 按轨道和组列出，spans 都是工程秒。"""
    def span(project: Project, ref: dict, group: dict) -> list[Span]:
        if ref["isInstrumental"]:
            start = project.seconds(ref["blickOffset"])
            return [(start, start + (ref.get("audio") or {}).get("duration", 0.0))]
        found = extent(group)
        return [tuple(project.seconds(b + ref["blickOffset"]) for b in found)] if found else []

    edits = []

    def record(track: str, group: str | None, fields: dict[str, list[Span]]):
        if fields:
            edits.append({"track": track, "group": group, "fields": {
                name: [[round(s, 3), round(e, 3)] for s, e in merge(spans)] for name, spans in fields.items()}})

    for name, track in new.tracks.items():
        if name not in old.tracks:
            continue
        before, after = old.references(old.tracks[name]), new.references(track)
        everywhere = [s for p, refs in ((old, before), (new, after)) for r, g in refs.values() for s in span(p, r, g)]
        record(name, None, {f"mixer.{k}": everywhere for k in changed_keys(old.tracks[name]["mixer"], track["mixer"])})
        for key in [*before, *(k for k in after if k not in before)]:
            if key not in before or key not in after:
                project, (ref, group) = (old, before[key]) if key in before else (new, after[key])
                record(name, group["name"], {"removed" if key in before else "added": span(project, ref, group)})
                continue
            (ref_a, group_a), (ref_b, group_b) = before[key], after[key]
            # 主引用的声线会传给各组，所以算在整条轨上。
            whole = everywhere if key[0] == "main" else span(old, ref_a, group_a) + span(new, ref_b, group_b)
            fields = {k: whole for k in changed_keys(ref_a, ref_b, {"audio"})}
            if old.audio(ref_a) != new.audio(ref_b):
                fields["audio"] = whole
            for field, spans in group_fields(group_a, group_b).items():
                fields[field] = [tuple(new.seconds(b + ref_b["blickOffset"]) for b in s) for s in spans]
            record(name, None if key[0] == "main" else group_b["name"], fields)
    return {
        "project": [k for k in ("time", "projectMixer") if old.data.get(k) != new.data.get(k)],
        "tracksAdded": [n for n in new.tracks if n not in old.tracks],
        "tracksRemoved": [n for n in old.tracks if n not in new.tracks],
        "edits": edits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(diff(Project(args.old), Project(args.new)), ensure_ascii=False, indent=1))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法比较：{exc!r}\n")


if __name__ == "__main__":
    main()
