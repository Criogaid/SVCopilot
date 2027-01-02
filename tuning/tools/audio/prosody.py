"""用干声和已对齐的单声部参考逐句比较演唱动作。只读，不生成修音曲线。见 docs/prosody.md。"""

import argparse
from itertools import pairwise
from math import ceil, floor
from pathlib import Path
from statistics import median

from tools import f0_gestures as f0, score, vocal_events
from tools.audio.report import write
from tools.capture import Capture
from tools.json_records import read, require
from tools.phrase_captions import group_keys
from tools.pitch_frames import frames
from tools.production_files import check_states, digest, file_states
from tools.project_clock import TIME_EPS, sample_index


def _phrases(parts, keys, selections):
    # Retain full context for the transition detector, even across a manual selection edge.
    notes = [p.note for p in parts if not p.silent]
    rests = [p.sounding[0] for p in parts if p.silent]
    indexed = {p.note.onset: p for p in parts}
    lines = {}
    for number, phrase in enumerate(score.phrases(notes, rests), 1):
        line = [indexed[n.onset] for n in phrase]
        for p in line:
            p.line = number
        lines[str(number)] = line
    if selections:
        lines = {}
        for label, group, first, last in selections:
            require(all(type(i) in (int, str) for i in (first, last)), "组内序号必须为整数")
            first, last = int(first), int(last)
            require(label.strip() and label not in lines, f"空白或重复的乐句编号 {label!r}")
            line = [p for p in parts if keys[id(p.group)] == group and first <= p.index <= last]
            require(1 <= first <= last and len(line) == last-first+1,
                    f"{group} #{first}–{last} 缺音、静音或超出当前轨道，重名组用 UUID:偏移")
            lines[label] = line
    require(lines, "没有可分析的歌唱乐句")
    for line in lines.values():
        for p in line:
            p.event = p.index
    return lines


def _measure(doc, capture, track, phones, vowels, series, selections, source, origin):
    timed = vocal_events.active_phones(doc, phones, track, capture=capture)
    require(timed, f"没有 {track} 的音素时间")
    parts = vocal_events.locate(doc, track, timed, vowels, capture=capture)
    keys = {id(g): k for g, k in zip(doc["groups"], group_keys(doc["groups"]), strict=True)}
    lines = _phrases(parts, keys, selections)
    observations = f0.measure(doc, parts, series, clock=capture.clock)
    measured = {row["onset"]: row for row in observations["notes"]}
    for part in parts:
        onset = part.note.onset
        if onset in measured:
            syllable = timed.get(onset)
            measured[onset]["phones"] = syllable.phones if syllable else None
            measured[onset]["timing"] = _timing(syllable, part, vowels)
    if source is not None:
        _sounds(source, origin, parts, measured)
    return {label: [(part, measured[part.note.onset]) for part in line] for label, line in lines.items()}


def _whole_vowel(part):
    return (part.own_vowel and len(part.vowels) == 1 and not part.partial_vowel
            and part.note.bounds == (part.note.onset, part.note.end))


def _sounds(source, origin, parts, measured):
    """按实际元音的先后顺序复用短片段，重叠或倒序选句也只测每个字一次。"""
    from tools.audio.common import read_window

    windows = []
    for part in parts:
        row = measured.get(part.note.onset)
        if row is None or not _whole_vowel(part):
            continue
        _, a, b = part.vowels[0]
        row["sound"] = None
        if b <= origin or a >= origin + source.frames/source.rate:
            continue
        # 整文件秒起读，使原采样和 48 kHz 同时落在整帧。留出重采样滤波上下文。
        first, last = max(0, floor(a-origin-.02)), ceil(b-origin+.02)
        # 相邻的字共用最多八秒的缓冲，单个长元音不在中途截断。
        if not windows or first > windows[-1][1] or last-windows[-1][0] > 8:
            windows.append([first, last, []])
        windows[-1][1] = last
        windows[-1][2].append((row, a, b))
    for first, last, notes in windows:
        clip = read_window(source.path, origin, origin+first, origin+last).clip()
        for row, a, b in notes:
            row["sound"] = _acoustics(clip, a, b)


