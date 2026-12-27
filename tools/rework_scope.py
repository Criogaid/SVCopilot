"""核对子轮试唱实际保存的改变。范围指谱面和控件，不能推断合成声音只在这里变。"""

from itertools import zip_longest
from math import isfinite

from tools.curve_scope import changed_spans
from tools.json_records import require
from tools.performance import LANES, VOICE, group_target
from tools.project_clock import finite
from tools.project_diff import Project, control_changes, control_span, unplaced_changes


def note_windows(project, ref, group, *, audible=False):
    """Written notes per placement. For roster inference only, exclude silenced notes and references."""
    if not group["notes"] or audible and (ref.get("mute") or ref.get("isInstrumental")):
        return
    shift = ref["blickOffset"]
    for note in group["notes"]:
        start = shift + note["onset"]
        stop = start + note["duration"]
        if audible:
            if note.get("attributes", {}).get("muted"):
                continue
            start = max(start, ref.get("blickAbsoluteBegin", start))
            end = ref.get("blickAbsoluteEnd", -1)
            if end >= 0:
                stop = min(stop, end)
            if start >= stop:
                continue
        yield project.seconds(start), project.seconds(stop)


def vocal_tracks(project, within=None):
    return {name for name in project.audible() if not project.tracks[name]["mainRef"]["isInstrumental"]
            and any(within is None or within[0] < b and a < within[1]
                    for ref, group in project.references(project.tracks[name]).values()
                    for a, b in note_windows(project, ref, group, audible=True))}


def _only(left, right, allowed, where):
    """Deny changes to unknown fields, including presence vs null. No broad project_diff ignores."""
    for key in left.keys() | right.keys():
        if key not in allowed:
            require(key in left and key in right and left[key] == right[key], f"{where} 额外改了 {key}")


def _seed(old, new, control):
    # Existing takes must survive unchanged. Adding or activating a take may affect only this seed.
    seed = "seed" + control.removeprefix("retake")
    _only(old, new, {"activeTakeId", "takes"}, "Retake")
    left, right = (s["takes"] for s in (old, new))
    require(right[:len(left)] == left and len(right) <= len(left) + 1, "改写了已有 Retake 或增添多项")
    a, b = ({t["id"]: t for t in rows} for rows in (left, right))
    require(len(b) == len(right) and (len(left) == len(right) or new["activeTakeId"] not in a), "Retake ID 不符")
    before, after = a[old["activeTakeId"]], b[new["activeTakeId"]]
    _only(before, after, {"id", seed}, "Retake")
    require(type(after[seed]) is int and after[seed] != before[seed], f"未改变 {seed}")


def _note(a, b, control):
    if control in ("pitch", "detune", "timing"):
        keys = {"onset", "duration"} if control == "timing" else {control}
        _only(a, b, keys, "谱面")
        require(all(type(b[k]) is int for k in keys), "谱面数据不完整")
        return
    if control.startswith("retake"):
        _only(a, b, {"takes"}, "音符")
        _seed(a["takes"], b["takes"], control)
        return
    _only(a, b, {"attributes"}, "音符")
    x, y = a.get("attributes", {}), b.get("attributes", {})
    if control in ("dF0VbrMod", "rTone", "rIntonation"):
        _only(x, y, {control}, "音符属性")
        require(x.get(control) != y.get(control) and all(finite(v[control]) for v in (x, y) if control in v),
                f"{control} 数据不完整")
        return
    require(control in ("strength", "leftOffset"), f"{control} 不应改写音符")
    _only(x, y, {"phonemes"}, "音符属性")
    changed = False
    for old, new in zip_longest(x.get("phonemes", []), y.get("phonemes", []), fillvalue={}):
        # setAttributes fills empty slots with zero strength. Absent leftOffset is model timing,
        # not necessarily a manual zero. Do not normalize it away.
        u, v = (dict({"alt": 0, "strength": 0}, **p) for p in (old, new))
        _only(u, v, {control}, "音素槽")
        require(all(finite(p[control]) for p in (u, v) if control in p), "音素值无效")
        changed |= u.get(control) != v.get(control)
    require(changed, "没有有效音素变化")


