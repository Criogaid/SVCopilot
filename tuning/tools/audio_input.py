"""Prepare one bounded local audio excerpt for the project Pi extension."""

import base64
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import wave

from tools.project_clock import sample_index

RATE = 24000
MIN_SAMPLES = RATE // 80  # 12.5 ms
# Force demuxers: an attachment must not be interpreted as a playlist or another URL.
FORMATS = {".wav": "wav", ".mp3": "mp3", ".flac": "flac", ".m4a": "mov",
           ".aac": "aac", ".ogg": "ogg", ".opus": "ogg"}


def find_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg") or Path.home() / ".agent-tools/bin/ffmpeg.exe"
    if not Path(ffmpeg).is_file():
        raise ValueError("FFmpeg not found. Add it to PATH or put it in ~/.agent-tools/bin/.")
    return str(ffmpeg)


def excerpt(path: Path, start: float, end: float | None, limit: int) -> bytes:
    if not math.isfinite(start) or start < 0 or type(limit) is not int or not 1 <= limit <= 300:
        raise ValueError("Start must be a non-negative number of seconds; the limit must be 1-300 seconds.")
    if end is not None and not 0 < end - start <= limit + 1e-9:
        raise ValueError(f"End must be after start, and the excerpt at most {limit} seconds.")
    if start * RATE > (1 << 63) - 1 - limit * RATE - 1:
        raise ValueError("Start is outside the decoder's sample range.")
    # Quantize both absolute edges, so [a, b) and [b, c) share exactly the same boundary.
    first = sample_index(start, 0, RATE)
    samples = limit * RATE if end is None else sample_index(end, 0, RATE) - first
    if samples < MIN_SAMPLES:
        raise ValueError("The excerpt is shorter than 12.5 ms. Check start and end.")
    if samples > limit * RATE:
        raise ValueError(f"Audio is longer than {limit} seconds. Specify start and end.")
    fmt = FORMATS.get(path.suffix.lower())
    if not fmt or path.drive.startswith("\\\\") or not path.is_file():
        raise ValueError("Expected a local audio file: " + ", ".join(FORMATS))
    ffmpeg = find_ffmpeg()
    # Decode before trimming: input-side -ss can skip the AAC priming interval twice in M4A.
    # One extra sample distinguishes a complete attachment from an implicit truncation.
    stop = first + samples + int(end is None)
    cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
           "-f", fmt, "-i", str(path.resolve()), "-map", "0:a:0",
           "-af", f"aresample={RATE},atrim=start_sample={first}:end_sample={stop}",
           "-ac", "1", "-f", "s16le", "pipe:1"]
    try:
        pcm = subprocess.run(cmd, capture_output=True, check=True, timeout=20).stdout
    except subprocess.CalledProcessError as exc:
        raise ValueError("Could not decode the audio. Check the format, file and start time.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Decoding timed out. Choose a shorter local excerpt.") from exc
    if len(pcm) > samples * 2:
        raise ValueError(f"Audio is longer than {limit} seconds. Specify start and end.")
    if len(pcm) < MIN_SAMPLES * 2:
        raise ValueError("The excerpt is shorter than 12.5 ms. Check start and end.")
    if end is not None and len(pcm) < samples * 2:
        raise ValueError("End is past the end of the audio. Shorten the range or give only a start.")
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        out.writeframes(pcm)
    return data.getvalue()


def compress(wav: bytes) -> bytes:
    """Encode for upload. Opus keeps the start and length exact; the same input gives the same bytes."""
    cmd = [find_ffmpeg(), "-nostdin", "-v", "error", "-f", "wav", "-i", "pipe:0",
           "-map_metadata", "-1", "-c:a", "libopus", "-b:a", "128k",
           "-fflags", "+bitexact", "-flags:a", "+bitexact", "-f", "ogg", "pipe:1"]
    try:
        # -nostdin only disables interactive commands; pipe:0 is still read.
        return subprocess.run(cmd, input=wav, capture_output=True, check=True, timeout=30).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Could not encode the excerpt. FFmpeg needs libopus.") from exc


def preview(wav: bytes) -> dict[str, str | float]:
    """Summarize the mono samples to be sent to the model, not the source file."""
    with wave.open(io.BytesIO(wav), "rb") as audio:
        count = audio.getnframes()
        samples = memoryview(audio.readframes(count)).cast("h")
    levels = "·▁▂▃▄▅▆▇█"
    bars: list[str] = []
    for i in range(48):
        block = samples[i * count // 48:(i + 1) * count // 48]
        peak = max(abs(min(block)), abs(max(block)))
        bars.append(levels[round(8 * math.sqrt(peak / 32768))])
    return {"waveform": "".join(bars), "duration": count / RATE}


if __name__ == "__main__":
    try:
        name, first, last, maximum = sys.argv[1:]
        wav = excerpt(Path(name), float(first), float(last) if last else None, int(maximum))
        data = compress(wav)
        print(json.dumps({**preview(wav), "sha256": hashlib.sha256(data).hexdigest()}))
        print(base64.b64encode(data).decode("ascii"))
    except (OSError, ValueError, OverflowError) as error:
        sys.exit(str(error))
