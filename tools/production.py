"""Read-only producer view over independent, already validated performance chains."""

from itertools import pairwise
from pathlib import Path

from tools.json_records import fields, read, require, revision, text as label
from tools.performance import approved_key, check_group_mode, covers, group_target, join_windows, pending_action, review, window
from tools.production_files import RoundFiles, archived_lock, check_blind_asset, digest, identity, local, report_path
from tools.project_diff import Project
from tools.render_evidence import material_status
from tools.review_notes import supplement
from tools.rework_scope import note_windows, trial_evidence, vocal_tracks
from tools.studio_plan import load_plan as _load_plan


def history_view(state):
    """只显示回放事实，不给出继续选段、批准、母带或交付的键。"""
    def summary(row):
        public = {k: v for k, v in row.items() if not k.endswith("_key")}
        if "sources" in row:
            public["sources"] = {k: dict(v, key=None) for k, v in row["sources"].items()}
        public.update(history=True, next="仅历史回放；不作为本轮批准或返工依据")
        return public

    view = summary(state)
    if "vocal" in view:
        view["vocal"] = summary(state["vocal"])
    return view


def check_edit(vocal):
    """只对已经核验的人声轮次执行锁检查。未锁不等于授权。"""
    require(not vocal.get("history"), "历史回放不得用于写前检查")
    require(vocal["stage"] != "VOCAL_LOCK", "VOCAL_LOCK：本轮已锁，不得改动本轮；明确获准返工后从原定稿另起新轮")


def projects(root, paths):
    require(isinstance(paths, dict), "projects 需要版本到工程的映射")
    seen, files = set(), {}
    for version, name in paths.items():
        path = local(root, name)
        require(path.suffix.lower() == ".svp", f"{version} 需要 SVP 工程")
        key = identity(path)
        require(key not in seen, f"{version} 重复使用同一工程文件")
        seen.add(key)
        files[label(version)] = path
    return files


def chain_versions(name, plan, files, paths, used, owners, records):
    """Reserve even rejected and not-yet-saved candidate IDs across branches."""
    history = {}
    for row in plan["phrases"].values():
        for action in row["gestures"]:
            if "candidate" not in action:
                continue
            version = action["candidate"]
            require(version not in used, f"{name} 跨链复用候选 {version}")
            used.add(version)
            if "choice" in action:
                require(version in files, f"{name} 缺少候选工程 {version}")
                fingerprint = records.digest(files[version])
                history[version] = [paths[version], fingerprint]
                if action["choice"] == "B":
                    require(fingerprint != owners["base"], f"{name} 的 {version} 与基线内容相同")
                require(fingerprint not in owners["other"], f"{name} 的 {version} 与另一条链的候选内容相同")
    owners["other"].update(h for _, h in history.values() if h != owners["base"])
    return history


def subset(main, plan, name, *, grants=None):
    """Keep Takes and legacy phrase identity exact. Only explicit child grants may cut a parent."""
    require(set(main["frozen"]) <= set(plan["frozen"]), f"{name} 放宽了冻结项")
    require(set(main["modes"]) == set(plan["modes"]), f"{name} 的声库可用模式与基线不符")
    require(set(plan.get("score_edits", [])) <= set(main.get("score_edits", [])),
            f"{name} 扩大了谱面权限")
    positions = {row["id"]: i for i, row in enumerate(main["scope"])}
    previous = None
    for n, row in enumerate(plan["scope"]):
        pid = row["id"]
        parent = pid
        if grants is not None:
            grant = fields(grants[n], ("id", "parent", "window", "tracks"))
            parent = label(grant["parent"])
            require(grant["id"] == pid and window(grant["window"]) == tuple(row["window"])
                    and "tracks" in row and grant["tracks"] == row["tracks"],
                    f"{pid} 的范围或声部与获准返工范围不符")
        i = positions.get(parent)
        require(i is not None, f"{name} 的 {pid} 不在原乐句范围")
        source = main["scope"][i]
        if grants is None:
            require(row["window"] == source["window"] and row.get("tracks") == source.get("tracks"),
                    f"{name} 的 {pid} 工程秒不符或声部不符")
        else:
            a, b = row["window"]
            require(source["window"][0] <= a < b <= source["window"][1], f"{pid} 超出父句 {parent} 范围")
        if previous is not None and i != previous and (i != previous + 1 or source.get("separate")):
            require(row.get("separate"), f"{name} 不能跨过未授权乐句，需 separate 和两端 cues")
        previous = i


