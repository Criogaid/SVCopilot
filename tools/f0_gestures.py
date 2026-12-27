"""Observe SV and dry MIDI on the project clock. No lyrics or style in the fit."""

from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
from math import ceil, sqrt
from statistics import fmean, median

from tools import pitch
from tools.project_clock import ProjectClock


@dataclass
class Series:
    times: list
    midi: list
    step: list
    periodicity: list
    hop: float | None = None  # WAV clock only; SV uses its variable tempo grid
    grid: list | None = None

    def cut(self, a, b):
        # Tempo integration and exported timestamps may differ at the last float bit.
        return range(bisect_left(self.times, a-1e-9), bisect_left(self.times, b-1e-9))

    def expected(self, a, b):
        if self.grid:
            def frame(t):
                i = max(0, bisect_right(self.grid, t, key=lambda m: m[0])-1)
                mark, index, dt = self.grid[i]
                return ceil(index + (t-mark-1e-9)/dt)

            return frame(b)-frame(a)
        if self.hop is None:
            return len(self.cut(a, b))
        # Extend the measured grid in both directions, even for a truncated clip.
        phase = self.times[0] if self.times else a
        return ceil((b-phase-1e-9)/self.hop) - ceil((a-phase-1e-9)/self.hop)


def calculated(doc, g, *, clock=None):
    if not g.get("f0"):
        return None
    values = g["f0"]
    step, count = g["step"], g["count"]
    pitch.require(len(values) == count and step == doc["step"] and step > 0 and
                  all(pitch.finite(v) and v >= 0 for v in values), "SV 帧或步长不符")
    clock = clock or ProjectClock.from_doc(doc)
    times = clock.frame_times(g)
    end = clock.seconds((g["frame"] + count) * step)
    grid = [(m.time, m.blick / step, step / m.blicks_per_second) for m in clock.marks]
    return Series(times, [x or None for x in values], [b-a for a, b in pairwise([*times, end])], [], grid=grid)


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
    pitch.require(all(b-a >= .5*step for a, b in pairwise(times)) and
                  all(abs(t-times[0]-round((t-times[0])/step)*step) <= 1e-9 for t in times),
                  "干声帧与声明步长不符")
    return Series(times, values, [step] * len(rows), confidence, step)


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


def bridge_window(old, new):
    _, a, b = old.vowels[-1]
    _, c, d = new.vowels[0]
    return max(a, b-.28), min(d, c+.28)


def approach(s, old, new, change):
    """Describe vowel contact and the extent of an already assigned dry movement.

    The owner of the first 10% crossing alone cannot say where the slide ends.
    Without a fit, report lost coverage separately from a fully sampled jump.
    """
    if (old.line < 0 or old.line != new.line or not old.vowels or not new.vowels
            or new.ornament and not new.own_vowel):
        return None
    end, start = old.vowels[-1][2], new.vowels[0][1]
    gap = round((start-end)*1000, 6) if start-end > 1e-6 else 0
    row = dict(left=old.note.onset, oldEnd=end, start=start, gapMs=gap, dry=None)
    if gap or s is None:
        return row
    if change:
        half = s.hop/2
        # A brief early 90% crossing can precede a second approach on the
        # new vowel. Claim an old-vowel arrival only if it has also settled.
        if change["t90_s"] < start-half and change["settled_s"] < start-1e-9:
            row["dry"] = "旧元音内"
        elif change["t10_s"] > start+half:
            row["dry"] = "新元音内"
        elif change["t10_s"] < start-half and change["t90_s"] > start+half:
            row["dry"] = "跨元音"
        else:
            row["dry"] = "边界未定"
    else:
        a, b = bridge_window(old, new)
        ids = s.cut(a, b)
        full = (ids and s.times[ids[0]] < start <= s.times[ids[-1]] and
                len(ids) == s.expected(a, b) and all(s.midi[i] is not None for i in ids))
        row["dry"] = "未确认滑动" if full else "临界窗缺测"
    return row


