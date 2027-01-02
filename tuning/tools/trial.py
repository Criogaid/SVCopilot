"""同一句试几种唱法：从同一份基线出发，逐个另存、写入、等合成、导出，并列出声线参数变了没有。

  python -X utf8 -m tools.trial host.pid plan.json 新目录

宿主先用 tools.host start 启动。计划：
  {"base": "A.svp", "track": "主唱", "range": [起秒, 止秒],
   "candidates": {"B": [{"script": "perform", "args": {...}}], "C": [...]}}
base 相对计划文件。script 是 tools/lua/ 里的 perform、expression、notes 或 bake，args 不写 apply 和 expected。
名字 A 留给基线。一个候选只放一项要比较的改动，才能知道差别从哪里来。

新目录里写出：
  B.svp、C.svp      各候选的完整工程，基线不改
  试听/等响人声/     A、B、C，都压到最轻那条的响度，用来比唱法和音色
  试听/合听/         A、B、C，保持工程里的实际音量
  report.json       每个候选的 timbre（声线参数前后值）、style（响度与手绘音高）、elsewhere（目标以外的改动）
  calls.jsonl       调用日志
结束后宿主回到基线。整轨和总混的原始导出只用来剪试听，用完即删。
timbre 不为空时音色可能像换了人，先确认这是要的。数值只说明改了什么，好不好听由人决定。
"""

import argparse
import json
import math
from pathlib import Path
from shutil import rmtree

from tools.blind_pack import match_levels, read_segment, samples, write_wav
from tools.json_records import read
from tools.phrase_audio import FLOAT
from tools.project_diff import Project, diff
from tools.session import MIX, Session, error_text
from tools.voice_levels import summary, track_parts

SCRIPTS = ("perform", "expression", "notes", "bake")
LUA = Path(__file__).resolve().parent / "lua"
BASE = "A"
# 改一个字时，宿主常把前后一两秒一起重新合成。
MARGIN = 2.0
# 曲线改动算到两侧最近的未改动点，会略宽于窗口。
EDGE = 0.25
# 不算声线的量：响度单独列，其余都会改变音色。
STYLE = {"loudness"}


def load_plan(path: Path) -> dict:
    plan = read(path)
    if not isinstance(plan, dict) or plan.keys() != {"base", "track", "range", "candidates"}:
        raise ValueError("计划需要且只能有 base、track、range、candidates")
    span, candidates = plan["range"], plan["candidates"]
    if (not isinstance(span, list) or len(span) != 2 or any(type(t) not in (int, float) for t in span)
            or not 0 <= span[0] < span[1] < math.inf):
        raise ValueError("range 需要 [起秒, 止秒]")
    if not isinstance(candidates, dict) or not candidates:
        raise ValueError("candidates 至少要有一个候选")
    if len({name.casefold() for name in candidates} | {BASE.casefold()}) != len(candidates) + 1:
        raise ValueError(f"候选名不能重复，也不能用 {BASE}")
    for name, edits in candidates.items():
        if not name.isalnum():
            raise ValueError(f"候选名 {name!r} 只能用文字和数字")
        if not isinstance(edits, list) or not edits:
            raise ValueError(f"{name} 没有改动")
        for edit in edits:
            if not isinstance(edit, dict) or edit.keys() != {"script", "args"} or not isinstance(edit["args"], dict):
                raise ValueError(f"{name} 的每项改动需要 script 和 args")
            if edit["script"] not in SCRIPTS:
                raise ValueError(f"{name}：script 只能是 {'、'.join(SCRIPTS)}")
            if {"apply", "expected"} & edit["args"].keys():
                raise ValueError(f"{name}：apply 和 expected 由本工具填写")
    base = (path.resolve().parent / plan["base"]).resolve(strict=True)
    project = Project(base)
    if plan["track"] not in project.audible():
        raise ValueError(f"{plan['track']} 不在出声的轨道里：{'、'.join(project.audible())}")
    if not list(track_parts(project, project.tracks[plan["track"]], tuple(span))):
        raise ValueError(f"{plan['track']} 在 {span} 秒没有音符")
    return {**plan, "base": base}


def voices(project: Project, track: str, span: tuple[float, float]) -> dict[str, object]:
    """这一句实际用到的声库（名字、版本、语言）与声线模式继承、合唱声部。"""
    main = project.tracks[track]["mainRef"]
    found: dict[str, set] = {"singer": set(), "choirStems": set()}
    for ref, group in project.references(project.tracks[track]).values():
        if not list(track_parts(_only(project, ref, group), {"mainRef": main}, span)):
            continue
        database = ref.get("database") or {}
        database = database if database.get("name") else main.get("database") or {}
        found["singer"].add(" ".join(str(database.get(k, "")) for k in ("name", "version")))
        found["choirStems"].add((ref.get("voice") or {}).get("choirNumStems", 1))
    return {k: sorted(v) for k, v in found.items()}


class _only:
    """只含一个引用的工程视图，借用 track_parts 判断它在窗内有没有音符。"""

    def __init__(self, project: Project, ref: dict, group: dict):
        self.clock, self.seconds, self._pair = project.clock, project.seconds, (ref, group)

    def references(self, _track):
        return {("only", 1): self._pair}


