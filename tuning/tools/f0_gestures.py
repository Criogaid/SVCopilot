"""Observe SV and dry MIDI on the project clock. No lyrics or style in the fit."""

from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise
from math import ceil, isfinite, log2, sqrt
from statistics import fmean, median

from tools import pitch
from tools.project_clock import TIME_EPS, ProjectClock

BRIDGE_RADIUS = .28
STEADY_WIDTH = 14.0  # cents across the whole window
STEADY_EDGE = 6.0  # cents between its two ends
EDGE_PLATEAU = "短平台与持续颤音不在同一高度，不用它估计整字中心"
QUANTIZED_PLATEAU = "短平台夹在相邻的等距选格之间，可能是慢滑，暂不估计音心"


def platform_issue(shape, fallback="未确认稳定平台"):
    """Explain why local evidence was retained without recommending a centre."""
    if "edgePlateau" in shape:
        return EDGE_PLATEAU
    if "quantizedPlateau" in shape:
        return QUANTIZED_PLATEAU
    return fallback


def grid_index(t, phase, hop):
    """First sample on or after t on a fixed project-time grid."""
    return ceil((t-phase-TIME_EPS)/hop)


@dataclass
class Series:
    times: list
    midi: list
    step: list
    periodicity: list
    hop: float | None = None  # WAV clock only; SV uses its variable tempo grid
    grid: list | None = None
    viterbi_bins: tuple | None = None

    def bins(self, ids):
        if self.viterbi_bins is not None and self.hop:
            return [self.viterbi_bins[i] for i in ids]

    def cut(self, a, b):
        # Tempo integration and exported timestamps may differ at the last float bit.
        return range(bisect_left(self.times, a-TIME_EPS), bisect_left(self.times, b-TIME_EPS))

    def expected(self, a, b):
        if self.grid:
            def frame(t):
                i = max(0, bisect_right(self.grid, t, key=lambda m: m[0])-1)
                mark, index, dt = self.grid[i]
                return ceil(index + (t-mark-TIME_EPS)/dt)

            return frame(b)-frame(a)
        if self.hop is None:
            return len(self.cut(a, b))
        # Extend the measured grid in both directions, even for a truncated clip.
        phase = self.times[0] if self.times else a
        return grid_index(b, phase, self.hop) - grid_index(a, phase, self.hop)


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
                  all(abs(t-times[0]-round((t-times[0])/step)*step) <= TIME_EPS for t in times),
                  "干声帧与声明步长不符")
    bins = getattr(rows, "viterbi_bins", None)
    pitch.require(bins is None or (len(bins) == len(rows) and abs(step-.01) <= TIME_EPS),
                  "Viterbi 选格需要原始 10 ms 网格")
    return Series(times, values, [step] * len(rows), confidence, step, viterbi_bins=bins)


def frame_runs(times, steps, valid_indices):
    """Retain both kinds of gaps: an invalid sample and a missing timestamp."""
    groups = []
    previous = None
    for i in valid_indices:
        if (previous is None or i != previous+1
                or times[i]-times[previous] > min(.04, steps[previous]*1.5)+TIME_EPS):
            groups.append([])
        groups[-1].append(i)
        previous = i
    return groups


def islands(s, ids):
    return frame_runs(s.times, s.step, (i for i in ids if s.midi[i] is not None))


def samples(s, ids):
    return {"seconds": [s.times[i] for i in ids], "f0": [s.midi[i] for i in ids]}


def direction(cents):
    return "上行" if cents > 5 else "下行" if cents < -5 else "平"


