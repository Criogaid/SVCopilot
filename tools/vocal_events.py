"""Locate one semantic phrase in a capture. Read the score before measuring pitch."""

from collections import defaultdict
from dataclasses import dataclass, field
from itertools import pairwise

from tools import pitch, score
from tools.phrase_review import fields, finite_seconds


@dataclass
class Part:
    group: dict
    index: int  # one-based within the source group
    raw: dict
    note: score.Note
    vowels: list = field(default_factory=list)
    line: int = -1
    event: int | None = None
    resolution: bool = False
    tension: bool = False

    @property
    def midi(self):
        return self.raw["pitch"] + self.raw.get("detune", 0) / 100

    @property
    def ref(self):
        g = self.group
        return {k: g[k] for k in ("track", "id", "offset", "first", "last")}

    @property
    def ornament(self):
        return self.note.lyric in ("-", "+")

    @property
    def silent(self):
        return self.raw.get("type") != "sing" or self.note.lyric in ("", "br", "cl", "sil", "pau", "っ", "ッ")


def locate(doc, track, phones, vowels):
    require_track = [t for t in doc.get("tracks", []) if t["name"] == track]
    pitch.require(len(require_track) <= 1, "轨道重名，不能唯一定位")
    pitch.require(isinstance(vowels, list) and all(isinstance(v, str) and v.strip() for v in vowels)
                  and not set(vowels) & {"cl", "sil", "br", "pau"}, "需要可靠的元音符号列表")
    parts = []
    for g in doc["groups"]:
        if g["track"] != track or g.get("muted"):
            continue
        for i, raw in enumerate(g["notes"], 1):
            a, b = raw["onset"], raw["onset"] + raw["duration"]
            start, end = pitch.project_seconds(doc, [a, b])
            times = (finite_seconds(raw["startSeconds"]), finite_seconds(raw["endSeconds"]))
            pitch.require(b > a and times[0] < times[1] and
                          max(abs(start - times[0]), abs(end - times[1])) < 1e-5, "音符与速度图不一致")
            note = score.Note(track, a, b, times, raw["lyrics"].strip(),
                              round(raw["pitch"] + raw.get("detune", 0) / 100))
            parts.append(Part(g, i, raw, note))
    parts.sort(key=lambda p: p.note.onset)
    pitch.require(parts, f"没有可用轨道 {track}")
    for left, right in pairwise(parts):
        pitch.require(left.note.end <= right.note.onset, f"{track} / {right.note.onset} 重叠，不能当作单声部")
    # Split an extended vowel at each written pitch. Do not invent vowels between phones.
    sustained = []
    for i, p in enumerate(parts):
        syllable = phones.get(p.note.onset)
        if syllable or not p.ornament or not i or parts[i-1].note.end != p.note.onset:
            sustained = [v for v in syllable.phones if v[0] in vowels] if syllable and not p.silent else []
        if p.silent:
            sustained = []
        for symbol, a, b in sustained:
            lo, hi = p.note.seconds
            if not p.ornament:
                lo = a  # actual onset, possibly before the written beat
            if i+1 == len(parts) or not parts[i+1].ornament:
                hi = b
            if max(a, lo) < min(b, hi):
                p.vowels.append((symbol, max(a, lo), min(b, hi)))
    spans = [span for p in parts for span in p.vowels]
    pitch.require(all(a[2] <= b[1]+1e-7 for a, b in pairwise(spans)), "元音重叠，不能唯一确定动作归属")
    return parts


def annotate(parts, meter, chords, keys, conflicts):
    sung = [p for p in parts if not p.silent]
    notes = [p.note for p in sung]
    if score.offgrid(notes, meter):
        conflicts.append("不足三成音头对齐拍或半拍，先核对小节线")
    breaths = [p.note.seconds[0] for p in parts if p.silent]
    index = {p.note.onset: p for p in sung}
    for i, line in enumerate(score.phrases(notes, breaths)):
        score.annotate(line, meter, chords, keys, not conflicts)
        for n in line:
            index[n.onset].line = i
        for a, b in pairwise(line):
            if a.kind in ("挂留（重唱）", "强位，级进离开（倚音类）") and b.kind == "和弦音":
                index[a.onset].tension = index[b.onset].resolution = True


def fact(p, meter, keys):
    n = p.note
    beat = meter.crossed(n.onset, n.end) if n.early else n.onset
    key = score.current(keys, beat) if n.level is not None else None
    function = None
    if key and n.chord:
        chord = score.chord(n.chord)
        root = (chord.root - key[1]) % 12
        if all((tone - key[1]) % 12 in key[2] for tone in chord.tones):
            function = {0: "主", 2: "下属倾向", 5: "下属倾向", 7: "属倾向"}.get(root)
    return dict(ref=p.ref, index=p.index, onset=n.onset, end=n.end, seconds=n.seconds,
                midi=p.midi, lyric=n.lyric, bar=n.bar, beat=n.beat, level=n.level, leap=n.leap,
                early=n.early, weightAt=beat, weight=meter.level(beat) if n.level is not None else None,
                key=key[0] if key else None, degree=n.degree, chord=n.chord, function=function,
                role=n.role, kind=n.kind, later=n.later, tension=p.tension, resolution=p.resolution)