def changes(old: Project, new: Project, track: str, span: tuple[float, float]) -> dict[str, object]:
    """这一句里变了的声线与唱法，以及目标以外的工程改动。levels 为 [平均, 低, 高, 占比]。"""
    timbre, style = {}, {}
    for key, before in voices(old, track, span).items():
        if before != (after := voices(new, track, span)[key]):
            timbre[key] = {"before": before, "after": after}
    before, after = (summary(list(track_parts(p, p.tracks[track], span))) for p in (old, new))
    for key in sorted(before["levels"].keys() | after["levels"].keys()):
        pair = {"before": before["levels"].get(key), "after": after["levels"].get(key)}
        if pair["before"] != pair["after"]:
            (style if key in STYLE else timbre)[key] = pair
    if before.get("pitch") != after.get("pitch"):
        style["pitch"] = {"before": before.get("pitch"), "after": after.get("pitch")}
    found = diff(old, new)
    elsewhere = {k: found[k] for k in ("project", "tracksAdded", "tracksRemoved") if found[k]}
    edits = []
    for edit in found["edits"]:
        fields = {name: outside for name, spans in edit["fields"].items()
                  if (outside := [s for s in spans if edit["track"] != track or s[0] < span[0] - EDGE or s[1] > span[1] + EDGE])}
        if fields:
            edits.append({**edit, "fields": fields})
    if edits:
        elsewhere["edits"] = edits
    return {"timbre": timbre, "style": style, "elsewhere": elsewhere}


def sound(result: dict, track: str, span: tuple[float, float]) -> dict[str, object]:
    """宿主合成结果的变化。outside 是目标轨窗口附近以外的变化段。"""
    inside, outside = [], []
    for group in result["groups"]:
        for segment in group.get("segments", []):
            near = (group["trackName"] == track and segment["start"] < span[1] + MARGIN
                    and segment["end"] > span[0] - MARGIN)
            row = {"track": group["trackName"], "start": segment["start"], "end": segment["end"],
                   "levelDb": segment["levelDb"], "spectrumDb": segment["spectrumDeltaDb"]["max"]}
            (inside if near else outside).append(row)
    return {"changed": bool(inside), "inside": inside, "outside": outside, "notReady": result["notReady"]}


def listening(files: dict[str, dict[str, Path]], out: Path, span: tuple[float, float]) -> dict[str, object]:
    """把各版导出剪成同长的试听文件。等响只衰减，合听不动音量。"""
    notes = {}
    for kind, folder in (("vocal", "等响人声"), ("mix", "合听")):
        layouts, clips = {}, {}
        for name, paths in files.items():
            # 导出从 span 起点开始，所以文件第 0 秒就是窗口起点。
            layouts[name], clips[name] = read_segment(paths[kind], span[0], *span)
        layout = layouts[BASE]
        if any(other != layout for other in layouts.values()):
            raise RuntimeError(f"{folder} 各版的格式不同：{layouts}")
        full = 1 if layout[0] == FLOAT else 2 ** (layout[3] - 1) - 1
        peaks = {name: max(map(abs, samples(data, layout)), default=0) for name, data in clips.items()}
        if silent := [name for name, peak in peaks.items() if not peak]:
            raise RuntimeError(f"{folder} 里 {'、'.join(silent)} 是静音")
        if over := [name for name, peak in peaks.items() if peak > full]:
            notes.setdefault("overFullScale", {})[folder] = over
        if kind == "vocal":
            notes["matchedGainDb"] = {k: round(v, 2) for k, v in match_levels(clips, layout).items()}
        target = out / "试听" / folder
        target.mkdir(parents=True)
        for name, data in clips.items():
            write_wav(target / f"{name}.wav", layout, data)
    return notes


def run(pid_file: Path, plan_file: Path, out: Path) -> dict[str, object]:
    plan = load_plan(plan_file)
    base, track, span = plan["base"], plan["track"], tuple(plan["range"])
    out.mkdir()
    out = out.resolve()
    raw = out / "导出"
    raw.mkdir()
    session = Session(pid_file, out / "calls.jsonl")
    files: dict[str, dict[str, Path]] = {}

    def export(name: str):
        # 多导一点，免得窗口末尾因取整差一帧。
        found = session.render(raw, name, tracks=[track], mixdown=True, range_seconds=(span[0], span[1] + 0.1),
                               bit_depth=32, channels=2)
        files[name] = {"vocal": found[track], "mix": found[MIX]}

    session.open_project(base)
    for edits in plan["candidates"].values():
        # 只读预览。写错组名或窗口时在导出之前就报出来；后面几项依赖前面的结果，写入时再预览。
        session.lua(LUA / f"{edits[0]['script']}.lua", edits[0]["args"])
    before = Project(base)
    report: dict[str, object] = {"base": str(base), "track": track, "range": list(span), "candidates": {}}
    try:
        session.wait_synthesis()
        export(BASE)
        for index, (name, edits) in enumerate(plan["candidates"].items()):
            if index:
                session.open_project(base)
            session._call("sv_synth_changes", action="mark")
            project = out / f"{name}.svp"
            session.save_as(project)
            for edit in edits:
                session.edit(LUA / f"{edit['script']}.lua", edit["args"])
                session.save(project)
            heard = sound(session._call("sv_synth_changes", action="compare"), track, span)
            export(name)
            report["candidates"][name] = {"project": str(project), **changes(before, Project(project), track, span),
                                          "sound": heard}
    finally:
        # 只可能停在本次另存的候选上，丢弃它的半成品改动不影响基线。
        current = session.check_host()["project"]["fileName"]
        if current and Path(current).parent == out:
            session.open_project(base, discard_changes=True)
    report["listening"] = listening(files, out, span)
    rmtree(raw)
    with (out / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=1)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pid_file", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("out", type=Path, help="尚不存在的目录，父目录须已存在")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.pid_file, args.plan, args.out), ensure_ascii=False, indent=1))
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        parser.exit(1, f"试唱未完成：{error_text(exc)}\n")


if __name__ == "__main__":
    main()