def bridge_window(old, new):
    _, a, b = old.vowels[-1]
    _, c, d = new.vowels[0]
    return max(a, b-BRIDGE_RADIUS), min(d, c+BRIDGE_RADIUS)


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
    if old.release_cut or new.attack_cut:
        # A reference boundary is neither a measured vowel edge nor a rest.
        return dict(row, gapMs=None, dry="临界窗缺测" if s else None)
    if gap or s is None:
        return row
    if change:
        half = s.hop/2
        # A brief early 90% crossing can precede a second approach on the
        # new vowel. Claim an old-vowel arrival only if it has also settled.
        if change["t90_s"] < start-half-TIME_EPS and change["settled_s"] < start-TIME_EPS:
            row["dry"] = "旧元音内"
        elif change["t10_s"] > start+half+TIME_EPS:
            row["dry"] = "新元音内"
        elif change["t10_s"] < start-half-TIME_EPS and change["t90_s"] > start+half+TIME_EPS:
            row["dry"] = "跨元音"
        else:
            row["dry"] = "边界未定"
    else:
        a, b = bridge_window(old, new)
        ids = s.cut(a, b)
        full = (ids and s.times[ids[0]] < start-TIME_EPS <= s.times[ids[-1]] and
                len(ids) == s.expected(a, b) and all(s.midi[i] is not None for i in ids))
        row["dry"] = "未确认滑动" if full else "临界窗缺测"
    return row


def _mean_step(y, i):
    """Two interior points exactly explained by a three-frame mean of a step.

    Work in frequency (as in CREPE), with rounding error from two MIDI
    observations stored to 0.001 semitone. No smoothing of the input here.
    """
    span = y[i+3]-y[i]
    if not 1 < abs(span) <= 2400:
        return False
    ratio = 2**(span/1200)
    return all(abs(y[i+j]-y[i]-1200*log2(1+j*(ratio-1)/3)) <= .101 for j in (1,2))


def unresolved_step(times, midi, start, end, *, bins=None):
    """A single jump can explain the full dry transition at this resolution."""
    i = bisect_right(times, start+TIME_EPS)
    j = bisect_left(times, end-TIME_EPS)
    if bins is not None:
        # A dip before a jump or an overshoot after it also changes bins
        # twice. Anchor on both flanks, not either excursion at the edge.
        if not 0 < i < j < len(times):
            return True
        low, high = sorted((median(bins[:i]), median(bins[j:])))
        return not any(low < b < high for b in bins[i:j])
    # Older or bare exports without a path: only an exact match.
    return (0 < i and j-i == 2 and j < len(times)
            and _mean_step([p*100 for p in midi[i-1:j+1]], 0))


def _bridge_fit(s, old, new, ids):
    data = samples(s, ids)
    try:
        change = pitch.transition(data)
    except ValueError:
        return None
    bins = s.bins(ids)
    if s.hop and unresolved_step(data["seconds"], data["f0"], change["t10_s"], change["t90_s"], bins=bins):
        return None
    delta = change["end_midi"] - change["start_midi"]
    if (abs((new.midi - old.midi) - delta) > .5 or
            abs(change["start_midi"] - old.midi) > .5 or abs(change["end_midi"] - new.midi) > .5):
        return None
    # A continuous ramp can stay within both median tolerances for 60 ms.
    # Require support on both sides without using the movement itself.
    t, y = data["seconds"], [100*x for x in data["f0"]]
    support = [(i, j) for i, j, steady in steady_windows(t, y, None, decoded=s.hop is not None, bins=bins) if steady]
    if (not support or t[support[0][1]] > change["t10_s"]+TIME_EPS
            or t[support[-1][0]] < change["settled_s"]-TIME_EPS):
        return None
    return change


def _outside_vibrato(s, old, new, ids):
    """Do not fit a transition to one phase of a longer sustained oscillation."""
    start, stop = ids[0], ids[-1]+1
    for part, side in ((old, -1), (new, 0)):
        _, a, b = part.vowels[side]
        if b-a < .6-TIME_EPS:
            continue
        # The bridge itself is too short to detect vibrato. Only the island
        # touching this boundary can constrain it, even if another is longer.
        runs = islands(s, s.cut(a, b))
        if not runs:
            continue
        run = runs[side]
        vib = oscillation([s.times[i] for i in run], [100*(s.midi[i]-part.midi) for i in run])
        if not vib:
            continue
        if part is old:
            start = bisect_right(s.times, vib["window"][1]+TIME_EPS, start, stop)
        else:
            stop = bisect_left(s.times, vib["window"][0]-TIME_EPS, start, stop)
    return range(start, stop)


