"""Compare computed MIDI frames or fit one continuous vowel on its project clock."""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path
from statistics import fmean, median

from tools.capture import Capture
from tools.json_records import require
from tools.project_clock import ProjectClock, finite, validate_seconds

# Use the same precision as the project-time F0 grid. Moving a window to a
# later verse must not change which duration and crossing tests it passes.
TIME_EPS = 1e-9


def _index(doc, capture, groups):
    step = doc["step"]
    require(type(step) is int and step > 0, "step must be positive integer blicks")
    notes = {}
    for gi in groups:
        spans = list(capture.visible(gi))
        if not spans:
            continue
        g = doc["groups"][gi]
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
            if capture.clock:
                capture.clock.frame_times(g)
            else:
                validate_seconds(g["seconds"], count)
        for span in spans:
            n = g["notes"][span.key.index - 1]
            require(finite(n["pitch"]), "expected finite pitch")
            require(finite(n.get("detune", 0)), "expected a finite SV2 detune in cents")
            # 裁剪后可有同谱面起点、同音高而来源不同的片段。旧谱没有 UUID 时不能凭数组顺序跨版配对。
            key = (g["track"], span.onset, n["pitch"], span.key if "id" in g else None)
            require(key not in notes, f"ambiguous note {key}")
            frames = span.frames(step)
            require(frame <= frames.start <= frames.stop <= frame + count, f"incomplete coverage {key}")
            notes[key] = n, g, frames, span
    require(notes, "expected at least one note")
    return notes


def index(doc):
    """保留三元键接口。不同引用的同名槽位只能由 compare 的完整身份区分。"""
    capture = Capture.from_doc(doc)
    notes = _index(doc, capture, range(len(capture.groups)))
    result = {key[:3]: row[:3] for key, row in notes.items()}
    require(len(result) == len(notes), "ambiguous legacy note key")
    return result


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
    a, b = (_index(doc, Capture.from_doc(doc), range(len(doc["groups"]))) for doc in (base, candidate))
    for field in ("tempo", "quarter", "meter"):
        require(base.get(field) == candidate.get(field), f"different {field}")
    step = base["step"]
    require(step == candidate["step"], "different step")
    require(a.keys() == b.keys(), "different track, onset, pitch or source index")
    rows = []
    for key in sorted(a, key=lambda k: (k[0], a[k][3].visible, k[2])):
        note, left, frames, source = a[key]
        other, right, _, target = b[key]
        duration = note["duration"]
        require(duration == other["duration"], f"different duration {key}")
        # The same integer MIDI key can have a different score centre in SV2.
        for field in ("detune", "lyrics", "type"):
            require(note.get(field) == other.get(field), f"different note {field} {key}")
        for field in ("id", "offset", "first", "last", "pitchOffset"):
            require(left.get(field) == right.get(field), f"different reference {field} {key}")
        require(source.seconds == target.seconds, f"different note seconds {key}")
        require(("seconds" in left) == ("seconds" in right), f"one-sided seconds for {key}")
        if "seconds" in left:
            for i in frames:
                if left["seconds"][i - left["frame"]] != right["seconds"][i - right["frame"]]:
                    raise ValueError(f"different seconds at project frame {i} for {key}")
        track, start, pitch, _ = key
        pairs = [(left["f0"][i - left["frame"]], right["f0"][i - right["frame"]]) for i in frames]
        middle = [pair for i, pair in zip(frames, pairs) if duration <= 5 * (i * step - start) < 4 * duration]
        row = {
            "track": track,
            "onset": start,
            "pitch": pitch,
            "detune": note.get("detune"),
            "duration": duration,
            "all": stats(pairs),
            "central": stats(middle),
        }
        if source.visible != (source.onset, source.end):
            row["visible"] = source.visible
            if source.sounding is not None:
                row["sounding"] = source.sounding
        rows.append(row)
    return rows


def project_seconds(doc, positions):
    clock = ProjectClock.from_doc(doc)
    return [clock.seconds(pos) for pos in positions]


def select_window(doc, track, first, last, *, crossing=False):
    if not track or first is None or last is None or not 0 <= first < last:
        raise ValueError("capture requires --track NAME --first BLICK --last BLICK")
    capture = Capture.from_doc(doc)
    matches = []
    for gi, group in enumerate(doc["groups"]):
        if group["track"] != track:
            continue
        spans = sorted(s.visible for s in capture.visible(gi))
        covered = first
        for a, b in spans:
            if a <= covered < b and (crossing or a <= first):
                covered = b
        if covered >= last:
            matches.append(gi)
    require(len(matches) == 1, "window must be inside one unambiguous reference")
    g, step = doc["groups"][matches[0]], doc["step"]
    _index(doc, capture, matches)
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
    require(all(b - a <= 0.04 + TIME_EPS for a, b in pairwise(times)), "seconds must increase with gaps at most 40 ms")
    require(all(finite(p) and p > 0 for p in pitches), "select continuous voiced f0 without zeros")
    return times, pitches


def crossing_times(times, progress):
    """Interpolate one measured movement between two independently established levels."""
    def first_crossing(level):
        i = next((i for i, value in enumerate(progress) if value >= level), None)
        require(i is not None and i > 0, "incomplete pitch transition")
        fraction = (level - progress[i - 1]) / (progress[i] - progress[i - 1])
        return times[i - 1] + fraction * (times[i] - times[i - 1])

    t10, t50, t90 = map(first_crossing, (0.1, 0.5, 0.9))
    # A direct step has interpolated crossings but no measured motion.
    require(any(t10 + TIME_EPS < t < t90 - TIME_EPS for t in times),
            "expected a measured sample inside the 10–90% transition")
    # A flick returning to the starting level and a later slide are two attempts.
    require(all(v >= .1 - 1e-12 for t, v in zip(times, progress) if t > t10 + TIME_EPS),
            "select a single transition without returning to the start")
    return t10, t50, t90


def transition(window, track=None, first=None, last=None):
    times, pitches = samples(window, track, first, last, crossing=True)
    require(times[-1] - times[0] >= 0.2 - TIME_EPS, "select at least 200 ms including both plateaus")
    hold = 0.06 - TIME_EPS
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
    t10, _, t90 = crossing_times(times, progress)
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
    require(span >= 0.6 - TIME_EPS, "select at least 0.6 seconds")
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
    for tick in range(max(60, math.ceil(40 / (span + TIME_EPS))), 181):  # at least two periods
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
