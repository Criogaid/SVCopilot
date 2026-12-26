"""Conservative read-only use of a pinned single-factor calibration response."""

from math import isclose
from pathlib import Path

from tools.pitch import finite, require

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
        report = Path(evidence["report"])
        require(report.is_file() and report.stat().st_size, "验证报告已缺失")
    require(not Path(trial["report"]).samefile(hold["report"]), "不能复用同一报告作独立留出")
    return x, y, base, slope, noise


def predict(pin, profile, part, metric, observed, gap):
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
    require(set(conditions) == CONDITIONS and isinstance(conditions["modes"], list)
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
    ctrl = pin["control"]
    field = "vibratoEnv" if metric == "peakToPeakCents" else "pitchDelta"
    unit = "ratio" if field == "vibratoEnv" else "cents"
    require(ctrl == dict(field=field, unit=unit, scope="local", axis="pitch") and
            row["control"] == dict(ctrl, readback=row["control"]["readback"]), "非局部音高轴或控制不符")
    require("points" in part.group and part.group.get("controls") == 0, "缺控件或曲线检查")
    if field == "pitchDelta":
        require(pin["baseline"] == part.raw.get("delta0"), "起点与本音回读不符")
    else:
        require("vibratoEnv" in part.group.get("curves", {}), "缺 vibratoEnv 采集")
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