def link(s, old, new):
    """Measure a single bridge, never joining across an unvoiced interval."""
    if s is None or not old.vowels or not new.vowels or old.release_cut or new.attack_cut:
        return None
    c = new.vowels[0][1]
    if abs(old.vowels[-1][2]-c) > 1e-6 or old.line != new.line:
        return None
    for ids in islands(s, s.cut(*bridge_window(old, new))):
        if not s.times[ids[0]] < c-TIME_EPS <= s.times[ids[-1]]:
            continue
        ids = _outside_vibrato(s, old, new, ids)
        change = _bridge_fit(s, old, new, ids)
        if not change:
            return None
        delta = change["end_midi"] - change["start_midi"]
        if new.ornament and not new.own_vowel:
            owner = "同元音换音"
        elif change["t10_s"] < c - s.step[ids[0]] / 2 - TIME_EPS:
            owner = "旧元音准备"
        elif change["t10_s"] > c + s.step[ids[0]] / 2 + TIME_EPS:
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
    if len(t) < 20 or t[-1]-t[0] < .6-TIME_EPS:
        return None
    # Ignore a small reversal inside one half-cycle when selecting extrema.
    # The frequency and fit still use the unmodified observations.
    peaks, sense = [], None
    for i in range(1, len(y)-1):
        up = y[i-1] < y[i] >= y[i+1]
        if not up and not y[i-1] > y[i] <= y[i+1]:
            continue
        if up == sense:
            if (y[i]-y[peaks[-1]]) * (1 if up else -1) > 0:
                peaks[-1] = i
        elif not peaks or abs(y[i]-y[peaks[-1]]) >= 8-1e-9:
            peaks.append(i)
            sense = up
    # First sustained train, not the dip into a note. No fitting across islands.
    trains = []
    for a, b in pairwise(peaks):
        if .04-TIME_EPS <= t[b]-t[a] <= .19+TIME_EPS and abs(y[b]-y[a]) >= 8-1e-9:
            if not trains or trains[-1][-1] != a:
                trains.append([a])
            trains[-1].append(b)
    if not trains:
        return None
    train = max(trains, key=len)
    if len(train) < 5:
        return None
    # A deep entry or exit can happen in time with the vibrato. Trust a
    # shorter train only if it independently passes all the same checks.
    inner = [y[i] for i in train[2:-2]]
    low, high = min(inner)-25, max(inner)+25
    first = max((j+1 for j in (0, 1) if not low <= y[train[j]] <= high), default=0)
    last = min((j for j in (len(train)-2, len(train)-1) if not low <= y[train[j]] <= high), default=len(train))
    if 5 <= last-first < len(train):
        fit = _fit_train(t, y, train[first:last])
        if fit:
            return fit
    return _fit_train(t, y, train)


def _fit_train(t, y, train):
    half = median(t[j]-t[i] for i, j in pairwise(train))
    # Removing an extreme drop can expose a partial final cycle.
    if abs((t[train[1]]-t[train[0]])/half-1) > .4+1e-9:
        train = train[1:]
    if abs((t[train[-1]]-t[train[-2]])/half-1) > .4+1e-9:
        train = train[:-1]
    if len(train) < 5:
        return None
    start = bisect_left(t, t[train[0]]-half/2-TIME_EPS)
    last = bisect_left(t, t[train[-1]]+half/2+TIME_EPS)
    # A quarter-cycle of padding helps locate onset, unless that padding
    # travels further than an entire typical peak-to-trough excursion.
    swings = [abs(y[j]-y[i]) for i, j in pairwise(train)]
    width = median(swings)
    if any(abs(v-y[train[0]]) > min(width, swings[0])+1e-9 for v in y[start:train[0]]):
        start = train[0]
    if any(abs(v-y[train[-1]]) > min(width, swings[-1])+1e-9 for v in y[train[-1]+1:last]):
        last = train[-1]+1
    times = t[start:last]
    if len(times) < 20 or times[-1]-times[0] < .6-TIME_EPS:
        return None
    fit = pitch.vibrato({"seconds": list(map(float, times)), "f0": [60+float(x)/100 for x in y[start:last]]})
    hz = fit["hz"]
    if not hz or fit["gain"] < .72-1e-9 or fit["peak_to_peak_cents"] < 12-1e-9 or hz*(fit["seconds"]+TIME_EPS) < 2:
        return None
    if any(abs(2*hz*(t[b]-t[a])-1) > .4+1e-9 for a, b in pairwise(train)):
        return None
    slope = fit["drift_cents_s"]
    env = [[t[a], t[b], abs(y[b]-y[a]-slope*(t[b]-t[a]))] for a, b in pairwise(train)]
    return dict(fit, window=[times[0], times[-1]], onsetWindow=[t[max(0, start-1)], t[start]],
                envelope=env, confidence="周期与拟合均支持")


