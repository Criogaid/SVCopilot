"""Read a short SynthV pitch capture and describe a user's strokes on that same clock."""

import math
from bisect import bisect_left
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import TypedDict, TypeGuard

from tools.phrase_review import read

# The shared duplicate-key reader accepts arbitrary JSON. Only this boundary knows the capture schema.
read_json: Callable[[Path], object] = read

Point = tuple[float, float]
MAX_WORDS = 32
MAX_STROKES = 32


class Sketch(TypedDict):
    comment: str
    units: str
    lyrics: list[list[str | float]]
    strokeSamples: list[list[list[float | None]]]



@dataclass(frozen=True)
class Word:
    start: float
    end: float
    lyric: str
    pitch: float | None


@dataclass(frozen=True)
class Chart:
    title: str
    start: float
    end: float
    low: int
    high: int
    words: tuple[Word, ...]
    # A missing F0 or a change of group ends a line, even between adjacent notes.
    runs: tuple[tuple[Point, ...], ...]

    def original(self, time: float) -> float | None:
        """Read the displayed line, never interpolate across an unvoiced gap."""
        for run in self.runs:
            if run[0][0] <= time <= run[-1][0]:
                i = bisect_left(run, (time, 0))
                t, p = run[i]
                if t == time:
                    return p
                u, q = run[i - 1]
                return q + (p - q) * (time - u) / (t - u)
        return None

    def describe(self, strokes: list[list[Point]], comment: str) -> Sketch:
        def sample(t: float, y: float) -> list[float | None]:
            if not self.runs:
                return [round(t, 1), round(y, 1)]
            ref = self.original(t)
            return [round(t, 4), round(y, 2), None if ref is None else round(ref, 2)]

        return {
            "comment": comment,
            "units": "project seconds, drawn MIDI, original MIDI or null" if self.runs
                     else "progress %, relative height % (higher = higher pitch); no reference",
            "lyrics": [[w.lyric, round(w.start, 4), round(w.end, 4)] for w in self.words],
            "strokeSamples": [[sample(*p) for p in landmarks(line)] for line in strokes],
        }


def landmarks(line: list[Point]) -> list[Point]:
    """The image carries the full gesture. Keep its ends, extrema and a few interior points in text."""
    if len(line) <= 12:
        return line
    ids = {round(i * (len(line) - 1) / 9) for i in range(10)}
    ids.add(min(range(len(line)), key=lambda i: line[i][1]))
    ids.add(max(range(len(line)), key=lambda i: line[i][1]))
    return [line[i] for i in sorted(ids)]


def free_chart(lyrics: str) -> Chart:
    parts = lyrics.split()
    if len(parts) == 1:
        parts = list(parts[0])
    if len(parts) > MAX_WORDS or any(len(s) > 24 for s in parts):
        raise ValueError(f"At most {MAX_WORDS} characters or space-separated syllables, each up to 24 characters.")
    words = tuple(Word(i * 100 / len(parts), (i + 1) * 100 / len(parts), s, None) for i, s in enumerate(parts))
    return Chart("Free sketch", 0, 100, 0, 100, words, ())


