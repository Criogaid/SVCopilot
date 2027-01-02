"""只读演唱规则：回放试唱、核实冻结与证据覆盖，区分实测、听审和用户确认。"""

from itertools import pairwise

from tools.json_records import fields, require, revision, text
from tools.project_clock import seconds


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


def check_transfer(dimension, frozen):
    """转交的是待验证维度，不是解除保护。谱面默认禁改的 pitch、timing 不代表演唱偏移也被冻结。"""
    controls = {"咬字": {"leftOffset", "strength"}, "声线": {"voice"},
                "气息": {"breathiness"}, "力度": {"loudness"}}
    if dimension in controls:
        require(not controls[dimension] <= frozen, f"{dimension}相关控制已冻结或不可用，不转交")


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


def evidence_kinds(record, required):
    """Validate both claims when they apply to the very same trial or reopened window."""
    fields(record, required, ("heard", "measured"))
    kinds = record.keys() & {"heard", "measured"}
    require(kinds, "需要实听或实测证据")
    if "heard" in kinds:
        text(record["heard"])
    if "measured" in kinds:
        measurement = fields(record["measured"], ("report", "summary"))
        text(measurement["report"])
        text(measurement["summary"])
    return kinds


def pending_action(plan, pid):
    """Only the first unresolved action can be bound to the selected version."""
    row = plan["phrases"].get(pid, {})
    return next((g for g in row.get("gestures", []) if "choice" not in g), None)


def pending_freeze(plan, pid):
    gesture = pending_action(plan, pid)
    return names(gesture.get("trial_frozen", [])) if gesture else set()


def group_target(value):
    """Local rework identifies a specific reference. Tracks may themselves contain a slash."""
    track, _, target = text(value).rpartition("/")
    uuid, _, offset = target.rpartition("@")
    require(track.strip() and uuid.strip() and uuid != "main" and offset.removeprefix("-").isdecimal(),
            "整组动作需指明非主组的轨道/UUID@偏移")
    return track, uuid, int(offset)


def check_group_mode(plan, mode, affected):
    """One group can sing several sections, including lines expressly kept unchanged."""
    for part in plan["sections"]:
        for pid in part["phrases"]:
            if pid in affected:
                require(mode in part["modes"], f"{pid} 所在段落未规划整组声线 {mode}")
                row = plan["phrases"].get(pid)
                require(row is None or row["decisions"]["voice"]["action"] == "test",
                        f"{pid} 的声线需保留或受限，不能随组试改 {mode}")


def trial_control(entry, gesture, part, frozen, legacy, plan):
    pid = entry["id"]
    fields(gesture, ("control", "aim"),
           ("group", "mode", "axis", "calibration", "baseline", "candidate", "choice", "evidence", "trial_frozen"))
    modes = part["modes"]
    if "trial_frozen" in gesture:
        temporary = names(gesture["trial_frozen"])
        require(temporary, "单次试唱冻结项不能为空")
        # Expand the union once. The expanded set contains default score guards
        # and must not be reinterpreted as explicit pitch or timing freezes.
        guards = dict(plan, frozen=sorted(temporary.union(plan["frozen"])))
        frozen, available = protections(guards, set(plan["modes"]))
        modes = available.intersection(modes)
    if "calibration" in gesture:
        text(gesture["calibration"])  # Included in the trial revision, never opened as a file.
    control = text(gesture["control"])
    text(gesture["aim"])
    require(control not in frozen, f"{pid} 不能试改冻结项 {control}")
    whole = control in MODES or control in VOICE
    if whole:
        require("group" in gesture, f"{pid} 整组控制缺少 group")
        group = text(gesture["group"])
        if "tracks" in entry:
            require(group_target(group)[0] in entry["tracks"], f"{pid} 整组控制须标明获准轨道和组")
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
        require(mode in modes, f"{pid} 声线未规划或本次试唱已冻结")
        return "voice"
    require(not (legacy and control == "leftOffset"), f"{pid} 不混用旧记录和 SV2 的 leftOffset")
    if control == "dur" and legacy:
        return control  # legacy listening record; no numerical conversion to a leftOffset
    require(control in CONTROLS, f"{pid} 未知控制 {control}")
    return control


def decisions(plan, entry, part, frozen, chain, blocked_by):
    pid = entry["id"]
    row = plan["phrases"][pid]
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
    context = [pid, entry["window"], part, row["intent"], row["reference"],
               {key: choices[key] for key in keys}, sorted(frozen)]
    if "tracks" in entry:
        context.append(entry["tracks"])
    for gesture in row["gestures"]:
        trials.add(trial_control(entry, gesture, part, frozen, legacy, plan))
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
            kinds = evidence_kinds(evidence, ("trial",))
            require(evidence["trial"] == key, f"{pid} 设计、动作、校准引用或前序版本与证据不符，请重新核验")
            if kinds == {"measured"}:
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