def _moving_steps(t, y, windows):
    """Find near-linear stretches moving farther than a steady window allows.

    Remove the slope through the endpoints. If the residuals fit the same
    narrow band as a hold, a small reversal is not a landing. Otherwise
    split where the slope fits worst, so a shallow drift can flank a glide
    in the same direction. This mask never changes the measured samples.
    """
    # Preserve a full 60 ms hold within one unit of exported MIDI precision
    # (0.001 semitone). The last small step into it still belongs to the glide.
    start, spans = 0, []
    for i, j, width in windows:
        if width <= .1+1e-9:
            if i > start:
                spans.append((start, i))
            start = j
    if start < len(y)-1:
        spans.append((start, len(y)-1))
    def clear_hold(a, b, deviation):
        # The bend away from a single straight ramp must exceed the spread
        # of the putative hold by more than a steady window's end tolerance.
        if t[b]-t[a] < .06-TIME_EPS:
            return False
        part = y[a:b+1]
        return deviation-(max(part)-min(part)) > STEADY_EDGE+1e-9

    moving = set()
    while spans:
        first, last = spans.pop()
        delta = y[last]-y[first]
        slope = delta/(t[last]-t[first])
        low = high = worst = 0.
        split = first
        for i in range(first+1, last):
            error = y[i]-y[first]-slope*(t[i]-t[first])
            low, high = min(low, error), max(high, error)
            if abs(error) > worst+1e-9:
                worst, split = abs(error), i
        if (high-low > STEADY_WIDTH+1e-9 or
                worst > STEADY_EDGE+1e-9 and (clear_hold(first, split, worst) or clear_hold(split, last, worst))):
            spans.extend(((first, split), (split, last)))
        elif abs(delta) > STEADY_WIDTH+1e-9:
            # Endpoints selected as local extremes can sit on opposite sides
            # of one held pitch. Confirm drift over the intervening samples,
            # on the same scale used to test the union of steady windows.
            fitted = trend(t[first:last+1], y[first:last+1])[0] * (t[last]-t[first])
            if abs(fitted) > STEADY_WIDTH+1e-9:
                moving.update(range(first, last))
    # The last sample step of a glide can be smaller than the nominal
    # window tolerance. If it continues the motion and exceeds the entire
    # variation of the remaining window, it is still part of the arrival.
    edges = set()
    for i, j, _ in windows:
        if i-1 in moving and i not in moving and (y[i]-y[i-1])*(y[i+1]-y[i]) > 0:
            tail = y[i+1:j+1]
            if abs(y[i+1]-y[i]) > max(.1, max(tail)-min(tail))+1e-9:
                edges.add(i)
        if j in moving and j-1 not in moving and (y[j+1]-y[j])*(y[j]-y[j-1]) > 0:
            head = y[i:j]
            if abs(y[j]-y[j-1]) > max(.1, max(head)-min(head))+1e-9:
                edges.add(j-1)
    return moving | edges


def _bin_triples(t, y, bins):
    """First sample of each new bin on three successive single-bin steps."""
    if bins is not None:
        steps = [(i, b-a) for i, (a, b) in enumerate(pairwise(bins), 1) if a != b]
        for (a, x), (b, z), (c, w) in zip(steps, steps[1:], steps[2:]):
            if x == z == w and abs(x) == 1:
                yield a, b, c
        return
    # Bare or older exports may carry only the three-frame Hz mean.
    steps = [i for i in range(len(y)-3)
             if abs(t[i+3]-t[i]-.03) <= TIME_EPS and abs(abs(y[i+3]-y[i])-20) <= .101
             and _mean_step(y, i)]
    for a, b, c in zip(steps, steps[1:], steps[2:]):
        if (abs(y[b]-y[a+3]) <= .101 and abs(y[c]-y[b+3]) <= .101
                and abs(abs(y[c+3]-y[a])-60) <= .101):
            yield a+2, b+2, c+2


