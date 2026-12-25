"""Small synthetic SVP documents for offline project and delivery tests."""

import json
from pathlib import Path
from typing import TypedDict

Q = 705_600_000  # Blicks per quarter note. At 120 BPM each quarter lasts 0.5 seconds.


class Track(TypedDict):
    name: str
    mixer: dict[str, float | bool]
    mainGroup: dict[str, object]
    mainRef: dict[str, object]
    groups: list[dict[str, object]]


def note(uuid: str, start: int = 0, length: int = 1, pitch: int = 60) -> dict[str, object]:
    return {"uuid": uuid, "onset": start * Q, "duration": length * Q, "pitch": pitch, "lyrics": "あ"}


def reference(group: str, offset: int = 0) -> dict[str, object]:
    return {"groupID": group, "blickOffset": offset * Q, "isInstrumental": False}


def track(name: str, *notes: dict[str, object], mute: bool = False, audio: str | None = None) -> Track:
    group_id = f"main-{name}"
    main: dict[str, object] = {"uuid": group_id, "name": "main", "notes": list(notes)}
    ref = reference(group_id)
    if audio is not None:
        ref.update(isInstrumental=True, audio={"filename": audio, "duration": 0.5})
    return {"name": name, "mixer": {"mute": mute, "solo": False}, "mainGroup": main, "mainRef": ref, "groups": []}


def project(*tracks: Track) -> dict[str, object]:
    return {"time": {"tempo": [{"position": 0, "bpm": 120}]}, "tracks": list(tracks), "library": []}


def write_project(path: Path, data: dict[str, object]) -> Path:
    _ = path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path
