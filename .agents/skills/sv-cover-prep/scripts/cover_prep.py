"""Normalize a single UST and optionally check independent accompaniment anchors."""

import argparse
import csv
import hashlib
import json
import math
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

PPQ = 480


def sections(text):
    name = None
    fields = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("[#") and line.endswith("]"):
            if name is not None:
                yield name, fields
            name, fields = line[2:-1], {}
        elif name == "VERSION" and not fields and line.startswith("UST Version"):
            fields["version"] = line
        else:
            key, sep, value = line.partition("=")
            key = key.strip().lower()
            if name is None or not sep or not key or key.startswith("[") or key in fields:
                raise ValueError(f"line {number}: expected a unique key=value in a section")
            fields[key] = value.strip()
    if name is not None:
        yield name, fields


def tempo(value, section):
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        bpm = float(value)
        if 0 < bpm < math.inf:
            return bpm
    raise ValueError(f"{section}: Tempo must be a positive decimal BPM")


def normalize(path, encoding):
    raw = path.read_bytes()
    text = raw.decode(encoding)
    if "\0" in text:
        raise ValueError("UST contains NUL")
    blocks = list(sections(text))
    if blocks and blocks[0][0] == "VERSION":
        blocks.pop(0)
    if len(blocks) < 3 or blocks[0][0] != "SETTING" or blocks[-1] != ("TRACKEND", {}):
        raise ValueError("expected SETTING, numbered notes and empty TRACKEND")
    settings = blocks[0][1]
    if settings.get("tracks", "1") != "1" or settings.keys() & {"resolution", "ppq", "timebase"}:
        raise ValueError("only single-track standard 480 PPQ UST supported")
    bpm = tempo(settings.get("tempo", ""), "SETTING")
    marks = [{"tick": 0, "bpm": bpm}]
    tick = 0
    seconds = 0.0
    notes = []
    for index, (name, fields) in enumerate(blocks[1:-1]):
        if name != f"{index:04d}":
            raise ValueError(f"expected [#{index:04d}], got [#{name}]")
        if fields.keys() & {"delta", "duration", "startpointtick", "onset"}:
            raise ValueError(f"{name}: non-sequential timing unsupported")
        if "tempo" in fields:
            changed = tempo(fields["tempo"], name)
            if tick == 0 and changed != bpm:
                raise ValueError("conflicting Tempo at tick 0")
            if changed != bpm:
                bpm = changed
                marks.append({"tick": tick, "bpm": bpm})
        lyric = fields.get("lyric", "")
        if not lyric or not re.fullmatch("[0-9]+", fields.get("length", "")) or int(fields["length"]) <= 0:
            raise ValueError(f"{name}: expected Lyric and positive integer Length")
        length = int(fields["length"])
        pitch = fields.get("notenum", "")
        if ("notenum" in fields or lyric != "R") and (not re.fullmatch("[0-9]+", pitch) or int(pitch) > 127):
            raise ValueError(f"{name}: expected NoteNum in 0..127")
        end = seconds + length * 60 / (PPQ * bpm)
        if not seconds < end < math.inf:
            raise ValueError(f"{name}: time outside representable range")
        notes.append(
            {
                "id": index,
                "tick": tick,
                "length": length,
                "lyric": lyric,
                "pitch": None if lyric == "R" else int(pitch),
                "start_s": seconds,
                "end_s": end,
            }
        )
        tick += length
        seconds = end
    return {
        "source": path.name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "encoding": encoding,
        "ppq": PPQ,
        "tempos": marks,
        "notes": notes,
    }


def clock_number(text: str) -> Fraction:
    value = Decimal(text)
    if not value.is_finite() or value < 0 or (value and not 0 < float(value) < math.inf):
        raise ValueError("expected a finite nonnegative clock value")
    return Fraction(value)


def check_clock(path: Path, tolerance_ms: str):
    tolerance = clock_number(tolerance_ms)
    if not tolerance:
        raise ValueError("tolerance_ms must be finite and positive")
    anchors: list[tuple[str, Fraction, Fraction]] = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != ["occurrence", "base_s", "ref_s"]:
            raise ValueError("expected occurrence,base_s,ref_s")
        for occurrence, base_text, ref_text in rows:
            base, ref = clock_number(base_text), clock_number(ref_text)
            if not occurrence.strip():
                raise ValueError("expected a nonempty occurrence")
            if anchors and (anchors[-1][1] >= base or anchors[-1][2] >= ref):
                raise ValueError("both clocks must increase strictly")
            anchors.append((occurrence, base, ref))
    if len(anchors) < 4:
        raise ValueError("need two endpoints and at least two independent checks")
    # Keep the endpoint fit and inclusive tolerance test exact, even for repeating rates.
    _, base_start, ref_start = anchors[0]
    _, base_end, ref_end = anchors[-1]
    rate = (ref_end - ref_start) / (base_end - base_start)
    offset = ref_start - rate * base_start
    if not 0 < float(rate) < math.inf:
        raise ValueError("invalid clock mapping")
    points = []
    passed = True
    for i, (occurrence, base, ref) in enumerate(anchors):
        residual = 1000 * (ref - (offset + rate * base))
        role = "fit" if i in (0, len(anchors) - 1) else "check"
        if role == "check" and abs(residual) > tolerance:
            passed = False
        points.append(
            {
                "occurrence": occurrence,
                "base_s": float(base),
                "ref_s": float(ref),
                "role": role,
                "raw_ms": float(1000 * (ref - base)),
                "residual_ms": float(residual),
            }
        )
    return {
        "offset_s": float(offset),
        "rate": float(rate),
        "tolerance_ms": float(tolerance),
        "passed": passed,
        "points": points,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ust", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--encoding", choices=["cp932", "utf-8-sig"], required=True)
    parser.add_argument("--anchors", type=Path)
    parser.add_argument("--tolerance-ms")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".json" or ":" in args.output.name:
        parser.error("output must be a new .json file")
    if (args.anchors is None) != (args.tolerance_ms is None):
        parser.error("supply --anchors and --tolerance-ms together")
    try:
        score = normalize(args.ust, args.encoding)
        clock = check_clock(args.anchors, args.tolerance_ms) if args.anchors else None
        report = {**score, "clock": clock} if clock else score
        data = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(data + "\n")
    except (OSError, ValueError, ArithmeticError, csv.Error) as error:
        parser.error(str(error))
    if clock and not clock["passed"]:
        parser.exit(1, "clock mismatch: report written, do not apply mapping\n")


if __name__ == "__main__":
    main()
