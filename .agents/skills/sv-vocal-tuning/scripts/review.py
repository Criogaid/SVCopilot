"""Read one performance record. Report untested decisions and unheard transitions."""

import argparse
import json
import sys
from hashlib import sha256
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


LANES = set("pitchDelta vibratoEnv loudness tension breathiness voicing gender toneShift".split())
VOICE = {"param" + lane[0].upper() + lane[1:]: lane
         for lane in ("loudness", "tension", "breathiness", "gender", "toneShift")}
TRANSITION = set("tF0Left tF0Right dF0Left dF0Right tF0VbrStart tF0VbrLeft tF0VbrRight dF0Vbr fF0Vbr".split())
PITCH = TRANSITION | {"tF0Offset", "pF0Vbr", "dF0Jitter", "dF0VbrMod", "rTone", "rIntonation"}
CONTROLS = LANES | VOICE.keys() | PITCH | {"vocalMode", "dur", "strength", "alt", "pitch", "timing",
                                          "tNoteOffset", "exprGroup"}
FREEZES = {"all", "score", "pitch", "timing", "dB", "tone", "phonemes", "voice", "modes"}


def protections(plan, modes):
    frozen = names(plan["frozen"])
    unknown = frozen - FREEZES - CONTROLS - {"vocalMode_" + mode for mode in modes}
    require(not unknown, f"未知冻结项 {sorted(unknown)}")
    allowed = names(plan.get("score_edits", []))
    require(allowed <= {"pitch", "timing"}, "谱面例外仅支持 pitch 和 timing")
    if "all" in frozen:
        frozen.update(CONTROLS)
    if "score" in frozen:
        allowed.clear()
    if "phonemes" in frozen:
        frozen.update(("dur", "strength", "alt"))
    if "pitch" in frozen:
        frozen.update(PITCH | {"pitchDelta", "vibratoEnv"})
    if "dB" in frozen:
        frozen.update(("loudness", "strength"))
    if "timing" in frozen:
        frozen.update(("dur", "tNoteOffset"))
    if "tone" in frozen:
        frozen.update(("voice", "strength", "tension", "breathiness", "voicing", "gender", "toneShift",
                       "rTone", "rIntonation", "alt", "exprGroup"))
    for group, lane in VOICE.items():
        if group in frozen or lane in frozen:
            frozen.update((group, lane))
    # A protected score still allows expressive pitch and internal phoneme timing.
    frozen.update({"pitch", "timing"} - allowed)
    available = {name for name in modes if "vocalMode_" + name not in frozen}
    if not available or frozen & {"voice", "modes", "vocalMode"}:
        frozen.add("voice")
        available.clear()
    return frozen, available


def revision(value):
    """Tie human listening records to one plan state without modifying the plan."""
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def trial_control(pid, gesture, part, frozen):
    fields(gesture, ("control", "aim"), ("group", "mode", "baseline", "candidate", "choice", "evidence"))
    control = text(gesture["control"])
    text(gesture["aim"])
    require(control not in frozen, f"{pid} 不能试改冻结项 {control}")
    whole = control == "vocalMode" or control in VOICE
    if whole or "group" in gesture:
        require(whole or control in TRANSITION, f"{pid} 局部控制不能登记为整组")
        require("group" in gesture, f"{pid} 整组控制缺少 group")
        text(gesture["group"])
    if control != "vocalMode":
        require("mode" not in gesture, f"{pid} 只有整组 vocalMode 单列 mode")
    if control == "vocalMode" or control.startswith("vocalMode_"):
        mode = text(gesture.get("mode")) if whole else control[10:]
        require(mode in part["modes"], f"{pid} 需要先在本段规划声线")
        return "voice"
    require(control in CONTROLS, f"{pid} 未知控制 {control}")
    return control


def decisions(pid, bounds, row, part, frozen):
    fields(row, ("intent", "reference", "decisions", "gestures"), ("result",))
    text(row["intent"])
    text(row["reference"])
    keys = ("entry", "stress", "exit", "listen_for")
    choices = fields(row["decisions"], (*keys, "voice", "dur", "strength"))
    for key in keys:
        text(choices[key])
    trials, accepted, pending = set(), [], []
    require(isinstance(row["gestures"], list), f"{pid} 的动作需要数组")
    next_trial, previous = None, None
    for gesture in row["gestures"]:
        trials.add(trial_control(pid, gesture, part, frozen))
        control = gesture["control"]
        key = None
        if "baseline" in gesture or "candidate" in gesture or "choice" in gesture:
            base, candidate = text(gesture.get("baseline")), text(gesture.get("candidate"))
            require(base != candidate, f"{pid} 基线与候选必须是不同版本")
            require(not pending, f"{pid} 先处理前一项试听")
            trial = {k: v for k, v in gesture.items() if k not in ("choice", "evidence")}
            key = revision([pid, bounds, part["id"], previous, trial])
        if "choice" not in gesture:
            require("evidence" not in gesture, f"{pid} 缺少试听选择")
            if not pending:
                next_trial = key
            pending.append(control)
        else:
            require(gesture["choice"] in ("A", "B"), f"{pid} 请选择 A 或 B")
            evidence = fields(gesture.get("evidence"), ("trial", "heard"))
            require(evidence["trial"] == key, f"{pid} 动作或版本已变化，请重新试听")
            text(evidence["heard"])
            previous = (key, gesture["choice"])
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
    return pending, accepted, next_trial


def covers(spans, start, stop):
    for a, b in spans:
        if a > start:
            break
        start = max(start, b)
    return start >= stop


def review(plan):
    fields(plan, ("scope", "arc", "peak", "reserve", "sections", "modes", "frozen", "phrases"),
           ("cues", "score_edits", "version", "reopened"))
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
    frozen, modes = protections(plan, names(plan["modes"]))
    parts = sections(plan, scope, modes)
    rows = plan["phrases"]
    require(isinstance(rows, dict) and rows.keys() <= scope.keys(), "乐句超出授权范围")
    pending, accepted, trials = {}, {}, {}
    for pid in scope:
        if pid not in rows:
            pending[pid] = ["design"]
            continue
        queue, accepted[pid], key = decisions(pid, scope[pid], rows[pid], parts[pid], frozen)
        if key:
            trials[pid] = key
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
    version = text(plan["version"]) if "version" in plan else None
    mix_key = None
    if version and not pending:
        mix_key = revision({k: v for k, v in plan.items() if k != "reopened"})
    if "reopened" in plan:
        require(not pending, "先处理未决乐句再复听重开版")
        final = fields(plan["reopened"], ("version", "mix"))
        require(text(final["version"]) == version, "重开版本与当前选定版本不符")
        require(isinstance(final["mix"], list), "需要重开版的带伴奏听审记录")
        for clip in final["mix"]:
            fields(clip, ("window", "heard", "key"))
            require(clip["key"] == mix_key, "演唱记录或版本已变化，请复听重开版")
            text(clip["heard"])
            heard.append(window(clip["window"]))
        heard.sort()
    missing = [pid for pid, bounds in scope.items() if not covers(heard, *bounds)]
    seams = [item for item in joins if not any(a <= item[2] and b >= item[3] for a, b in heard)]
    return {"next": next(iter(pending), None), "pending": pending, "accepted": accepted,
            "trials": trials, "mix_key": mix_key, "unheard": missing, "joins": seams,
            "complete": not (pending or missing or seams)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(review(read(args.plan)), ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, TypeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
