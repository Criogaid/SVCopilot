"""让一位歌手用不同设置唱同一句，导出干声和实测音素，供 tools.audio.voice_response 测量声库对参数的反应。

  python -X utf8 -m tools.host start output/calibration/host.pid
  python -X utf8 -m tools.voice_sweep output/calibration/host.pid output/calibration/AVER "AVER AI 2"

宿主里须是新建的空白工程。工程里有三条轨：sweep 逐项扫描；holdout 换一句词、换音高、取中间值，用来检查预测；
combined 唱与 sweep 相同的句子，把几项设置叠在一起，用来检查各项的变化能不能相加。
新目录里写出 plan.json（每组的设置与回读值）、sweep.svp、各轨干声和采集结果。
"""

import argparse
import json
from collections.abc import Iterable, Sequence
from itertools import combinations
from pathlib import Path

from tools.json_records import read
from tools.session import Session, error_text

SCRIPT = Path(__file__).resolve().parent / "lua/voice_sweep.lua"
BPM, LEAD, REST = 120, 2, 1
AXES = ("pitch", "timbre", "pronunciation")
# 组级字段。mouthOpening 和 voicing 没有组级字段，只能写曲线。
VOICE = {"loudness": "paramLoudness", "tension": "paramTension", "breathiness": "paramBreathiness",
         "gender": "paramGender", "toneShift": "paramToneShift"}
SWEEP = {"loudness": (-6, -3, 3, 6), "tension": (-0.6, -0.3, 0.3, 0.6, 0.9), "breathiness": (-0.6, -0.3, 0.3, 0.6, 0.9),
         "gender": (-0.6, -0.3, 0.3, 0.6), "toneShift": (-300, -150, 150, 300), "mouthOpening": (-0.6, -0.3, 0.3, 0.6),
         "voicing": (0.6, 0.8, 0.9)}
HOLDOUT = {"loudness": (-4.5, 4.5), "tension": (-0.45, 0.45, 0.75), "breathiness": (-0.45, 0.45, 0.75),
           "gender": (-0.45, 0.45), "toneShift": (-225, 225), "mouthOpening": (-0.45, 0.45), "voicing": (0.7, 0.85)}
# 叠加时各项取的值，都是 sweep 里测过的一档，方向取实际调音中常见的。声线模式取 MODE。
STACK = {"loudness": 3, "tension": 0.3, "breathiness": 0.3, "gender": -0.3, "toneShift": -150}
MODE = 50
SWEEP_WORDS = ("か", "み", "す", "て", "の")
HOLDOUT_WORDS = ("そ", "ら", "に", "ゆ", "め", "を")
HOLDOUT_SHAPE = (0, 2, 4, 2, 0, -1)


def setting(control: str, value: float, scope: str, mode: str | None = None, axis: str | None = None) -> dict[str, object]:
    row: dict[str, object] = {"control": control, "scope": scope, "mode": mode, "axis": axis, "value": value,
                              "voice": {}, "modes": {}, "curves": {}}
    if control == "vocalMode" and scope == "group":
        row["modes"] = {mode: {a: value if axis in (None, a) else 0 for a in AXES}}
    elif control == "vocalMode":
        row["curves"] = {f"vocalMode_{mode}": value}
    elif scope == "group":
        row["voice"] = {VOICE[control]: value}
    else:
        row["curves"] = {control: value}
    row["id"] = " ".join(str(x) for x in (control, mode, axis, scope, value) if x is not None)
    return row


def settings(modes: Iterable[str], holdout: bool) -> list[dict[str, object]]:
    rows = []
    for control, values in (HOLDOUT if holdout else SWEEP).items():
        rows += [setting(control, v, "group" if control in VOICE else "curve") for v in values]
        if control in VOICE and not holdout:  # 曲线与组级字段是否等效
            rows.append(setting(control, values[-1], "curve"))
    for mode in modes:
        if holdout:
            rows += [setting("vocalMode", 75, "group", mode)]
        else:
            rows += [setting("vocalMode", v, "group", mode) for v in (50, 100)]
            rows += [setting("vocalMode", 100, "group", mode, axis) for axis in AXES]
            rows.append(setting("vocalMode", 100, "curve", mode))
    return spread(rows)


def stack(parts: Sequence[dict[str, object]], same: str | None = None) -> dict[str, object]:
    """几项设置叠在一起。same 是理应等效的单项设置：同一参数的组级值与曲线值相加。"""
    row: dict[str, object] = {"control": "combined", "scope": None, "mode": None, "axis": None, "value": None,
                              "voice": {}, "modes": {}, "curves": {}, "parts": [p["id"] for p in parts], "same": same}
    for part in parts:
        for name in ("voice", "modes", "curves"):
            row[name] |= part[name]
    row["id"] = " + ".join(row["parts"])
    return row


def stacks(modes: Iterable[str]) -> list[dict[str, object]]:
    """两两叠加、全部叠加，以及同一参数的组级值与曲线值叠加。"""
    controls = [setting(c, v, "group") for c, v in STACK.items()]
    voices = [setting("vocalMode", MODE, "group", m) for m in modes]
    rows = [stack(pair) for pair in combinations(controls + voices, 2)]
    rows += [stack(controls)] + [stack([*controls, v]) for v in voices]
    rows += [stack([setting(c, v, "group"), setting(c, v, "curve")], setting(c, 2 * v, "group")["id"]) for c, v in STACK.items()]
    rows += [stack([v, setting("vocalMode", MODE, "curve", v["mode"])], setting("vocalMode", 2 * MODE, "group", v["mode"])["id"])
             for v in voices]
    return spread(rows)


