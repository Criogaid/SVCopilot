"""列出 .svp 里每条轨（或每组）的张力、气声、响度、声线模式等实际用了多少，手绘音高画了多少音、多深。只读文件。

  python -X utf8 -m tools.voice_levels 我们的.svp 参考.svp --track 主唱
  python -X utf8 -m tools.voice_levels 我们的.svp --track 主唱 --groups

每行一条 JSON。levels 的每一项是 [平均, 低, 高, 占比]，按音符时长统计：低和高是第 10 和第 90 百分位，
占比是离开默认值的时长比例，用来区分整段都抬高和只在几处用。
pitch 只看手绘的音高偏差和音高控件，不含宿主自动唱出的音高：drawn 是画过的音占多少，cents 是这些音
偏离幅度的第 25、50、75 百分位，under50 是其中不到 50 音分的比例，controls 是音高控件个数。
"""

import argparse
import json
from bisect import bisect_left, bisect_right
from collections.abc import Iterator
from pathlib import Path

from tools.project_diff import Project

# 每个音取这几个位置的曲线值。
PLACES = (0.1, 0.3, 0.5, 0.7, 0.9)
# 音高类曲线不属于声音状态。
SKIPPED = {"pitchDelta", "vibratoEnv"}
DEFAULTS = {"voicing": 1.0}
# 音高每个音取这几个位置。偏离不到 DRAWN 音分的当作没画。
PITCH_PLACES = (0.02, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.98)
DRAWN = 5.0
BASES = {"paramLoudness": "loudness", "paramTension": "tension", "paramBreathiness": "breathiness",
         "paramGender": "gender", "paramToneShift": "toneShift"}
Samples = dict[str, list[tuple[float, float]]]


def value(points: list[float], at: float, default: float) -> float:
    """曲线在 at 处的值。各种插值都按直线算，两端以外保持端点值。"""
    xs, ys = points[::2], points[1::2]
    if not xs:
        return default
    i = bisect_right(xs, at)
    if i in (0, len(xs)):
        return ys[0 if i == 0 else -1]
    return ys[i - 1] + (ys[i] - ys[i - 1]) * (at - xs[i - 1]) / (xs[i] - xs[i - 1])


def bases(ref: dict, main: dict) -> dict[str, float]:
    """组级设置。声线模式取音色轴，继承时用轨道的表。"""
    voice = ref["voice"]
    modes = (main["voice"] if voice.get("vocalModeInherited") else voice).get("vocalModeParams") or {}
    return {name: voice.get(key, 0.0) for key, name in BASES.items()} | {
        f"vocalMode_{name}": axes.get("timbre", 0.0) for name, axes in modes.items()}


def samples(ref: dict, group: dict, main: dict) -> Samples:
    """{参数: [(组级值加曲线值, 权重)]}，权重是音符时长。"""
    base = bases(ref, main)
    curves = {k: c.get("points", []) for k, c in group["parameters"].items() if k not in SKIPPED}
    curves |= {f"vocalMode_{k}": c.get("points", []) for k, c in (group.get("vocalModes") or {}).items()}
    return {name: [(base.get(name, 0.0) + value(curves.get(name, []), n["onset"] + n["duration"] * place,
                                              DEFAULTS.get(name, 0.0)), n["duration"])
                   for n in group["notes"] for place in PLACES]
            for name in base.keys() | curves.keys()}


def depths(group: dict) -> list[float]:
    """每个音的手绘音高离开原位多少音分，上下两边相加。偏差曲线相对自动音高，音高控件相对谱面音高。"""
    curve = group["parameters"].get("pitchDelta", {}).get("points", [])
    anchors = sorted((c["pos"] + x, c["pitch"] + y) for c in group.get("pitchControls") or []
                     for x, y in zip((c.get("points") or [0, 0])[::2], (c.get("points") or [0, 0])[1::2]))
    result = []
    for n in group["notes"]:
        away = [0.0, *(value(curve, n["onset"] + n["duration"] * place, 0.0) for place in PITCH_PLACES)]
        first = bisect_left(anchors, (n["onset"],))
        last = bisect_left(anchors, (n["onset"] + n["duration"],))
        away += [100 * (pitch - n["pitch"]) for _, pitch in anchors[first:last]]
        result.append(max(away) - min(away))
    return result