def rank(event, line, language, timed):
    """Musical evidence and explicit word stress; never infer particles from kana."""
    head = line[0]
    notes = event["music"]
    anchor = max(zip(line, notes), key=lambda pair: (
        bool(pair[0].vowels),
        pair[0].tension, pair[0].note.kind not in ("经过", "辅助"),
        pair[0].note.early, pair[1]["weight"] or 0, pair[0].note.beats))
    p, very = anchor
    event["anchor"] = p.note.onset
    event["language"] = language
    cues, against = [], []
    if head.silent or head.ornament or not event["inside"]:
        against.append("气口、闭塞、孤立延音或只读上下文")
    elif language.get("unvoiced") or (timed and not any(x.vowels for x in line)):
        against.append("没有可承重的有声元音")
    eligible = not against
    n = head.note
    baseline = dict(beat=n.level or 0, duration=min(2, sum(x.note.beats for x in line)),
                    leap=int(abs(n.leap or 0) >= 4), weak=-2 if language.get("weak") else 0)
    event.update(baseline=baseline, reasons=cues, against=against)
    if not eligible:
        return None
    if language.get("contrast"):
        cues.append("明确语义转折：" + language["contrast"])
    if language.get("stress"):
        cues.append("指定词重音：" + language["stress"])
    if p.tension:
        cues.append("强位不协和向和弦音解决，重在解决之前")
    if very["early"]:
        cues.append("提前跨强拍" + ("，落在新拍和弦音" if very["kind"] == "和弦音" else "") + "，只发力一次")
    if very["weight"] and very["weight"] >= 2:
        cues.append("强拍支撑")
    if baseline["leap"]:
        cues.append("跳进落点")
    if baseline["duration"] >= 1:
        cues.append("有延展空间")
    if language.get("weak"):
        against.append("标注为轻读")
    if p.note.kind in ("经过", "辅助"):
        against.append(f"{p.note.kind}音连接，不按高度加重")
    if p.resolution and not p.tension:
        against.append("解决应比前音轻")
    explicit = 2 if language.get("contrast") else int(bool(language.get("stress")))
    if (against and not explicit and not p.tension) or not cues:
        return None
    return (explicit, p.tension, bool(very["early"] and very["kind"] == "和弦音"),
            very["weight"] or 0, baseline["leap"], baseline["duration"])


def select(parts, window, words, meter, keys, timed):
    first, last = window
    events, lines = [], []
    labels = {}
    for w in words:
        fields(w, ("onset",), ("word", "stress", "contrast", "weak", "unvoiced"))
        pitch.require(type(w["onset"]) is int and w["onset"] not in labels, "词义定位重复或无效")
        for k in w.keys() & {"word", "stress", "contrast"}:
            pitch.require(isinstance(w[k], str) and w[k].strip(), f"{k} 需要明确说明")
        for k in w.keys() & {"weak", "unvoiced"}:
            pitch.require(type(w[k]) is bool, f"{k} 需要布尔值")
        labels[w["onset"]] = w
    for i, p in enumerate(parts):
        n = p.note
        if p.ornament and not p.silent and lines and parts[i-1].line == p.line and parts[i-1].note.end == n.onset:
            lines[-1].append(p)
        else:
            lines.append([p])
    candidates, by_event = {}, {}
    for line in lines:
        a, b = line[0].note.seconds[0], line[-1].note.seconds[1]
        if b <= first or a >= last:
            continue
        eid = line[0].note.onset
        for p in line:
            p.event = eid
        e = dict(id=eid, lyric=line[0].note.lyric, inside=first <= a and b <= last,
                 music=[fact(p, meter, keys) for p in line])
        priority = rank(e, line, labels.pop(eid, {}), timed)
        if priority is not None:
            candidates[eid] = priority
        events.append(e)
        by_event[eid] = line
    pitch.require(not labels, f"词义须指向本句字头的工程 blick：{list(labels)}")
    highest = max(candidates.values(), default=None)
    best = [k for k, value in candidates.items() if value == highest]
    main = best[0] if len(best) == 1 else None
    why = "同等证据，等词义判定" if best else "没有可独立承重的字"
    for i, e in enumerate(events):
        p = by_event[e["id"]][0]
        if e["id"] == main:
            e["role"] = "主事件"
            why = "；".join(e["reasons"])
        elif p.silent:
            e["role"] = "留白"
        elif not e["inside"] or p.ornament or e["language"].get("unvoiced") or (
                timed and not any(q.vowels for q in by_event[e["id"]])):
            e["role"] = "保护"
        elif p.resolution:
            e["role"] = "解决"
        elif main is not None and i+1 < len(events) and events[i+1]["id"] == main and p.line == by_event[main][0].line:
            e["role"] = "准备"
        else:
            e["role"] = "连接"
    baseline = sorted((e for e in events if e["role"] not in ("保护", "留白")),
                      key=lambda e: -sum(e["baseline"].values()))
    return dict(events=events, main=main, why=why,
                baseline=[{"id": e["id"], "score": sum(e["baseline"].values())} for e in baseline])


def guards(doc, parts, window, frozen):
    refs = defaultdict(list)
    for g in doc["groups"]:
        refs[g["id"]].append({k: g[k] for k in ("track", "offset", "first", "last")})
    reasons = []
    for p in parts:
        if p.event is None:
            continue
        g, n = p.group, p.note
        if n.seconds[0] < window[0] or n.seconds[1] > window[1]:
            reasons.append(f"{n.onset}：字跨选区，只读上下文")
        if not g["first"] <= n.onset < n.end <= g["last"]:
            reasons.append(f"{n.onset}：音符超出引用裁剪")
        if len(refs[g["id"]]) > 1:
            reasons.append(f'{g["id"]} 共享引用：{refs[g["id"]]}')
        if g.get("controls") or g.get("points") or p.raw.get("delta0") or p.raw.get("attr", {}).get("dF0VbrMod"):
            reasons.append(f'{g["id"]} 已有音高控件或曲线')
        if not p.silent and p.raw.get("auto") is False:
            reasons.append(f"{n.onset}：保留手动音高状态")
    if set(frozen) & {"pitch", "all"}:
        reasons.append("音高冻结")
    return list(dict.fromkeys(reasons))