def _acoustics(clip, start, end):
    if clip is None:
        return None
    from tools.audio.common import FLOOR, RATE, band_power, db, power, thirds_power

    if sample_index(start, clip.start, RATE) < 0 or sample_index(end, clip.start, RATE) > len(clip.samples):
        return None

    data = clip.cut(start, end)
    energy = power(data)
    if len(data) < .02*RATE or energy <= FLOOR:
        return None
    result = dict(rmsDb=db(energy), brightnessDb=None, releaseMinusAttackDb=None)
    if len(data) >= 2048:
        bands = band_power(data)
        low, high = bands["80-500"] + bands["500-2k"], bands["2k-5k"]
        if min(low, high) > FLOOR:
            result["brightnessDb"] = db(high / low)
    if parts := thirds_power(data):
        first, _, last = parts
        result["thirdsDb"] = [db(v) if v > FLOOR else None for v in parts]
        if min(first, last) > FLOOR:
            result["releaseMinusAttackDb"] = db(last / first)
    return result


def _thirds(obs):
    if obs and obs["vowelThirds"]:
        return [round(w["medianCents"], 1) for w in obs["vowelThirds"]]
    return None


def _overlap(a, b, weak, origin, rate):
    start = sample_index(a, origin, rate)
    end = sample_index(b, origin, rate)
    return any(start < sample_index(y, origin, rate) and sample_index(x, origin, rate) < end
               for x, y in weak)


def _voice(part, record, series, limit, weak=(), rate=None, origin=0.):
    obs = record["dry"]
    result = dict(valid=obs["valid"], expected=obs["total"], coreFrames=obs["used"], vowel=None,
                  medianCents=None, thirdsCents=None, motionCents=None, acoustics=None)
    if not _whole_vowel(part):
        if part.group_trim:
            head, tail = part.group_trim
            result["groupTrimMs"] = [round(1000*t, 3) for t in part.group_trim]
            edges = [f"{edge} {1000*t:.3f} ms" for edge, t in (("组首", head), ("组尾", tail)) if t]
            result["skip"] = "元音超出引用" + "、".join(edges) + "，只核实字界与窗内帧"
        elif part.note.bounds != (part.note.onset, part.note.end):
            result["skip"] = "谱音被引用裁剪"
        elif part.partial_vowel:
            result["skip"] = "跨音元音，单字归属不明"
        else:
            result["skip"] = "缺少完整独立的单元音"
        return result
    symbol, a, b = part.vowels[0]
    result["vowel"] = [symbol, a, b]
    # relativeDb belongs to the requested phrase, even when phrases share a vowel.
    sound = result["acoustics"] = record["sound"].copy() if record.get("sound") else None
    if weak and _overlap(a, b, weak, origin, rate):
        result["excluded"] = "弱主声，与合并人声核对声部分配"
    elif sound and limit is not None and sound["rmsDb"] < limit:
        result["excluded"] = "相对本轨极弱，复核是否仍是该歌手的声音"
    if "excluded" in result:
        # Keep the measured level for inspection, not a tone or pitch on behalf of the singer.
        result["acoustics"] = {"rmsDb": sound["rmsDb"]} if sound else None
        return result
    if "sound" in record and sound is None:
        result["excluded"] = "音频未覆盖、静音或元音短于 20 ms"
        return result
    if obs["valid"] != obs["total"] or obs["valid"] < 3 or len(obs["islands"]) != 1:
        result["skip"] = "缺帧、低周期性、换音或不足三帧"
        return result
    values = [series.midi[i] for i in series.cut(a, b)]
    if any(abs(v-u) >= 7 for u, v in pairwise(values)):
        result["skip"] = "相邻 F0 跳变过大，复核串音或八度"
        return result
    result["medianCents"] = round((median(values)-part.midi)*100, 1)
    if obs["vibrato"]:
        result["vibrato"] = {k: obs["vibrato"][k] for k in ("hz", "peak_to_peak_cents", "window")}
    thirds = _thirds(obs)
    if thirds is None:
        result["skip"] = "三窗不足或涉及连音过渡"
    else:
        result.update(thirdsCents=thirds, motionCents=round(thirds[-1]-thirds[0], 1))
    return result


