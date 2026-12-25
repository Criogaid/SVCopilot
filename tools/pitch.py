"""Compare computed MIDI frames or fit one continuous vowel on its project clock."""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path
from statistics import fmean, median


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_seconds(times, count: int):
    if not isinstance(times, list) or len(times) != count or not all(finite(t) for t in times):
        raise ValueError("seconds must contain one finite timestamp per frame")
    require(all(a < b for a, b in pairwise(times)), "seconds must strictly increase")
    return times


def index(doc):
    step = doc["step"]
    require(type(step) is int and step > 0, "step must be positive integer blicks")
    notes = {}
    for g in doc["groups"]:
        frame, count, values = g["frame"], g["count"], g["f0"]
        require(
            type(frame) is int
            and type(count) is int
            and count > 0
            and type(g["step"]) is int
            and g["step"] == step
            and isinstance(values, list)
            and len(values) == count,
            "expected matching step, integer frame and count equal to nonempty f0 length",
        )
        require(all(finite(x) and x >= 0 for x in values), "f0 must be finite nonnegative MIDI")
        require(isinstance(g["track"], str) and g["track"], "track must be a nonempty name")
        if "seconds" in g:
            validate_seconds(g["seconds"], count)
        for n in g["notes"]:
            start, length = n["onset"], n["duration"]
            require(
                type(start) is int and type(length) is int and length > 0 and finite(n["pitch"]),
                "expected integer onset, positive integer duration and finite pitch",
            )
            require(finite(n.get("detune", 0)), "expected a finite SV2 detune in cents")
            key = g["track"], start, n["pitch"]
            require(key not in notes, f"ambiguous note {key}")
            first, stop = -(-start // step), -(-(start + length) // step)
            require(
                frame <= first <= stop <= frame + count
                and g.get("first", start) <= start
                and start + length <= g.get("last", start + length),
                f"incomplete coverage {key}",
            )
            notes[key] = n, g, range(first, stop)
    require(notes, "expected at least one note")
    return notes


def stats(pairs):
    deltas = [100 * (b - a) for a, b in pairs if a and b]
    return {
        "frames": len(pairs),
        "paired": len(deltas),
        "one_sided": sum(bool(a) != bool(b) for a, b in pairs),
        "median_cents": median(deltas) if deltas else None,
        "max_abs_cents": max(map(abs, deltas), default=None),
    }


def compare(base, candidate):
    a, b = index(base), index(candidate)
    for field in ("tempo", "quarter", "meter"):
        require(base.get(field) == candidate.get(field), f"different {field}")
    step = base["step"]
    require(step == candidate["step"], "different step")
    require(a.keys() == b.keys(), "different track, onset or pitch")
    rows = []
    for key in sorted(a):
        note, left, frames = a[key]
        other, right, _ = b[key]
        duration = note["duration"]
        require(duration == other["duration"], f"different duration {key}")
        # The same integer MIDI key can have a different score centre in SV2.
        for field in ("detune", "lyrics", "type"):
            require(note.get(field) == other.get(field), f"different note {field} {key}")
        for field in ("id", "offset", "first", "last", "pitchOffset"):
            require(left.get(field) == right.get(field), f"different reference {field} {key}")
        require(("seconds" in left) == ("seconds" in right), f"one-sided seconds for {key}")
        if "seconds" in left:
            for i in frames:
                if left["seconds"][i - left["frame"]] != right["seconds"][i - right["frame"]]:
                    raise ValueError(f"different seconds at project frame {i} for {key}")
        track, start, pitch = key
        pairs = [(left["f0"][i - left["frame"]], right["f0"][i - right["frame"]]) for i in frames]
        middle = [pair for i, pair in zip(frames, pairs) if duration <= 5 * (i * step - start) < 4 * duration]
        rows.append(
            {
                "track": track,
                "onset": start,
                "pitch": pitch,
                "detune": note.get("detune"),
                "duration": duration,
                "all": stats(pairs),
                "central": stats(middle),
            }
        )
    return rows


def project_seconds(doc, positions):
    quarter, marks = doc.get("quarter"), doc.get("tempo")
    require(
        type(quarter) is int and quarter > 0 and isinstance(marks, list) and marks,
        "expected positive quarter and tempo marks or group seconds",
    )
    changes = []
    for mark in marks:
        start, bpm = mark["position"], mark["bpm"]
        require(
            type(start) is int and (start > changes[-1][0] if changes else start == 0) and finite(bpm) and bpm > 0,
            "tempo must start at 0 and increase with positive bpm",
        )
        changes.append((start, 60 / (quarter * bpm)))
    i = 0
    elapsed = 0
    times = []
    for pos in positions:
        while i + 1 < len(changes) and changes[i + 1][0] <= pos:
            elapsed += (changes[i + 1][0] - changes[i][0]) * changes[i][1]
            i += 1
        times.append(elapsed + (pos - changes[i][0]) * changes[i][1])
    return times


def select_window(doc, track, first, last, *, crossing=False):
    if not track or first is None or last is None or not 0 <= first < last:
        raise ValueError("capture requires --track NAME --first BLICK --last BLICK")
    matches = [
        g
        for g in doc["groups"]
        if g["track"] == track
        and g.get("first", first) <= first
        and last <= g.get("last", last)
        and any(n["onset"] <= first < n["onset"] + n["duration"] for n in g["notes"])
        and any(
            n["onset"] < last <= n["onset"] + n["duration"] and (crossing or n["onset"] <= first) for n in g["notes"]
        )
    ]
    require(len(matches) == 1, "window must be inside one unambiguous reference")
    g, step = matches[0], doc["step"]
    index({"step": step, "groups": matches})
    start = -(-first // step) - g["frame"]
    stop = -(-last // step) - g["frame"]
    if "seconds" in g:
        times = g["seconds"][start:stop]
    else:
        times = project_seconds(doc, ((g["frame"] + i) * step for i in range(start, stop)))
    return {"seconds": times, "f0": g["f0"][start:stop]}


def samples(window, track, first, last, *, crossing=False):
    if "groups" in window:
        window = select_window(window, track, first, last, crossing=crossing)
    else:
        require(track is None and first is None and last is None, "window options require a capture")
    pitches = window["f0"]
    require(isinstance(pitches, list) and len(pitches) >= 2, "f0 must have at least two frames")
    times = validate_seconds(window.get("seconds"), len(pitches))
    require(all(b - a <= 0.04 + 1e-12 for a, b in pairwise(times)), "seconds must increase with gaps at most 40 ms")
    require(all(finite(p) and p > 0 for p in pitches), "select continuous voiced f0 without zeros")
    return times, pitches


def transition(window, track=None, first=None, last=None):
    times, pitches = samples(window, track, first, last, crossing=True)
    require(times[-1] - times[0] >= 0.2, "select at least 200 ms including both plateaus")
    hold = 0.06 - 1e-12
    left = next(i for i, t in enumerate(times) if t - times[0] >= hold)
    right = max(i for i, t in enumerate(times) if times[-1] - t >= hold)
    require(0 < left < right, "select separate plateaus")
    start, end = median(pitches[: left + 1]), median(pitches[right:])
    delta = end - start
    require(abs(delta) >= 0.5, "plateaus must differ by at least 50 cents")
    tolerance = min(0.1, abs(delta) * 0.08)
    for values, level in [(pitches[: left + 1], start), (pitches[right:], end)]:
        require(
            all(abs(v - level) <= tolerance + 1e-12 for v in values),
            "unstable plateau: select a longer steady vowel on each side",
        )

    progress = [(p - start) / delta for p in pitches]

    def first_crossing(level):
        i = next(i for i, value in enumerate(progress) if value >= level)
        fraction = (level - progress[i - 1]) / (progress[i] - progress[i - 1])
        return times[i - 1] + fraction * (times[i] - times[i - 1])

    t10, t90 = first_crossing(0.1), first_crossing(0.9)
    # Use the final continuous in-band run, even if an earlier crossing looked stable.
    settled = 1 + max(i for i, p in enumerate(pitches) if abs(p - end) > tolerance + 1e-12)
    return {
        "frames": len(times),
        "start_midi": start,
        "end_midi": end,
        "t10_s": t10,
        "t90_s": t90,
        "rise_ms": 1000 * (t90 - t10),
        "overshoot_cents": 100 * abs(delta) * max(0, max(progress) - 1),
        "tolerance_cents": 100 * tolerance,
        "settled_s": times[settled],
        "return_after_90_ms": 1000 * (times[settled] - t90),
    }


def vibrato(window, track=None, first=None, last=None):
    times, pitches = samples(window, track, first, last)
    require(len(times) >= 20, "select at least 20 frames")
    span = times[-1] - times[0]
    require(span >= 0.6, "select at least 0.6 seconds")
    center = fmean(times)
    t = [x - center for x in times]

    def dot(x, y):
        return math.fsum(a * b for a, b in zip(x, y))

    # Remove intercept and slope from every column before solving for sine and cosine.
    def detrend(x):
        mean, slope = fmean(x), dot(t, x) / dot(t, t)
        return [a - mean - slope * b for a, b in zip(x, t)], slope

    y, drift = detrend([100 * (p - pitches[0]) for p in pitches])
    energy = dot(y, y)
    result = {
        "frames": len(t),
        "seconds": span,
        "drift_cents_s": drift,
        "hz": None,
        "peak_to_peak_cents": None,
        "gain": None,
    }
    if energy < 1e-12:
        return result
    best = energy
    for tick in range(max(60, math.ceil(40 / span)), 181):  # at least two periods
        omega = math.tau * tick / 20
        s, ds = detrend([math.sin(omega * x) for x in t])
        c, dc = detrend([math.cos(omega * x) for x in t])
        ss, sc, cc = dot(s, s), dot(s, c), dot(c, c)
        sy, cy = dot(s, y), dot(c, y)
        det = ss * cc - sc * sc
        a, b = (sy * cc - cy * sc) / det, (cy * ss - sy * sc) / det
        residual = math.fsum((v - a * u - b * w) ** 2 for v, u, w in zip(y, s, c))
        if residual < best:
            best = residual
            result.update(
                hz=tick / 20,
                peak_to_peak_cents=2 * math.hypot(a, b),
                drift_cents_s=drift - a * ds - b * dc,
                gain=1 - best / energy,
            )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, fn, files in [
        ("compare", compare, ["base", "candidate"]),
        ("vibrato", vibrato, ["window"]),
        ("transition", transition, ["window"]),
    ]:
        sub = commands.add_parser(name)
        for field in files:
            sub.add_argument(field, type=Path)
        if name != "compare":
            sub.add_argument("--track")
            sub.add_argument("--first", type=int)
            sub.add_argument("--last", type=int)
            files.extend(["track", "first", "last"])
        sub.set_defaults(fn=fn, files=files)
    args = parser.parse_args()
    try:
        values = [getattr(args, field) for field in args.files]
        result = args.fn(*(json.loads(v.read_text(encoding="utf-8-sig")) if isinstance(v, Path) else v for v in values))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
