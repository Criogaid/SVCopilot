"""Conservative read-only use of a pinned single-factor calibration response."""

from math import isclose
from pathlib import Path

from tools.f0_gestures import calculated
from tools.json_records import read, require
from tools.project_clock import finite

METHOD = "sv2-f0/v1"
UNITS = {"startCents": "cents", "endCents": "cents", "settleMs": "ms", "peakToPeakCents": "cents"}
CONDITIONS = set("host language modes preset inherited pitchAuto voiceGeneration musicalType "
                 "expressionPad unison tuning retake vowel context background".split())


def numbers(*values):
    require(all(finite(x) for x in values), "响应缺少有限读数")


def protected(evidence, limits):
    for key, limit in (("pitchDeltaCents", "maxAbsPitchDeltaCents"), ("nextVowelDeltaMs", "maxAbsNextVowelDeltaMs")):
        value, bound = evidence["sideEffects"][key], limits[limit]
        numbers(value, bound)
        require(abs(value) <= bound, f"{key} 超出保护范围")


def report_file(evidence, keys):
    path = Path(__file__).resolve().parents[1] / evidence["report"]
    require(path.suffix.lower() == ".json" and path.is_file(), "验证报告已缺失或不是 JSON")
    data = read(path)
    require(isinstance(data, dict) and all(finite(data.get(k)) and data[k] == evidence[k] for k in keys),
            "验证报告缺少原始读数或与响应摘要不符")
    require({"window", "readback", "sideEffects"} <= data.keys(), "验证报告缺窗口、控制回读或保护读数")
    for key in (data.keys() & evidence.keys()) - {"report"}:
        require(data[key] == evidence[key], f"验证报告与摘要的 {key} 不符")
    return path


def validate(row, resolution):
    trial, hold = row["trial"], row["holdout"]
    require(row["status"] == "validated" and row.get("form") != "sweep", "缺单因素独立验证")
    require(0 < trial["validFrames"] <= trial["totalFrames"], "缺有效帧")
    a, repeat, b = trial["A"], trial["A2"], trial["B"]
    x, y = row["control"]["readback"]
    numbers(a, repeat, b, x, y, resolution, trial["noise"], trial["slope"], trial["delta"])
    require(x != y and resolution > 0 and trial["noise"] >= 0, "无有效回读档位或分辨率")
    base = (a + repeat)/2
    noise = max(abs(a-repeat), resolution, trial["noise"])
    delta = b-base
    require((b-a)*(b-repeat) > 0 and abs(delta) > noise, "响应未超过同版波动")
    slope = delta/(y-x)
    require(isclose(delta, trial["delta"], abs_tol=1e-6) and isclose(slope, trial["slope"], abs_tol=1e-6),
            "响应方向或斜率与回读不符")
    lo, hi = trial["window"]
    p, q = hold["window"]
    u, v = hold["readback"]
    actual, pred = hold["actualDelta"], hold["predictedDelta"]
    numbers(lo, hi, p, q, u, v, actual, pred, hold["noise"], hold["tolerance"])
    require(lo < hi and p < q and (hi <= p or q <= lo), "缺独立留出窗")
    require(0 <= (u-x)/(y-x) <= 1 and 0 <= (v-x)/(y-x) <= 1 and
            isclose(pred, slope*(v-u), abs_tol=1e-6) and actual*pred > 0 and hold["noise"] >= 0 and
            abs(actual) > max(hold["noise"], resolution) and abs(actual-pred) <= hold["tolerance"],
            "留出方向、幅度或噪声不符")
    for evidence in (trial, hold):
        protected(evidence, row["limits"])
    a_report = report_file(dict(trial, readback=row["control"]["readback"]), ("A", "A2", "B"))
    b_report = report_file(hold, ("actualDelta",))
    require(not a_report.samefile(b_report), "不能复用同一报告作独立留出")
    return x, y, base, slope, noise


def mode_axes(params):
    # SV can encode an empty Lua table as []. Missing evidence is different.
    if params == []:
        return {}
    require(isinstance(params, dict), "缺有效声线模式轴")
    active = {}
    for name, values in params.items():
        require(isinstance(values, dict) and values.keys() <= {"pitch", "timbre", "pronunciation"},
                "声线模式轴不明")
        numbers(*values.values())
        if any(values.values()):
            active[name] = {axis: value for axis, value in values.items() if value}
    return active


def source_modes(doc, group, inherited):
    """Read only the active reference. The group's local curves are separate."""
    if inherited:
        tracks = [t for t in doc.get("tracks", []) if t["name"] == group["track"]]
        require(len(tracks) == 1 and "mainVoice" in tracks[0], "缺继承源，重新采集主引用声线")
        voice = tracks[0]["mainVoice"]
    else:
        voice = group.get("voice")
    require(isinstance(voice, dict) or voice == [], "缺继承源的主引用声线" if inherited else "缺组声线回读")
    return mode_axes((voice or {}).get("vocalModeParams", {}))