def planned_tracks(studio, pid):
    return {r["track"] for r in studio["parts"] if pid in r["phrases"]}


def effective_scope(main, studio, parent, grants, base, history):
    """Derive current limits without modifying the plans or their existing approval keys."""
    inherited = {p["id"]: p for p in parent["effective_scope"]} if parent else {}
    local = bool(grants or parent and ("local_scope" in parent or len(main["scope"]) < len(inherited)))
    # The first rework of a standalone production must pin the original roster, even
    # for old-style whole phrases. An unreadable historical project grants no tracks.
    fallback = {}
    if any("tracks" not in row for row in inherited.values()):
        try:
            original = Project(base)
            fallback = {pid: vocal_tracks(original, p["window"]) for pid, p in inherited.items()}
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
            if (grants or studio) and not history:
                raise ValueError("无法从原定稿工程核对返工声部") from exc
    result = []
    for i, entry in enumerate(main["scope"]):
        pid = entry["id"]
        row = dict(id=pid, window=entry["window"])
        assigned = planned_tracks(studio, pid) if studio else None
        if parent:
            prior = row["parent"] = grants[i]["parent"] if grants else pid
            allowed = set(inherited[prior].get("tracks", fallback.get(prior, ())))
            if grants:
                # A lead can remain on the sheet as read-only context for an answer.
                requested = set(entry["tracks"])
                require(assigned is None or requested <= assigned, f"{pid} 的获准声部未列入本轮工作室")
                require(requested <= allowed, f"{pid} 超出父句 {prior} 的人声轨范围")
                assigned = entry["tracks"]
            else:
                if assigned is None:
                    assigned = allowed
                require(assigned <= allowed or history, f"{pid} 的工作室声部超出父句 {prior} 的人声轨范围")
                assigned &= allowed
                local |= not assigned or assigned != allowed
        if assigned is not None:
            row["tracks"] = list(assigned) if grants else sorted(assigned)
        result.append(row)
    return result, local


def check_group_scope(project, selector, scope, *, phrase=None):
    """Check every placement of the UUID and return the phrases affected in project seconds."""
    track, uuid, offset = group_target(selector)
    require(track in vocal_tracks(project), "整组动作未指向可用人声轨")
    matches = 0
    affected = set()
    addressed = phrase is None
    for name, item in project.tracks.items():
        for (group_id, _), (ref, group) in project.references(item).items():
            if group_id != uuid:
                continue
            shift = ref["blickOffset"]
            target = name == track and shift == offset
            matches += target
            windows = {p["id"]: p["window"] for p in scope if name in p.get("tracks", ())}
            require(windows and group["notes"], f"整组影响范围不明或涉及未获准轨道 {name}")
            for a, b in note_windows(project, ref, group):
                require(a < b and covers(windows.values(), a, b),
                        f"整组动作影响 {name} {a:.6f}–{b:.6f} 秒，超出获准范围")
                hits = {pid for pid, (first, last) in windows.items() if first < b and a < last}
                affected.update(hits)
                if target and phrase in hits:
                    addressed = True
    require(matches == 1 and addressed, "整组目标未唯一对应本句的人声引用")
    return affected


def report_uses(plan, effective=()):
    limits = {r["id"]: r for r in effective}
    scope = {r["id"]: limits.get(r["id"], r) for r in plan["scope"]}
    for pid, row in plan["phrases"].items():
        entry = scope[pid]
        for action in row["gestures"]:
            record = action.get("evidence", {})
            if "measured" in record:
                yield (record["measured"]["report"], action["candidate"], entry["window"],
                       action["baseline"], entry.get("tracks", ()))
    for clip in plan.get("reopened", {}).get("mix", []):
        if "measured" in clip:
            a, b = clip["window"]
            tracks = {t for r in scope.values() if a < r["window"][1] and r["window"][0] < b
                      for t in r.get("tracks", ())}
            yield clip["measured"]["report"], plan["version"], clip["window"], None, tracks


def reports(plan):
    return {name for name, *_ in report_uses(plan)}


def materials(root, doc, main, files, version, records, effective):
    uses = list(report_uses(main, effective))
    for take in doc.get("takes", []):
        uses.extend(report_uses(records.read(local(root, take["performance"])), effective))
    if "technical" in doc:
        for entry in effective + main.get("cues", []):
            uses.append((doc["technical"]["report"], version, entry["window"], None, entry.get("tracks", ())))
    status = material_status(root, uses, files, records, archived=archived_lock(root, doc))
    if status["issues"] and "lock" not in doc and not records.history:
        raise ValueError("；".join(status["issues"]))
    return status