def _regular_steps(t, y, bins):
    for a, b, c in _bin_triples(t, y, bins):
        spacing = max(t[b]-t[a], t[c]-t[b])
        if min(t[b]-t[a], t[c]-t[b]) >= .8*spacing-TIME_EPS:
            yield a, b, c, spacing


def _staircase(t, y, bins=None):
    """Mask regular steps but allow an independent, longer landing."""
    for a, _, c, spacing in _regular_steps(t, y, bins):
        # Include both interior samples of each three-frame smoothing ramp.
        first, last = max(0, a-2), min(len(t)-1, c+1)
        if t[first]-t[0] <= spacing+TIME_EPS:
            first = 0
        if t[-1]-t[last] <= spacing+TIME_EPS:
            last = len(t)-1
        yield from range(first, last)


def check_adjacent_steps(shape, signal, interval, neighbours):
    """A vowel edge can hide part of a quantized ramp. Never add voiced support.

    Each neighbour is the adjacent vowel interval, () for a known break or
    None if only a cropped label is available. Stop at the first missing frame.
    """
    path = getattr(signal, "viterbi_bins", None)
    plateau = shape["platform"]
    if not plateau or path is None or len(path) != len(signal.times):
        return
    times = signal.times
    first, last = shape["window"]
    start, stop = interval
    left, right = neighbours
    lo, hi = bisect_left(times, first), bisect_right(times, last)
    # A held level is not disqualified by steps in other notes. At least
    # one step must have a full 60 ms of this island on both sides.
    levels = set(path[lo:hi])
    if last-first < .12-TIME_EPS or len(levels) < 2 or None in levels:
        return

    def usable(i, j):
        m = signal.midi[i]
        return (path[i] is not None and m is not None and isfinite(m) and m > 0
                and abs(abs(times[i]-times[j])-.01) <= TIME_EPS)

    a, b = first-BRIDGE_RADIUS, last+BRIDGE_RADIUS+TIME_EPS
    if left is not None:
        a = max(a, left[0]) if left and abs(left[1]-start) <= TIME_EPS else first
    if right is not None:
        b = min(b, right[1]-TIME_EPS) if right and abs(right[0]-stop) <= TIME_EPS else last
    while lo and times[lo-1] >= a-TIME_EPS and usable(lo-1, lo):
        lo -= 1
    while hi < len(times) and times[hi] < b and usable(hi, hi-1):
        hi += 1
    t, bins = times[lo:hi], path[lo:hi]
    for i, j, k, _ in _regular_steps(t, None, bins):
        steps = [float(t[x]) for x in (i, j, k)]
        if (steps[0] <= plateau["window"][0] and steps[2] >= plateau["window"][1]
                and any(first+.06-TIME_EPS <= v <= last-.06+TIME_EPS for v in steps)):
            shape["quantizedPlateau"] = dict(plateau, stepSeconds=steps, binStep=bins[j]-bins[i])
            shape["platform"] = None
            return


def steady_windows(t, y, vib, *, decoded=False, bins=None):
    """Locally narrow windows. A near-score crossing can still be moving."""
    windows = []
    for i, a in enumerate(t):
        j = bisect_left(t, a+.06-TIME_EPS, i)
        if j >= len(t):
            break
        if vib and t[j] >= vib["window"][0]-TIME_EPS and a <= vib["window"][1]+TIME_EPS:
            continue
        span = y[i:j+1]
        width = max(span)-min(span)
        if width <= STEADY_WIDTH+1e-9 and abs(span[-1]-span[0]) <= STEADY_EDGE+1e-9:
            windows.append((i, j, width))
    if not windows:
        return
    moving = _moving_steps(t, y, windows)
    if decoded:
        moving.update(_staircase(t, y, bins))
    for i, j, _ in windows:
        yield i, j, moving.isdisjoint(range(i, j))


