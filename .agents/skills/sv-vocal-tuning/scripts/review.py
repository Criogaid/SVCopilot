"""Read one performance record. Keep measurement coverage separate from listening."""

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
    parts, order, schedule, seen = {}, [], [], set()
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
        pilot = part["pilot"]
        if allowed or pilot is not None:
            require(isinstance(pilot, str) and pilot in phrases, f"{part['id']} 需要本段内的代表句")
            schedule.append(pilot)
        schedule.extend(pid for pid in part["phrases"] if pid != pilot)
        order.extend(part["phrases"])
        parts.update(dict.fromkeys(phrases, part))
    require(order == list(scope), "段落必须按时间顺序覆盖范围内每句且只覆盖一次")
    return parts, schedule


LANES = set("pitchDelta vibratoEnv loudness tension breathiness voicing gender toneShift".split())
VOICE = {"param" + lane[0].upper() + lane[1:]: lane
         for lane in ("loudness", "tension", "breathiness", "gender", "toneShift")}
PITCH = {"dF0VbrMod", "rTone", "rIntonation", "pitchControl", "retakePitch", "detune"}
MODES = {"vocalModeParams", "vocalMode"}  # second spelling: historical records, not a setVoice key
CONTROLS = LANES | VOICE.keys() | PITCH | MODES | {"leftOffset", "strength", "pitch", "timing",
                                                "retakeDuration", "retakeTimbre"}
# Older plans can still protect retired fields, never use them as SV2 write commands.
OLD_PROTECTIONS = {"alt", "dur", "tNoteOffset", "exprGroup"}
FREEZES = {"all", "score", "pitch", "timing", "dB", "tone", "phonemes", "voice", "modes"}


def protections(plan, modes):
    frozen = names(plan["frozen"])
    unknown = frozen - FREEZES - CONTROLS - OLD_PROTECTIONS - {"vocalMode_" + mode for mode in modes}
    require(not unknown, f"未知冻结项 {sorted(unknown)}")
    allowed = names(plan.get("score_edits", []))
    require(allowed <= {"pitch", "timing"}, "谱面例外仅支持 pitch 和 timing")
    if "all" in frozen:
        frozen.update(CONTROLS)
    if "score" in frozen:
        allowed.clear()
    if "phonemes" in frozen:
        frozen.update(("leftOffset", "strength"))
    if "pitch" in frozen:
        frozen.update(PITCH | {"pitchDelta", "vibratoEnv", "vocalModeParams.pitch"})
    if "dB" in frozen:
        frozen.update(("loudness", "strength"))
    if "timing" in frozen:
        frozen.update(("leftOffset", "retakeDuration"))
    if frozen & {"dur", "tNoteOffset", "leftOffset"}:
        frozen.update(("leftOffset", "dur"))
    if "tone" in frozen:
        frozen.update(("voice", "strength", "tension", "breathiness", "voicing", "gender", "toneShift",
                       "rTone", "rIntonation", "retakeTimbre"))
    for group, lane in VOICE.items():
        if group in frozen or lane in frozen:
            frozen.update((group, lane))
    # A protected score still allows expressive pitch and internal phoneme timing.
    frozen.update({"pitch", "timing"} - allowed)
    if "pitch" in frozen:
        frozen.add("detune")
    available = {name for name in modes if "vocalMode_" + name not in frozen}
    if not available or frozen & ({"voice", "modes"} | MODES):
        frozen.add("voice")
        available.clear()
    return frozen, available


def revision(value):
    """Tie evidence to one plan state without modifying the plan."""
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def version_id(value):
    name = text(value)
    require(name == name.strip(), "版本标识首尾不能有空白")
    return name


class VersionChain:
    """Replay one project's choices in execution order, not in score order."""

    def __init__(self, plan):
        self.current = version_id(plan["initial_version"]) if "initial_version" in plan else None
        self.used = set()
        self.previous = None

    def begin(self, pid, gesture, context):
        base = version_id(gesture.get("baseline"))
        candidate = version_id(gesture.get("candidate"))
        if self.current is None:  # Plans predating initial_version start at the first A.
            self.current = base
        require(base == self.current, f"{pid} 基线应为当前选定版 {self.current}，不是 {base}")
        require(candidate != base and candidate not in self.used, f"{pid} 候选须用未使用的版本标识")
        self.used.update((base, candidate))
        trial = {k: v for k, v in gesture.items() if k not in ("choice", "evidence")}
        return revision([context, self.previous, trial])

    def choose(self, key, gesture):
        self.previous = (key, gesture["choice"])
        if gesture["choice"] == "B":
            self.current = gesture["candidate"]


