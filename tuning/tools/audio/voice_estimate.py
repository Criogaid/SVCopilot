"""估算一组设置会让声音变多少：读 tools.audio.voice_response 的结果，插值后逐项相加。不启动宿主，不读音频。

在 tuning/ 里用 .venv 运行：
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_estimate output/calibration/AVER/response.json loudness=2 tension=0.15 Soft=30 --midi 66 72
设置写成 参数=值、模式=百分比 或 模式.轴=百分比。同一参数的组级值与曲线值先自行相加。
只估算测过的档位和音区之内，不外推。字段说明见 docs/audio-analysis.md。
"""

import argparse
from pathlib import Path

from tools.audio.report import write
from tools.audio.response_math import key, predict
from tools.json_records import read

AXES = ("pitch", "timbre", "pronunciation")


def load_table(report: dict) -> dict[tuple, dict]:
    """voice_response 只写出可分辨的指标，没写出的按没有变化处理。"""
    return {key(row): {**row, "points": [{k: v if k == "value" else {m: {"range": v.get(m, [0.0])} for m in report["resolution"]}
                                          for k, v in point.items()} for point in row["points"]]}
            for row in report["responses"]}


def find(table: dict[tuple, dict], text: str) -> tuple[dict, dict]:
    """把 loudness=2、Soft=30、Soft.timbre=30 对到实测的那一行。"""
    name, equals, value = text.partition("=")
    if not equals:
        raise ValueError(f"设置要写成 名字=值：{text}")
    mode, dot, axis = name.partition(".")
    if dot and axis not in AXES:
        raise ValueError(f"{name}：轴只能是 {'、'.join(AXES)}")
    for control, which, scope in ((name, None, "group"), (name, None, "curve"), ("vocalMode", mode, "group")):
        setting = {"control": control, "mode": which, "axis": axis or None, "scope": scope, "value": float(value)}
        if row := table.get(key(setting)):
            break
    else:
        known = sorted({k[1] or k[0] for k in table})
        raise ValueError(f"没有测过 {name}，可选：{'、'.join(known)}")
    values = [1.0 if control == "voicing" else 0.0, *(p["value"] for p in row["points"])]
    if not min(values) <= setting["value"] <= max(values):
        raise ValueError(f"{name} 只测过 {min(values):g} 到 {max(values):g}")
    return setting, row


def estimate(report: dict, settings: list[str], pitches: list[float]) -> dict[str, object]:
    table, registers = load_table(report), report["registers"]
    parts = {text: find(table, text) for text in settings}
    if len({key(setting) for setting, _ in parts.values()}) < len(settings):
        raise ValueError("同一参数只能写一次，组级值与曲线值先相加")
    if outside := [p for p in pitches if not min(registers) <= p <= max(registers)]:
        raise ValueError(f"MIDI {', '.join(f'{p:g}' for p in outside)} 不在测过的音区 {min(registers)} 到 {max(registers)} 内")
    rows = []
    for pitch in pitches:
        each = {text: {m: predict(table, setting, pitch, m) for m in report["resolution"]} for text, (setting, _) in parts.items()}
        total = {m: sum(values[m] for values in each.values()) for m in report["resolution"]}
        shown = [m for m, least in report["resolution"].items() if abs(total[m]) >= least]
        rows.append({"midi": pitch, "change": {m: round(total[m], 2) for m in shown},
                     "parts": {text: {m: round(v, 2) for m, v in values.items() if abs(v) >= report["resolution"][m]}
                               for text, values in each.items()}})
    checks: dict[str, list[int]] = {}
    for _, row in parts.values():
        for metric, (passed, _, count) in row.get("holdout", {}).items():
            before = checks.setdefault(metric, [0, 0])
            before[0] += passed
            before[1] += count
    return {**{k: report[k] for k in ("singer", "language", "host")}, "estimates": rows, "holdout": checks}


def main() -> None:
    parser = argparse.ArgumentParser(usage="%(prog)s [-h] [-o OUTPUT] report settings [settings ...] --midi MIDI [MIDI ...]",
                                     description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("report", type=Path, help="tools.audio.voice_response 写出的 JSON")
    parser.add_argument("settings", nargs="+", help="例如 loudness=2 gender=-0.15 Soft=30 Powerful.timbre=40")
    parser.add_argument("--midi", type=float, nargs="+", required=True, help="要估算的音高")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    try:
        report = read(args.report)
        if report.get("schema") != "sv2-voice-response/v1":
            raise ValueError("不是 tools.audio.voice_response 写出的结果")
        write(estimate(report, args.settings, args.midi), args.output)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