def _nearby_plateaus(s, old, new, previous, current):
    """Extra dry support for a fully sampled but unconfirmed contact. Never a link."""
    a, b = bridge_window(old, new)
    contact = new.vowels[0][1]
    if abs(old.vowels[-1][2]-contact) > 1e-6:
        return None
    # Extend the search for support only. Stay on the two adjacent vowels
    # and the single island that contains the complete original window.
    outer = s.cut(max(old.vowels[-1][1], a-BRIDGE_RADIUS), min(new.vowels[0][2], b+BRIDGE_RADIUS))
    inner = s.cut(a, b)
    island = next((run for run in islands(s, outer) if run[0] <= inner[0] and run[-1] >= inner[-1]), None)
    if not island or not previous["islands"] or not current["islands"]:
        return None

    def support(ids, shape):
        # Either side of the search is shorter than the 600 ms vibrato test.
        # Reuse the full contact island, which need not be the longest one.
        lo, hi = shape["window"]
        ids = [i for i in ids if lo <= s.times[i] <= hi]
        t, y = [s.times[i] for i in ids], [100*s.midi[i] for i in ids]
        windows = steady_windows(t, y, shape["vibrato"], decoded=True, bins=s.bins(ids))
        suspect = shape.get("quantizedPlateau")
        return [(ids[i], ids[j]) for i, j, steady in windows if steady
                and (not suspect or t[j] < suspect["window"][0] or t[i] > suspect["window"][1])]

    k = bisect_left(s.times, contact-TIME_EPS)-island[0]
    left = support(island[:k], previous["islands"][-1])
    right = support(island[k:], current["islands"][0])
    if not left or not right:
        return None
    start, stop = left[-1][0], right[0][1]
    if start >= inner[0] and stop <= inner[-1]:
        return None
    fit = _bridge_fit(s, old, new, range(start, stop+1))
    if not fit or fit["t10_s"] < a-TIME_EPS or fit["t90_s"] >= b-TIME_EPS:
        return None
    # A closer plateau must not hide an earlier attempt and return.
    delta = fit["end_midi"]-fit["start_midi"]
    try:
        pitch.crossing_times([s.times[i] for i in inner], [(s.midi[i]-fit["start_midi"])/delta for i in inner])
    except ValueError:
        return None
    return dict(windows=[[s.times[i], s.times[j]] for i, j in (left[-1], right[0])],
                direction=direction(delta*100), start_midi=fit["start_midi"], end_midi=fit["end_midi"],
                t10_s=fit["t10_s"], t90_s=fit["t90_s"], rise_ms=fit["rise_ms"])


def contour(t, y, *, decoded=False, bins=None):
    """Times and cents relative to the score for one uninterrupted island."""
    return contour_windows(t, y, decoded=decoded, bins=bins)[0]


