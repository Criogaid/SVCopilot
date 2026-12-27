"""用干声和已对齐的单声部参考逐句比较演唱动作。只读，不生成修音曲线。见 docs/prosody.md。"""

import argparse
from itertools import pairwise
from pathlib import Path
from statistics import median

from tools import f0_gestures as f0, score, vocal_events
from tools.audio.report import write
from tools.capture import Capture
from tools.json_records import read, require
from tools.phrase_captions import group_keys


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


def _measure(doc, capture, track, phones, vowels, series, selections):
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
            measured[onset]["timing"] = _timing(timed.get(onset), part, vowels)
    return {label: [(part, measured[part.note.onset]) for part in line] for label, line in lines.items()}


def _acoustics(clip, start, end):
    if clip is None or start < clip.start or end > clip.end:
        return None
    from tools.audio.common import FLOOR, RATE, band_power, db, power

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
    third = len(data) // 3
    if third >= .02*RATE:
        first, last = power(data[:third]), power(data[-third:])
        if min(first, last) > FLOOR:
            result["releaseMinusAttackDb"] = db(last / first)
    return result


def _thirds(obs):
    if obs and obs["vowelThirds"]:
        return [round(w["medianCents"], 1) for w in obs["vowelThirds"]]
    return None


def _voice(part, obs, series, clip):
    result = dict(valid=obs["valid"], expected=obs["total"], vowel=None,
                  medianCents=None, thirdsCents=None, motionCents=None, acoustics=None)
    if not part.own_vowel or len(part.vowels) != 1 or part.partial_vowel or (
            part.note.bounds != (part.note.onset, part.note.end)):
        result["skip"] = "缺少完整独立的单元音"
        return result
    symbol, a, b = part.vowels[0]
    result["vowel"] = [symbol, a, b]
    result["acoustics"] = _acoustics(clip, a, b)
    if clip is not None and result["acoustics"] is None:
        result["skip"] = "音频未覆盖、静音或元音短于 20 ms"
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


def _compare(take, ref, dry, reference, clips, independent):
    part, observed = take
    other, measured = ref
    require(part.note.onset == other.note.onset, "两份音素的谱面定位不一致")
    left = _voice(part, observed["dry"], dry, clips[0])
    right = _voice(other, measured["dry"], reference, clips[1])
    left["timing"] = observed["timing"]
    right["timing"] = measured["timing"] if independent else None
    row = dict(group=part.group["name"], groupId=part.group.get("id"), offset=part.group["offset"],
               index=part.index, lyric=part.note.lyric, onset=part.note.onset, score=part.note.seconds, midi=part.midi,
               svThirdsCents=_thirds(observed["sv"]), dry=left, reference=right,
               laterThanReferenceMs=None, medianGapCents=None, contourGapCents=None, relativeLevelGapDb=None)
    t, u = left["timing"], right["timing"]
    if t and u and t["vowelSymbol"] == u["vowelSymbol"]:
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


def analyze(groups, phones, track, dry_f0, ref_f0, *, version, ref_origin, origin=0., phrases=(),
            ref_phones=None, audio=None, vowels="a e i o u", threshold=.55, ref_threshold=.60):
    doc = read(groups)
    require(version.strip() and doc.get("version", version) == version, "采集版本不符或版本名为空")
    capture = Capture.from_doc(doc)
    timed = read(phones)
    dry = f0.dry(read(dry_f0), origin, .01, threshold)
    ref = f0.dry(read(ref_f0), ref_origin, .01, ref_threshold)
    require(dry.times and ref.times, "F0 表为空")
    symbols = vowels.split()
    require(symbols, "需要元音符号")
    phrases = tuple(phrases)
    if ref_phones:
        require(not Path(phones).samefile(ref_phones), "请提供独立参考音素，借用干声时间窗时省略 --ref-phones")
    left = _measure(doc, capture, track, timed, symbols, dry, phrases)
    right = _measure(doc, capture, track, read(ref_phones) if ref_phones else timed, symbols, ref, phrases)
    clips = (None, None)
    if audio:
        from tools.audio.common import load

        windows = [v for side in (left, right) for line in side.values() for part, _ in line for v in part.vowels]
        if windows:
            start, end = min(v[1] for v in windows), max(v[2] for v in windows)
            clips = tuple(load(path, zero, start-.01, end+.01)
                          for path, zero in zip(audio, (origin, ref_origin), strict=True))
    result = []
    for label, line in left.items():
        rows = [_compare(a, b, dry, ref, clips, ref_phones is not None)
                for a, b in zip(line, right[label], strict=True)]
        result.append(_summarize(label, rows))
    return dict(version=version, track=track, heard=False, timing="separate" if ref_phones else "shared",
                sources=dict(project=doc.get("path"), groups=str(groups), phones=str(phones),
                             dryF0=str(dry_f0), referenceF0=str(ref_f0),
                             referencePhones=str(ref_phones) if ref_phones else None,
                             audio=list(map(str, audio or ())), origin=origin, referenceOrigin=ref_origin,
                             threshold=threshold, referenceThreshold=ref_threshold, vowels=symbols),
                phrases=result)


def show(report):
    mode = ("同一工程时间窗，参考字界未确认" if report["timing"] == "shared" else "两份音素独立定位")
    lines = [f'{report["version"]} / {report["track"]} · {mode} · 未听审']
    for phrase in report["phrases"]:
        a, b = phrase["window"]
        rows = phrase["notes"]
        lines.append(f'{phrase["id"]}  {a:.3f}–{b:.3f} s  共 {len(rows)} 音，'
                     f'元音配对 {phrase["paired"]}，完整三窗 {phrase["contours"]}')
        if phrase["medianGapCents"] is not None:
            lines.append(f'  配对元音音高中位差 {phrase["medianGapCents"]:+.0f} ct（干声减参考）')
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
        if not phrase["contours"]:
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
