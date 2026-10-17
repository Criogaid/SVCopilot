"""Identical supported-subset checks for offline and live JSON-RPC endpoints.

Live execution uses the existing exact-PID/hash harness. Values are restored after
successful checks; a failure stops immediately and retains the request evidence.
This suite does not assert mock/live undo, synthesis or FX equivalence.
"""
from __future__ import annotations

from collections.abc import Callable

from test_bridge_live import BridgeTest, handle_value, main, object_value

Request = Callable[[str, dict[str, object]], dict[str, object]]


class Conformance:
    def __init__(self, request: Request):
        self.request = request
        self.handles: set[int] = set()

    def result(self, method: str, params: dict[str, object]) -> object:
        frame = self.request(method, params)
        assert "result" in frame and "error" not in frame, frame
        return frame["result"]

    def call(self, method: str, args: list[object], handle: int | None = None) -> object:
        params: dict[str, object] = {"method": method, "args": args}
        if handle is not None:
            params["handle"] = handle
        return self.result("bridge.call", params)

    def object(self, method: str, args: list[object], handle: int | None = None) -> int:
        value = handle_value(self.call(method, args, handle))
        self.handles.add(value)
        return value

    def cycle(self, endpoint: str, getter: str, receiver: int, indices: dict[str, object],
              value: object, invalid: object, expected: object = None):
        original = self.call(getter, [], receiver)
        frame = self.request(endpoint, {**indices, "value": invalid})
        assert object_value(frame["error"])["code"] == -32602, frame
        assert self.call(getter, [], receiver) == original
        actual = object_value(self.result(endpoint, {**indices, "value": value}))["value"]
        assert actual == (value if expected is None else expected), actual
        assert self.call(getter, [], receiver) == actual
        self.result(endpoint, {**indices, "value": original})
        assert self.call(getter, [], receiver) == original

    def run(self):
        assert object_value(self.result("bridge.ping", {}))["pong"] is True
        assert self.result("bridge.index", {"field": "QUARTER"}) == 705600000
        root = object_value(self.result("bridge.root", {}))
        for name, expected_type in (("project", "Project"), ("mainEditor", "MainEditorView"),
                                    ("playback", "PlaybackControl")):
            self.handles.add(handle_value(root[name]))
            assert object_value(root[name])["__type__"] == expected_type
        if root["arrangement"] is not None:
            self.handles.add(handle_value(root["arrangement"]))
        project = self.object("getProject", [])
        tracks = self.call("getNumTracks", [], project)
        assert type(tracks) is int and tracks > 0, tracks
        assert self.call("getNumTracks", [], handle_value(root["project"])) == tracks
        inventory: list[dict[str, object]] = []
        fixture: tuple[int, int, int, int, int] | None = None
        for track_index in range(tracks):
            track = self.object("getTrack", [track_index + 1], project)
            refs = self.call("getNumGroups", [], track)
            assert type(refs) is int and refs > 0, refs
            counts = []
            for ref_index in range(refs):
                ref = self.object("getGroupReference", [ref_index + 1], track)
                group = self.object("getTarget", [], ref)
                notes = self.call("getNumNotes", [], group)
                assert type(notes) is int and notes >= 0, notes
                counts.append(notes)
                if notes and fixture is None:
                    fixture = track_index, ref_index, track, ref, self.object("getNote", [1], group)
            inventory.append({"track": track_index, "name": self.call("getName", [], track), "notesPerRef": counts})
        print(f"Fixture inventory: {inventory}", flush=True)
        assert fixture is not None, "The shared suite requires an existing note; no source file is patched"
        track_index, ref_index, track, ref, note = fixture
        mixer = self.object("getMixer", [], track)
        indices: dict[str, object] = {"trackIndex": track_index}
        for endpoint, getter, receiver, value, invalid in (
            ("sv_set_track_muted", "isMuted", mixer, not self.call("isMuted", [], mixer), 1),
            ("sv_set_track_solo", "isSolo", mixer, not self.call("isSolo", [], mixer), "true"),
            ("sv_set_track_bounced", "isBounced", track, not self.call("isBounced", [], track), None),
            ("sv_set_mixer_gain", "getGainDecibel", mixer, -6.5, 25),
            ("sv_set_mixer_pan", "getPan", mixer, 0.75, -2),
        ):
            self.cycle(endpoint, getter, receiver, indices, value, invalid)
        indices["refIndex"] = ref_index
        self.cycle("sv_set_group_ref_time_offset", "getTimeOffset", ref, indices, -705600000, 0.5)
        self.cycle("sv_set_group_ref_pitch_offset", "getPitchOffset", ref, indices, -12.75, 2147483648, -12)
        indices["noteIndex"] = 0
        for endpoint, getter in (("sv_set_note_lyrics", "getLyrics"), ("sv_set_note_phonemes", "getPhonemes")):
            self.cycle(endpoint, getter, note, indices, 'text "quoted" \\ \n中文 🎵', "bad\0tail")
        for params in ({"trackIndex": -1, "value": 0}, {"trackIndex": 0.5, "value": 0}):
            assert object_value(self.request("sv_set_mixer_pan", params)["error"])["code"] == -32602
        missing = self.request("sv_set_mixer_pan", {"trackIndex": tracks, "value": 0})
        assert object_value(missing["error"])["code"] == -32000, missing
        assert object_value(self.request("bridge.call", {"method": "notAnApi", "args": []})["error"])["code"] == -32601
        for handle in sorted(self.handles):
            assert object_value(self.result("bridge.free", {"handle": handle}))["freed"] is True
        stale = self.request("bridge.call", {"handle": project, "method": "getNumTracks", "args": []})
        assert object_value(stale["error"])["code"] == -32004, stale
        return inventory


class LiveConformance(BridgeTest):
    def run(self):
        Conformance(self.request).run()
        self.report.fixture_cleanup_verified = True


if __name__ == "__main__":
    raise SystemExit(main(LiveConformance, "conformance-live"))