def join_windows(plan):
    """Yield a review window and its owners. Cue text is never a phrase ID."""
    scope = {row["id"]: row["window"] for row in plan["scope"]}
    local = [row["id"] for row in plan["scope"] if "tracks" in row]
    # A complete pair of isolated clips need not contain the join.
    # A child may be a single vowel in a previously locked performance.
    # Review both edges in context. These cues never extend the edit window.
    required = {(pid, t) for pid in local for t in scope[pid] if t > 0}
    for previous, current in pairwise(plan["scope"]):
        left, right = previous["id"], current["id"]
        if current.get("separate"):
            required.update(((left, scope[left][1]), (right, scope[right][0])))
            continue
        a, b = scope[left]
        c, d = scope[right]
        if b == c:
            required.discard((left, b))
            required.discard((right, c))
        if c - b <= 8:
            yield (left, right, max(a, b - .5), min(c + .5, d)), (left, right)
        else:
            yield (left, right, max(a, b - .5), b + .5), (left,)
            yield (left, right, c - .5, min(c + .5, d)), (right,)
    require(isinstance(plan.get("cues", []), list), "cues 需要数组")
    for cue in plan.get("cues", []):
        fields(cue, ("phrase", "window", "listen_for"))
        pid = text(cue["phrase"])
        a, b = window(cue["window"])
        require(pid in scope and any(a <= t <= b for t in scope[pid]), "额外听审窗需要覆盖授权句的入口或出口")
        yield (pid, text(cue["listen_for"]), a, b), (pid,)
        for edge in scope[pid]:
            if a < edge < b:
                required.discard((pid, edge))
    require(not required, f"子窗或不连续的范围需补齐两端接句的听审窗 {sorted(required)}")


def review(plan):
    fields(plan, ("scope", "arc", "peak", "reserve", "sections", "modes", "frozen", "phrases"),
           ("cues", "score_edits", "initial_version", "version", "reopened"))
    text(plan["arc"])
    text(plan["reserve"])
    scope, entries = {}, {}
    end = 0
    require(isinstance(plan["scope"], list), "scope 需要按演唱顺序排列")
    for entry in plan["scope"]:
        fields(entry, ("id", "window"), ("separate", "tracks"))
        require(type(entry.get("separate", False)) is bool, "separate 需要布尔值")
        pid = text(entry["id"])
        start, stop = window(entry["window"])
        require(pid not in scope and start >= end, f"{pid} 重复、重叠或乱序")
        if "tracks" in entry:
            allowed = names(entry["tracks"])
            require(allowed and "mix" not in allowed, f"{pid} 需列出获准人声轨")
            if scope and start > end:
                require(entry.get("separate"), f"{pid} 与前一子窗不相连，需 separate 和两端 cues")
        scope[pid] = start, stop
        entries[pid] = entry
        end = stop
    local = {pid for pid, row in entries.items() if "tracks" in row}
    require(not local or local == scope.keys(), "不可混用限定声部的子窗与普通乐句")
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
            plan, entries[pid], parts[pid], frozen, chain, next(iter(pending), None))
        if measured:
            measured_trials[pid] = measured
        if key:
            trials[pid] = key
        if "result" not in rows[pid]:
            pending[pid] = queue or ["result"]

    joins = [join for join, _ in join_windows(plan)]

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
            kinds = evidence_kinds(clip, ("window", "key"))
            require(clip["key"] == mix_key, "演唱记录或版本已变化，请复核重开版")
            interval = window(clip["window"])
            for kind in kinds:
                windows[kind].append(interval)

    def gaps(spans):
        spans.sort()
        missing = [pid for pid, bounds in scope.items() if not covers(spans, *bounds)]
        seams = [item for item in joins if not any(a <= item[2] and b >= item[3] for a, b in spans)]
        return missing, seams

    missing, seams = gaps(windows["heard"])
    unmeasured, measure_seams = gaps(windows["measured"])
    legacy = [pid for pid, row in rows.items() if "dur" in row["decisions"]]
    if legacy:
        require(not local and not any("trial_frozen" in g for row in rows.values() for g in row["gestures"]),
                "旧 dur/vocalMode 记录无法核实 SV2 维度，不可混用子窗或单次试唱冻结")
    return {"next": next(iter(pending), None), "current_version": chain.current,
            "legacy_records": legacy, "pending": pending, "accepted": accepted,
            "trials": trials, "mix_key": mix_key, "unheard": missing, "joins": seams,
            "measured_trials": measured_trials,
            "measurement_coverage": {"missing": unmeasured, "joins": measure_seams,
                                     "complete": bool(mix_key) and not (unmeasured or measure_seams)},
            "complete": not (pending or missing or seams or measured_trials)}


def approved_key(row, key, action, *, version=None):
    """批准前的材料键不是用户确认。只有当前材料和原话匹配，才产生下游可绑定的批准键。"""
    required = ("key", "user_confirmation")
    fields(row, required if version is None else (*required, "version"))
    if version is not None:
        require(row["version"] == version and row["key"] == key, f"{action}与当前版本或技术复核不符")
    else:
        require(row["key"] == key, f"{action}与当前文件或版本不符")
    text(row["user_confirmation"])
    return revision([key, row])