def evidence_files(root, plan, previous, records):
    signed = {name: records.digest(report_path(root, name)) for name in reports(plan)}
    require(previous.isdisjoint(signed.values()), "不同演唱链不能复用同一份实测报告")
    previous.update(signed.values())
    return signed


def _parent_joins(source):
    """Recover the parent's actual joins before a whole-phrase cut drops a neighbour."""
    neighbours = {}
    for left, right in pairwise(source["scope"]):
        neighbours.setdefault(left["id"], []).append((right["id"], left["window"][1]))
        neighbours.setdefault(right["id"], []).append((left["id"], right["window"][0]))
    # Request all joins from the same performance rules, including long breaks
    # and explicit cues. The parent's recording cannot cover the new version.
    for join, owners in join_windows(source):
        for pid in owners:
            for peer, edge in neighbours.get(pid, ()):
                if join[2] < edge < join[3]:
                    yield pid, peer, join


def _check_joins(plan, result, edges, chain, historical_issues):
    """Include omitted neighbours in the review, never in the writable scope or signed plan."""
    coverage = result["measurement_coverage"]
    if not edges:
        return coverage["complete"]
    included = {row["id"] for row in plan["scope"]}
    # If two neighbours still form one phrase pair, review() has already
    # checked their shared window. Splitting them must not erase that window.
    joined = {frozenset((a["id"], b["id"])) for a, b in pairwise(plan["scope"]) if not b.get("separate")}
    required = dict.fromkeys(join for pid, peer, join in edges
                             if pid in included and frozenset((pid, peer)) not in joined)
    previous = coverage["complete"]
    clips = plan.get("reopened", {}).get("mix", [])
    for kind, gaps in (("heard", result["joins"]), ("measured", coverage["joins"])):
        windows = [clip["window"] for clip in clips if kind in clip]
        for join in required:
            if join not in gaps and not any(a <= join[2] and join[3] <= b for a, b in windows):
                gaps.append(join)
    if previous and coverage["joins"]:
        coverage["complete"] = False
        if historical_issues is not None:
            historical_issues.append(f"{chain} 旧版重开实测未覆盖原轮接缝 {coverage['joins']}")
            return True  # Preserve the historical signature. Material issues block any new use.
    return coverage["complete"]


