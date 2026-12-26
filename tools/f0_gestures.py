"""Observe SV and dry MIDI on the project clock. No lyrics or style in the fit."""

from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
from math import sqrt
from statistics import fmean, median

from tools import pitch


@dataclass
class Series:
    times: list
    midi: list
    step: list
    periodicity: list

    def cut(self, a, b):
        # Tempo integration and exported timestamps may differ at the last float bit.
        return range(bisect_left(self.times, a-1e-9), bisect_left(self.times, b-1e-9))


def calculated(doc, g):
    if not g.get("f0"):
        return None
    values = g["f0"]
    step, count = g["step"], g["count"]
    pitch.require(len(values) == count and step == doc["step"] and step > 0 and
                  all(pitch.finite(v) and v >= 0 for v in values), "SV 帧或步长不符")
    expected = pitch.project_seconds(doc, ((g["frame"] + i) * step for i in range(count + 1)))
    times = pitch.validate_seconds(g.get("seconds", expected[:-1]), count)
    pitch.require(all(abs(t - u) < 1e-5 for t, u in zip(times, expected)), "SV 帧秒与速度图不符")
    return Series(times, [x or None for x in values], [b-a for a, b in pairwise(expected)], [])


def dry(rows, origin, step, threshold):
    pitch.require(pitch.finite(origin) and pitch.finite(step) and 0 < step <= .04
                  and pitch.finite(threshold) and 0 <= threshold < 1, "干声时钟或周期性门限不符")
    times, values, confidence = [], [], []
    for t, x, q in rows:
        pitch.require(pitch.finite(t) and t >= 0 and (x is None or pitch.finite(x) and x >= 0)
                      and pitch.finite(q) and 0 <= q <= 1, "需要 [WAV秒, MIDI或null, 周期性]")
        times.append(round(origin + t, 9))
        values.append(x if q > threshold and x else None)
        confidence.append(q)
    pitch.validate_seconds(times, len(rows))
    pitch.require(all(b - a >= .5 * step for a, b in pairwise(times)), "干声帧与声明步长不符")
    return Series(times, values, [step] * len(rows), confidence)


def consecutive(s, i, j):
    return i+1 == j and s.times[j] - s.times[i] <= min(.04, s.step[i] * 1.5) + 1e-9


def islands(s, ids):
    groups = []
    for i in ids:
        if s.midi[i] is None:
            continue
        if not groups or not consecutive(s, groups[-1][-1], i):
            groups.append([])
        groups[-1].append(i)
    return groups


def samples(s, ids):
    return {"seconds": [s.times[i] for i in ids], "f0": [s.midi[i] for i in ids]}


def direction(cents):
    return "上行" if cents > 5 else "下行" if cents < -5 else "平"


def link(s, old, new):
    """Measure a single bridge, never joining across an unvoiced interval."""
    if s is None or not old.vowels or not new.vowels:
        return None
    _, a, b = old.vowels[-1]
    _, c, d = new.vowels[0]
    if abs(b-c) > 1e-6 or old.line != new.line:
        return None
    for ids in islands(s, s.cut(max(a, b-.28), min(d, c+.28))):
        if not s.times[ids[0]] < c <= s.times[ids[-1]]:
            continue
        try:
            change = pitch.transition(samples(s, ids))
        except ValueError:
            return None
        # A one-frame step has no measured interior. Interpolation alone cannot
        # establish either the speed of a slide or which vowel carried it.
        if not any(change["t10_s"] < s.times[i] < change["t90_s"] for i in ids):
            return None
        delta = change["end_midi"] - change["start_midi"]
        if abs((new.midi - old.midi) - delta) > .5:
            return None
        if new.ornament:
            owner = "同元音换音"
        elif change["t10_s"] < c - s.step[ids[0]] / 2:
            owner = "旧元音准备"
        elif change["t10_s"] > c + s.step[ids[0]] / 2:
            owner = "新音しゃくり" if delta > 0 else "新音下滑"
        else:
            owner = "边界未定"
        return dict(change, owner=owner, direction=direction(delta*100),
                    left=old.note.onset, right=new.note.onset,
                    window=[s.times[ids[0]], s.times[ids[-1]]], valid=len(ids))
    return None


def trend(t, y):
    tm, ym = fmean(t), fmean(y)
    xx = sum((a-tm)**2 for a in t)
    slope = sum((a-tm)*(b-ym) for a, b in zip(t, y))/xx if xx else 0
    residual = [b-ym-slope*(a-tm) for a, b in zip(t, y)]
    return slope, residual


