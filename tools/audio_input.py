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

RATE = 24000
# Force demuxers: an attachment must not be interpreted as a playlist or another URL.
FORMATS = {".wav": "wav", ".mp3": "mp3", ".flac": "flac", ".m4a": "mov",
           ".aac": "aac", ".ogg": "ogg", ".opus": "ogg"}


def excerpt(path: Path, start: float, end: float | None, limit: int) -> bytes:
    if not math.isfinite(start) or start < 0 or not 1 <= limit <= 60:
        raise ValueError("起点必须是非负秒数，时长上限为 1–60 秒。")
    if end is not None and not 0 < end - start <= limit + 1e-9:
        raise ValueError(f"终点必须晚于起点，片段不能超过 {limit} 秒。")
    fmt = FORMATS.get(path.suffix.lower())
    if not fmt or path.drive.startswith("\\\\") or not path.is_file():
        raise ValueError("请指定本地音频文件：" + "、".join(FORMATS))
    ffmpeg = shutil.which("ffmpeg") or Path.home() / ".agent-tools/bin/ffmpeg.exe"
    if not Path(ffmpeg).is_file():
        raise ValueError("找不到 FFmpeg，请将 ffmpeg 加入 PATH 或放在 ~/.agent-tools/bin/。")
    # One extra sample distinguishes a complete attachment from an implicit truncation.
    samples = round(((end - start) if end is not None else limit) * RATE)
    # Decode before trimming: input-side -ss can skip the AAC priming interval twice in M4A.
    first = round(start * RATE)
    stop = first + samples + int(end is None)
    cmd = [str(ffmpeg), "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
           "-f", fmt, "-i", str(path.resolve()), "-map", "0:a:0",
           "-af", f"aresample={RATE},atrim=start_sample={first}:end_sample={stop}",
           "-ac", "1", "-f", "s16le", "pipe:1"]
    try:
        pcm = subprocess.run(cmd, capture_output=True, check=True, timeout=20).stdout
    except subprocess.CalledProcessError as exc:
        raise ValueError("音频解码失败，请检查格式、文件和起点。") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("解码超时，请选择较短的本地片段。") from exc
    if len(pcm) > samples * 2:
        raise ValueError(f"音频超过 {limit} 秒，请指定起止秒数。")
    if len(pcm) < RATE // 40:
        raise ValueError("所选片段不足 12.5 毫秒，请检查起止时间。")
    if end is not None and len(pcm) < samples * 2:
        raise ValueError("终点超过音频结尾，请缩短范围或只填写起点。")
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        out.writeframes(pcm)
    return data.getvalue()


def preview(wav: bytes) -> dict[str, str | float]:
    """Summarize the exact mono samples sent to the model, not the source file."""
    with wave.open(io.BytesIO(wav), "rb") as audio:
        count = audio.getnframes()
        samples = memoryview(audio.readframes(count)).cast("h")
    levels = "·▁▂▃▄▅▆▇█"
    bars: list[str] = []
    for i in range(48):
        block = samples[i * count // 48:(i + 1) * count // 48]
        peak = max(abs(min(block)), abs(max(block)))
        bars.append(levels[round(8 * math.sqrt(peak / 32768))])
    return {"waveform": "".join(bars), "duration": count / RATE, "digest": hashlib.sha256(wav).hexdigest()}


if __name__ == "__main__":
    try:
        name, first, last, maximum = sys.argv[1:]
        wav = excerpt(Path(name), float(first), float(last) if last else None, int(maximum))
        print(json.dumps(preview(wav)))
        print(base64.b64encode(wav).decode("ascii"))
    except (OSError, ValueError, OverflowError) as error:
        sys.exit(str(error))