def sources_for(root, doc, main, files, records, scope, main_result, edges, historical_issues):
    base = main["initial_version"]
    require(base in files, f"缺少已保存基线 {base}")
    loaded = {}
    trials = []

    def verify_edits(plan, result, chain):
        pending = []
        if "rework" not in doc:
            return pending
        for row in trial_evidence(plan, files, scope, phrase_order=result["accepted"].keys()):
            if row.get("issue") and row["selected"] == "B" and "lock" not in doc and not records.history:
                raise ValueError(row["issue"])
            trials.append(dict(chain=chain, **row))
        if records.history:
            return pending
        require(not result["legacy_records"], "旧 dur/vocalMode 仅供历史回放，返工需按 SV2 维度重新核实")
        included = {p["id"] for p in plan["scope"]}
        selected = [p for p in scope if p["id"] in included]
        current = pending_action(plan, result["next"])
        for pid, row in plan["phrases"].items():
            for gesture in row["gestures"]:
                if "group" not in gesture:
                    continue
                action = gesture["group"]
                track = group_target(action)[0]
                target = next(p for p in selected if p["id"] == pid)
                require(track in target["tracks"], f"{pid} 整组动作超出获准轨道")
                if "baseline" not in gesture and gesture is not current:
                    pending.append(dict(phrase=pid, group=action, control=gesture["control"],
                                        reason="待前序选版后核对整组范围"))
                    continue
                version = gesture.get("baseline", result["current_version"])
                require(version in files, f"整组动作缺少已保存基线 {version}")
                if version not in loaded:
                    loaded[version] = Project(files[version])
                affected = check_group_scope(loaded[version], action, selected, phrase=pid)
                if "mode" in gesture:
                    check_group_mode(plan, gesture["mode"], affected)
        return pending

    main_pending = verify_edits(main, main_result, "main")
    base_hash = records.digest(files[base])
    used, owners, evidence = set(), {"base": base_hash, "other": set()}, set()
    history = chain_versions("整合版", main, files, doc["projects"], used, owners, records)
    checked = evidence_files(root, main, evidence, records)
    # A source key stays stable while the main chain is being edited.
    direction = {k: v for k, v in main.items() if k not in ("phrases", "version", "reopened")}
    base_key = revision([doc["brief"], direction, doc["projects"][base], base_hash])
    sources = {"BASE": {"version": base, "phrases": [p["id"] for p in main["scope"]], "key": base_key}}
    seen_plans = {identity(local(root, doc["main"]))}
    for take in doc.get("takes", []):
        fields(take, ("id", "intent", "performance"))
        name, intent = label(take["id"]), label(take["intent"])
        require(name not in sources, f"重复或保留的 Take 名 {name}")
        path = local(root, take["performance"])
        record_id = identity(path)
        require(record_id not in seen_plans, f"{name} 需要独立演唱记录")
        seen_plans.add(record_id)
        plan = records.read(path)
        result = review(plan)
        require(plan.get("initial_version") == base, f"{name} 必须从共同基线 {base} 开始")
        subset(main, plan, name)
        pending_groups = verify_edits(plan, result, name)
        candidates = chain_versions(name, plan, files, doc["projects"], used, owners, records)
        measurements = evidence_files(root, plan, evidence, records)
        version = result["current_version"]
        coverage = result["measurement_coverage"]
        key = None
        # A lock only binds the takes actually in its comp. It must not give a
        # previously incomplete, unused take a selection key or a veto.
        selected = any(isinstance(pick, dict) and pick.get("take") == name for pick in doc.get("comp", ()))
        if _check_joins(plan, result, edges, name, historical_issues if selected else None) and version != base:
            key = revision([base_key, take, plan, candidates, measurements])
        sources[name] = {"intent": intent, "version": version, "key": key,
                         "phrases": [p["id"] for p in plan["scope"]], "pending": result["pending"],
                         "legacy_records": result["legacy_records"], "pending_groups": pending_groups,
                         "measurement_coverage": coverage, "unheard": result["unheard"], "joins": result["joins"],
                         "measured_trials": result["measured_trials"]}
    return sources, history, checked, main_pending, trials


def unselected(scope, sources, comp):
    order = {row["id"]: i for i, row in enumerate(scope)}
    selected = set()
    last = -1
    for pick in comp:
        fields(pick, ("phrases", "take", "key", "why"))
        name = label(pick["take"])
        label(pick["why"])
        require(name in sources, f"未知演唱来源 {name}")
        source = sources[name]
        require(source["key"], f"{name} 未完成独立复核或仍是原版，原版请选 BASE")
        require(pick["key"] == source["key"], f"{name} 来源有变化，请重新选段")
        phrases = pick["phrases"]
        require(isinstance(phrases, list) and phrases, "选段需要完整乐句列表")
        for j, pid in enumerate(phrases):
            require(label(pid) in source["phrases"], f"{name} 不含乐句 {pid}")
            i = order[pid]
            require(i > last, f"{pid} 重复选段或次序错误")
            if j:
                require(i == last + 1 and not scope[i].get("separate"), "一个呼吸单元不能跨过其他乐句")
            last = i
            selected.add(pid)
    return [pid for pid in order if pid not in selected]


def finish(root, doc, main, history, checked, eligible, state, records):
    version = state["current_version"]
    if not eligible:
        require("technical" not in doc and "lock" not in doc, "整合版的重开乐句与接缝实测尚未覆盖")
        return
    if any(pick["take"] != "BASE" for pick in doc["comp"]):
        require(version != main["initial_version"], "已选非原版 Take，整合工程仍为基线")
    # The checked source keys in comp already bind the brief and selected takes.
    review_key = revision([doc["title"], doc["comp"], doc.get("rework"), doc["main"],
                           main, doc["projects"][version], history, checked, state.get("arrangement_key")])
    state.update(review_key=review_key, next="核对实际整合工程、选段落地与重开结果，记录技术结论")
    if "technical" not in doc:
        require("lock" not in doc, "不能跳过技术复核直接定稿")
        return
    technical = fields(doc["technical"], ("key", "report", "summary"))
    require(technical["key"] == review_key, "选段、工程或证据已变化，请重新技术复核")
    label(technical["summary"])
    report = report_path(root, technical["report"])
    lock_key = revision([technical, records.digest(report)])
    state.update(stage="EDITED", lock_key=lock_key, next="等待用户明确确认本轮整合版，不能从实测推定")
    if "lock" in doc:
        approved = approved_key(doc["lock"], lock_key, "定稿确认", version=version)
        state.update(stage="VOCAL_LOCK", approved_key=approved, next="保留本轮；仅在明确授权返工后另开新轮")