def _timing(syllable, part, vowels):
    # A synthesised consonant or frame-rounded vowel can precede a group's first
    # note. Keep the measured boundary even when the F0 window is incomplete.
    if (not syllable or part.silent or syllable.attack_cut or syllable.release_cut
            or part.note.bounds != (part.note.onset, part.note.end)):
        return None
    nuclei = [p for p in syllable.phones if p[0] in vowels and p[2] > p[1]]
    if len(nuclei) != 1:
        return None
    symbol, start, end = nuclei[0]
    a, b = part.note.seconds
    return dict(symbols=[p[0] for p in syllable.phones], vowelSymbol=symbol,
                attackOffsetMs=round(1000*(syllable.start-a), 2),
                vowelOffsetMs=round(1000*(start-a), 2), durationMs=round(1000*(end-start), 2),
                releaseOffsetMs=round(1000*(syllable.end-b), 2))


def _compare(take, ref, dry, reference, ref_origin, support, skip):
    part, observed = take
    other, measured = ref
    require(part.note.onset == other.note.onset, "两份音素的谱面定位不一致")
    left = _voice(part, observed, dry, support["dryLimitDb"])
    right = _voice(other, measured, reference, support["referenceLimitDb"],
                   support["weakLeadProject"], support.get("rate"), ref_origin)
    separate = observed["phones"] != measured["phones"]
    left["timing"] = observed["timing"]
    right["timing"] = measured["timing"] if separate else None
    row = dict(group=part.group["name"], groupId=part.group.get("id"), offset=part.group["offset"],
               index=part.index, lyric=part.note.lyric, onset=part.note.onset, score=part.note.seconds, midi=part.midi,
               svThirdsCents=_thirds(observed["sv"]), dry=left, reference=right, timing="separate" if separate else "shared",
               laterThanReferenceMs=None, medianGapCents=None, contourGapCents=None, relativeLevelGapDb=None)
    if skip:
        row["skip"] = skip
        return row
    if "excluded" in right or "excluded" in left:
        row["skip"] = "声部或电平存疑，保留各自字界，不作对照"
        return row
    t, u = left["timing"], right["timing"]
    if (t and u and t["vowelSymbol"] == u["vowelSymbol"]
            and ("rate" not in support or left["acoustics"] and right["acoustics"])):
        row["laterThanReferenceMs"] = round(t["vowelOffsetMs"]-u["vowelOffsetMs"], 2)
    if not left["vowel"] or not right["vowel"] or left["vowel"][0] != right["vowel"][0]:
        row["skip"] = "不能配对同一元音"
        return row
    if left["medianCents"] is not None and right["medianCents"] is not None:
        row["medianGapCents"] = round(left["medianCents"]-right["medianCents"], 1)
    if left["thirdsCents"] and right["thirdsCents"]:
        # A constant change in register cancels. A middle-only turn remains visible.
        gaps = [x-y for x, y in zip(left["thirdsCents"], right["thirdsCents"], strict=True)]
        row["contourGapCents"] = round(max(gaps)-min(gaps), 1)
    return row


def _summarize(label, rows):
    paired = [r for r in rows if r["medianGapCents"] is not None]
    levels = [r for r in paired if r["dry"]["acoustics"] and r["reference"]["acoustics"]]
    if len(levels) >= 2:
        # Same set of vowels in both medians. A fixed track gain must cancel.
        for key in ("dry", "reference"):
            center = median(r[key]["acoustics"]["rmsDb"] for r in levels)
            for r in levels:
                item = r[key]["acoustics"]
                item["relativeDb"] = round(item["rmsDb"]-center, 2)
        for r in levels:
            r["relativeLevelGapDb"] = round(
                r["dry"]["acoustics"]["relativeDb"]-r["reference"]["acoustics"]["relativeDb"], 2)

    def largest(key):
        candidates = [r for r in rows if r[key]]
        return max(candidates, key=lambda r: abs(r[key]))["onset"] if candidates else None

    return dict(id=label, window=[rows[0]["score"][0], rows[-1]["score"][1]], levelPairs=len(levels),
                paired=len(paired), contours=sum(r["contourGapCents"] is not None for r in rows),
                medianGapCents=round(median(r["medianGapCents"] for r in paired), 1) if paired else None,
                focus={key: largest(key) for key in ("contourGapCents", "relativeLevelGapDb", "laterThanReferenceMs")},
                notes=rows)


