"""Read-only producer view over independent, already validated performance chains."""

from hashlib import file_digest
from pathlib import Path

from tools.performance import approved_key, require, review, revision, text as label
from tools.phrase_review import fields, read


class RoundFiles:
    """一次只读核对内，各入口共享同一份 JSON 与材料摘要。下次调用必须重新读取。"""

    def __init__(self, *, history=False):
        self.history = history
        self._records = {}
        self._hashes = {}

    def read(self, path):
        path = path.resolve()
        if path not in self._records:
            self._records[path] = read(path)
        return self._records[path]

    def digest(self, path):
        if path not in self._hashes:
            self._hashes[path] = digest(path)
        return self._hashes[path]

    def fingerprint(self):
        """使设计结果随实际材料变化，不参与历史试唱、选段或审批键的计算。"""
        return revision([sorted((p.as_posix(), v) for p, v in rows.items())
                         for rows in (self._records, self._hashes)])

    def approval_link(self, actual, current, legacy, action):
        """旧键不含确认文字，只在明确请求的历史回放里用于核对旧链。"""
        if actual != current:
            require(actual == legacy, action)
            require(self.history, "旧记录只绑定技术复核；请用 --history 只读回放，新轮需使用人声 approved_key")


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


def local(root, name):
    path = (root / label(name)).resolve()
    require(path.is_relative_to(root), f"文件越出制作目录：{name}")
    require(path.is_file() and path.stat().st_size, f"文件不存在或为空：{name}")
    return path


def check_blind_asset(path):
    answer = path.name.casefold() == "key.json" and (path.parent / "public").is_dir()
    clip = any(p.name.casefold() == "public" and (p.parent / "key.json").is_file() for p in path.parents)
    require(not (answer or clip), "盲听包的答案或片段不能作为实测报告、技术复核或正式成品")