def evidence_kind(record, required):
    fields(record, required, ("heard", "measured"))
    require(("heard" in record) != ("measured" in record), "实听和实测证据必须且只能选一种")
    if "heard" in record:
        text(record["heard"])
        return "heard"
    measurement = fields(record["measured"], ("report", "summary"))
    text(measurement["report"])
    text(measurement["summary"])
    return "measured"


def trial_control(pid, gesture, part, frozen, legacy=False):
    fields(gesture, ("control", "aim"),
           ("group", "mode", "axis", "calibration", "baseline", "candidate", "choice", "evidence"))
    if "calibration" in gesture:
        text(gesture["calibration"])  # Included in the trial revision, never opened as a file.
    control = text(gesture["control"])
    text(gesture["aim"])
    require(control not in frozen, f"{pid} 不能试改冻结项 {control}")
    whole = control in MODES or control in VOICE
    if whole:
        require("group" in gesture, f"{pid} 整组控制缺少 group")
        text(gesture["group"])
    else:
        require("group" not in gesture, f"{pid} 局部控制不能登记为整组")
    if control == "vocalModeParams":
        axis = gesture.get("axis", "all")
        require(axis in ("pitch", "timbre", "pronunciation", "all"), f"{pid} 未知声线维度")
        if "vocalModeParams.pitch" in frozen:
            require(axis not in ("pitch", "all"), f"{pid} 已冻结音高，不能试改声线的 pitch 维度")
    else:
        require("axis" not in gesture, f"{pid} 只有整组 vocalModeParams 可指定 axis")
    if control == "vocalMode":
        require(legacy, f"{pid} 请使用 SV2 的 vocalModeParams")
    if control not in MODES:
        require("mode" not in gesture, f"{pid} 只有整组声线单列 mode")
    if control in MODES or control.startswith("vocalMode_"):
        mode = text(gesture.get("mode")) if whole else control.removeprefix("vocalMode_")
        require(mode in part["modes"], f"{pid} 需要先在本段规划声线")
        return "voice"
    require(not (legacy and control == "leftOffset"), f"{pid} 不混用旧记录和 SV2 的 leftOffset")
    if control == "dur" and legacy:
        return control  # legacy listening record; no numerical conversion to a leftOffset
    require(control in CONTROLS, f"{pid} 未知控制 {control}")
    return control


def decisions(pid, bounds, row, part, frozen, chain, blocked_by):
    fields(row, ("intent", "reference", "decisions", "gestures"), ("result",))
    text(row["intent"])
    text(row["reference"])
    keys = ("entry", "stress", "exit", "listen_for")
    legacy = isinstance(row["decisions"], dict) and "dur" in row["decisions"]
    timing_key = "dur" if legacy else "leftOffset"
    choices = fields(row["decisions"], (*keys, "voice", timing_key, "strength"))
    for key in keys:
        text(choices[key])
    trials, accepted, pending, measured_trials = set(), [], [], []
    require(isinstance(row["gestures"], list), f"{pid} 的动作需要数组")
    next_trial = None
    context = [pid, bounds, part, row["intent"], row["reference"],
               {key: choices[key] for key in keys}, sorted(frozen)]
    for gesture in row["gestures"]:
        trials.add(trial_control(pid, gesture, part, frozen, legacy))
        control = gesture["control"]
        key = None
        if "baseline" in gesture or "candidate" in gesture or "choice" in gesture:
            require(blocked_by is None, f"{pid} 暂不能绑定试唱版本；先完成 {blocked_by}")
            require(not pending, f"{pid} 先核验前一项对照")
            key = chain.begin(pid, gesture, context)
        if "choice" not in gesture:
            require("evidence" not in gesture, f"{pid} 缺少对照选择")
            if not pending:
                next_trial = key
            pending.append(control)
        else:
            require(gesture["choice"] in ("A", "B"), f"{pid} 请选择 A 或 B")
            evidence = gesture.get("evidence")
            kind = evidence_kind(evidence, ("trial",))
            require(evidence["trial"] == key, f"{pid} 设计、动作、校准引用或前序版本与证据不符，请重新核验")
            if kind == "measured":
                measured_trials.append(key)
            chain.choose(key, gesture)
            if gesture["choice"] == "B":
                accepted.append(control)
    for key in ("voice", timing_key, "strength"):
        item = fields(choices[key], ("action", "why"))
        text(item["why"])
        action = item["action"]
        require(action in ("test", "keep", "blocked"), f"{pid} 需要判断 {key}")
        require((action == "test") == (key in trials), f"{pid} 的 {key} 判断与试唱动作不一致")
        if key in frozen:
            require(action == "blocked", f"{pid} 需要说明 {key} 受限的原因")
    if pid == part["pilot"] and part["modes"]:
        require("voice" in trials, f"{pid} 是代表句，缺少声线试唱")
    if "result" in row:
        require(not pending, f"{pid} 仍有待试动作")
        text(row["result"])
    return pending, accepted, next_trial, measured_trials


