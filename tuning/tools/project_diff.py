"""列出两份 .svp 之间改了什么：音符、参数曲线、音高控件、声线、混音和伴奏文件，附工程秒。只读文件。

  python -X utf8 -m tools.project_diff 源.svp           # 只列未挂轨的库组
  python -X utf8 -m tools.project_diff 旧.svp 新.svp

fields 的每一项是 [起, 止] 列表。曲线改了一个点，影响到两侧最近的未改动点为止。
"""

import argparse
import json
from bisect import bisect_left
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

from tools.capture import visible_bounds
from tools.json_records import unique
from tools.project_clock import ProjectClock

QUARTER = 705600000
Span = tuple[float, float]
# 宿主重开或另存时自己改写，或只影响显示与导出面板的字段。
IGNORED = {"uuid", "id", "groupID", "timestampLMR", "timestampLRSR", "display"}


def saved_data(path: Path, *, normalize=False) -> dict:
    """Load an SVP without pairing tracks. Normalize only known host Save As rewrites on request."""
    data = json.loads(path.read_text(encoding="utf-8-sig").rstrip("\0"), object_pairs_hook=unique)
    if not isinstance(data, dict) or not {"library", "tracks", "time"} <= data.keys():
        raise ValueError(f"{path} 不是 Synthesizer V Studio 2 工程")
    if normalize:
        for track in data["tracks"]:
            group, main = track["mainGroup"], track["mainRef"]
            if not group["notes"] and group["uuid"] == main["groupID"]:
                del group["uuid"], main["groupID"]
            main.pop("uuid", None)
            for ref in (main, *track["groups"]):
                ref.pop("timestampLMR", None)
                ref.pop("timestampLRSR", None)
                audio = ref.get("audio") or {}
                if audio.get("filename"):
                    audio["filename"] = str((path.parent / audio["filename"]).resolve())
    return data


def singer(ref: dict, main: dict | None = None) -> str:
    """保存的歌手名。组未指定时沿用轨道主引用，名称不能证明声库版本或后端。"""
    for source in (ref, main):
        if source and (name := (source.get("database") or {}).get("name")):
            return name
    return ""


def reference_bounds(ref: dict, group: dict) -> dict[str, int]:
    """保存引用的绝对工程边界，与采集表的 first/last 同坐标。-1 表示自动结束。"""
    first, last = ref.get("blickAbsoluteBegin"), ref.get("blickAbsoluteEnd")
    if last == -1:
        last = ref["blickOffset"] + max((n["onset"] + n["duration"] for n in group["notes"]), default=0)
    return {k: v for k, v in (("first", first), ("last", last)) if v is not None}


def visible_notes(ref: dict, group: dict) -> Iterator[tuple[dict, int, int]]:
    """原音符及裁剪后的工程 blick 半开窗。包括 br，保留源组次序和坐标。轨道混音另核。"""
    if ref.get("mute") or ref.get("isInstrumental") or not group["notes"]:
        return
    bounds = reference_bounds(ref, group)
    for note in group["notes"]:
        placed = {"onset": ref["blickOffset"] + note["onset"], "duration": note["duration"],
                  "attr": note.get("attributes")}
        if window := visible_bounds(bounds, placed):
            yield note, *window


class Project:
    def __init__(self, path: Path, *, normalize=False):
        self.path = Path(path).resolve(strict=True)
        self.data = saved_data(self.path, normalize=normalize)
        self.tracks = {t["name"]: t for t in self.data["tracks"]}
        if len(self.tracks) != len(self.data["tracks"]):
            raise ValueError(f"{path} 有同名轨道，无法按名字对应")
        self.library = {g["uuid"]: g for g in self.data["library"]}
        if len(self.library) != len(self.data["library"]):
            raise ValueError(f"{path} 库中存在重复组 ID，无法核实引用")
        # positionSeconds is a capture field, never a second anchor for a saved tempo map.
        self.tempo = [(m["position"], m["bpm"]) for m in self.data["time"]["tempo"]]
        changes = [dict(position=t, bpm=b) for t, b in self.tempo]
        self.clock = ProjectClock.from_doc(dict(quarter=QUARTER, tempo=changes))

    def seconds(self, blick: float) -> float:
        return self.clock.seconds(blick)

    def unplaced(self) -> set[str]:
        """Library groups without a reference. A muted track still owns its references."""
        return {g["uuid"] for g in library_inventory(self.data)}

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


def curve_spans(old: dict, new: dict, whole: Span, *, first_only=False) -> list[Span]:
    """没有点的曲线和不存在的曲线等价。逐版定位时只取本版实际存在的变化点。"""
    a, b = (dict(zip(c.get("points", [])[::2], c.get("points", [])[1::2], strict=True)) for c in (old, new))
    if a and b and old.get("mode") != new.get("mode"):
        return [whole]
    same = sorted(p for p in a.keys() & b.keys() if a[p] == b[p])
    result = []
    points = a.keys() if first_only else a.keys() | b.keys()
    for point in sorted(points - set(same)):
        i = bisect_left(same, point)
        start = same[i - 1] if i else min(whole[0], point)
        end = same[i] if i < len(same) else max(whole[1], point)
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