def rework(root, doc, main, files, records, visited):
    link = fields(doc["rework"], ("from", "key", "reason", "scope"))
    label(link["reason"])
    prior = local(root, link["from"])
    require(prior.parent == root and prior not in visited, "返工必须引用同目录的独立旧轮，不得循环")
    locked = review_round(prior, records, visited=visited)
    require(locked["stage"] == "VOCAL_LOCK", "返工来源不是指定定稿")
    require(records.history or not locked["materials"]["issues"], "返工来源材料失配，先核对原定稿")
    records.approval_link(link["key"], locked["approved_key"], locked["lock_key"], "返工来源不是指定定稿")
    old = records.read(prior)
    base = main["initial_version"]
    require(base == locked["current_version"] and base in files and doc["projects"][base] == old["projects"][base],
            "返工必须从原定稿工程开始")
    source = records.read(local(root, old["main"]))
    scope = link["scope"]
    require(isinstance(scope, list) and len(scope) == len(main["scope"]), "新轮范围与获准返工范围不符")
    if "tracks" in main["scope"][0]:
        subset(source, main, "返工", grants=scope)
    else:
        require(scope == [row["id"] for row in main["scope"]], "新轮范围与获准返工范围不符")
        subset(source, main, "返工")

    def archive(entry):
        plans = [local(root, entry["main"])] + [local(root, t["performance"]) for t in entry.get("takes", [])]
        assets = [local(root, name) for path in plans for name in reports(records.read(path))]
        versions = set(entry["projects"])
        versions.update(g["candidate"] for path in plans for p in records.read(path)["phrases"].values()
                        for g in p["gestures"] if "candidate" in g)
        if "technical" in entry:
            assets.append(local(root, entry["technical"]["report"]))
        return {identity(path) for path in plans + assets}, {records.digest(path) for path in assets}, versions

    # The recursive check above validated the full lineage. Do not allow a
    # grandparent's rejected version or evidence back under a new branch name.
    current, reports_now, proposed = archive(doc)
    proposed.discard(base)
    fresh = {v: (identity(p), records.digest(p)) for v, p in files.items() if v != base}
    edges = []
    while True:
        # A later revision of the same phrase still has the first round's
        # omitted neighbour. Explicit cuts have their own cross-edge cues.
        if "tracks" not in main["scope"][0]:
            edges.extend(_parent_joins(records.read(local(root, old["main"]))))
        archived, past_reports, past_versions = archive(old)
        require(archived.isdisjoint(current) and past_reports.isdisjoint(reports_now),
                "返工需要新的演唱记录和报告，保留已定稿记录")
        require(records.history or proposed.isdisjoint(past_versions), "返工不能复用旧轮其他版本标识")
        earlier = [local(root, name) for name in old["projects"].values()]
        prior_files = {identity(p) for p in earlier}
        prior_data = {records.digest(p) for p in earlier} if fresh else set()
        for version, (file_id, content) in fresh.items():
            require(version not in old["projects"] and file_id not in prior_files and content not in prior_data,
                    "返工不能复用旧轮其他版本")
        if "rework" not in old:
            break
        old = records.read(local(root, old["rework"]["from"]))
    return locked, edges


def draft(title):
    return {"title": label(title), "stage": "DRAFT", "next": "确定制作方向与主记录"}


def production(path: Path, *, records=None):
    records = records or RoundFiles()
    state = review_round(path, records)
    return history_view(state) if records.history else state


