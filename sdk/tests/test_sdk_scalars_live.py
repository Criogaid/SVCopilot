"""Exercise C SDK scalar setters with official readback and host undo history."""
from test_bridge_live import BridgeTest, handle_value, main, object_value


class ScalarsTest(BridgeTest):
    def cycle(self, endpoint, getter, receiver, value, indices):
        original = self.call(getter, [], receiver)
        assert original != value
        if object_value(self.result("session.status", {}))["active"]:
            assert object_value(self.result("session.finish", {}))["ok"]
        commits = object_value(self.result("session.status", {}))["commits"]
        result = object_value(self.result(endpoint, {**indices, "value": value}))
        assert result["value"] == value
        status = object_value(self.result("session.status", {}))
        assert status["commits"] > commits and not status["active"]
        assert self.call(getter, [], receiver) == value
        assert object_value(self.result("sv_undo", {}))["undone"]
        assert self.call(getter, [], receiver) == original
        assert object_value(self.result("sv_redo", {}))["redone"]
        assert self.call(getter, [], receiver) == value
        assert object_value(self.result("sv_undo", {}))["undone"]
        assert self.call(getter, [], receiver) == original

    def run(self):
        project = handle_value(self.call("getProject", []))
        assert self.call("getNumTracks", [], project) == 1
        track = handle_value(self.call("getTrack", [1], project))
        mixer = handle_value(self.call("getMixer", [], track))
        for endpoint, getter, value in (
            ("sv_set_track_muted", "isMuted", not self.call("isMuted", [], mixer)),
            ("sv_set_track_solo", "isSolo", not self.call("isSolo", [], mixer)),
            ("sv_set_mixer_gain", "getGainDecibel", -6.5),
            ("sv_set_mixer_pan", "getPan", 0.75),
        ):
            self.cycle(endpoint, getter, mixer, value, {"trackIndex": 0})
        # The official bounced setter notifies observers but does not create an undo action.
        bounced = self.call("isBounced", [], track)
        for value in (not bounced, bounced):
            assert object_value(self.result("sv_set_track_bounced", {"trackIndex": 0, "value": value}))["value"] == value
            assert self.call("isBounced", [], track) == value
        for endpoint, value in (("sv_set_track_muted", 1), ("sv_set_mixer_gain", 25),
                                ("sv_set_mixer_pan", 2), ("sv_set_mixer_pan", "0")):
            frame = self.request(endpoint, {"trackIndex": 0, "value": value})
            assert object_value(frame["error"])["code"] == -32602
        ref = handle_value(self.call("getGroupReference", [1], track))
        group = handle_value(self.call("getTarget", [], ref))
        count = self.call("getNumNotes", [], group)
        assert count == 0, "Use the empty single-track fixture for bounded note tests"
        self.report.fixture_creation_requested = True
        self.result("sv_add_notes", {"trackIndex": 0, "notes": [{
            "pitch": 60, "onset": 0, "duration": 705600000, "lyrics": "SDK-fixture",
        }]})
        assert self.call("getNumNotes", [], group) == 1
        note = handle_value(self.call("getNote", [1], group))
        assert self.call("getLyrics", [], note) == "SDK-fixture"
        indices = {"trackIndex": 0, "refIndex": 0, "noteIndex": 0}
        self.cycle("sv_set_note_lyrics", "getLyrics", note, '中文 🎵 "quoted" \\ line\nnext', indices)
        self.cycle("sv_set_note_phonemes", "getPhonemes", note, "hh ah", indices)
        frame = self.request("sv_set_note_lyrics", {**indices, "value": "bad\0tail"})
        assert object_value(frame["error"])["code"] == -32602
        self.result("sv_remove_note", {"track": 0, "ref": 0, "note": 0})
        assert self.call("getNumNotes", [], group) == 0
        self.report.fixture_cleanup_verified = True


if __name__ == "__main__":
    raise SystemExit(main(ScalarsTest, "sdk-scalars-live"))