def covers(spans, start, stop):
    for a, b in spans:
        if a > start:
            break
        start = max(start, b)
    return start >= stop


def review(plan):
    fields(plan, ("scope", "arc", "peak", "reserve", "sections", "modes", "frozen", "phrases"),
           ("cues", "score_edits", "initial_version", "version", "reopened"))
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
    parts, schedule = sections(plan, scope, modes)
    chain = VersionChain(plan)
    rows = plan["phrases"]
    require(isinstance(rows, dict) and rows.keys() <= scope.keys(), "乐句超出授权范围")
    pending, accepted, trials, measured_trials = {}, {}, {}, {}
    for pid in schedule:
        if pid not in rows:
            pending[pid] = ["design"]
            continue
        queue, accepted[pid], key, measured = decisions(
            pid, scope[pid], rows[pid], parts[pid], frozen, chain, next(iter(pending), None))
        if measured:
            measured_trials[pid] = measured
        if key:
            trials[pid] = key
        if "result" not in rows[pid]:
            pending[pid] = queue or ["result"]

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

    windows = {"heard": [], "measured": []}
    version = version_id(plan["version"]) if "version" in plan else None
    mix_key = None
    if version:
        require(not pending, "完成所有乐句后再登记交付版本")
        require(chain.current is not None, "没有可追溯的起点，请核实并填写 initial_version")
        require(version == chain.current, f"交付版本应为 {chain.current}，不是 {version}")
        mix_key = revision({k: v for k, v in plan.items() if k != "reopened"})
    if "reopened" in plan:
        require(mix_key is not None, "先处理未决乐句并登记交付版本，再复核重开版")
        final = fields(plan["reopened"], ("version", "mix"))
        require(text(final["version"]) == version, "重开版本与当前选定版本不符")
        require(isinstance(final["mix"], list), "需要重开版的带伴奏核验记录")
        for clip in final["mix"]:
            kind = evidence_kind(clip, ("window", "key"))
            require(clip["key"] == mix_key, "演唱记录或版本已变化，请复核重开版")
            windows[kind].append(window(clip["window"]))

    def gaps(spans):
        spans.sort()
        missing = [pid for pid, bounds in scope.items() if not covers(spans, *bounds)]
        seams = [item for item in joins if not any(a <= item[2] and b >= item[3] for a, b in spans)]
        return missing, seams

    missing, seams = gaps(windows["heard"])
    unmeasured, measure_seams = gaps(windows["measured"])
    legacy = [pid for pid, row in rows.items() if "dur" in row["decisions"]]
    return {"next": next(iter(pending), None), "current_version": chain.current,
            "legacy_records": legacy, "pending": pending, "accepted": accepted,
            "trials": trials, "mix_key": mix_key, "unheard": missing, "joins": seams,
            "measured_trials": measured_trials,
            "measurement_coverage": {"missing": unmeasured, "joins": measure_seams,
                                     "complete": bool(mix_key) and not (unmeasured or measure_seams)},
            "complete": not (pending or missing or seams or measured_trials)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--production", action="store_true", help="只读检查制作索引和关联演唱记录")
    mode.add_argument("--studio", action="store_true", help="查看全流程工作室记录")
    parser.add_argument("--sheet", action="store_true", help="与 --studio 合用，向标准输出打印制作单")
    parser.add_argument("--check-edit", action="store_true", help="制作写前检查：已定稿时非零退出，不授予写权限")
    args = parser.parse_args()
    if args.sheet and not args.studio:
        parser.error("--sheet 需要 --studio")
    if args.check_edit and not args.production:
        parser.error("--check-edit 需要 --production 和制作索引")
    try:
        if args.studio:
            from tools.studio import sheet, studio
            result = studio(args.plan, review, revision)
        elif args.production:
            from tools.production import production
            result = production(args.plan, review, revision)
            if args.check_edit and result["stage"] == "VOCAL_LOCK":
                parser.error("VOCAL_LOCK：不得改动本轮；明确获准返工后从原定稿另起新轮")
        else:
            result = review(read(args.plan))
        print(sheet(result) if args.sheet else json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
