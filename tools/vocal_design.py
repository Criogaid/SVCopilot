"""Read one phrase. Never generate automation, change the project or mark a listening pass."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from tools import f0_gestures, performance, score, vocal_events, vocal_response
from tools.capture import Capture
from tools.json_records import fields, read, require, unique
from tools.pitch import project_seconds
from tools.production import check_edit, evidence_files, production
from tools.production_files import RoundFiles, local
from tools.project_clock import finite, seconds
from tools.studio import studio


def _source(path, kind, job, info, blocks):
    """Resolve the named chain, but only trust a version from the complete review of its enclosing round."""
    files = RoundFiles()
    index, plan_path = path, path
    doc = {}
    take = job.get("take")
    if kind == "studio":
        workspace = files.read(path)
        info["card"] = workspace.get("cards", {}).get(job["phrase"])
        index = local(path.parent, workspace["production"])
        require(index.parent == path.parent, "工作室与制作索引应在同一歌曲目录")
    if kind != "performance":
        doc = files.read(index)
        require("main" in doc, "制作草案尚无主记录")
        name = doc["main"]
        if take is not None:
            entries = [row for row in doc.get("takes", []) if row["id"] == take]
            require(len(entries) == 1, "Take 不存在或不唯一")
            name = entries[0]["performance"]
            info["take"] = take
        plan_path = local(index.parent, name)
    plan = files.read(plan_path)
    try:
        if kind == "performance":
            evidence = performance.review(plan)
            evidence_files(path.parent, plan, set(), files)
            current = evidence["current_version"]
        else:
            if kind == "studio":
                state = studio(path, records=files)
                info["studioStage"] = state["stage"]
                vocal = state["vocal"]
            else:
                vocal = production(index, records=files)
            info.update(vocalStage=vocal["stage"], vocalApproved="approved_key" in vocal)
            # comp is a source selection, not a switch to a different project.
            evidence = vocal["sources"][take] if take else vocal
            current = evidence["version"] if take else vocal["current_version"]
            try:
                check_edit(vocal)
            except ValueError as exc:
                blocks.append(str(exc))
        info.update(currentVersion=current, recordKey=files.fingerprint())
        for key in ("unheard", "joins", "measured_trials", "measurement_coverage"):
            if key in evidence:
                info[key] = evidence[key]
        if current != job["version"]:
            blocks.append(f"当前选定版本为 {current or '未知'}，不是 {job['version']}")
    except (OSError, KeyError, TypeError, ValueError, OverflowError, AttributeError, IndexError) as err:
        # A readable direction remains useful, but it cannot clear an invalid lock or authorize a prediction.
        blocks.append(("制作声明已锁；" if "lock" in doc else "") + f"制作记录未通过校验：{err}")
    return plan_path, plan


def context(root, job, blocks):
    """Consume existing records, not their control flow. No migrations or inferred authorization."""
    sources = [k for k in ("studio", "production", "performance") if k in job]
    require(len(sources) <= 1, "只指定一个制作入口")
    if "take" in job:
        require(sources and sources[0] != "performance", "指定 Take 需要 production 或 studio")
        performance.text(job["take"])
    frozen = set()
    modes = []
    pid = job.get("phrase")
    info = dict(phrase=pid, intent=job.get("intent"), style=job.get("style"), source="job")
    window = job.get("window")
    if sources:
        require(pid, "使用制作记录需要 phrase")
        kind = sources[0]
        path, plan = _source((root / job[kind]).resolve(), kind, job, info, blocks)
        scope = [row["window"] for row in plan["scope"] if row["id"] == pid]
        sections = [s for s in plan["sections"] if pid in s["phrases"]]
        require(len(scope) == len(sections) == 1, "乐句或遍次不存在或不唯一")
        if window is not None and window != scope[0]:
            blocks.append("选区与制作记录不一致")
        window = scope[0]
        frozen.update(performance.names(plan["frozen"]))
        modes = plan.get("modes", [])
        row = plan["phrases"].get(pid, {})
        info.update(section=sections[0], arc=plan["arc"], peak=plan["peak"], reserve=plan["reserve"],
                    decisions=row.get("decisions"), recordedIntent=row.get("intent"))
        if not info["intent"]:
            info.update(intent=row.get("intent", sections[0]["intent"]), source=str(path))
    require(isinstance(window, list) and len(window) == 2 and seconds(window[0]) < seconds(window[1]), "需要乐句工程秒窗")
    if info["style"] is None and info["intent"] in ("试探", "坚定"):
        info["style"] = info["intent"]
    require(info["style"] in (None, "试探", "坚定"), "style 只接受试探或坚定，其他句意写 intent")
    if job.get("locked"):
        blocks.append("工程已锁")
    dimension = job.get("dimension", "F0")
    if "frozen" in job or dimension != "F0":
        mode_names = performance.names(modes)
        if job.get("voice"):
            mode_names.update(performance.names(job["voice"].get("conditions", {}).get("modes", [])))
        # Apply job restrictions after replay, never change historical trial keys.
        frozen.update(performance.names(job.get("frozen", [])))
        effective, _ = performance.protections({"frozen": sorted(frozen)}, mode_names)
        try:
            performance.check_transfer(dimension, effective)
        except ValueError as exc:
            blocks.append(str(exc))
    info["frozen"] = sorted(frozen)
    return window, info


def evidence(root, job, doc, warnings, *, capture=None):
    phones, audio = {}, None
    for key in ("phones", "audio"):
        item = job.get(key)
        if item is None:
            warnings.append("缺音素时间表" if key == "phones" else "未提供单轨干声 F0")
            continue
        if (item.get("version"), item.get("track")) != (job["version"], job["track"]):
            warnings.append(key + " 版本或轨道不符")
            continue
        if key == "phones":
            phones = vocal_events.active_phones(doc, read(root / item["file"]), item["track"], capture=capture)
            if not phones:
                warnings.append("所选轨没有音素边界")
        elif item.get("source") == "dry":
            audio = f0_gestures.dry(read(root / item["file"]), item["origin"],
                                    item.get("step", .01), item.get("threshold", .35))
        else:
            warnings.append("不能将混音、叠唱或分离残留当作独唱")
    return phones, audio


def prepares_upward(p):
    return not p.ornament and (p.note.leap or 0) >= 4


def milestones(doc, parts, p, job, info, window, approach):
    n = p.note
    tail, after = p, None
    for q in parts:
        if q.note.onset <= n.onset:
            continue
        if not q.tied or q.event != p.event or q.note.chord != n.chord or (p.vowels and not q.vowels):
            after = q
            break
        tail = q
    entry = p.vowels[0][1] if p.vowels else n.sounding[0]
    end = tail.vowels[-1][2] if tail.vowels else tail.note.sounding[1]
    stops = [end, window[1]]
    if "answer" in job:
        stops.append(seconds(job["answer"]))
    if after:
        stops.append(after.vowels[0][1] if after.vowels else after.note.sounding[0])
    deadline = min(stops)
    beat = n.sounding[0]
    if n.early:
        beat = project_seconds(doc, [score.Meter(doc["meter"], doc["quarter"]).crossed(*n.bounds)])[0]
    anchor = max(entry, beat)
    space = deadline-anchor
    short = space < .20 or len(p.vowels) > 1
    path = "沿原音程进入"
    if p.ornament:
        path = "按实际元音进入" if p.own_vowel else "沿同元音换音，不另起字"
    elif prepares_upward(p):
        path = "从前一元音准备上行"
        if approach and approach["gapMs"]:
            path = "前后元音分开，保护间隔，单看新字入口"
        elif p.vowels and not approach:
            path = "先核前字元音，不预设连滑"
    style = info["style"]
    if short:
        hold, leave = "只保承重元音，省去滑入、尾颤", "给下一口气和接话让位"
    elif style == "试探":
        hold, leave = "先站稳本音，后半松开支撑", "在回答前撤力，不强压低音高"
    elif style == "坚定":
        hold, leave = "站稳本音，保持支撑到尾段", "干净收住，不加尾坠"
    else:
        hold, leave = "回到本音中心，保留已有动势", "保留下一个起声空间"
    if after and tail.note.end == after.note.onset and after.line == p.line and p.line >= 0:
        leave = "接向下一音，不另作句尾" + ("；解决音让轻" if p.tension else "")
    goal = job.get("goal")
    if goal:
        fields(goal, ("metric", "range"))
        lo, hi = goal["range"]
        require(goal["metric"] in vocal_response.UNITS and finite(lo) and finite(hi) and lo <= hi, "不支持此目标或范围")
        require(goal["metric"] not in ("settleMs", "peakToPeakCents") or lo >= 0, "时间或深度不能为负")
    support_end = deadline
    if not short and style == "试探":
        support_end = anchor + space/2
    return dict(onset=n.onset, lastOnset=tail.note.onset, end=end,
                entry=path + ("，提前承重一次" if n.early else "，保留元音落点"),
                hold=hold, exit=leave, anchor=anchor, noteStart=n.seconds[0], deadline=deadline,
                support=[anchor, support_end] if space > 0 else None,
                window=[entry, deadline] if space > 0 else None, short=short,
                basis="元音" if p.vowels else "仅谱面", goal=goal, dimension=job.get("dimension", "F0"))


def check_approach(approach, obs):
    if approach["gapMs"]:
        return "保留", "元音分开，保留新字已有落点；前字蓄势另看，不跨间隙推断滑音"
    span = approach["dry"]
    if span in ("旧元音内", "跨元音"):
        return "保留", f"前一元音已有上行准备（10–90%：{span}），不重复加滑入"
    if span == "新元音内":
        return "待测", "实测滑动在新元音内，与前一元音带起的设计不同；先核对句意"
    if span == "边界未定":
        return "待测", "已测到滑动，字界附近的起势或回稳不足以确认整段归属"
    if span == "未确认滑动" and obs["entry"] == "平入":
        return "保留", "已有落稳依据，未确认可归属的滑动；不据此加滑音"
    return "待测", f"{span}，新字落稳不能证明前一元音带起"


def decision(job, info, p, target, report, profile, profile_error, doc):
    blocked = report["blocks"]
    data = report["observed"]["notes"]
    result = dict(current=None, gap=None, prediction=None,
                  retract="若偏离本音、挤掉下一元音、误动邻字或同窗复测不支持，撤回",
                  question="请听承重是否只发生一次，收尾有没有抢下一句？")

    def finish(status, reason):
        result.update(status=status, reason=reason)
        return result

    if not p:
        return finish("受限" if blocked else "保留", "；".join(blocked) or report["why"])
    item = next(r for r in data if r["onset"] == p.note.onset)
    obs = item["dry"]
    result["current"] = {k: obs[k] for k in ("centerCents", "startCents", "endCents", "settleMs",
                                             "entry", "release", "valid", "total")} if obs else None
    if blocked:
        return finish("受限", "；".join(blocked))
    if target["dimension"] != "F0":
        result["transfer"] = dict(dimension=target["dimension"], window=target["window"],
                                  cue=info["intent"] or target["hold"])
        return finish("保留", f'保留音高，转交{target["dimension"]}：{result["transfer"]["cue"]}')
    if not obs or obs["centerCents"] is None:
        return finish("待测", "需要同版干声及连续稳定元音，不能用 SV 帧补测")
    centers = [r["dry"]["centerCents"] for r in data if r["dry"] and r["dry"]["centerCents"] is not None
               and r["onset"] in report["sameRef"]]
    if len(centers) >= 2 and (min(centers) > 25 or max(centers) < -25):
        return finish("待测", "所见同组中心同向偏移，先核对调音、移调和时钟，不逐字补偿")
    if abs(obs["centerCents"]) > 25:
        return finish("待测", "先核对稳定中心与谱音差异")
    if obs["valid"] != obs["total"] or len(obs["islands"]) != 1:
        return finish("待测", "元音内有缺测或多个有效岛")
    if target["short"]:
        return finish("保留", "空间有限，保护元音及回答，省去附加动作")
    goal = target["goal"]
    if not goal:
        if info["style"] == "坚定" and obs["release"] == "フォール候选":
            return finish("待测", "现有尾坠与干净收声有分歧；先核实是否需要保留这个下行")
        if prepares_upward(p) and item["approach"]:
            status, reason = check_approach(item["approach"], obs)
            if status == "待测":
                result["question"] = "前字带起还是新字才滑入？先保留已有动作作对照，不再叠加。"
            return finish(status, reason)
        return finish("保留", "已有落稳依据，未指定可验证的额外 F0 差距；支撑和语气留待听审")
    if target["lastOnset"] != target["onset"]:
        return finish("待测", "同音延续跨多个谱音，不能用单音响应推算整段")
    metric = goal["metric"]
    val = ((obs["vibrato"] or {}).get("peak_to_peak_cents") if metric == "peakToPeakCents" else obs[metric])
    if val is None:
        return finish("待测", "目标区间未覆盖、周期不足或已归入音间连接")
    lo, hi = goal["range"]
    gap = min(max(val, lo), hi)-val
    result.update(measured=val, gap=gap, unit=vocal_response.UNITS[metric])
    if abs(gap) < 1e-6:
        return finish("保留", "已有动作在目标内，不重复叠加")
    if metric == "settleMs" and lo > 1000*(target["deadline"]-target["window"][0]):
        return finish("受限", "回稳晚于让位时间")
    result["question"] = f"同一元音的 {metric} 能否在不改变中心和下一起声的情况下靠近目标？"
    if not profile:
        return finish("待测", profile_error or "缺同版同条件响应")
    if "version" not in doc and "captureSha256" not in job:
        return finish("待测", "快照缺版本标识，请核对同版采集文件并固定 captureSha256")
    if job.get("reference") != p.ref or job.get("exclusive") is not True or job.get("locked") is not False:
        return finish("受限", "先核对目标引用、未采样轨的共享关系及制作锁")
    try:
        result["prediction"] = vocal_response.predict(job["voice"], profile, p, metric, val, gap, doc)
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as err:
        return finish("待测", f"核对声库响应：{err}")
    return finish("建议", "只验证一个局部因素；不是已合成或已听审的结果")


def analyze(path):
    root, job = path.parent, read(path)
    fields(job, ("capture", "track", "version"),
           ("window", "phrase", "performance", "production", "studio", "take", "intent", "style", "words", "captureSha256",
            "chart", "conflicts", "phones", "vowels", "audio", "answer", "goal", "dimension",
            "voice", "reference", "frozen", "locked", "exclusive"))
    require(all(isinstance(job[k], str) and job[k].strip() for k in ("track", "version")), "轨名和版本不能为空")
    require(job.get("dimension", "F0") in ("F0", "咬字", "声线", "力度", "气息"), "表达维度无效")
    blocks, warnings = [], []
    window, info = context(root, job, blocks)
    snapshot = (root / job["capture"]).read_bytes()
    doc = json.loads(snapshot.decode("utf-8-sig"), object_pairs_hook=unique)
    if "captureSha256" in job and sha256(snapshot).hexdigest() != str(job["captureSha256"]).lower():
        blocks.append("采集文件已变化，请核对版本及 captureSha256")
    if "version" in doc and doc["version"] != job["version"]:
        blocks.append("采集版本与请求不符")
    capture = Capture.from_doc(doc)
    phones, audio = evidence(root, job, doc, warnings, capture=capture)
    parts = vocal_events.locate(doc, job["track"], phones, job.get("vowels", list("aeiou")), capture=capture)
    meter = score.Meter(doc["meter"], doc["quarter"])
    chords, keys = score.chart(root / job["chart"], meter) if "chart" in job else ([], [])
    conflicts = list(job.get("conflicts", []))
    vocal_events.annotate(parts, meter, chords, keys, conflicts)
    words = job.get("words", [])
    stress = (info.get("decisions") or {}).get("stress")
    exact = [p for p in parts if p.note.lyric == stress and not p.silent and not p.ornament
             and window[0] <= p.note.seconds[0] < window[1]]
    if not words and len(exact) == 1:
        words = [dict(onset=exact[0].note.onset, stress="制作记录：" + stress)]
    selected = vocal_events.select(parts, window, words, meter, keys, bool(phones))
    silent = {e["id"] for e in selected["events"] if e["language"].get("unvoiced")}
    for part in parts:
        if part.event in silent:
            part.vowels.clear()
    blocks.extend(vocal_events.guards(doc, parts, window, info["frozen"]))
    if conflicts:
        warnings.append("拍位或和声冲突，停用相关推断：" + "；".join(conflicts))
    if not chords:
        warnings.append("无和弦表，不猜和声功能")
    obs = f0_gestures.measure(doc, parts, audio, clock=capture.clock)
    main = next((e for e in selected["events"] if e["id"] == selected["main"]), None)
    p = next(q for q in parts if q.note.onset == main["anchor"]) if main else None
    approach = next((n["approach"] for n in obs["notes"] if p and n["onset"] == p.note.onset), None)
    target = milestones(doc, parts, p, job, info, window, approach) if p else None
    if p:
        if "reference" in job and p.ref != job["reference"]:
            blocks.append(f"选错引用，当前为 {p.ref}")
        if (not target["window"] or target["window"][0] < window[0] or
                target["end"] > target["deadline"]+1e-6 or
                "answer" in job and job["answer"] < p.note.seconds[1]-1e-6):
            blocks.append("承重音与选区、换气或回答空间冲突")
        if target["goal"]:
            lane = "vibratoEnv" if target["goal"]["metric"] == "peakToPeakCents" else "pitchDelta"
            if lane in info["frozen"] or (p.group.get("curves") or {}).get(lane, {}).get("points"):
                blocks.append(lane + " 冻结或已有曲线")
    pin, profile, error = job.get("voice"), None, None
    if pin:
        try:
            profile = read(root / pin["profile"])
        except (OSError, ValueError, KeyError) as err:
            error = f"固定修订不可用：{err}"
    inputs = [job, doc, info, window, blocks, profile, str(chords), str(keys), str(phones), vars(audio) if audio else None]
    digest = sha256(json.dumps(inputs, sort_keys=True, allow_nan=False).encode()).hexdigest()
    report = dict(selected, schema="sv2-vocal-design/v1", fingerprint=digest, version=job["version"],
                  track=job["track"], window=window, emotion=info, observed=obs, target=target,
                  sources={k: job[k] for k in ("capture", "phones", "audio", "chart", "production", "performance", "take",
                                               "studio", "voice") if k in job},
                  blocks=blocks, warnings=warnings, heard=False,
                  sameRef=[q.note.onset for q in parts if p and q.group is p.group and q.event is not None],
                  invalidatedBy="换工程、选区、歌手、语义、时钟、帧、控制或响应修订后，按引用重新核对")
    report["decision"] = decision(job, info, p, target, report, profile, error, doc)
    return report


def show(report):
    d, target, info = report["decision"], report["target"], report["emotion"]
    lines = [f'{report["version"]} / {report["track"]} / {report["window"]} s / {info["phrase"] or "选句"}']
    if target:
        e = next(e for e in report["events"] if e["id"] == report["main"])
        note = next(n for n in e["music"] if n["onset"] == target["onset"])
        lines.append(f'第 {note["bar"]} 小节 {note["beat"]} 拍「{e["lyric"]}」：{report["why"]}')
        if note["chord"]:
            lines.append(f'承重点：{note["chord"]} / {note["role"]}，{note["kind"]}')
        if info["intent"] and info["style"]:
            lines.append("句意：" + info["intent"])
        obs = next(n for n in report["observed"]["notes"] if n["onset"] == note["onset"])
        approach = obs.get("approach")
        if approach:
            if approach["gapMs"]:
                lines.append(f'前后元音间隔 {approach["gapMs"]:.1f} ms，不能跨接 F0')
            elif approach["dry"]:
                lines.append(f'元音交界 {approach["start"]:.3f} s，干声过渡：{approach["dry"]}')
        for key, name in (("sv", "SV 计算"), ("dry", "干声")):
            x = obs[key]
            bridge = next((b for b in report["observed"]["transitions"][key] if b["right"] == note["onset"]), None)
            detail = "缺测"
            if x:
                detail = f'{x["valid"]}/{x["total"]} 帧，' + "；".join(x["issues"])
                if x["centerCents"] is not None:
                    entry = x["entry"] or ("入口见过渡" if bridge else "入口未定")
                    detail += f' 中心相对谱面 {x["centerCents"]:+.1f} ct，{entry}，{x["release"] or "收声未定"}'
                if x["vibrato"]:
                    detail += f' {x["vibrato"]["hz"]:.2f} Hz，峰峰 {x["vibrato"]["peak_to_peak_cents"]:.1f} ct'
            lines.append(f"{name}：{detail}")
            if x and x["centerCents"] is None and x.get("vowelThirds"):
                values = " / ".join(f'{w["medianCents"]:+.1f}' for w in x["vowelThirds"])
                lines.append(f"{name}元音三等分相对谱音 {values} ct（前、中、后中位数）")
            if x and x.get("firstNearScore"):
                first, last = x["firstNearScore"]
                line = f"{name}首次近谱稳窗 {first:.3f}–{last:.3f} s"
                if note["early"]:
                    line += f'，末帧距承重点 {(last-target["anchor"])*1000:+.1f} ms'
                if x["settleMs"] is not None:
                    line += f'；最长稳定段从元音后 {x["settleMs"]:.1f} ms 起'
                lines.append(line)
            if bridge:
                lines.append(f'{bridge["owner"]}，{bridge["direction"]} 10–90% 用时 {bridge["rise_ms"]:.1f} ms')
        lines.append(f'{info["style"] or info["intent"] or "目标"}：{target["entry"]}；{target["hold"]}；'
                     f'{target["exit"]}，最迟 {target["deadline"]:.3f} s。')
    lines.extend(report["warnings"])
    lines.append(f'{d["status"]}：{d["reason"]}')
    if d["gap"] is not None:
        lines.append(f'{target["goal"]["metric"]}：实测 {d["measured"]:.2f}，距目标 {d["gap"]:+.2f} {d["unit"]}')
    if d["prediction"]:
        pred = d["prediction"]
        lines.append(f'{pred["evidence"]}：{pred["factor"]} 只试相对变化 {pred["change"]:+.3g} {pred["unit"]}；{pred["check"]}')
    lines.extend((d["retract"], "未听审：" + d["question"]))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("--text", action="store_true")
    args = parser.parse_args()
    try:
        report = analyze(args.job)
        print(show(report) if args.text else json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
