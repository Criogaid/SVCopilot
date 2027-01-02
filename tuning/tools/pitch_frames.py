"""Read a CREPE table with optional source identity, without decoding sound."""

import re
from pathlib import Path

from tools.json_records import fields, read, require, text
from tools.production_files import digest
from tools.project_clock import TIME_EPS, finite


class ViterbiFrames(list):
    """The usual triples plus the aligned path before dither and smoothing.

    A slice or a bare JSON array deliberately carries no path. Only a complete
    decoder table can supply this extra evidence to the pitch measurements.
    """

    def __init__(self, rows, bins):
        super().__init__(rows)
        self.viterbi_bins = tuple(b if row[1] is not None else None for row, b in zip(rows, bins, strict=True))


def _full_cells(rows, native):
    """Validate a dense decoder grid. Count only complete native [t, t+10 ms) intervals."""
    fields(native, ("sampleRate", "sourceFrames", "first", "last"))
    rate, first, last = native["sampleRate"], native["first"], native["last"]
    require(all(type(v) is int for v in native.values()) and rate > 0
            and 0 <= first < last <= native["sourceFrames"], "F0 原采样率或截取范围无效")
    cells, tail = divmod((last-first)*100, rate)
    # CREPE includes the initial centre. Resampling up to the next 16 kHz
    # sample can also put one centre just past the clip (160 samples/hop).
    require(len(rows) == cells+1 or (len(rows) == cells+2 and (rate-tail)*160 <= rate),
            "F0 帧数与截取范围不符")
    for i, row in enumerate(rows):
        require(isinstance(row, list) and len(row) == 3 and finite(row[0])
                and abs(row[0] - (first*100 + i*rate)/(rate*100)) <= TIME_EPS,
                f"F0 第 {i+1} 帧与原采样位置或 10 ms 网格不符")
        # Reject malformed input also on a tail that full_hop would blank.
        require((row[1] is None or finite(row[1]) and row[1] >= 0) and finite(row[2]) and 0 <= row[2] <= 1,
                f"F0 第 {i+1} 帧的音高或周期性不符")
    return cells


def _check_wav(audio, native):
    """Cross-check the caller's RIFF WAV header without decoding or rereading its PCM."""
    from tools.phrase_audio import FLOAT, PCM, wav_layout

    with audio.open("rb") as stream:
        head = stream.read(12)
        if head[:4] != b"RIFF" or head[8:] != b"WAVE":
            return  # Other libsndfile formats still have the hash and grid checks.
        stream.seek(0)
        (kind, channels, rate, bits), size = wav_layout(stream)
        require(rate == native["sampleRate"], f"{audio} 与 F0 原采样率不符")
        if kind in (PCM, FLOAT):
            require(channels > 0 and bits > 0 and size*8 == native["sourceFrames"]*channels*bits
                    and stream.tell()+size <= audio.stat().st_size, f"{audio} 与 F0 原采样帧数不符")


def frames(path: Path, audio: Path | None = None, *, full_hop=False):
    """Only hash caller-selected files. A source name inside a table is descriptive.

    full_hop keeps timestamps and periodicity but clears MIDI without a complete
    forward 10 ms cell. Old tables have unknown coverage and pass through as-is.
    """
    data = read(path)
    binding = {}
    if not isinstance(data, list):
        fields(data, ("sha256", "frames"), ("source", "coverage", "viterbiBins"))
        recorded = text(data["sha256"]).lower()
        require(re.fullmatch("[0-9a-f]{64}", recorded) and isinstance(data["frames"], list),
                f"{path} 需要 SHA-256 与逐帧表")
        binding = dict(source=text(data["source"]) if "source" in data else None, sourceSha256=recorded)
        rows = data["frames"]
        if "coverage" in data:
            binding["coverage"] = data["coverage"]
            cells = _full_cells(rows, data["coverage"])
            if full_hop:
                rows = rows[:cells] + [[t, None, q] for t, _, q in rows[cells:]]
        if "viterbiBins" in data:
            require("coverage" in data, "Viterbi 选格需要原采样范围")
            bins = data["viterbiBins"]
            require(isinstance(bins, list) and len(bins) == len(rows)
                    and all(type(b) is int and 0 <= b < 360 if midi is not None else b is None
                            for (_, midi, _), b in zip(data["frames"], bins)), "Viterbi 选格与 F0 表不符")
            rows = ViterbiFrames(rows, bins)
        data = rows
    actual = digest(Path(audio)) if audio is not None else None
    matched = bool(binding) and actual is not None
    if matched:
        require(actual == binding["sourceSha256"], f"{path} 的 F0 来源与所给音频不符")
        if "coverage" in binding:
            _check_wav(Path(audio), binding["coverage"])
    if full_hop:
        binding.setdefault("coverage", None)
    return data, dict(audioSha256=actual, matched=matched, **binding)
