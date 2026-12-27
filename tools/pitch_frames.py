"""Read a CREPE table with optional source identity, without decoding sound."""

import re
from pathlib import Path

from tools.json_records import fields, read, require, text
from tools.production_files import digest


def frames(path: Path, audio: Path | None = None):
    """Only hash caller-selected files. A source name inside a table is descriptive."""
    data = read(path)
    binding = {}
    if not isinstance(data, list):
        fields(data, ("sha256", "frames"), ("source",))
        recorded = text(data["sha256"]).lower()
        require(re.fullmatch("[0-9a-f]{64}", recorded) and isinstance(data["frames"], list),
                f"{path} 需要 SHA-256 与逐帧表")
        binding = dict(source=text(data["source"]) if "source" in data else None, sourceSha256=recorded)
        data = data["frames"]
    actual = digest(Path(audio)) if audio is not None else None
    matched = bool(binding) and actual is not None
    if matched:
        require(actual == binding["sourceSha256"], f"{path} 的 F0 来源与所给音频不符")
    return data, dict(audioSha256=actual, matched=matched, **binding)