def oscillation(t, y):
    """Demand repeated alternating extrema as well as a good harmonic fit."""
    if len(t) < 20 or t[-1]-t[0] < .6:
        return None
    peaks = [i for i in range(1, len(y)-1)
             if y[i-1] < y[i] >= y[i+1] or y[i-1] > y[i] <= y[i+1]]
    # First sustained train, not the dip into a note. No fitting across islands.
    trains = []
    for a, b in pairwise(peaks):
        if .04-1e-8 <= t[b]-t[a] <= .19 and abs(y[b]-y[a]) >= 8:
            if not trains or trains[-1][-1] != a:
                trains.append([a])
            trains[-1].append(b)
    if not trains:
        return None
    train = max(trains, key=len)
    if len(train) < 5:
        return None
    half = median(t[j]-t[i] for i, j in pairwise(train))
    start = max(0, bisect_left(t, t[train[0]]-half/2-1e-9))
    last = bisect_left(t, t[train[-1]]+half/2+1e-9)
    times = t[start:last]
    if len(times) < 20 or times[-1]-times[0] < .6:
        return None
    fit = pitch.vibrato({"seconds": times, "f0": [60+x/100 for x in y[start:last]]})
    hz = fit["hz"]
    if not hz or fit["gain"] < .72 or fit["peak_to_peak_cents"] < 12 or hz*fit["seconds"] < 2:
        return None
    if any(abs(2*hz*(t[b]-t[a])-1) > .4 for a, b in pairwise(train)):
        return None
    slope = fit["drift_cents_s"]
    env = [[t[a], t[b], abs(y[b]-y[a]-slope*(t[b]-t[a]))] for a, b in pairwise(train)]
    return dict(fit, window=[times[0], times[-1]], onsetWindow=[t[max(0, start-1)], t[start]],
                envelope=env, confidence="周期与拟合均支持")


def contour(t, y):
    """Times and cents relative to the score for one uninterrupted island."""
    slope, residual = trend(t, y)
    vib = oscillation(t, y)
    out = dict(window=[t[0], t[-1]], frames=len(t), direction=direction(y[-1]-y[0]),
               driftCentsPerS=slope if t[-1]-t[0] >= .06 else None,
               vibrato=vib, platform=None, turn=None, residualRmsCents=None)
    if vib:
        left, right = vib["window"]
        residual = [x for a, x in zip(t, residual) if not left <= a <= right]
        # Residual energy after the harmonic fit, not a second "gesture".
        first, stop = bisect_left(t, left), bisect_left(t, right)+1
        _, inside = trend(t[first:stop], y[first:stop])
        energy = sum(x*x for x in inside)*(1-vib["gain"])
    else:
        energy = 0
    if len(t) >= 3:
        out["residualRmsCents"] = sqrt((sum(x*x for x in residual)+energy)/len(t))
    # Find steady runs independently of absolute tuning. A ramp is not a platform.
    runs = []
    for i, a in enumerate(t):
        j = bisect_left(t, a+.06-1e-9, i)
        if j >= len(t) or vib and t[j] >= vib["window"][0]:
            break
        span = y[i:j+1]
        if max(span)-min(span) <= 14 and abs(span[-1]-span[0]) <= 6:
            if runs and i <= runs[-1][1]:
                runs[-1][1] = j
            else:
                runs.append([i, j])
    if runs:
        i, j = max(runs, key=lambda pair: t[pair[1]]-t[pair[0]])
        center = median(y[i:j+1])
        if max(abs(v-center) for v in y[i:j+1]) <= 25:
            out["platform"] = dict(window=[t[i], t[j]], centerCents=center)
    if not vib and len(t) >= 5:
        k = max(range(len(y)), key=lambda i: abs(residual[i]))
        if 0 < k < len(y)-1 and (y[k]-y[0])*(y[k]-y[-1]) > 0:
            size = min(abs(y[k]-y[0]), abs(y[k]-y[-1]))
            if size >= 25:
                out["turn"] = dict(at=t[k], excursionCents=size, direction=direction(y[k]-y[0]))
    return out


