"""Synthetic SVP documents and the offline Lua project used by tools tests."""

import json
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict
from unittest import SkipTest

Q = 705_600_000  # Blicks per quarter note. At 120 BPM each quarter lasts 0.5 seconds.


class Track(TypedDict):
    name: str
    mixer: dict[str, float | bool]
    mainGroup: dict[str, object]
    mainRef: dict[str, object]
    groups: list[dict[str, object]]


def note(uuid: str, start: int = 0, length: int = 1, pitch: int = 60) -> dict[str, object]:
    return {"uuid": uuid, "onset": start * Q, "duration": length * Q, "pitch": pitch, "lyrics": "あ"}


def reference(group: str, offset: int = 0, *, end_blick: int = -1) -> dict[str, object]:
    return {"groupID": group, "blickOffset": offset * Q, "blickAbsoluteEnd": end_blick, "isInstrumental": False}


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


def run_lua_test(script: Path, *args: str) -> None:
    if not find_spec("lupa"):
        raise SkipTest("Requires Lua from tuning/.venv")
    from lupa.lua54 import LuaRuntime

    fixture = Path(__file__).with_suffix(".lua")
    wrapper = fixture.resolve().parents[3] / "server/lua/eval_wrapper.lua"
    with TemporaryDirectory() as root:
        lua = LuaRuntime(unpack_returned_tuples=True)
        host = lua.execute(fixture.read_text(encoding="utf-8"), str(wrapper), str(Path(root) / "result"), name=fixture.name)
        _ = lua.execute(script.read_text(encoding="utf-8"), host, *args, name=script.name)
