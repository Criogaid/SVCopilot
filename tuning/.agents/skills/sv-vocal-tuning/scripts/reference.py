"""Compare one aligned solo phrase on a shared project clock. No host or project writes."""

import argparse
import json
import math
import sys
from pathlib import Path
from statistics import fmean, median

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.phrase_audio import SCALE, SR, clip, frame, rms
from tools.production_files import check_states, digest, file_states, identity

HOP = .005
RATE = SR // 8
HALF = 144  # 48 ms at 6 kHz


def pitch(samples, rate=RATE):
    """Normalized autocorrelation. Leave weak or aperiodic windows unvoiced."""
    # Surrounding periodic audio is not evidence in a silent frame.
    mid, radius = len(samples)//2, round(HOP*rate/2)
    cell = samples[mid-radius:mid+radius]
    average = fmean(cell)
    if fmean((s-average)**2 for s in cell) < 1e-8:
        return None
    # Limit smoothing to this 48 ms estimator window. A sharp overtone
    # can otherwise make a multiple the strongest correlation peak.
    samples = [(samples[i-1]+2*samples[i]+samples[i+1])*.25 for i in range(1, len(samples)-1)]
    mean = fmean(samples)
    x = [s - mean for s in samples]
    energy = [0.]
    for s in x:
        energy.append(energy[-1] + s * s)
    if energy[-1] / len(x) < 1e-8:
        return None
    # Test the peak at its fractional lag before comparing with multiples.
    # A shorter period can lie between bins while its double falls on a sample.
    peaks = []
    a = b = 0.
    # An above-range fundamental must compete before its in-range
    # multiples. The first possible interior maximum is at lag two.
    for lag in range(1, int(rate / 80) + 3):
        norm = math.sqrt(energy[-lag-1] * (energy[-1] - energy[lag]))
        c = math.sumprod(x[:-lag], x[lag:]) / norm if norm else 0
        if lag > 2 and a < b >= c:
            delta = .5 * (a - c) / (a - 2*b + c)
            score = min(1., b + .25*(c-a)*delta)
            if score >= .8:
                peaks.append((lag-1+delta, score))
                # No later correlation can disqualify a first peak this high.
                if len(peaks) == 1 and score >= .94:
                    break
        a, b = b, c
    if not peaks:
        return None
    threshold = .94 * max(score for _, score in peaks)
    lag = next(lag for lag, score in peaks if score >= threshold)
    frequency = rate / lag
    if 80 <= frequency <= 850:
        return 6900 + 1200 * math.log2(frequency / 440)
    return None


def snapshot(paths, clocks, origin=0., *, sources=None):
    """Capture all requested PCM windows before estimating the first contour."""
    before = file_states(paths.values())
    if len({identity(p) for p in paths.values()}) != len(paths):
        raise ValueError("参考、基线、独立重渲与候选需要独立文件")
    samples = {}
    for label, path in paths.items():
        times = clocks[label]
        # A/A2/B share the actual sv_render start; a reference has its own file clock.
        source_zero = 0 if label == "reference" else origin
        first = frame(times[0], source_zero) - HALF * 8
        stop = frame(times[-1], source_zero) + HALF * 8
        if first < 0:
            raise ValueError(f"{label} 起点不足，请核对 --origin 和参考时钟")
        samples[label] = clip(path, first, stop)
        if sources is not None:
            sources[label] = dict(path=str(path.resolve()), sha256=digest(path), frames=[first, stop])
    check_states(before)
    return samples


