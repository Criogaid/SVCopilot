"""Read one performance record. Report untested decisions and unheard transitions."""

import argparse
import json
import sys
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.phrase_review import fields, read, seconds


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value, "需要非空文本")
    return value


def names(values):
    require(isinstance(values, list), "需要名称列表")
    unique = {text(value) for value in values}
    require(len(unique) == len(values), "名称或编号重复")
    return unique


def window(values):
    require(isinstance(values, list) and len(values) == 2, "需要起止工程秒")
    start, stop = map(seconds, values)
    require(start < stop, "结束时间必须晚于开始时间")
    return start, stop


def sections(plan, scope, modes):
    parts, order, seen = {}, [], set()
    require(isinstance(plan["sections"], list), "需要按演唱顺序列出段落")
    for part in plan["sections"]:
        keys = "id role backing intent entry exit contrast voice".split()
        fields(part, (*keys, "phrases", "modes", "pilot"))
        for key in keys:
            text(part[key])
        require(part["id"] not in seen, "重复段落需要区分遍次")
        seen.add(part["id"])
        phrases = names(part["phrases"])
        require(phrases, "段落内缺少乐句")
        allowed = names(part["modes"])
        require(allowed <= modes, "出现未登记或已冻结的声线模式")
        if allowed:
            require(part["pilot"] in phrases, "请在本段指定试唱声线的代表句")
        else:
            require(part["pilot"] is None, "保留声线时 pilot 应为空")
        order.extend(part["phrases"])
        parts.update(dict.fromkeys(phrases, part))
    require(order == list(scope), "段落必须按时间顺序覆盖范围内每句且只覆盖一次")
    return parts


def decisions(pid, row, part, frozen):
    fields(row, ("intent", "reference", "decisions", "gestures"), ("result",))
    text(row["intent"])
    text(row["reference"])
    keys = ("entry", "stress", "exit", "listen_for")
    choices = fields(row["decisions"], (*keys, "voice", "dur", "strength"))
    for key in keys:
        text(choices[key])
    trials, accepted, pending = set(), [], []
    require(isinstance(row["gestures"], list), f"{pid} 的动作需要数组")
    for gesture in row["gestures"]:
        fields(gesture, ("control", "aim"), ("choice", "evidence"))
        control = text(gesture["control"])
        text(gesture["aim"])
        require(control not in frozen, f"{pid} 不能试改冻结项 {control}")
        if control.startswith("vocalMode_"):
            require(control[10:] in part["modes"], f"{pid} 需要先在本段规划声线")
            trials.add("voice")
        else:
            require(control in ("dur", "strength", "pitch", "timing", "pitchDelta", "vibratoEnv",
                                "loudness", "tension", "breathiness", "voicing", "gender", "toneShift"),
                    f"{pid} 未知控制 {control}")
            trials.add(control)
        if "choice" not in gesture:
            pending.append(control)
        else:
            require(gesture["choice"] in ("A", "B") and not pending, f"{pid} 先处理前一项试听")
            text(gesture.get("evidence"))
            if gesture["choice"] == "B":
                accepted.append(control)
    for key in ("voice", "dur", "strength"):
        item = fields(choices[key], ("action", "why"))
        text(item["why"])
        action = item["action"]
        require(action in ("test", "keep", "blocked"), f"{pid} 需要判断 {key}")
        require((action == "test") == (key in trials), f"{pid} 的 {key} 判断与试唱动作不一致")
        if key in frozen:
            require(action == "blocked", f"{pid} 需要说明 {key} 受限的原因")
    if pid == part["pilot"]:
        require("voice" in trials, f"{pid} 是代表句，缺少声线试唱")
    if "result" in row:
        require(not pending, f"{pid} 仍有待试动作")
        text(row["result"])
    return pending, accepted


def covers(spans, start, stop):
    for a, b in spans:
        if a > start:
            break
        start = max(start, b)
    return start >= stop