def _support(audio, ref_origin, ref_vocals, ref):
    support = dict(dryLimitDb=None, referenceLimitDb=None, weakLeadProject=[], referenceVocals=None)
    if not audio:
        return (None, None), support
    from tools.audio.lead_support import file_ranges, scan

    dry = scan(audio[0])
    lead = scan(audio[1], split=ref_vocals is not None)
    support.update(dryLimitDb=dry.limit_db, referenceLimitDb=lead.limit_db, rate=lead.rate)
    if ref_vocals is not None:
        require(not Path(ref_vocals).samefile(audio[1]), "请提供拆分前的合并人声")
        vocals = scan(ref_vocals, split=True)
        support["referenceVocals"] = dict(file=str(ref_vocals), sha256=digest(Path(ref_vocals)),
                                           distinct=not vocals.same_samples(lead), sameAsDry=vocals.same_samples(dry))
        for span in file_ranges(vocals, lead):
            # 对齐原采样边界后再舍入。提前按文件报告的六位秒裁整可能抹掉下一元音的首帧。
            a, b = (t + ref_origin for t in span)
            support["weakLeadProject"].append([round(a, 9), round(b, 9)])
            for i in ref.cut(a, b):
                ref.midi[i] = None
    return (dry, lead), support


def _identity(tracks, take, ref, same_frames, origin, ref_origin):
    """不同字节不能证明独立录制。没有 WAV 时只报告 F0 的声明或复用情况。"""
    dry, lead = tracks
    same_bytes = take["audioSha256"] == ref["audioSha256"] if dry else None
    same_pcm = (same_bytes or dry.same_samples(lead)) if dry else None
    same_source = (take["sourceSha256"] == ref["sourceSha256"]
                   if "sourceSha256" in take and "sourceSha256" in ref else None)
    skip = None
    if abs(origin-ref_origin) <= TIME_EPS or (dry and sample_index(ref_origin, origin, dry.rate) == 0):
        if same_pcm:
            skip = "两侧音频采样相同、起点相同，不推断两次演唱的差异"
        elif same_source:
            skip = "两份 F0 记录同一音源、起点相同，不能独立对照"
        elif same_frames and same_source is None and dry is None:
            skip = "两侧 F0 帧与起点相同，未核实独立音源"
    return dict(sameAudioBytes=same_bytes, samePcm=same_pcm, sameF0Source=same_source,
                sameF0Frames=same_frames, comparisonSkip=skip)


