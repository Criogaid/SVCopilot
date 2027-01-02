"""只读 .svp，按轨或组列出保存的声音设置与手绘音高。只统计引用内未静音的谱面音符（含 br），不证明实际发声。

  python -X utf8 -m tools.voice_levels 我们的.svp 参考.svp --track 主唱
  python -X utf8 -m tools.voice_levels 我们的.svp --track 主唱 --groups

每行一条 JSON。singer 是组内指定或继承的歌手名，留空表示未指定或整轨有多位（另列 singers）。
与主引用不一致或混用时，整轨另列 trackSinger。名字不区分声库版本，绑定前还须核对同版保存引用和 sv_list_singers。
levels 的每一项是 [平均, 低, 高, 占比]，按可见时长加权，低和高是第 10 和第 90 百分位，
占比是离开默认值的时长比例，用来区分整段都抬高和只在几处用。
pitch 只看手绘的音高偏差和音高控件，不含宿主自动唱出的音高：drawn 是画过的音占多少，cents 是这些音
偏离幅度的第 25、50、75 百分位，under50 是其中不到 50 音分的比例。
pitch.controls 是每次引用的整组已存控件个数，含可见音外的控件。未测到手绘深度时另列非零的 storedControls。
"""

import argparse
import json
from bisect import bisect_left, bisect_right
from collections.abc import Iterator
from dataclasses import dataclass
from math import fsum, isclose
from pathlib import Path

from tools.project_diff import Project, singer, visible_notes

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
    voice = ref.get("voice") or {}
    source = (main.get("voice") or {}) if voice.get("vocalModeInherited") else voice
    modes = source.get("vocalModeParams") or {}
    return {name: voice.get(key, 0.0) for key, name in BASES.items()} | {
        f"vocalMode_{name}": axes.get("timbre", 0.0) for name, axes in modes.items()}


def samples(ref: dict, group: dict, main: dict, positions: list[tuple[int, float]]) -> Samples:
    """positions 为组内采样位置和该音可见时长（秒）。保留窗外曲线点对窗内插值的影响。"""
    base = bases(ref, main)
    curves = {k: c.get("points", []) for k, c in group.get("parameters", {}).items() if k not in SKIPPED}
    curves |= {f"vocalMode_{k}": c.get("points", []) for k, c in (group.get("vocalModes") or {}).items()}
    return {name: [(base.get(name, 0.0) + value(curves.get(name, []), at, DEFAULTS.get(name, 0.0)), duration)
                   for at, duration in positions]
            for name in base.keys() | curves.keys()}


def depths(group: dict) -> list[float]:
    """每个音的手绘音高离开原位多少音分，上下两边相加。偏差曲线相对自动音高，音高控件相对谱面音高。"""
    curve = group.get("parameters", {}).get("pitchDelta", {}).get("points", [])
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
    target = share * fsum(w for _, w in pairs)
    seen = 0.0
    for x, weight in sorted(pairs):
        seen += weight
        # 工程秒相减和累加都有舍入误差，恰好到达分位时仍取当前值。
        if seen >= target or isclose(seen, target, rel_tol=1e-12):
            return x
    return max(pairs)[0]


def levels(found: Samples) -> dict[str, list[float]]:
    """{参数: [平均, 低, 高, 离开默认值的时长比例]}，全程停在默认值的不列。"""
    result = {}
    for name in sorted(found):
        pairs = found[name]
        total = fsum(w for _, w in pairs)
        moved = fsum(w for x, w in pairs if abs(x - DEFAULTS.get(name, 0.0)) >= 0.005) / total
        if moved:
            mean = fsum(x * w for x, w in pairs) / total
            # 加 0.0 把 -0.0 变成 0.0。
            result[name] = [round(x, 2) + 0.0 for x in (mean, quantile(pairs, 0.1), quantile(pairs, 0.9), moved)]
    return result


@dataclass
class Part:
    group: str
    seconds: tuple[float, float]
    singer: str
    found: Samples
    away: list[float]
    controls: int


def track_parts(project: Project, track: dict, span: tuple[float, float] | None = None) -> Iterator[Part]:
    """span 为工程秒，只取与它重叠的音符。"""
    main = track["mainRef"]
    for ref, group in project.references(track).values():
        windows = [w for w in visible_notes(ref, group)
                   if span is None or project.seconds(w[1]) < span[1] and project.seconds(w[2]) > span[0]]
        if not windows:
            continue
        notes, positions = [], []
        offset = ref["blickOffset"]
        for note, first, last in windows:
            notes.append({**note, "onset": first - offset, "duration": last - first})
            start, end = project.seconds(first), project.seconds(last)
            # 在工程秒中等分，再回到组内取曲线值。极短的裁剪窗也不能舍入到右端之外。
            for place in PLACES:
                at = project.clock.blick(start + (end - start) * place)
                positions.append((max(first, min(at, last - 1)) - offset, end - start))
        bounds = (project.seconds(min(first for _, first, _ in windows)),
                  project.seconds(max(last for _, _, last in windows)))
        yield Part(group["name"], bounds, singer(ref, main), samples(ref, group, main, positions),
                   depths({**group, "notes": notes}), len(group.get("pitchControls") or []))


def summary(parts: list[Part]) -> dict[str, object]:
    whole: Samples = {}
    for key in {k for p in parts for k in p.found}:
        # 某组没有的声线模式就是 0，仍需计入这一组的时长。
        whole[key] = [pair for p in parts for pair in
                      p.found.get(key) or [(DEFAULTS.get(key, 0.0), w) for _, w in next(iter(p.found.values()))]]
    singers = list(dict.fromkeys(p.singer for p in parts))
    away = [x for p in parts for x in p.away]
    controls = sum(p.controls for p in parts)
    row: dict[str, object] = {"singer": singers[0] if len(singers) == 1 else "",
                              "notes": len(away), "levels": levels(whole)}
    if len(singers) > 1:
        row["singers"] = singers
    if pitch := drawing(away, controls):
        row["pitch"] = pitch
    elif controls:
        row["storedControls"] = controls
    return row


def report(project: Project, track: str | None, by_group: bool) -> Iterator[dict[str, object]]:
    if track is not None and track not in project.tracks:
        raise ValueError(f"{project.path.name} 没有轨道 {track}，现有：{'、'.join(project.tracks)}")
    for name in [track] if track is not None else project.audible():
        main = project.tracks[name]["mainRef"]
        parts = sorted(track_parts(project, project.tracks[name]), key=lambda p: p.seconds)
        if not parts:
            continue
        head: dict[str, object] = {"file": project.path.name, "track": name}
        if by_group:
            for part in parts:
                yield {**head, "group": part.group, "seconds": [round(t, 6) for t in part.seconds], **summary([part])}
            continue
        row = {**head, **summary(parts)}
        if "singers" in row or row["singer"] != singer(main):
            row["trackSinger"] = singer(main)
        if own := {BASES[k]: round(v, 2) for k, v in (main.get("voice") or {}).items() if k in BASES and v}:
            row["trackVoice"] = own
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("projects", type=Path, nargs="+", metavar="SVP")
    parser.add_argument("--track", help="指定一条轨（含静音轨），省略则按轨道独奏和静音筛选")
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