def review(plan):
    fields(plan, ("scope", "arc", "peak", "reserve", "sections", "modes", "frozen", "phrases"),
           ("cues", "score_edits", "reopened"))
    text(plan["arc"])
    text(plan["reserve"])
    scope = {}
    end = 0
    require(isinstance(plan["scope"], list), "scope 需要按演唱顺序排列")
    for entry in plan["scope"]:
        fields(entry, ("id", "window"), ("separate",))
        require(type(entry.get("separate", False)) is bool, "separate 需要布尔值")
        pid = text(entry["id"])
        start, stop = window(entry["window"])
        require(pid not in scope and start >= end, f"{pid} 重复、重叠或乱序")
        scope[pid] = start, stop
        end = stop
    require(text(plan["peak"]) in scope, "请指定本次范围内的重心")
    frozen = names(plan["frozen"])
    modes = names(plan["modes"])
    allowed = names(plan.get("score_edits", []))
    require(allowed <= {"pitch", "timing"}, "谱面例外仅支持 pitch 和 timing")
    if "all" in frozen:
        frozen.update(("pitch", "timing", "dB", "tone"))
    if "score" in frozen:
        allowed.clear()
    if "phonemes" in frozen:
        frozen.update(("dur", "strength"))
    if "pitch" in frozen:
        frozen.update(("pitchDelta", "vibratoEnv"))
    if "dB" in frozen:
        frozen.update(("loudness", "strength"))
    if "timing" in frozen:
        frozen.add("dur")
    # A protected score still allows expressive pitch and internal phoneme timing.
    frozen.update({"pitch", "timing"} - allowed)
    if "tone" in frozen:
        frozen.update(("voice", "strength", "tension", "breathiness", "voicing", "gender", "toneShift"))
    modes = {name for name in modes if "vocalMode_" + name not in frozen}
    if not modes or "modes" in frozen or "voice" in frozen:
        modes.clear()
        frozen.add("voice")
    parts = sections(plan, scope, modes)
    rows = plan["phrases"]
    require(isinstance(rows, dict) and rows.keys() <= scope.keys(), "乐句超出授权范围")
    pending, accepted = {}, {}
    for pid in scope:
        if pid not in rows:
            pending[pid] = ["design"]
            continue
        queue, accepted[pid] = decisions(pid, rows[pid], parts[pid], frozen)
        if "result" not in rows[pid]:
            pending[pid] = queue or ["listen"]

    # A complete pair of isolated clips need not contain the join.
    joins, required = [], set()
    for previous, current in pairwise(plan["scope"]):
        left, right = previous["id"], current["id"]
        if current.get("separate"):
            required.update(((left, scope[left][1]), (right, scope[right][0])))
            continue
        a, b = scope[left]
        c, d = scope[right]
        if c - b <= 8:
            joins.append((left, right, max(a, b - .5), min(c + .5, d)))
        else:
            joins.extend([(left, right, max(a, b - .5), b + .5), (left, right, c - .5, min(c + .5, d))])
    require(isinstance(plan.get("cues", []), list), "cues 需要数组")
    for cue in plan.get("cues", []):
        fields(cue, ("phrase", "window", "listen_for"))
        pid = text(cue["phrase"])
        a, b = window(cue["window"])
        require(pid in scope and any(a <= t <= b for t in scope[pid]), "额外听审窗需要覆盖授权句的入口或出口")
        joins.append((pid, text(cue["listen_for"]), a, b))
        for edge in scope[pid]:
            if a < edge < b:
                required.discard((pid, edge))
    require(not required, f"不连续的范围需补齐两端接句的听审窗 {sorted(required)}")

    heard = []
    if "reopened" in plan:
        require(not pending, "先处理未决乐句再复听重开版")
        final = fields(plan["reopened"], ("version", "mix"))
        text(final["version"])
        require(isinstance(final["mix"], list), "需要重开版的带伴奏听审记录")
        for clip in final["mix"]:
            fields(clip, ("window", "heard"))
            text(clip["heard"])
            heard.append(window(clip["window"]))
        heard.sort()
    missing = [pid for pid, bounds in scope.items() if not covers(heard, *bounds)]
    seams = [item for item in joins if not any(a <= item[2] and b >= item[3] for a, b in heard)]
    return {"next": next(iter(pending), None), "pending": pending, "accepted": accepted,
            "unheard": missing, "joins": seams, "complete": not (pending or missing or seams)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(review(read(args.plan)), ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, TypeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