def check_modes(doc, part, conditions):
    g = part.group
    actual = source_modes(doc, g, conditions["inherited"])
    require(sorted(actual) == sorted(conditions["modes"]), "采集的有效声线模式与响应不符")
    require(actual == mode_axes(conditions.get("modeParams", {})), "缺声线模式轴或轴值不符")
    curves = g.get("curves") or {}
    for mode in actual:
        lane = curves.get("vocalMode_" + mode, {})
        require(lane.get("samples") and len(lane["samples"]) == g.get("count"), "缺局部声线模式采集")
    for name, lane in curves.items():
        if name.startswith("vocalMode_"):
            require(not lane.get("points") and all(finite(v) and v == 0 for v in lane.get("samples", [])),
                    "存在局部声线模式变化或缺测")


def check_baseline(doc, part, field, baseline):
    g = part.group
    numbers(baseline)
    require("points" in g and g.get("controls") == 0, "缺控件或曲线检查")
    if field == "pitchDelta":
        require(finite(part.raw.get("delta0")) and baseline == part.raw["delta0"], "起点与本音回读不符")
        samples = g.get("samples")
        if samples is None:
            return  # flat curve verified by guards and onset readback
    else:
        samples = g.get("curves", {}).get("vibratoEnv", {}).get("samples")
    require(isinstance(samples, list) and len(samples) == g.get("count"), f"缺 {field} 逐帧采集")
    grid = calculated(doc, g)
    require(grid is not None, "缺回读时钟")
    _, start, end = part.vowels[0]
    ids = grid.cut(start, end)
    require(ids and grid.times[ids[0]]-start <= grid.step[ids[0]]+1e-8
            and end-grid.times[ids[-1]] <= grid.step[ids[-1]]+1e-8
            and all(finite(samples[i]) and isclose(samples[i], baseline, abs_tol=1e-6) for i in ids),
            f"{field} 元音窗回读与验证起点不符")


def predict(pin, profile, part, metric, observed, gap, doc):
    rev = pin["revision"]
    bank = pin["bank"]
    path = Path(pin["profile"])
    require(type(rev) is int and rev > 0 and path.name == f"profile-{rev:06d}.json" and
            path.parent.name == pin["bankId"], "需固定声库与修订文件")
    require(profile["schema"] == "sv2-voice-calibration/v2" and profile["example"] is False and
            profile["revision"] == rev and profile["bankId"] == pin["bankId"] and
            profile["bank"] == bank and all(bank[k] for k in ("name", "version", "backendType")),
            "歌手、版本、后端或修订不符")
    matches = [r for r in profile["responses"] if r["id"] == pin["response"]]
    require(len(matches) == 1, "响应已失效或不唯一")
    row = matches[0]
    conditions = pin["conditions"]
    require(set(conditions) - {"modeParams"} == CONDITIONS and isinstance(conditions["modes"], list)
            and all(isinstance(conditions[k], str) and conditions[k].strip()
                    for k in CONDITIONS - {"preset", "modes", "pitchAuto", "inherited"})
            and row["conditions"] == dict(conditions, midiRange=row["conditions"]["midiRange"]),
            "语言、模式、元音或背景条件不符")
    low, high = row["conditions"]["midiRange"]
    numbers(low, high)
    leap = part.note.leap
    approach = "起句" if leap is None else "上行" if leap > 0 else "下行" if leap < 0 else "同音"
    require(low <= part.midi <= high and len(part.vowels) == 1 and conditions["vowel"] == part.vowels[0][0]
            and conditions["context"].startswith(approach + "："), "音区、元音或进入方向不符")
    require(conditions["pitchAuto"] is True and part.raw.get("auto") is True and
            conditions["musicalType"] == part.raw["type"] == "sing" and
            type(conditions["inherited"]) is bool and part.group.get("vocalModeInherited") is conditions["inherited"],
            "自动音高、发声类型或继承未知")
    check_modes(doc, part, conditions)
    ctrl = pin["control"]
    field = "vibratoEnv" if metric == "peakToPeakCents" else "pitchDelta"
    unit = "ratio" if field == "vibratoEnv" else "cents"
    require(ctrl == dict(field=field, unit=unit, scope="local", axis="pitch") and
            row["control"] == dict(ctrl, readback=row["control"]["readback"]), "非局部音高轴或控制不符")
    check_baseline(doc, part, field, pin["baseline"])
    resolution = row["metric"]["resolution"]
    require(row["metric"] == dict(name=metric, method=METHOD, unit=UNITS[metric], resolution=resolution),
            "目标指标、单位或测量方法不符")
    x, y, base, slope, noise = validate(row, resolution)
    # A table with another point on this axis must not silently skip a closer point or a reversal.
    for r in profile["responses"]:
        if r is row or r.get("conditions") != row["conditions"] or r.get("metric") != row["metric"]:
            continue
        c = r.get("control", {})
        if all(c.get(k) == v for k, v in ctrl.items()):
            require(False, "同条件有多组档位，先核相邻档和方向")
    numbers(pin["baseline"])
    require(pin["baseline"] == x and abs(observed-base) <= noise, "当前回读或唱法不在已验证起点")
    require(abs(gap) > noise and 0 < gap/slope/(y-x) <= 1 and
            0 <= (observed+gap-base)/slope/(y-x) <= 1, "差距未超过噪声或超出相邻档位")
    return dict(evidence=pin["profile"] + "#" + row["id"], revision=rev, factor=field, unit=unit,
                change=gap/slope, expectedDelta=gap, noise=noise, limits=row["limits"],
                scope=row["limitsOfUse"], check="单因素 A/B/A2：检查中心和下一元音；超界、反向或未超同版波动就撤回")
