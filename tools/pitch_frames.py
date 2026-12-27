"""Read a CREPE table with optional source identity, without decoding sound."""

import re
from pathlib import Path

from tools.json_records import fields, read, require, text
from tools.production_files import digest


def frames(path: Path, audio: Path | None = None):
    """Only hash caller-selected files. A source name inside a table is descriptive."""
    data = read(path)
    actual = digest(Path(audio)) if audio is not None else None
    info = dict(audioSha256=actual, matched=False)
    if isinstance(data, list):
        return data, info
    fields(data, ("source", "sha256", "frames"))
    recorded = text(data["sha256"]).lower()
    require(re.fullmatch("[0-9a-f]{64}", recorded) and isinstance(data["frames"], list),
            f"{path} 需要 SHA-256 与逐帧表")
    require(actual is None or actual == recorded, f"{path} 的 F0 来源与所给音频不符")
    info.update(source=text(data["source"]), sourceSha256=recorded, matched=actual is not None)
    return data["frames"], info