def spread(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """原样的基准组均匀穿插在各处，用来估计重复波动。"""
    base = {"control": None, "scope": None, "mode": None, "axis": None, "value": None, "voice": {}, "modes": {}, "curves": {}}
    step = max(1, len(rows) // 4)
    result: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if i % step == 0:
            result.append({**base, "id": f"base {i // step + 1}"})
        result.append(row)
    return result


def phrase(words: Iterable[str], registers: Iterable[int], shape: Iterable[int]) -> list[dict[str, object]]:
    """每个音区唱一遍，末字两拍，音区之间休止一拍。"""
    words, shape = tuple(words), tuple(shape)
    notes, at = [], 0
    for register in registers:
        for i, (word, step) in enumerate(zip(words, shape, strict=True)):
            duration = 2 if i == len(words) - 1 else 1
            notes.append({"lyrics": word, "pitch": register + step, "onset": at, "duration": duration, "register": register})
            at += duration
        at += REST
    return notes


def make_plan(singer: dict[str, object], language: str, registers: tuple[int, ...]) -> dict[str, object]:
    middle = [round((a + b) / 2) for a, b in zip(registers, registers[1:])] or list(registers)
    tracks = []
    flat, modes = (0,) * len(SWEEP_WORDS), singer["vocalModes"]
    for name, words, places, shape, rows in (("sweep", SWEEP_WORDS, registers, flat, settings(modes, False)),
                                             ("holdout", HOLDOUT_WORDS, middle, HOLDOUT_SHAPE, settings(modes, True)),
                                             ("combined", SWEEP_WORDS, registers, flat, stacks(modes))):
        notes = phrase(words, places, shape)
        length = notes[-1]["onset"] + notes[-1]["duration"] + REST
        tracks.append({"name": name, "length": length, "phrase": notes, "settings": rows})
    return {"schema": "sv2-voice-sweep/v1", "singer": {k: singer[k] for k in ("name", "version", "backendType")},
            "language": language, "bpm": BPM, "lead": LEAD, "registers": list(registers), "tracks": tracks}


def run(pid_file: Path, folder: Path, name: str, language: str, registers: tuple[int, ...]) -> dict[str, object]:
    folder = folder.resolve()
    folder.mkdir(parents=True)
    session = Session(pid_file, folder / "calls.jsonl")
    info = session.check_host()
    if info["project"] != {"fileName": "", "modified": False}:
        raise RuntimeError("宿主里须是新建的空白工程，请先用 tools.host 重新启动专用宿主")
    installed = {s["name"]: s for s in session.singers()}
    if name not in installed:
        raise ValueError(f"没有安装 {name!r}，可选：{', '.join(installed)}")
    plan = make_plan(installed[name], language, registers)
    names = [t["name"] for t in plan["tracks"]]
    session.lua(SCRIPT, {"names": names})
    for index in range(1, len(names) + 1):
        session.set_singer(index, name, language)
    plan["host"] = info["productVersion"]
    for track, rows in zip(plan["tracks"], session.lua(SCRIPT, plan), strict=True):
        for row, back in zip(track["settings"], rows, strict=True):
            row["readback"] = back
    session.save_as(folder / "sweep.svp")
    session.wait_synthesis(300)  # 约 27 分钟的歌声，机器忙时超过默认的等待时间
    groups = read(session.capture(names, folder / "take", params=(), step_seconds=0.05)[0])["groups"]
    inherited = {(g["track"], g["name"]): g["vocalModeInherited"] for g in groups}
    if any(row["modes"] and inherited[track["name"], row["id"]] for track in plan["tracks"] for row in track["settings"]):
        raise RuntimeError("有分组仍在继承轨道的声线模式，组级模式没有生效")
    files = session.render(folder, "take", tracks=names, mixdown=False, bit_depth=32, channels=1, sample_rate=48000)
    plan["audio"] = {k: v.name for k, v in files.items()}
    (folder / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"folder": str(folder), "groups": {t["name"]: len(t["settings"]) for t in plan["tracks"]},
            "seconds": {t["name"]: (LEAD + t["length"] * len(t["settings"])) * 60 / BPM for t in plan["tracks"]}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pid_file", type=Path, help="tools.host start 写出的 PIDFILE")
    parser.add_argument("folder", type=Path, help="新目录")
    parser.add_argument("singer", help="sv_list_singers 里的声库名")
    parser.add_argument("--language", default="japanese", help="演唱语种，默认 japanese")
    parser.add_argument("--registers", type=int, nargs="+", default=[57, 66, 75], metavar="MIDI", help="扫描的音高，从低到高")
    args = parser.parse_args()
    if args.registers != sorted(set(args.registers)):
        parser.error("--registers 需要从低到高且不重复")
    try:
        print(json.dumps(run(args.pid_file, args.folder, args.singer, args.language, tuple(args.registers)), ensure_ascii=False))
    except (KeyError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"没有完成：{error_text(exc)}\n")


if __name__ == "__main__":
    main()