def report_path(root, name):
    path = local(root, name)
    check_blind_asset(path)
    return path


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def identity(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino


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


def subset(main, plan, name):
    require(set(main["frozen"]) <= set(plan["frozen"]), f"{name} 放宽了冻结项")
    require(set(main["modes"]) == set(plan["modes"]), f"{name} 的声库可用模式与基线不符")
    require(set(plan.get("score_edits", [])) <= set(main.get("score_edits", [])),
            f"{name} 扩大了谱面权限")
    positions = {row["id"]: i for i, row in enumerate(main["scope"])}
    previous = None
    for row in plan["scope"]:
        i = positions.get(row["id"])
        require(i is not None and row["window"] == main["scope"][i]["window"],
                f"{name} 的 {row['id']} 不在原乐句范围或工程秒不符")
        if previous is not None and (i != previous + 1 or main["scope"][i].get("separate")):
            require(row.get("separate"), f"{name} 不能跨过未授权乐句，需 separate 和两端 cues")
        previous = i


def reports(plan):
    records = list(plan.get("reopened", {}).get("mix", []))
    for row in plan["phrases"].values():
        records.extend(action["evidence"] for action in row["gestures"] if "evidence" in action)
    return {row["measured"]["report"] for row in records if "measured" in row}


def evidence_files(root, plan, previous, records):
    signed = {name: records.digest(report_path(root, name)) for name in reports(plan)}
    require(previous.isdisjoint(signed.values()), "不同演唱链不能复用同一份实测报告")
    previous.update(signed.values())
    return signed


def sources_for(root, doc, main, files, records):
    base = main["initial_version"]
    require(base in files, f"缺少已保存基线 {base}")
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
        candidates = chain_versions(name, plan, files, doc["projects"], used, owners, records)
        measurements = evidence_files(root, plan, evidence, records)
        version = result["current_version"]
        coverage = result["measurement_coverage"]
        key = None
        if coverage["complete"] and version != base:
            key = revision([base_key, take, plan, candidates, measurements])
        sources[name] = {"intent": intent, "version": version, "key": key,
                         "phrases": [p["id"] for p in plan["scope"]], "pending": result["pending"],
                         "measurement_coverage": coverage, "unheard": result["unheard"], "joins": result["joins"],
                         "measured_trials": result["measured_trials"]}
    return sources, history, checked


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


def finish(root, doc, main, history, checked, result, state, records):
    version = result["current_version"]
    if not result["measurement_coverage"]["complete"]:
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
    records.approval_link(link["key"], locked["approved_key"], locked["lock_key"], "返工来源不是指定定稿")
    old = records.read(prior)
    base = main["initial_version"]
    require(base == locked["current_version"] and base in files and doc["projects"][base] == old["projects"][base],
            "返工必须从原定稿工程开始")
    require(link["scope"] == [row["id"] for row in main["scope"]], "新轮范围与获准返工范围不符")
    subset(records.read(local(root, old["main"])), main, "返工")

    def archive(entry):
        plans = [local(root, entry["main"])] + [local(root, t["performance"]) for t in entry.get("takes", [])]
        assets = [local(root, name) for path in plans for name in reports(records.read(path))]
        if "technical" in entry:
            assets.append(local(root, entry["technical"]["report"]))
        return {identity(path) for path in plans + assets}, {records.digest(path) for path in assets}

    # The recursive check above validated the full lineage. Do not allow a
    # grandparent's rejected version or evidence back under a new branch name.
    current, reports_now = archive(doc)
    fresh = {v: (identity(p), records.digest(p)) for v, p in files.items() if v != base}
    while True:
        archived, past_reports = archive(old)
        require(archived.isdisjoint(current) and past_reports.isdisjoint(reports_now),
                "返工需要新的演唱记录和报告，保留已定稿记录")
        earlier = [local(root, name) for name in old["projects"].values()]
        prior_files = {identity(p) for p in earlier}
        prior_data = {records.digest(p) for p in earlier} if fresh else set()
        for version, (file_id, content) in fresh.items():
            require(version not in old["projects"] and file_id not in prior_files and content not in prior_data,
                    "返工不能复用旧轮其他版本")
        if "rework" not in old:
            break
        old = records.read(local(root, old["rework"]["from"]))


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
             "current_version": result["current_version"]}
    if records.history:
        state["history"] = True
    if "studio" in doc:
        # Only the vocal direction belongs to the lock. Mix revisions must not
        # invalidate it, nor may a different arrangement borrow it.
        from tools.studio import load_plan
        plan, index, _, _ = load_plan(local(root, doc["studio"]), records=records)
        require(index == path.resolve(), "工作室绑定不是本制作轮次")
        state["arrangement_key"] = revision([doc["studio"], plan["session"], plan["cards"],
                                             plan["parts"], plan["backing"]])
    takes, comp = doc.get("takes", []), doc.get("comp", [])
    require(isinstance(takes, list) and isinstance(comp, list), "takes 和 comp 需要数组")
    files = projects(root, doc.get("projects", {}))
    if "rework" in doc:
        rework(root, doc, main, files, records, visited | {path.resolve()})
    if "projects" not in doc and not takes and not comp:
        require("technical" not in doc and "lock" not in doc, "不能从未登记工程的方向直接定稿")
        require(result["current_version"] == main["initial_version"] and "version" not in main,
                "主记录已有选定版，请核对并登记实际工程和选段")
        require(not any("choice" in g for row in main["phrases"].values() for g in row["gestures"]),
                "主记录已有试唱取舍，请登记基线与候选工程")
        return state
    sources, history, checked = sources_for(root, doc, main, files, records)
    missing = unselected(main["scope"], sources, comp)
    selected = [{k: p[k] for k in ("phrases", "take", "why")} for p in comp]
    state.update(sources=sources, selected=selected, unselected=missing,
                 current_project=doc["projects"][result["current_version"]])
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
    finish(root, doc, main, history, checked, result, state, records)
    return state