def number(value: object, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return value


def record(value: object) -> TypeGuard[dict[str, object]]:
    # JSON object keys are always strings.
    return isinstance(value, dict)


def is_array(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)



def array(value: object, field: str) -> list[object]:
    if not is_array(value):
        raise ValueError(f"{field} must be an array")
    return value


def integer(group: Mapping[str, object], field: str) -> int:
    value = group.get(field)
    if type(value) is not int:
        raise ValueError(f"groups.{field} must be an integer")
    return value


def pitch_runs(group: Mapping[str, object], start: float, end: float) -> Iterator[tuple[Point, ...]]:
    times = array(group.get("seconds"), "seconds")
    pitches = array(group.get("f0"), "f0")
    if not times or len(times) != len(pitches) or len(times) != integer(group, "count"):
        raise ValueError("Expected one seconds timestamp and f0 value per frame; recapture the group")
    first, last, frame, step = (integer(group, k) for k in ("first", "last", "frame", "step"))
    if step <= 0 or first >= last:
        raise ValueError("Expected capture grid with step > 0 and first < last")
    run: list[Point] = []
    previous = -math.inf
    for i, (time, f0) in enumerate(zip(times, pitches, strict=True)):
        t, p = number(time, "seconds"), number(f0, "f0")
        if t <= previous or not 0 <= p < 128:
            raise ValueError("seconds must strictly increase; f0 must be MIDI in [0,128) with 0 for missing")
        previous = t
        # pitchFrames rounds the reference outwards. A boundary frame can belong to the next group.
        if not start <= t < end or not first <= (frame + i) * step < last:
            continue
        if p > 0:
            run.append((t, p))
        elif run:
            yield tuple(run)
            run.clear()
    if run:
        yield tuple(run)


def captured_chart(path: Path, track: str, start: float, end: float) -> Chart:
    if not 0 <= start < end or end - start > 12:
        raise ValueError("Select a positive window of at most 12 project seconds: 0 <= startSeconds < endSeconds")
    if path.drive.startswith("\\\\") or path.suffix.lower() != ".json" or not path.is_file():
        raise ValueError("capture must be a local groups JSON file from project.py capture, not an SVP")
    doc = read_json(path)
    if not record(doc):
        raise ValueError("capture must be an object with a groups array")
    source = doc.get("path")
    project = Path(source).stem if isinstance(source, str) and source else path.stem
    words: list[Word] = []
    runs: list[tuple[Point, ...]] = []
    names: list[str] = []
    for group in array(doc.get("groups"), "groups"):
        if not record(group):
            raise ValueError("Each group must be an object")
        if group.get("track") != track:
            continue
        selected: list[Word] = []
        for n in array(group.get("notes"), "notes"):
            if not record(n):
                raise ValueError("Each captured note must be an object")
            a = number(n.get("startSeconds"), "notes.startSeconds")
            b = number(n.get("endSeconds"), "notes.endSeconds")
            if a >= b:
                raise ValueError("Each note must have startSeconds < endSeconds")
            if b <= start or a >= end:
                continue
            lyric = n.get("lyrics")
            if not isinstance(lyric, str) or len(lyric) > 64:
                raise ValueError("notes.lyrics must be a string of at most 64 characters")
            # capture.lua already added the reference pitch offset, but not detune.
            pitch = number(n.get("pitch"), "pitch") + number(n.get("detune", 0), "detune") / 100
            if not 0 < pitch < 128:
                raise ValueError("Expected a MIDI note with 0 < pitch + detune/100 < 128")
            selected.append(Word(a, b, lyric, pitch))
        if not selected:
            continue
        words.extend(selected)
        name = group.get("name")
        if not isinstance(name, str):
            raise ValueError("groups.name must be a string")
        names.append(name)
        runs.extend(pitch_runs(group, start, end))

    words.sort(key=lambda w: w.start)
    runs.sort()
    if not words or not runs:
        raise ValueError("No sung notes with computed pitch in this window. Check track, project seconds and capture")
    if len(words) > MAX_WORDS:
        raise ValueError(f"Select a shorter phrase with at most {MAX_WORDS} notes")
    if any(a.end > b.start for a, b in pairwise(words)) or any(a[-1][0] >= b[0][0] for a, b in pairwise(runs)):
        raise ValueError("Overlapping notes or pitch references. Select a single unambiguous vocal line")
    values = [p for run in runs for _, p in run] + [w.pitch for w in words if w.pitch is not None]
    title = f"{project}   /   {track}   /   {' · '.join(names)}"
    return Chart(title, start, end, math.floor(min(values)) - 2, math.ceil(max(values)) + 2,
                 tuple(words), tuple(runs))