def link(s, old, new):
    """Measure a single bridge, never joining across an unvoiced interval."""
    if s is None or not old.vowels or not new.vowels:
        return None
    c = new.vowels[0][1]
    if abs(old.vowels[-1][2]-c) > 1e-6 or old.line != new.line:
        return None
    for ids in islands(s, s.cut(*bridge_window(old, new))):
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
        # After a retreat below 10%, the first crossing may describe a flick
        # rather than the start of the actual glide. Don't join the attempts.
        if any((s.midi[i]-change["start_midi"])/delta < .1-1e-12
               for i in ids if s.times[i] > change["t10_s"]):
            return None
        if (abs((new.midi - old.midi) - delta) > .5 or
                abs(change["start_midi"] - old.midi) > .5 or abs(change["end_midi"] - new.midi) > .5):
            return None
        if new.ornament and not new.own_vowel:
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
               vibrato=vib, platform=None, firstNearScore=None, turn=None, residualRmsCents=None)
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
        width, change = max(span)-min(span), abs(span[-1]-span[0])
        # Keep v1 platform/settleMs unchanged. Only the new observation
        # tolerates floating-point roundoff at a decimal cent boundary.
        if (out["firstNearScore"] is None and width <= 14+1e-9 and change <= 6+1e-9
                and max(map(abs, span)) <= 25+1e-9):
            out["firstNearScore"] = [a, t[j]]
        if width <= 14 and change <= 6:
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


def vowel_thirds(s, p):
    """Describe one intact vowel relative to the score, without estimating a pitch centre."""
    _, a, b = p.vowels[0]
    bounds = [a, a+(b-a)/3, a+2*(b-a)/3, b]
    windows = []
    for start, stop in pairwise(bounds):
        indices = s.cut(start, stop)
        if len(indices) < 3:
            return None
        cents = median((s.midi[i]-p.midi)*100 for i in indices)
        windows.append(dict(window=[start, stop], frames=len(indices), medianCents=cents))
    return windows


def observe(s, p, incoming=None, outgoing=None, joined=False):
    if s is None:
        return None
    a, b = p.sounding or p.note.seconds
    raw = s.cut(a, b)
    raw_values = [s.midi[i] for i in raw if s.midi[i] is not None]
    out = dict(scoreFrames=len(raw), voicedScoreFrames=len(raw_values),
               scoreWindowMedianMidi=median(raw_values) if raw_values and not p.silent else None,
               islands=[], valid=0, received=0, total=0, excluded=Counter(), centerCents=None, startCents=None,
               endCents=None, settleMs=None, firstNearScore=None, vowelThirds=None,
               entry=None, release=None, vibrato=None, issues=[])
    if not p.vowels:
        out["issues"].append("缺元音边界或非元音，只列谱窗覆盖")
        return out
    spans = []
    for symbol, a, b in p.vowels:
        ids = s.cut(a, b)
        out["received"] += len(ids)
        out["total"] += s.expected(a, b)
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
            first_near = shape.pop("firstNearScore")
            out["islands"].append(shape)
            spans.append((shape, core, first_near))
    if out["total"] > out["received"]:
        out["excluded"]["时间戳缺失或窗外"] = out["total"]-out["received"]
        out["issues"].append(("干声" if s.hop else "SV") + "未覆盖完整元音")
    if not spans:
        out["issues"].append("缺可靠元音帧或只覆盖换音")
        return out
    if len(spans) > 1 or out["valid"] < out["total"]:
        out["issues"].append("分段或缺测，不跨间隙推断")
    shape, core, first_near = max(spans, key=lambda pair: pair[0]["window"][1]-pair[0]["window"][0])
    if (not incoming and (not p.ornament or p.own_vowel) and len(p.vowels) == len(spans) == 1
            and out["valid"] == out["total"] and p.note.bounds == (p.note.onset, p.note.end)):
        out["firstNearScore"] = first_near
        if not outgoing and not p.partial_vowel and out["received"] == out["valid"]:
            out["vowelThirds"] = vowel_thirds(s, p)
    out["vibrato"] = shape["vibrato"]
    if not out["vibrato"]:
        out["issues"].append("未确认连续周期")
    plateau = shape["platform"]
    if not plateau:
        out["issues"].append("未确认主平台，短窗不代替中心" if out["firstNearScore"] else "无稳定平台")
        return out
    center = out["centerCents"] = plateau["centerCents"]
    first, last = core[0], core[-1]
    a, b = p.vowels[0][1], p.vowels[-1][2]
    if p.note.bounds[0] != p.note.onset:
        out["issues"].append("引用裁掉音头，不判断进入")
    elif incoming:
        # Reference the single bridge, never label it as another scoop.
        out["settleMs"] = max(0, (incoming["settled_s"]-a)*1000)
    elif (not p.ornament or p.own_vowel) and s.times[first]-a < s.step[first]-1e-9:
        delta = out["startCents"] = (s.midi[first]-p.midi)*100-center
        out["settleMs"] = max(0, (plateau["window"][0]-a)*1000)
        out["entry"] = "しゃくり候选" if delta < -35 else "从上方进入" if delta > 35 else "平入"
    if p.note.bounds[1] != p.note.end:
        out["issues"].append("引用裁掉音尾，不判断收音")
    elif not joined and not outgoing and b-s.times[last] <= s.step[last]+1e-8:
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
        pairs = []
        for i in left:
            if sv.midi[i] is None or not right:
                continue
            t = sv.times[i]
            k = bisect_left(audio.times, t)
            for j in (k-1, k):
                if j in right and audio.midi[j] is not None:
                    distance = abs(audio.times[j]-t)
                    if distance <= .5*audio.step[j]+1e-8:
                        # Treat equidistant half-hop ties chronologically. Binary
                        # rounding must not let the later frame steal a match.
                        pairs.append((round(distance, 9), i, j))
        # Reserve exact matches before a faster source can consume them.
        used_sv, used_dry = set(), set()
        for _, i, j in sorted(pairs):
            if i in used_sv or j in used_dry:
                continue
            used_sv.add(i)
            used_dry.add(j)
            deltas.append((audio.midi[j]-sv.midi[i])*100)
    return dict(pairs=len(deltas), svOnly=nsv-len(deltas), dryOnly=naud-len(deltas),
                dryMinusSvCents=median(deltas) if deltas else None)