def observe(s, p, incoming=None, outgoing=None, joined=False):
    if s is None:
        return None
    a, b = p.note.seconds
    raw = s.cut(a, b)
    raw_values = [s.midi[i] for i in raw if s.midi[i] is not None]
    out = dict(scoreFrames=len(raw), voicedScoreFrames=len(raw_values),
               scoreWindowMedianMidi=median(raw_values) if raw_values and not p.silent else None,
               islands=[], valid=0, total=0, excluded=Counter(), centerCents=None, startCents=None,
               endCents=None, settleMs=None, entry=None, release=None, vibrato=None, issues=[])
    if not p.vowels:
        out["issues"].append("缺元音边界或非元音，只列谱窗覆盖")
        return out
    spans = []
    for symbol, a, b in p.vowels:
        ids = s.cut(a, b)
        out["total"] += len(ids)
        for i in ids:
            if s.midi[i] is None:
                out["excluded"]["低周期性或无声" if s.periodicity else "SV 无声"] += 1
        for run in islands(s, ids):
            out["valid"] += len(run)
            core = [i for i in run if (not incoming or s.times[i] >= incoming["settled_s"])
                    and (not outgoing or s.times[i] < outgoing["t10_s"])]
            if not core:
                continue
            t = [s.times[i] for i in core]
            y = [(s.midi[i]-p.midi)*100 for i in core]
            shape = contour(t, y)
            shape.update(vowel=symbol, seconds=t, stepRange=[min(s.step[i] for i in core), max(s.step[i] for i in core)])
            if s.periodicity:
                shape["periodicity"] = [s.periodicity[i] for i in core]
            out["islands"].append(shape)
            spans.append((shape, core))
    if not spans:
        out["issues"].append("缺可靠元音帧或只覆盖换音")
        return out
    if len(spans) > 1 or out["valid"] < out["total"]:
        out["issues"].append("分段或缺测，不跨间隙推断")
    shape, core = max(spans, key=lambda pair: pair[0]["window"][1]-pair[0]["window"][0])
    out["vibrato"] = shape["vibrato"]
    if not out["vibrato"]:
        out["issues"].append("未确认连续周期")
    plateau = shape["platform"]
    if not plateau:
        out["issues"].append("无稳定平台")
        return out
    center = out["centerCents"] = plateau["centerCents"]
    first, last = core[0], core[-1]
    a, b = p.vowels[0][1], p.vowels[-1][2]
    if incoming:
        # Reference the single bridge, never label it as another scoop.
        out["settleMs"] = max(0, (incoming["settled_s"]-a)*1000)
    elif not p.ornament and s.times[first]-a <= s.step[first]+1e-8:
        delta = out["startCents"] = (s.midi[first]-p.midi)*100-center
        out["settleMs"] = max(0, (plateau["window"][0]-a)*1000)
        out["entry"] = "しゃくり候选" if delta < -35 else "从上方进入" if delta > 35 else "平入"
    if not joined and not outgoing and b-s.times[last] <= s.step[last]+1e-8:
        vib = shape["vibrato"]
        if not vib or s.times[last] - vib["window"][1] >= .06:
            delta = out["endCents"] = (s.midi[last]-p.midi)*100-center
            out["release"] = "フォール候选" if delta < -35 else "上扬" if delta > 35 else "平收"
    return out


def compare(sv, audio, vowels):
    """One-to-one nearest samples; do not recycle one source for absent frames."""
    if sv is None or audio is None or not vowels:
        return None
    deltas = []
    nsv = naud = 0
    for _, a, b in vowels:
        left, right = sv.cut(a, b), audio.cut(a, b)
        nsv += sum(sv.midi[i] is not None for i in left)
        naud += sum(audio.midi[i] is not None for i in right)
        used = set()
        for i in left:
            if sv.midi[i] is None or not right:
                continue
            t = sv.times[i]
            k = bisect_left(audio.times, t)
            j = min((j for j in (k-1, k) if j in right), key=lambda j: abs(audio.times[j]-t), default=None)
            if (j is not None and j not in used and audio.midi[j] is not None
                    and abs(audio.times[j]-t) <= .5*audio.step[j]+1e-8):
                used.add(j)
                deltas.append((audio.midi[j]-sv.midi[i])*100)
    return dict(pairs=len(deltas), svOnly=nsv-len(deltas), dryOnly=naud-len(deltas),
                dryMinusSvCents=median(deltas) if deltas else None)


def measure(doc, parts, audio):
    sources, bridges, rows = {}, {"sv": [], "dry": []}, []
    for p in parts:
        if p.event is not None and id(p.group) not in sources:
            sources[id(p.group)] = calculated(doc, p.group)
    sv = [sources.get(id(p.group)) for p in parts]
    for i, p in enumerate(parts):
        if p.event is None:
            continue
        row = dict(onset=p.note.onset, midi=p.midi, vowels=p.vowels, comparison=compare(sv[i], audio, p.vowels))
        after = parts[i+1] if i+1 < len(parts) else None
        joined = (after is not None and after.line == p.line and p.line >= 0
                  and (p.note.end == after.note.onset or
                       p.vowels and after.vowels and abs(p.vowels[-1][2]-after.vowels[0][1]) < 1e-6))
        for name, series in (("sv", sv[i]), ("dry", audio)):
            prev = bridges[name][-1] if bridges[name] else None
            incoming = prev if prev and prev["right"] == p.note.onset else None
            outgoing = None
            if joined and after.event is not None and (name == "dry" or p.group is after.group):
                outgoing = link(series, p, after)
                if outgoing:
                    bridges[name].append(outgoing)
            row[name] = observe(series, p, incoming, outgoing, joined)
        rows.append(row)
    return dict(notes=rows, transitions=bridges)