def control_changes(old, new):
    """Pair each original control once. A Save As may reissue the id, even for coincident controls."""
    unmatched = {}
    for side, group in enumerate((old, new)):
        for row in group.get("pitchControls") or []:
            item = {k: v for k, v in row.items() if k != "id"}
            bucket = unmatched.setdefault(item["pos"], [])
            if not side:
                bucket.append(item)
            elif item in bucket:
                bucket.remove(item)
            else:
                yield 1, item
    for bucket in unmatched.values():
        for item in bucket:
            yield 0, item


def control_span(control: dict) -> Span:
    # Points are relative to a real pitch/time anchor, which need not be among them.
    offsets = [0, *control.get("points", [])[::2]]
    return control["pos"] + min(offsets), control["pos"] + max(offsets)


def group_fields(old: dict, new: dict, *, clocks=None) -> dict[str, list[Span]]:
    """先在各自的引用和速度图中定位，再合并同一字段。省略 clocks 时返回组内 blick。"""
    fields: dict[str, list[Span]] = {}

    def add(name, side, bounds):
        if clocks is not None:
            project, ref = clocks[side]
            bounds = tuple(project.seconds(t + ref["blickOffset"]) for t in bounds)
        fields.setdefault(name, []).append(bounds)

    for a, b in note_pairs(old["notes"], new["notes"]):
        names = changed_keys(a, b) if a and b else ["removed" if a else "added"]
        for name in names:
            for side, n in enumerate((a, b)):
                if n:
                    add(f"notes.{name}", side, (n["onset"], n["onset"] + n["duration"]))
    for side, control in control_changes(old, new):
        add("pitchControls", side, control_span(control))
    other_fields = changed_keys(old, new, {"notes", "parameters", "vocalModes", "pitchControls"})
    for side, (group, other) in enumerate(((old, new), (new, old))):
        whole = extent(group) or (0, 0)
        for kind, prefix in (("parameters", ""), ("vocalModes", "vocalMode_")):
            others = other.get(kind) or {}
            for name, curve in sorted((group.get(kind) or {}).items()):
                for bounds in curve_spans(curve or {}, others.get(name) or {}, whole, first_only=True):
                    add(prefix + name, side, bounds)
        for name in other_fields:
            if name in group:
                add(name, side, whole)
    return {name: merge(spans) for name, spans in fields.items()}


def library_inventory(data: dict) -> list[dict]:
    """Expose material at risk before reopening, even when tracks share a name."""
    linked = {r["groupID"] for t in data["tracks"] for r in t["groups"]}
    return [dict(uuid=g["uuid"], name=g.get("name"), notes=len(g["notes"]))
            for g in data["library"] if g["uuid"] not in linked]


def unplaced_changes(old: Project, new: Project) -> list[dict]:
    """The library has no project-second windows of its own. Never label a change as heard."""
    before, after = old.unplaced(), new.unplaced()
    rows = []
    for uid in sorted(before | after):
        a, b = old.library.get(uid), new.library.get(uid)
        if uid in before and uid in after and a == b:
            continue
        rows.append(dict(uuid=uid, name=(b or a).get("name"),
                         before="absent" if a is None else "unplaced" if uid in before else "placed",
                         after="absent" if b is None else "unplaced" if uid in after else "placed",
                         contentChanged=a != b if a is not None and b is not None else None))
    return rows

def diff(old: Project, new: Project, *, exact: bool = False) -> dict[str, object]:
    """两份工程的差异。默认显示到毫秒，核对音频覆盖范围时用 exact 保留原工程秒。"""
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
                name: [[s, e] if exact else [round(s, 3), round(e, 3)] for s, e in merge(spans)]
                for name, spans in fields.items()}})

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
            fields.update(group_fields(group_a, group_b, clocks=((old, ref_a), (new, ref_b))))
            record(name, None if key[0] == "main" else group_b["name"], fields)
    unplaced = unplaced_changes(old, new)
    return {
        **({"unplacedGroups": unplaced} if unplaced else {}),
        "project": [k for k in ("time", "projectMixer") if old.data.get(k) != new.data.get(k)],
        "tracksAdded": [n for n in new.tracks if n not in old.tracks],
        "tracksRemoved": [n for n in old.tracks if n not in new.tracks],
        "edits": edits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path, nargs="?", help="省略时只列源文件中没有引用的库组")
    args = parser.parse_args()
    try:
        result = (diff(Project(args.old), Project(args.new)) if args.new
                  else {"unplacedGroups": library_inventory(saved_data(args.old))})
        print(json.dumps(result, ensure_ascii=False, indent=1))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法比较：{exc!r}\n")


if __name__ == "__main__":
    main()