def review_round(path: Path, records, *, visited=frozenset()):
    """供整轮与工作室内部核验。历史签名只用于核对已有链接，不发布下一步的键。"""
    root = path.resolve().parent
    doc = records.read(path)
    if isinstance(doc, dict) and doc.keys() == {"title"}:
        return draft(doc["title"])

    fields(doc, ("title", "brief", "main"), ("studio", "projects", "takes", "comp", "technical", "lock", "rework"))
    brief = fields(doc["brief"], ("singer", "address", "roles", "protect"))
    for value in brief.values():
        label(value)
    main = records.read(local(root, doc["main"]))
    result = review(main)
    require("initial_version" in main, "主记录需要 initial_version")
    direction = {**brief, **{k: main[k] for k in ("arc", "peak", "reserve", "frozen")}}
    direction["pilots"] = [{"phrase": part["pilot"], "contrast": part["contrast"]}
                           for part in main["sections"] if part["pilot"] is not None]
    state = {"title": label(doc["title"]), "direction": direction,
             "stage": "DIRECTED", "next": "从同一已保存基线试唱代表句，或明确保留原版",
             "current_version": result["current_version"], "legacy_records": result["legacy_records"]}
    if records.history:
        state["history"] = True
    plan = None
    if "studio" in doc:
        # Only the vocal direction belongs to the lock. Mix revisions must not
        # invalidate it, nor may a different arrangement borrow it.
        plan, index, _, _ = _load_plan(local(root, doc["studio"]), records=records)
        require(index == path.resolve(), "工作室绑定不是本制作轮次")
        state["arrangement_key"] = revision([doc["studio"], plan["session"], plan["cards"],
                                             plan["parts"], plan["backing"]])
    takes, comp = doc.get("takes", []), doc.get("comp", [])
    require(isinstance(takes, list) and isinstance(comp, list), "takes 和 comp 需要数组")
    files = projects(root, doc.get("projects", {}))
    parent, grants, edges = None, None, ()
    if "rework" in doc:
        parent, edges = rework(root, doc, main, files, records, visited | {path.resolve()})
    if "tracks" in main["scope"][0]:
        require("rework" in doc, "限定声部的子窗需绑定原定稿与返工授权")
        grants = doc["rework"]["scope"]
    effective, limited = effective_scope(main, plan, parent, grants, files.get(main["initial_version"]), records.history)
    state["effective_scope"] = effective
    if limited:
        state["local_scope"] = effective
    if "projects" not in doc and not takes and not comp:
        require("technical" not in doc and "lock" not in doc, "不能从未登记工程的方向直接定稿")
        require(result["current_version"] == main["initial_version"] and "version" not in main,
                "主记录已有选定版，请核对并登记实际工程和选段")
        require(not any("choice" in g for row in main["phrases"].values() for g in row["gestures"]),
                "主记录已有试唱取舍，请登记基线与候选工程")
        return state
    historical_issues = [] if "lock" in doc or records.history else None
    eligible = _check_joins(main, result, edges, "整合版", historical_issues)
    sources, history, checked, pending, trials = sources_for(root, doc, main, files, records, effective, result,
                                                            edges, historical_issues)
    state["pending_groups"] = pending
    state["materials"] = materials(root, doc, main, files, result["current_version"], records, effective)
    if historical_issues:
        state["materials"]["issues"].extend(historical_issues)
    if trials:
        state["saved_trials"] = trials
        state["materials"]["issues"].extend(t["issue"] for t in trials if "issue" in t and t["selected"] == "B")
    if parent and records.history:
        state["materials"]["issues"].extend(f'{doc["rework"]["from"]} → {issue}'
                                            for issue in parent["materials"]["issues"])
    missing = unselected(main["scope"], sources, comp)
    selected = [{k: p[k] for k in ("phrases", "take", "why")} for p in comp]
    state.update(sources=sources, selected=selected, unselected=missing,
                 current_project=doc["projects"][result["current_version"]])
    if not visited:
        supplement(path.resolve(), state, records)
    if missing:
        require("technical" not in doc and "lock" not in doc, "选段未完成，不能复核或定稿")
        require(result["current_version"] == main["initial_version"] and "version" not in main,
                "选段还未完成，请先核实整合版的选段来源")
        if takes or comp:
            state.update(stage="TAKES", next="核对候选的重开实测，按气口选择余下乐句")
        return state
    state.update(stage="COMPED", next="另行整合并复核主记录的每句、接缝与回答",
                 pending=result["pending"], measurement_coverage=result["measurement_coverage"],
                 unheard=result["unheard"], joins=result["joins"], measured_trials=result["measured_trials"])
    finish(root, doc, main, history, checked, eligible, state, records)
    if state["materials"]["issues"]:
        state["next"] = "保留原批准和定稿，材料失配。先核对原导出，不能据此交接或返工。"
    elif "local_scope" in state and state["stage"] == "VOCAL_LOCK":
        state["next"] = "仅锁定本轮列明的子窗和声部。整曲未重新批准。"
    return state