def analyze(groups, phones, track, dry_f0, ref_f0, *, version, ref_origin, origin=0., phrases=(),
            ref_phones=None, audio=None, ref_vocals=None, vowels="a e i o u", threshold=.55, ref_threshold=.60):
    require(audio is None or len(audio) == 2, "--audio 需要两份人声")
    require(ref_vocals is None or audio, "--ref-vocals 需要 --audio 的两份对应人声")
    inputs = dict(groups=groups, phones=phones, dryF0=dry_f0, referenceF0=ref_f0)
    if ref_phones:
        inputs["referencePhones"] = ref_phones
    before = file_states([*inputs.values(), *(audio or ()), ref_vocals])
    doc = read(groups)
    require(version.strip() and doc.get("version", version) == version, "采集版本不符或版本名为空")
    capture = Capture.from_doc(doc)
    timed = read(phones)
    take_rows, take_info = frames(dry_f0, audio[0] if audio else None, full_hop=True)
    ref_rows, ref_info = frames(ref_f0, audio[1] if audio else None, full_hop=True)
    dry = f0.dry(take_rows, origin, .01, threshold)
    ref = f0.dry(ref_rows, ref_origin, .01, ref_threshold)
    require(dry.times and ref.times, "F0 表为空")
    symbols = vowels.split()
    require(symbols, "需要元音符号")
    phrases = tuple(phrases)
    if ref_phones:
        require(not Path(phones).samefile(ref_phones), "请提供独立参考音素，借用干声时间窗时省略 --ref-phones")
    other_timed = read(ref_phones) if ref_phones else timed
    tracks, support = _support(audio, ref_origin, ref_vocals, ref)
    if combined := support["referenceVocals"]:
        combined["sameAudioBytes"] = combined["sha256"] == ref_info["audioSha256"]
    identity = _identity(tracks, take_info, ref_info, take_rows == ref_rows, origin, ref_origin)
    left = _measure(doc, capture, track, timed, symbols, dry, phrases, tracks[0], origin)
    right = _measure(doc, capture, track, other_timed, symbols, ref, phrases, tracks[1], ref_origin)
    result = []
    for label, line in left.items():
        rows = [_compare(a, b, dry, ref, ref_origin, support, identity["comparisonSkip"])
                for a, b in zip(line, right[label], strict=True)]
        result.append(_summarize(label, rows))
    hashes = {k: digest(v) for k, v in inputs.items()}
    check_states(before)
    timing = {row["timing"] for line in result for row in line["notes"]}
    return dict(version=version, track=track, heard=False, timing=timing.pop() if len(timing) == 1 else "mixed",
                sources=dict(project=doc.get("path"), groups=str(groups), phones=str(phones),
                             captureVersion=doc.get("version"), sha256=hashes,
                             dryF0=str(dry_f0), referenceF0=str(ref_f0),
                             dryBinding=take_info, referenceBinding=ref_info, **identity,
                             referencePhones=str(ref_phones) if ref_phones else None,
                             audio=list(map(str, audio or ())), origin=origin, referenceOrigin=ref_origin,
                             threshold=threshold, referenceThreshold=ref_threshold, vowels=symbols),
                support=support, phrases=result)