def contour_windows(t, y, *, decoded=False, bins=None):
    """Return the observation and its local windows for attack, bend and release checks."""
    pitch.require(len(t) == len(y) > 0 and all(x is not None and isfinite(x) for x in y)
                  and all(a is not None and isfinite(a) for a in t)
                  and all(0 < b-a <= .04+TIME_EPS for a, b in pairwise(t)),
                  "需要连续的有效帧与严格递增的工程秒，间隔最多 40 ms")
    slope, residual = trend(t, y)
    vib = oscillation(t, y)
    # Preserve actual endpoints and extrema even when the pitch is moving
    # throughout. A small reversal need not qualify as a separate turn.
    landmarks = sorted({0, len(y)-1, min(range(len(y)), key=y.__getitem__),
                         max(range(len(y)), key=y.__getitem__)})
    out = dict(window=[t[0], t[-1]], frames=len(t), direction=direction(y[-1]-y[0]) if len(t) > 1 else None,
               trajectory=[[t[i], round(y[i], 6)] for i in landmarks],
               driftCentsPerS=slope if t[-1]-t[0] >= .06-TIME_EPS else None,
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
    windows = list(steady_windows(t, y, vib, decoded=decoded, bins=bins))
    for i, j, settled in windows:
        if out["firstNearScore"] is None and max(map(abs, y[i:j+1])) <= 25+1e-9:
            out["firstNearScore"] = [t[i], t[j]]
        if not runs or i > runs[-1][-1][1]:
            runs.append([])
        runs[-1].append((i, j, settled))
    # Select the main region before removing gliding edges. If it was
    # moving throughout, a short secondary landing cannot stand in for it.
    main = max(runs, key=lambda run: round(t[run[-1][1]]-t[run[0][0]], 9), default=[])
    # A turn can begin and end on the same pitch. Never fill its moving
    # middle just because the net drift of both ends together is small.
    supported = []
    for i, j, settled in main:
        if not settled:
            continue
        if not supported or i > supported[-1][1]:
            supported.append([i, j])
        else:
            supported[-1][1] = j
    if supported:
        i, j = max(supported, key=lambda bounds: round(t[bounds[1]]-t[bounds[0]], 9))
        center = median(y[i:j+1])
        # Several individually narrow windows can add up to a long slide.
        # Bound the fitted drift of the union by the same local width.
        drift = trend(t[i:j+1], y[i:j+1])[0] * (t[j]-t[i])
        # Net drift can vanish on a slow staircase that returns to its
        # starting pitch. Its sustained windows must also agree locally.
        centers = [median(y[a:b+1]) for a, b, steady in main if steady and i <= a <= b <= j]
        if (abs(drift) <= STEADY_WIDTH+1e-9 and max(centers)-min(centers) <= STEADY_WIDTH+1e-9
                and max(abs(v-center) for v in y[i:j+1]) <= 25+1e-9):
            plateau = dict(window=[t[i], t[j]], centerCents=center)
            if (vib and t[j]-t[i] < right-left-TIME_EPS
                    and (center < min(y[first:stop])-25-1e-9 or center > max(y[first:stop])+25+1e-9)):
                out["edgePlateau"] = plateau
            else:
                out["platform"] = plateau
    if not vib and len(t) >= 5:
        k = max(range(len(y)), key=lambda i: abs(residual[i]))
        if 0 < k < len(y)-1 and (y[k]-y[0])*(y[k]-y[-1]) > 0:
            size = min(abs(y[k]-y[0]), abs(y[k]-y[-1]))
            if size >= 25:
                out["turn"] = dict(at=t[k], excursionCents=size, direction=direction(y[k]-y[0]))
    return out, windows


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


def observe(s, p, incoming=None, outgoing=None, joined=False, *, neighbours=(None, None)):
    if s is None:
        return None
    a, b = p.sounding or p.note.seconds
    raw = s.cut(a, b)
    raw_values = [s.midi[i] for i in raw if s.midi[i] is not None]
    out = dict(scoreFrames=len(raw), voicedScoreFrames=len(raw_values),
               scoreWindowMedianMidi=median(raw_values) if raw_values and not p.silent else None,
               islands=[], valid=0, used=0, received=0, total=0, excluded=Counter(), centerCents=None, startCents=None,
               endCents=None, settleMs=None, firstNearScore=None, vowelThirds=None,
               entry=None, release=None, vibrato=None, issues=[])
    head, tail = p.group_trim or (0., 0.)
    cut_head, cut_tail = p.attack_cut, p.release_cut
    if cut_head:
        out["issues"].append("元音超出引用组首，不判断进入" if head > TIME_EPS else "引用裁掉音头，不判断进入")
    if cut_tail:
        out["issues"].append("元音超出引用组尾，不判断收音" if tail > TIME_EPS else "引用裁掉音尾，不判断收音")
    if not p.vowels:
        out["issues"].append("缺元音边界或非元音，只列谱窗覆盖")
        return out
    spans = []
    left = () if p.non_vowel_edges[0] else neighbours[0]
    right = () if p.non_vowel_edges[1] else neighbours[1]
    for index, (symbol, a, b) in enumerate(p.vowels):
        ids = s.cut(a, b)
        out["received"] += len(ids)
        out["total"] += s.expected(a, b)
        for i in ids:
            if s.midi[i] is None:
                out["excluded"]["低周期性或无声" if s.periodicity else "SV 无声"] += 1
        for run in islands(s, ids):
            out["valid"] += len(run)
            core = [i for i in run if (not incoming or s.times[i] >= incoming["settled_s"]-TIME_EPS)
                    and (not outgoing or s.times[i] < outgoing["t10_s"]-TIME_EPS)]
            if not core:
                continue
            t = [s.times[i] for i in core]
            y = [(s.midi[i]-p.midi)*100 for i in core]
            shape = contour(t, y, decoded=s.hop is not None, bins=s.bins(core))
            if s.hop and s.viterbi_bins is not None:
                # Check the nearest vowel even within a diphthong. The same
                # contact and missing-frame rules apply on either side.
                before = p.vowels[index-1][1:] if index else left
                after = p.vowels[index+1][1:] if index+1 < len(p.vowels) else right
                check_adjacent_steps(shape, s, (a, b),
                                     (() if cut_head or incoming else before,
                                      () if cut_tail or outgoing else after))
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
    shape, core, first_near = max(spans, key=lambda pair: round(pair[0]["window"][1]-pair[0]["window"][0], 9))
    out["used"] = len(core)
    if (not incoming and not p.partial_vowel and (not p.ornament or p.own_vowel) and len(p.vowels) == len(spans) == 1
            and out["valid"] == out["total"] and not cut_head and not cut_tail):
        out["firstNearScore"] = first_near
        if not outgoing and out["received"] == out["valid"]:
            out["vowelThirds"] = vowel_thirds(s, p)
    out["vibrato"] = shape["vibrato"]
    if not out["vibrato"]:
        out["issues"].append("未确认连续周期")
    plateau = shape["platform"]
    if not plateau:
        issue = "未确认主平台，短窗不代替中心" if out["firstNearScore"] else "无稳定平台"
        out["issues"].append(platform_issue(shape, issue))
        return out
    center = out["centerCents"] = plateau["centerCents"]
    first, last = core[0], core[-1]
    a, b = p.vowels[0][1], p.vowels[-1][2]
    if not cut_head and shape["vibrato"] and shape["vibrato"]["window"][0] < plateau["window"][0]:
        out["issues"].append("平台在颤音之后，不从首帧相位推断起音")
    elif not cut_head and incoming:
        # Reference the single bridge, never label it as another scoop.
        if s.expected(max(a, incoming["settled_s"]), s.times[first]) == 0:
            out["settleMs"] = max(0, (incoming["settled_s"]-a)*1000)
    elif not cut_head and (not p.ornament or p.own_vowel) and s.expected(a, s.times[first]) == 0:
        delta = out["startCents"] = (s.midi[first]-p.midi)*100-center
        out["settleMs"] = max(0, (plateau["window"][0]-a)*1000)
        out["entry"] = "しゃくり候选" if delta < -35 else "从上方进入" if delta > 35 else "平入"
    if not cut_tail and not joined and not outgoing and s.expected(s.times[last], b) == 1:
        vib = shape["vibrato"]
        if not vib or s.times[last] - vib["window"][1] >= .06-TIME_EPS:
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
        if (prev and change["t10_s"] < prev["t90_s"]-TIME_EPS
                and prev["t10_s"] < change["t90_s"]-TIME_EPS):
            def fit(k, item):
                pitch_error = (abs(parts[k].midi-item["start_midi"]) +
                               abs(parts[k+1].midi-item["end_midi"]))
                mid = (item["t10_s"]+item["t90_s"])/2
                return pitch_error, round(abs(mid-parts[k+1].vowels[0][1]), 9)

            if fit(i-1, prev) <= fit(i, change):
                continue
            del found[i-1]
        found[i] = change
    return found


def measure(doc, parts, audio, *, clock=None):
    def neighbours(i):
        def adjacent(j, edge):
            if 0 <= j < len(parts):
                p = parts[j]
                if (not p.vowels or p.line != parts[i].line or p.non_vowel_edges[edge]
                        or (p.release_cut if edge else p.attack_cut)):
                    return ()
                return p.vowels[edge][1:]
        return adjacent(i-1, -1), adjacent(i+1, 0)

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
        nearby = neighbours(i)
        for name, signal in signals.items():
            actions = links[name]
            row[name] = observe(signal[i], p, actions.get(i-1), actions.get(i),
                                i+1 < len(parts) and joined(p, parts[i+1]), neighbours=nearby)
        if row["approach"] and row["approach"]["dry"] == "未确认滑动":
            previous = rows[-1]["dry"] if i-1 in selected else observe(
                audio, parts[i-1], joined=True, neighbours=neighbours(i-1))
            evidence = _nearby_plateaus(audio, parts[i-1], p, previous, row["dry"])
            if evidence:
                row["nearbyPlateaus"] = evidence
        rows.append(row)
    return dict(notes=rows, transitions={k: list(v.values()) for k, v in links.items()})