def joined(left, right):
    return left.line >= 0 and left.line == right.line and (
        left.note.end == right.note.onset or
        left.vowels and right.vowels and abs(left.vowels[-1][2]-right.vowels[0][1]) < 1e-6)


def assign_links(parts, series, edges):
    """Assign movements before trimming any vowel. Overlapping analysis windows
    are fine; overlapping 10–90% intervals on the same movement are not."""
    found = {}
    for i in edges:
        if series[i] is not series[i+1]:
            continue
        change = link(series[i], parts[i], parts[i+1])
        if not change:
            continue
        prev = found.get(i-1)
        if prev and change["t10_s"] < prev["t90_s"] and prev["t10_s"] < change["t90_s"]:
            def fit(k, item):
                pitch_error = (abs(parts[k].midi-item["start_midi"]) +
                               abs(parts[k+1].midi-item["end_midi"]))
                mid = (item["t10_s"]+item["t90_s"])/2
                return pitch_error, abs(mid-parts[k+1].vowels[0][1])

            if fit(i-1, prev) <= fit(i, change):
                continue
            del found[i-1]
        found[i] = change
    return found


def measure(doc, parts, audio, *, clock=None):
    selected = {i for i, p in enumerate(parts) if p.event is not None}
    # Use immediate context on either side; a selection edge is not a breath.
    edges = [i for i, (a, b) in enumerate(pairwise(parts))
             if (i in selected or i+1 in selected) and joined(a, b)]
    sources = {}
    for i in selected:
        g = parts[i].group
        if id(g) not in sources:
            sources[id(g)] = calculated(doc, g, clock=clock)
    sv = [sources.get(id(p.group)) for p in parts]
    signals = {"sv": sv, "dry": [audio]*len(parts)}
    links = {name: assign_links(parts, signal, edges) for name, signal in signals.items()}
    rows = []
    for i in sorted(selected):
        p = parts[i]
        row = dict(onset=p.note.onset, midi=p.midi, vowels=p.vowels, comparison=compare(sv[i], audio, p.vowels))
        row["approach"] = approach(audio, parts[i-1], p, links["dry"].get(i-1)) if i else None
        for name, signal in signals.items():
            actions = links[name]
            row[name] = observe(signal[i], p, actions.get(i-1), actions.get(i),
                                i+1 < len(parts) and joined(p, parts[i+1]))
        rows.append(row)
    return dict(notes=rows, transitions={k: list(v.values()) for k, v in links.items()})