def _voice(a, b, gesture):
    control = gesture["control"]
    _only(a, b, {control}, "整组声线")
    if control in VOICE:
        require(a.get(control, 0) != b.get(control, 0) and finite(b.get(control, 0)), "声线值没有改变")
        return
    require(control == "vocalModeParams" and not a.get("vocalModeInherited", True),
            "未独立的组声线不能作为本次局部模式改变")
    mode, axis = gesture["mode"], gesture.get("axis", "all")
    x, y = a.get(control, {}), b.get(control, {})
    _only(x, y, {mode}, "声线模式")
    zero = dict(pitch=0, timbre=0, pronunciation=0)
    before, after = (dict(zero, **v.get(mode, {})) for v in (x, y))
    _only(before, after, zero.keys() if axis == "all" else {axis}, "声线维度")
    require(before != after and all(finite(after[k]) for k in zero), "没有有效声线变化")


def _lane(a, b, control):
    mode = control.startswith("vocalMode_")
    field = "vocalModes" if mode else "parameters"
    key = control.removeprefix("vocalMode_")
    _only(a, b, {field}, "音符组")
    before, after = a.get(field, {}), b.get(field, {})
    _only(before, after, {key}, field)
    old, new = before.get(key, {}), after.get(key, {})
    default = 1.0 if not mode and key in {"voicing", "vibratoEnv"} else 0.0
    spans = changed_spans(old, new, default=default)
    require(spans is not None, f"{key} 非线性插值或数据不明，不能核实实际范围")
    require(spans, f"{key} 没有可核实的改变")
    # The saved anchors must themselves stay inside the grant. A near-equal
    # interpolation result alone cannot prove that an outside anchor survived.
    left, right = (v.get("points", []) for v in (old, new))
    anchors = set(zip(left[::2], left[1::2])) ^ set(zip(right[::2], right[1::2]))
    return spans, [x for x, _ in anchors]


def _validate_control(c):
    kind = c.get("type")
    require(kind in ("point", "curve") and not c.keys() - {"pos", "pitch", "id", "type", "points"}
            and type(c["pos"]) is int and finite(c["pitch"]), "音高控件格式不明")
    pts = c.get("points", [])
    require(isinstance(pts, list) and not len(pts) % 2
            and (bool(pts) if kind == "curve" else "points" not in c)
            and all(type(x) is int for x in pts[::2]) and all(finite(y) for y in pts[1::2]),
            "音高控件相对坐标不明")


def _group(a, b, control):
    if control in LANES or control.startswith("vocalMode_"):
        return _lane(a, b, control)
    spans = []
    if control == "pitchControl":
        _only(a, b, {"pitchControls"}, "音符组")
        # A pitch control owns its last point, unlike an end boundary on an automation lane.
        # Validate each stored item before pairing. In Python 1, 1.0 and True can compare equal.
        for group in (a, b):
            for item in group.get("pitchControls", []):
                _validate_control(item)
        for _, item in control_changes(a, b):
            first, last = control_span(item)
            spans.extend(((first, first), (last, last)))
    else:
        _only(a, b, {"notes"}, "音符组")
        for old, new in zip(a["notes"], b["notes"], strict=True):
            if old != new:
                _note(old, new, control)
                for n in (old, new):
                    require(type(n["duration"]) is int and n["duration"] > 0, "时值无效")
                    spans.append((n["onset"], n["onset"] + n["duration"]))
    require(spans, f"{control} 没有可核实的改变")
    return spans, []