def drawing(found: list[float], controls: int) -> dict[str, object] | None:
    """手绘音高的用量，没画过就是 None。"""
    drawn = [(x, 1.0) for x in found if x >= DRAWN]
    if not drawn:
        return None
    return {"drawn": round(len(drawn) / len(found), 2), "cents": [round(quantile(drawn, q)) for q in (0.25, 0.5, 0.75)],
            "under50": round(sum(x < 50 for x, _ in drawn) / len(drawn), 2), "controls": controls}


def quantile(pairs: list[tuple[float, float]], share: float) -> float:
    left = share * sum(w for _, w in pairs)
    for x, weight in sorted(pairs):
        left -= weight
        if left <= 0:
            return x
    return max(pairs)[0]


def levels(found: Samples) -> dict[str, list[float]]:
    """{参数: [平均, 低, 高, 离开默认值的时长比例]}，全程停在默认值的不列。"""
    result = {}
    for name in sorted(found):
        pairs = found[name]
        total = sum(w for _, w in pairs)
        moved = sum(w for x, w in pairs if abs(x - DEFAULTS.get(name, 0.0)) >= 0.005) / total
        if moved:
            mean = sum(x * w for x, w in pairs) / total
            # 加 0.0 把 -0.0 变成 0.0。
            result[name] = [round(x, 2) + 0.0 for x in (mean, quantile(pairs, 0.1), quantile(pairs, 0.9), moved)]
    return result


def report(project: Project, track: str | None, by_group: bool) -> Iterator[dict[str, object]]:
    if track is not None and track not in project.tracks:
        raise ValueError(f"{project.path.name} 没有轨道 {track}，现有：{'、'.join(project.tracks)}")
    for name in [track] if track is not None else project.audible():
        main = project.tracks[name]["mainRef"]
        parts = sorted(((project.seconds(g["notes"][0]["onset"] + r["blickOffset"]),
                         project.seconds(max(n["onset"] + n["duration"] for n in g["notes"]) + r["blickOffset"]),
                         g["name"], len(g["notes"]), samples(r, g, main), depths(g),
                         len(g.get("pitchControls") or []))
                        for r, g in project.references(project.tracks[name]).values()
                        if g["notes"] and not r.get("mute") and not r["isInstrumental"]), key=lambda p: p[:2])
        if not parts:
            continue
        head: dict[str, object] = {"file": project.path.name, "track": name}
        if by_group:
            for start, end, group, notes, found, away, controls in parts:
                row = {**head, "group": group, "seconds": [round(start, 2), round(end, 2)], "notes": notes,
                       "levels": levels(found)}
                if pitch := drawing(away, controls):
                    row["pitch"] = pitch
                yield row
            continue
        whole: Samples = {}
        for key in {k for p in parts for k in p[4]}:
            # 某组没有的声线模式就是 0。
            whole[key] = [pair for p in parts for pair in
                          p[4].get(key) or [(DEFAULTS.get(key, 0.0), w) for _, w in next(iter(p[4].values()))]]
        row = {**head, "singer": main["database"].get("name", ""),
               "notes": sum(p[3] for p in parts), "levels": levels(whole)}
        if pitch := drawing([x for p in parts for x in p[5]], sum(p[6] for p in parts)):
            row["pitch"] = pitch
        if own := {BASES[k]: round(v, 2) for k, v in main["voice"].items() if k in BASES and v}:
            row["trackVoice"] = own
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("projects", type=Path, nargs="+", metavar="SVP")
    parser.add_argument("--track", help="只看这条轨，省略则列出所有会出声的轨")
    parser.add_argument("--groups", action="store_true", help="逐组列出，而不是整条轨合计")
    args = parser.parse_args()
    try:
        for path in args.projects:
            project = Project(path)
            if project.data["version"] < 180:
                raise ValueError(f"{path} 是 Synthesizer V Studio 1 工程，参数量程不同")
            for row in report(project, args.track, args.groups):
                print(json.dumps(row, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法读取：{exc}\n")


if __name__ == "__main__":
    main()