def contour(raw, times, transpose=0, *, origin=0.):
    first = frame(times[0], origin)
    values, levels = [], []
    for t in times:
        # Select the exact stereo frame first. A rate-mapped reference
        # need not land on either decimation grid.
        start = 2 * (frame(t, origin) - first)
        stop = start + 2 * HALF * 8 * 2
        x = [sum(raw[i:i+16]) / (16*SCALE) for i in range(start, stop, 16)]
        fine = [sum(raw[i:i+4]) / (4*SCALE) for i in range(start, stop, 4)]
        cents = pitch(fine, SR // 2)
        values.append(None if cents is None else round(cents + transpose, 2))
        levels.append(10 * math.log10(max(1e-12, math.sumprod(x, x) / len(x))))
    valid = [i for i, value in enumerate(values) if value is not None]
    centre = median(levels[i] for i in valid) if valid else None
    relative = [round(level - centre, 2) if value is not None else None
                for level, value in zip(levels, values, strict=True)]
    level = rms(raw)
    return values, relative, round(20 * math.log10(level), 2) if level else None


def difference(left, right, indices):
    if not indices:
        return None
    delta = [right[0][i] - left[0][i] for i in indices]
    level = [abs(right[1][i] - left[1][i]) for i in indices]
    return {"bias_cents": round(median(delta), 2), "mean_abs_cents": round(fmean(map(abs, delta)), 2),
            "over_semitone_ms": round(1000 * HOP * sum(abs(v) > 100 for v in delta)),
            "mean_abs_relative_db": round(fmean(level), 2)}


def compare(args):
    start, stop = args.range
    origin = getattr(args, "origin", 0.)
    if not all(map(math.isfinite, (start, stop, origin, args.offset, args.rate, args.transpose))):
        raise ValueError("需要有限时间、速率与移调量")
    if not 0 <= start < stop <= 86400 or stop - start > 30 or not .5 <= args.rate <= 2:
        raise ValueError("请核对工程秒与参考速率，每次分析不超过 30 秒")
    if not 0 <= origin <= start:
        raise ValueError("--origin 必须为非负工程秒，且不能晚于分析窗起点")
    if not args.reference and (args.offset or args.transpose or args.rate != 1):
        raise ValueError("参考时钟与移调只适用于参考音频")
    paths = {"A": args.baseline}
    for label, path in (("reference", args.reference), ("A2", args.repeat), ("B", args.candidate)):
        if path:
            paths[label] = path

    # Only sample windows fully contained in this phrase on both clocks.
    margin = HALF / RATE / min(1, args.rate)
    count = 1 + math.floor((stop - start - 2 * margin) / HOP + 1e-8)
    if count < 3:
        raise ValueError("乐句过短，请包含前后文")
    times = [start + margin + i * HOP for i in range(count)]
    ref_times = [args.offset + args.rate * t for t in times]
    clocks = {k: ref_times if k == "reference" else times for k in paths}
    sources = {}
    samples = snapshot(paths, clocks, origin, sources=sources)
    tracks = {}
    summary = {}
    for label, raw in samples.items():
        data = contour(raw, clocks[label], args.transpose if label == "reference" else 0,
                       origin=0 if label == "reference" else origin)
        tracks[label] = data
        valid = [i for i, value in enumerate(data[0]) if value is not None]
        summary[label] = {"voiced_frames": len(valid), "rms_dbfs": data[2]}
        if valid:
            peak = max(valid, key=data[1].__getitem__)
            summary[label].update(first_s=round(times[valid[0]], 6), last_s=round(times[valid[-1]], 6),
                                  peak_s=round(times[peak], 6))
    paired = [i for i in range(count) if all(track[0][i] is not None for track in tracks.values())]
    result = dict(origin=origin, range=[start, stop], frames=count, paired=len(paired), hop_s=HOP,
                  pitchMethod="acf-24k-fractional/v2", summary=summary, differences={}, sources=sources, heard=False)
    if args.reference:
        result["referenceClock"] = dict(offset=args.offset, rate=args.rate, transposeCents=args.transpose)
    for label in ("A", "A2", "B"):
        if label not in tracks:
            continue
        for base in (("reference", "A", "A2") if label == "B" else ("reference", "A")):
            if base in tracks and base != label:
                result["differences"][label + "-" + base] = difference(tracks[base], tracks[label], paired)
    # Preserve common support for the four-way comparison. Also expose the A/A2/B
    # comparison without a weak or silent reference, on one shared dry frame set.
    if "reference" in tracks and len(tracks) >= 3:
        takes = [k for k in tracks if k != "reference"]
        valid = [i for i in range(count) if all(tracks[k][0][i] is not None for k in takes)]
        if len(valid) != len(paired):
            changes = {}
            for i, label in enumerate(takes):
                for base in takes[:i]:
                    changes[label+"-"+base] = difference(tracks[base], tracks[label], valid)
            result["withoutReference"] = dict(paired=len(valid), differences=changes)
    if args.frames:
        result["time_s"] = [round(t, 6) for t in times]
        if args.reference:
            result["reference_s"] = [round(t, 6) for t in ref_times]
        result["contours"] = {label: {"midi_cents": data[0], "relative_db": data[1]}
                              for label, data in tracks.items()}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--range", type=float, nargs=2, required=True, metavar=("START", "STOP"))
    parser.add_argument("--origin", type=float, default=0, help="project second at sample 0 of A/A2/B, not the reference")
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--offset", type=float, default=0, help="reference seconds at project zero")
    parser.add_argument("--rate", type=float, default=1, help="reference seconds per project second")
    parser.add_argument("--transpose", type=float, default=0, help="cents added to the reference")
    parser.add_argument("--repeat", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--frames", action="store_true")
    try:
        print(json.dumps(compare(parser.parse_args()), ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
