"""Check SDK reference setters against official thunk readback and undo/redo."""
from test_bridge_live import BridgeTest, handle_value, main, object_value


class OffsetsTest(BridgeTest):
    def run(self):
        project = handle_value(self.call("getProject", []))
        assert self.call("getNumTracks", [], project) >= 1
        track = handle_value(self.call("getTrack", [1], project))
        assert self.call("getNumGroups", [], track) >= 1
        reference = handle_value(self.call("getGroupReference", [1], track))
        initial = (self.call("getTimeOffset", [], reference), self.call("getPitchOffset", [], reference))
        cases = (("time", "getTimeOffset", 4294967297, 4294967297),
                 ("time", "getTimeOffset", -705600000, -705600000),
                 ("pitch", "getPitchOffset", -12, -12),
                 ("pitch", "getPitchOffset", 2.75, 2))
        for field, getter, value, expected in cases:
            original = self.call(getter, [], reference)
            assert original != expected, "Fixture must exercise a changed value"
            # Leave session ownership to the SDK, rather than the bridge's prior calls.
            if object_value(self.result("session.status", {}))["active"]:
                assert object_value(self.result("session.finish", {}))["ok"] is True
            commits = object_value(self.result("session.status", {}))["commits"]
            result = object_value(self.result(f"sv_set_group_ref_{field}_offset", {
                "trackIndex": 0, "refIndex": 0, "value": value,
            }))
            assert result["value"] == expected, "SDK readback differs from the host's integer offset contract"
            assert object_value(self.result("session.status", {}))["commits"] > commits
            assert self.call(getter, [], reference) == expected, "Official readback disagrees with SDK setter"
            assert object_value(self.result("sv_undo", {}))["undone"] is True
            assert self.call(getter, [], reference) == original, "Undo did not restore offset"
            assert object_value(self.result("sv_redo", {}))["redone"] is True
            assert self.call(getter, [], reference) == expected, "Redo did not replay offset"
            assert object_value(self.result("sv_undo", {}))["undone"] is True
            assert self.call(getter, [], reference) == original, "Final undo did not restore offset"
        invalid = (("pitch", 2147483648), ("time", 0.5), ("time", True), ("pitch", "12"))
        for field, value in invalid:
            frame = self.request(f"sv_set_group_ref_{field}_offset", {
                "trackIndex": 0, "refIndex": 0, "value": value,
            })
            assert object_value(frame.get("error"))["code"] == -32602, frame
        assert (self.call("getTimeOffset", [], reference), self.call("getPitchOffset", [], reference)) == initial


if __name__ == "__main__":
    raise SystemExit(main(OffsetsTest, "sdk-offsets-live"))
