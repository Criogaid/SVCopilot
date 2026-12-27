"""Offline checks for studio exports. Reads manifest metadata, never opens the host."""
from hashlib import sha256
from pathlib import Path

from tools.json_records import fields, require, revision, text as label
from tools.performance import approved_key
from tools.phrase_audio import FLOAT, PCM, wav_layout
from tools.production_files import RoundFiles, check_blind_asset, digest, identity, local, report_path
from tools.project_clock import finite_seconds, seconds
from tools.studio_plan import roster, texts

FORMATS = {(PCM, 16): "PCM_16", (PCM, 24): "PCM_24", (FLOAT, 32): "FLOAT"}
OWNERS = {"production", "direction", "arrangement", "editing", "mix", "master"}


def wav(path: Path):
    with path.open("rb") as stream:
        (kind, channels, rate, bits), size = wav_layout(stream, exact_bits=True)
        fmt = FORMATS.get((kind, bits))
        require(fmt and channels in (1, 2) and rate > 0, f"{path.name} 不支持的 WAV 布局")
        frame = channels * bits // 8
        require(size and not size % frame and stream.tell() + size <= path.stat().st_size,
                f"{path.name} WAV 数据不完整")
        audio = sha256()
        remaining = size
        while remaining:
            chunk = stream.read(min(remaining, 1024 * 1024))
            require(chunk, f"{path.name} WAV 数据被截断")
            audio.update(chunk)
            remaining -= len(chunk)
    return {"sampleRate": rate, "channels": channels, "format": fmt,
            "frames": size // frame, "sha256": digest(path), "audioSha256": audio.hexdigest()}


def batch(root, doc, main, source, *, records=None):
    """Link the actual zero-origin render and the current full-scope arrangement."""
    records = records or RoundFiles()
    report = records.read(report_path(root, source))
    index = records.read(local(root, doc["production"]))
    version = main["version"]
    project = local(root, index["projects"][version])
    require(project == local(root, report["project"]), "不是当前整合工程的导出")
    binding = report.get("binding")
    require(isinstance(binding, dict) and seconds(binding["origin"]) == 0 and binding["project"] == records.digest(project),
            "缺少同版工程与零点依据；旧报告只能参考，正式交接需重导")
    inputs = roster(doc["parts"] + doc["backing"])
    rows = report["files"]
    absent = inputs.keys() & set(report["silencedTracks"])
    require(not absent, f"计划声部被静音：{sorted(absent)}")
    mismatch = set(rows) ^ (inputs.keys() | {"mix"})
    require(not mismatch, f"漏轨或多余轨道：{sorted(mismatch)}")
    require(rows.keys() == binding["files"].keys(), "导出内容标识与清单不符")
    files, seen = {}, set()
    for name, row in rows.items():
        path = local(root, row["path"])
        check_blind_asset(path)
        info = wav(path)
        require(info["sha256"] == binding["files"][name], f"{name} 导出后内容变化")
        require(info["sampleRate"] == 48000 and info["format"] == "FLOAT" and info["channels"] == 2
                and row["bytes"] == path.stat().st_size and row["seconds"] == round(info["frames"] / 48000, 3)
                and all(row[key] == info[key] for key in ("sampleRate", "format", "channels")),
                f"{name} 与整批 48 kHz 双声道浮点导出不符")
        require(identity(path) not in seen, f"{name} 重复引用同一音频")
        seen.add(identity(path))
        require(row["peakDb"] is not None, f"{name} 整轨静音")
        finite_seconds(row["peakDb"])
        require(seconds(row["peakAt"]) <= row["seconds"] and type(row["overFullScale"]) is int
                and 0 <= row["overFullScale"] <= info["frames"], f"{name} 峰值位置或超零计数异常")
        files[name] = {**info, "path": str(path.relative_to(root)), "peakDb": row["peakDb"],
                       "peakAt": row["peakAt"], "overFullScale": row["overFullScale"]}
    require(len({r["frames"] for r in files.values()}) == 1, "分轨与总混帧数不一")
    return {"source": source, "sha256": digest(local(root, source)), "binding": binding,
            "version": version, "files": files, "mixMinusStems": report["mixMinusStems"],
            "parts": doc["parts"], "backing": doc["backing"], "scope": main["scope"], "cues": main.get("cues", [])}


def feedback(rows, duration):
    require(isinstance(rows, list), "反馈需按条列出")
    pending = []
    for row in rows:
        fields(row, ("at", "owner", "issue", "protect"), ("result",))
        texts(row, "owner", "issue", "protect")
        require(seconds(row["at"]) < duration and row["owner"] in OWNERS, "反馈超出范围或责任阶段不明")
        if "result" in row:
            label(row["result"])
        else:
            pending.append(row)
    return pending


def missing_parts(inputs, windows):
    """A late answer can be in its cue. A silent choir cannot borrow a different verse."""
    expected = inputs["scope"] + inputs["cues"]
    require(isinstance(windows, list) and len(windows) == len(expected), "分层复核缺乐句或接句")
    roles = {p["track"]: p for p in inputs["parts"]}
    primary, cues = {}, {}
    for entry, row in zip(expected, windows):
        pid = entry.get("id", entry.get("phrase"))
        require(row["window"] == entry["window"] and row["phrase"] == pid, "分层复核的乐句或接句不符")
        require(isinstance(row["active"], list) and set(row["active"]) <= roles.keys(), "分层实测声部不符")
        require({"lead", "allVocals", "mix"} <= row["levels"].keys(), "分层电平不完整")
        if "id" in entry:
            primary[pid] = set(row["active"])
        else:
            cues.setdefault(pid, set()).update(row["active"])
    missing = []
    for track, part in roles.items():
        for pid in part["phrases"]:
            if track not in primary[pid]:
                if part["role"] in ("call", "adlib", "fx") and track in cues.get(pid, set()):
                    continue
                missing.append(f"{pid} 计划声部 {track} 无声，核对声部表与实际入口")
    return missing


def handoff(root, doc, main, state, records):
    rough = fields(doc["rough"], ("report", "printing", "feedback"), ("review",))
    path = report_path(root, rough["report"])
    report = records.read(path)
    inputs = batch(root, doc, main, report["batch"]["source"], records=records)
    require(inputs == report["batch"], "演唱、分轨或时间范围变化，重新分层复核")
    missing = missing_parts(inputs, report["windows"])
    tracks = roster(doc["parts"] + doc["backing"])
    printing = rough["printing"]
    require(isinstance(printing, dict) and printing.keys() == tracks.keys(), "逐轨注明干湿依据，参考总混不能叠加")
    files = inputs["files"]
    pending = feedback(rough["feedback"], files["mix"]["frames"] / 48000)
    notes = ["", "### 原增益分轨（同从工程 0 秒导入）", ""]
    notes.append(f"- 同批 48 kHz / 32-bit float / 2 ch，{files['mix']['frames']} 帧。"
                 f"总混减分轨峰值 {inputs['mixMinusStems']['peakDb']} dBFS。")
    for name, item in printing.items():
        fields(item, ("kind", "basis"))
        kind = item["kind"]
        require(kind in ("dry", "printed", "unknown"), f"{name} 干湿状态不明")
        desc = {"dry": "确认干声", "printed": "已带处理", "unknown": "分轨，旁路未知"}[kind]
        notes.append(f"- {name}：{files[name]['path']} ｜ {files[name]['peakDb']} dBFS ｜ {desc}：{label(item['basis'])}")
    notes.append(f"- 参考总混（不要叠加）：{files['mix']['path']}。非线性处理可能造成残差。")
    notes.extend("- 待核：" + label(item) for item in report["warnings"])
    notes.extend(f"- {r['at']} 秒 → {r['owner']}：{r['issue']}；保留 {r['protect']}；{r.get('result', '待处理')}"
                 for r in rough["feedback"])
    state.update(notes=notes, pending=pending, files=files, warnings=report["warnings"],
                 layer_report=rough["report"], residual=inputs["mixMinusStems"], missing_parts=missing)
    vocal = state["vocal"]
    if "local_scope" in vocal and not records.history:
        require("post" not in doc, "子窗复核不能作为整版人声批准进入混音")
        if vocal["stage"] == "VOCAL_LOCK":
            state["next"] = "仅批准列明的子窗和声部，整版交接需另核完整范围"
        return
    if missing:
        require("post" not in doc, "计划声部缺失，不可交接：" + "；".join(missing))
        state["next"] = missing[0]
        return
    if pending or vocal["stage"] != "VOCAL_LOCK" or not state["mix_plan"] or "review" not in rough:
        require("post" not in doc, "粗混未决、人声未锁或缺混音方案和复核，不可交接")
        if pending:
            state["next"] = "先处理反馈：" + pending[0]["owner"] + " / " + pending[0]["issue"]
        elif vocal["stage"] == "VOCAL_LOCK":
            state["next"] = "补齐混音方案和粗混复核结论"
        return
    label(rough["review"])
    notes.append("- 粗混复核：" + rough["review"])
    evidence = [doc["session"], doc["cards"], rough, records.digest(path), state["mix_plan"]]
    state.update(handoff_key=revision([vocal["approved_key"], *evidence]), next="交接条件齐，待 DAW 复原与首版混音")
    if "post" in doc:
        post(root, doc["post"], state, records, evidence)


def check_public_asset(path, asset, state):
    require(asset["audioSha256"] != state["files"]["mix"]["audioSha256"], "参考总混不能作为混音版、母带或交付件")
    check_blind_asset(path)


def post(root, doc, state, records, evidence):
    fields(doc, ("mixes",), ("approval", "master", "delivery"))
    versions = doc["mixes"]
    require(isinstance(versions, list) and versions, "需首版混音")
    key = state["handoff_key"]
    files, names = set(), set()
    notes = state["notes"]
    notes.extend(["", "## 混音返修与交付", ""])
    for i, mix in enumerate(versions):
        fields(mix, ("id", "source_key", "file", "changes", "feedback"))
        texts(mix, "id", "changes")
        path = local(root, mix["file"])
        message = f"{mix['id']} 来源或前一版反馈已经变化"
        if i == 0:
            legacy = revision([state["vocal"]["lock_key"], *evidence])
            records.approval_link(mix["source_key"], key, legacy, message)
        else:
            require(mix["source_key"] == key, message)
        require(mix["id"] not in names and identity(path) not in files, "混音版本与文件不得复用")
        names.add(mix["id"])
        files.add(identity(path))
        asset = wav(path)
        check_public_asset(path, asset, state)
        require(asset["channels"] == 2, "混音验收需要双声道")
        pending = feedback(mix["feedback"], asset["frames"] / asset["sampleRate"])
        require(not pending or mix is versions[-1], "上一版反馈未处理，不得跳过")
        key = revision([mix, asset])
        notes.append(f"- {mix['id']}：{mix['file']} ｜ {mix['changes']}")
        notes.extend(f"  - {n['at']} 秒 → {n['owner']}：{n['issue']}；保护 {n['protect']}；{n.get('result', '待处理')}"
                     for n in mix["feedback"])
    state.update(stage="MIXING", mix_key=key, pending=pending, next="处理未决反馈" if pending else "待用户批准最新混音")
    if "approval" not in doc:
        require("master" not in doc and "delivery" not in doc, "未批准混音，不能进入母带与交付")
        return
    require(not pending, "混音反馈未处理，不能批准")
    approved = approved_key(doc["approval"], key, "混音批准")
    state.update(stage="MIX_APPROVED", approved_key=approved, next="对实际母带文件按约复测与听审")
    if "master" not in doc:
        require("delivery" not in doc, "缺少母带验收")
        return
    master = fields(doc["master"], ("source_key", "file", "report", "target", "checks"))
    require(master["source_key"] == approved, "母带来源不是获批混音")
    report = records.read(report_path(root, master["report"]))
    master_path = local(root, master["file"])
    audio = wav(master_path)
    check_public_asset(master_path, audio, state)
    require(report.get("approved_key") == approved, "母带测量未绑定当前获批混音，请核对来源并重测")
    require(report["asset"] == audio and audio["channels"] == 2 and report["peakRate"] == audio["sampleRate"],
            "母带与实测文件不符")
    target = fields(master["target"], ("sampleRate", "format", "lufs", "maxTruePeakDb"))
    require(all(target[k] == audio[k] for k in ("sampleRate", "format")), "母带格式不符合约定")
    bounds = target["lufs"]
    require(isinstance(bounds, list) and len(bounds) == 2, "目标响度需要上下限")
    lo, hi = map(finite_seconds, bounds)
    loudness = finite_seconds(report["loudness"]["integratedLufs"])
    peak = finite_seconds(report["peak"]["truePeakDb"])
    require(lo <= loudness <= hi, "母带综合响度不符合约定")
    require(peak <= finite_seconds(target["maxTruePeakDb"]), "母带真峰值超出约定")
    checks = ("tone", "dynamics", "mono", "devices", "ends", "encoding")
    texts(fields(master["checks"], checks), *checks)
    key = revision([master, report])
    notes.append(f"- 母带：{master['file']} ｜ {loudness} LUFS，{peak} dBTP（估计），左右相关 {report['stereo']['correlation']}")
    state.update(stage="MASTERED", master_key=key, next="按订单核验交付清单和归档说明")
    if "delivery" in doc:
        delivery(root, doc["delivery"], state, audio)


def delivery(root, job, state, master):
    fields(job, ("master_key", "order", "files", "archive"), ("receipt",))
    require(job["master_key"] == state["master_key"], "交付引用了过期母带")
    order, paths = job["order"], job["files"]
    require(isinstance(order, dict) and isinstance(paths, dict) and "Master" in order, "订单需含 Master")
    missing = order.keys() ^ paths.keys()
    require(not missing, f"交付缺项或多交：{sorted(missing)}")
    archive = local(root, job["archive"])
    require(archive.suffix.lower() in (".md", ".txt"), "归档说明应为独立的文本文件")
    label(archive.read_text(encoding="utf-8-sig"))
    manifest, seen = {}, set()
    for name, spec in order.items():
        label(name)
        fields(spec, ("sampleRate", "channels", "format"))
        path = local(root, paths[name])
        require(path.suffix.lower() == ".wav", "仅接受约定的 WAV 音频，不交日志与盲听答案")
        asset = wav(path)
        check_public_asset(path, asset, state)
        require(all(asset[k] == v for k, v in spec.items()), f"{name} 格式与订单不符")
        require(asset["audioSha256"] not in seen, f"{name} 与其他交付件内容重复")
        if name == "Master":
            require(asset == master, "交付的 Master 不是已验收母带")
        seen.add(asset["audioSha256"])
        manifest[name] = {"path": paths[name], "bytes": path.stat().st_size, **asset}
        state["notes"].append(f"- {name}：{paths[name]} ｜ {asset['sampleRate']} Hz，{asset['channels']} ch，{asset['format']}")
    key = revision([state["master_key"], manifest, job["archive"], digest(archive)])
    state.update(manifest=manifest, delivery_key=key, next="待接收方核对同一份清单并签收")
    if "receipt" in job:
        approved_key(job["receipt"], key, "签收")
        state.update(stage="DELIVERED", next="保留本版与归档；签收不等于平台发行")