def show(report):
    mode = {"shared": "同一工程时间窗，参考字界未确认", "mixed": "部分字界共用，独立性需核对",
            "separate": "分用两份音素表，独立性需核对"}[report["timing"]]
    lines = [f'{report["version"]} / {report["track"]} · {mode} · 未听审']
    sources = report["sources"]
    if sources.get("comparisonSkip"):
        lines.append(sources["comparisonSkip"] + "。")
    elif sources.get("samePcm") or sources.get("sameF0Source"):
        lines.append("同源不同起点，请确认比较的是不同遍次。")
    elif sources.get("sameF0Frames"):
        lines.append("两侧 F0 帧相同，请核实是否复用了同一份表。")
    if report["support"]["referenceVocals"] is None:
        lines.append("未核对分离前人声。若参考来自分离，补 --ref-vocals 排查弱主声。")
    elif not report["support"]["referenceVocals"]["distinct"]:
        lines.append("合并人声与参考主唱内容相同，不能据此独立核验分离质量。")
    elif report["support"]["referenceVocals"].get("sameAsDry"):
        lines.append("合并人声与干声采样相同，请核实拆分来源，不能据此独立核验分离质量。")
    if report["sources"]["captureVersion"] is None:
        lines.append("采集无版本字段，版本由调用者声明。")
    if not all(report["sources"][k]["matched"] for k in ("dryBinding", "referenceBinding")):
        lines.append("F0 与音源未全部核实，请另查版本、声部和时钟。")
    if not all(report["sources"][k].get("coverage") for k in ("dryBinding", "referenceBinding")):
        lines.append("存在未记录裁片范围的旧 F0 表，核对边缘帧是否属于当前片段。")
    for phrase in report["phrases"]:
        a, b = phrase["window"]
        rows = phrase["notes"]
        lines.append(f'{phrase["id"]}  {a:.3f}–{b:.3f} s  共 {len(rows)} 音，'
                     f'元音配对 {phrase["paired"]}，完整三窗 {phrase["contours"]}')
        for side, name in (("dry", "干声"), ("reference", "参考")):
            trims = [r for r in rows if "groupTrimMs" in r[side]]
            if trims:
                first = trims[0]
                lines.append(f'  {name} {len(trims)} 处组边界，首处 {first["group"]} #{first["index"]} '
                             f'{first[side]["skip"]}。')
            excluded = [r for r in rows if "excluded" in r[side]]
            if excluded:
                r = excluded[0]
                lines.append(f'  {name}排除 {len(excluded)} 处，首处 {r["group"]} #{r["index"]} '
                             f'{r["score"][0]:.3f} s {r[side]["excluded"]}。')
        if phrase["medianGapCents"] is not None:
            lines.append(f'  配对元音全窗中位差 {phrase["medianGapCents"]:+.0f} ct（含过渡，干声减参考）')
        by_onset = {r["onset"]: r for r in rows}
        for key, onset in phrase["focus"].items():
            if onset is None:
                continue
            row = by_onset[onset]
            where = f'  {row["group"]} #{row["index"]} {row["lyric"]} {row["score"][0]:.3f} s'
            if key == "contourGapCents":
                x, y = row["dry"]["motionCents"], row["reference"]["motionCents"]
                lines.append(f'{where}  元音首尾变化 {x:+.0f} / 参考 {y:+.0f} ct，三窗轮廓差 {row[key]:.0f} ct')
                if row[key] < 25:
                    continue
                if abs(x-y) < row[key]/2:
                    lines.append("  先听元音中段的转折，首尾相似也可能有不同的拐点。")
                elif min(abs(x), abs(y)) < 25:
                    lines.append("  一边首尾接近，另一边有起伏。先听元音是贴着音高唱，还是随语气移动。")
                elif x*y < 0:
                    lines.append("  两边的走势方向不同，先核实同字、同声部和起音位置。")
                else:
                    lines.append("  对照这个字的起音高度和收尾方向，保留邻字和鼓点一起听。")
            elif key == "relativeLevelGapDb":
                lines.append(f'{where}  句内相对电平比参考 {row[key]:+.1f} dB')
            else:
                direction = "晚" if row[key] > 0 else "早"
                lines.append(f'{where}  元音比参考{direction} {abs(row[key]):.1f} ms')
        if not phrase["contours"] and not sources.get("comparisonSkip"):
            lines.append("  缺可比的完整轮廓，先查字界、清化、换音或分离残留。")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="同版 groups.json")
    parser.add_argument("phones", type=Path, help="同版 phones.json")
    parser.add_argument("--track", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--dry-f0", type=Path, required=True, help="单轨 CREPE JSON，10 ms 步长")
    parser.add_argument("--ref-f0", type=Path, required=True, help="已对齐的参考独唱 CREPE JSON")
    parser.add_argument("--origin", type=float, default=0., help="干声文件起点对应的工程秒")
    parser.add_argument("--ref-origin", type=float, required=True, help="参考文件起点对应的工程秒，先校时，可为负")
    parser.add_argument("--ref-phones", type=Path, help="同谱、同音素的独立参考字界，已换算为工程秒")
    parser.add_argument("--phrase", dest="phrases", action="append", nargs=4, default=[],
                        metavar=("ID", "GROUP", "FIRST", "LAST"), help="可重复，组内从 1 开始含首尾。省略按谱面分句")
    parser.add_argument("--audio", type=Path, nargs=2, metavar=("DRY", "REFERENCE"), help="补测电平和频带比")
    parser.add_argument("--ref-vocals", type=Path, help="与参考主唱同起点、等长的拆分前合并人声 WAV")
    parser.add_argument("--vowels", default="a e i o u", help="空格分隔的元音符号")
    parser.add_argument("--threshold", type=float, default=.55)
    parser.add_argument("--ref-threshold", type=float, default=.60)
    parser.add_argument("--text", action="store_true", help="在终端显示每句最值得复核的位置")
    parser.add_argument("-o", "--output", type=Path, help="另存新的 JSON 报告")
    options = vars(parser.parse_args())
    output, as_text = options.pop("output"), options.pop("text")
    try:
        report = analyze(**options)
        if output or not as_text:
            write(report, output)
        if as_text:
            print(show(report))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, ImportError) as exc:
        parser.exit(2, f"分析失败，{exc}\n")


if __name__ == "__main__":
    main()
