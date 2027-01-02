"""Read a short SynthV pitch capture and describe a user's strokes on that same clock."""

import math
from bisect import bisect_left
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import TypedDict, TypeGuard

from tools.capture import Capture, NoteSpan
from tools.json_records import read
from tools.project_clock import ProjectClock, validate_seconds

# The shared duplicate-key reader accepts arbitrary JSON.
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
    span: NoteSpan | None = None

    @property
    def bounds(self) -> tuple[float, float]:
        # A computed crop and a stored note can differ by one float bit at the same blick.
        # Only a seconds-only chart needs to compare the displayed times.
        if self.span is not None and self.span.visible is not None:
            return self.span.visible
        return self.start, self.end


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


def _visible_notes(
    group: Mapping[str, object], capture: Capture | None, gi: int,
) -> Iterator[tuple[dict[str, object], float, float, NoteSpan | None]]:
    notes = array(group.get("notes"), "notes")
    if capture:
        slots = ((notes[s.key.index - 1], s) for s in capture.visible(gi))
    else:
        slots = ((note, None) for note in notes)
    for note, span in slots:
        if not record(note):
            raise ValueError("Each captured note must be an object")
        if span is not None:
            _, (a, b) = span.require_seconds()
        else:
            # Only legacy inputs with no note blicks can lack the project clock.
            if "onset" in note or "duration" in note:
                raise ValueError("Captured note blicks require a tempo map and quarter")
            attr = note.get("attr") or {}
            if not record(attr):
                raise ValueError("notes.attr must be an object")
            if group.get("muted") or note.get("muted") or attr.get("muted"):
                continue
            a = number(note.get("startSeconds"), "notes.startSeconds")
            b = number(note.get("endSeconds"), "notes.endSeconds")
            if a >= b:
                raise ValueError("Each note must have startSeconds < endSeconds")
        yield note, a, b, span


def pitch_runs(group: Mapping[str, object], start: float, end: float,
               selected: list[Word], clock: ProjectClock | None) -> Iterator[tuple[Point, ...]]:
    pitches = array(group.get("f0"), "f0")
    count = integer(group, "count")
    if not pitches or len(pitches) != count:
        raise ValueError("Expected one f0 value per frame; recapture the group")
    first, last, frame, step = (integer(group, k) for k in ("first", "last", "frame", "step"))
    if step <= 0 or first >= last:
        raise ValueError("Expected capture grid with step > 0 and first < last")
    times = clock.frame_times(group) if clock else validate_seconds(group.get("seconds"), count)
    if any(not 0 <= number(p, "f0") < 128 for p in pitches):
        raise ValueError("f0 must be MIDI in [0,128) with 0 for missing")
    run: list[Point] = []
    previous_end = None
    for word in sorted(selected, key=lambda w: w.bounds):
        # A gap shorter than one grid step still breaks a line. Adjacent notes can share it.
        a, b = word.bounds
        if run and previous_end != a:
            yield tuple(run)
            run.clear()
        previous_end = b
        span = word.span
        if span is None:
            left, right = bisect_left(times, word.start), bisect_left(times, word.end)
        else:
            frames = span.frames(step)
            left, right = frames.start - frame, frames.stop - frame
            if left < 0 or right > count:
                raise ValueError(f"Incomplete pitch coverage for {span.key}")
        for i in range(left, right):
            # pitchFrames rounds the reference outwards, including in seconds-only archives.
            if not start <= times[i] < end or not first <= (frame + i) * step < last:
                continue
            p = number(pitches[i], "f0")
            if p > 0:
                run.append((times[i], p))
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
    groups = array(doc.get("groups"), "groups")
    capture = None
    if "tempo" in doc or "quarter" in doc:
        try:
            capture = Capture.from_doc(doc)
        except (KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise ValueError(f"Invalid capture coordinates: {exc}") from exc
        if capture.clock is None:
            raise ValueError("Expected a tempo map and quarter for this capture")
    source = doc.get("path")
    project = Path(source).stem if isinstance(source, str) and source else path.stem
    words: list[Word] = []
    runs: list[tuple[Point, ...]] = []
    names: list[str] = []
    for gi, group in enumerate(groups):
        if not record(group):
            raise ValueError("Each group must be an object")
        if group.get("track") != track:
            continue
        selected: list[Word] = []
        slots: list[tuple[float, float]] = []
        for n, a, b, span in _visible_notes(group, capture, gi):
            slots.append(span.visible if span and span.visible else (a, b))
            if b <= start or a >= end:
                continue
            lyric = n.get("lyrics")
            if not isinstance(lyric, str) or len(lyric) > 64:
                raise ValueError("notes.lyrics must be a string of at most 64 characters")
            # Same rests, breaths and closures as vocal_events.Part.silent. Older
            # sketches omit type. Both "-" and "+" can carry a sustained vowel.
            if n.get("type", "sing") != "sing" or lyric.strip() in ("", "br", "cl", "sil", "pau", "っ", "ッ"):
                continue
            # capture.lua already added the reference pitch offset, but not detune.
            pitch = number(n.get("pitch"), "pitch") + number(n.get("detune", 0), "detune") / 100
            if not 0 < pitch < 128:
                raise ValueError("Expected a MIDI note with 0 < pitch + detune/100 < 128")
            selected.append(Word(a, b, lyric, pitch, span))
        if not selected:
            continue
        words.extend(selected)
        if len(words) > MAX_WORDS:
            raise ValueError(f"Select a shorter phrase with at most {MAX_WORDS} notes")
        name = group.get("name")
        if not isinstance(name, str):
            raise ValueError("groups.name must be a string")
        # As in phrasing.scan, a same-group overlap drops both notes, even for br.
        # Each selected note intersects itself once. A second slot can be outside the viewport.
        for word in selected:
            left, right = word.bounds
            if sum(a < right and left < b for a, b in slots) > 1:
                raise ValueError(f"Overlapping notes in {name!r}: SynthV silences {word.lyric!r} and its neighbour")
        names.append(name)
        if "step" in doc and (type(doc["step"]) is not int or group.get("step") != doc["step"]):
            raise ValueError("Capture and group step disagree")
        runs.extend(pitch_runs(group, start, end, selected, capture.clock if capture else None))

    words.sort(key=lambda w: w.bounds)
    runs.sort()
    if not words or not runs:
        raise ValueError("No sung notes with computed pitch in this window. Check track, project seconds and capture")
    if any(a.bounds[1] > b.bounds[0] for a, b in pairwise(words)) or any(a[-1][0] >= b[0][0] for a, b in pairwise(runs)):
        raise ValueError("Overlapping notes or pitch references. Select a single unambiguous vocal line")
    values = [p for run in runs for _, p in run] + [w.pitch for w in words if w.pitch is not None]
    title = f"{project}   /   {track}   /   {' · '.join(names)}"
    return Chart(title, start, end, math.floor(min(values)) - 2, math.ceil(max(values)) + 2,
                 tuple(words), tuple(runs))