def _placement(clock, target, track, ref, changes):
    """Intervals are half-open. Only an unchanged-value boundary anchor may coincide with the end."""
    start, stop = target["window"]
    require(track in target["tracks"] and not ref.get("isInstrumental"), f"影响未获准的人声轨 {track}")
    shift = ref["blickOffset"]
    require(type(shift) is int, "引用偏移不明")
    spans, points = changes
    for x in points:
        require(start <= clock.seconds(x + shift) <= stop, f"{track} 锚点 {x} blick 在窗外")
    for a, b in spans:
        require(isfinite(a) and isfinite(b), f"{track} 曲线端值延伸到窗外，需保留原边界")
        require(type(a) is int and type(b) is int and a <= b, "控件位置无效")
        first, last = clock.seconds(a + shift), clock.seconds(b + shift)
        require(start <= first < stop and last <= stop,
                f"{track} {first:.10f}–{last:.10f} 秒超出本句 {start}–{stop} 秒")


def verify_trial(before: Project, after: Project, target, gesture):
    """One actual A → B. Whole-group grants have already been checked for every placement."""
    old, new = before.data, after.data
    _only(old, new, {"tracks", "library", "renderConfig"}, "工程")
    _only(old.get("renderConfig", {}), new.get("renderConfig", {}), {"filename", "destination"}, "导出")
    clock = before.clock
    if lost := unplaced_changes(before, after):
        raise ValueError(f"未挂轨库组有变化，请保留原件并核对 {lost[0]['name'] or lost[0]['uuid']}")
    require(list(before.tracks) == list(after.tracks), "增删或重排了轨道")
    chosen = group_target(gesture["group"]) if "group" in gesture else None
    control = gesture["control"]
    # Compare the library once, but locate all of its uses, even on muted tracks.
    edits = {}
    for x, y in zip(old["library"], new["library"], strict=True):
        if x != y:
            edits[x["uuid"]] = _group(x, y, control)
    seen = set()
    changed = False
    for name, left in before.tracks.items():
        right = after.tracks[name]
        _only(left, right, {"mainGroup", "groups"}, name)
        x, y = left["mainGroup"], right["mainGroup"]
        if x != y:
            _placement(clock, target, name, left["mainRef"], _group(x, y, control))
            changed = True
        for a, b in zip(left["groups"], right["groups"], strict=True):
            uid = a["groupID"]
            require(uid in before.library, f"{name} 引用缺失")
            if a != b:
                _only(a, b, {"voice"}, name)
                require(chosen == (name, uid, a["blickOffset"]), f"{name} 不在整组声线试唱目标中")
                _voice(a.get("voice", {}), b.get("voice", {}), gesture)
                changed = True
            if uid in edits:
                _placement(clock, target, name, a, edits[uid])
                seen.add(uid)
                changed = True
    require(edits.keys() == seen, "改动了没有引用的音符组")
    require(changed, "只有另存信息变化，没有可验证的试唱改变")


def trial_evidence(plan, files, scope, *, phrase_order):
    """Report every closed A/B trial, including rejected versions. Never infer permission from the candidate."""
    by_phrase = {p["id"]: p for p in scope}
    current = baseline = None
    # review() records every designed phrase in execution order, including those that kept A.
    # A pilot can run before earlier phrases regardless of the JSON object's key order.
    for pid in phrase_order:
        for g in plan["phrases"][pid]["gestures"]:
            if "choice" not in g:
                continue
            a, b = g["baseline"], g["candidate"]
            result = dict(phrase=pid, baseline=a, candidate=b, control=g["control"], selected=g["choice"])
            try:
                if current != a:
                    baseline = Project(files[a], normalize=True)
                    current = a
                candidate = Project(files[b], normalize=True)
                verify_trial(baseline, candidate, by_phrase[pid], g)
                if g["choice"] == "B":
                    current, baseline = b, candidate
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError) as exc:
                result["issue"] = f"{pid} 返工 {a} → {b} 的实际范围未通过核对，{exc}"
            yield result
