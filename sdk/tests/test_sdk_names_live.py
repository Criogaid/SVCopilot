"""Verify SDK track names against the host's readback and undo stack."""
from collections.abc import Callable

from test_bridge_live import BridgeTest, main, object_value

Request = Callable[[str, dict[str, object]], dict[str, object]]


def verify_track_names(request: Request) -> None:
    def result(method: str, params: dict[str, object]) -> dict[str, object]:
        frame = request(method, params)
        assert "error" not in frame, frame
        return object_value(frame["result"])

    def read() -> str:
        value = result("sv_get_track_name", {"trackIndex": 0})["name"]
        assert isinstance(value, str), value
        return value

    original = read()
    for name in ('中文 "🎵" \\ line\nnext\tend', "", "a" * 255):
        result("sv_set_track_name", {"trackIndex": 0, "name": name})
        assert read() == name, "SDK name did not round-trip"
        assert result("sv_undo", {})["undone"] is True
        assert read() == original, "One undo did not restore the original track name"
        assert result("sv_redo", {})["redone"] is True
        assert read() == name, "Redo did not restore the renamed track"
        assert result("sv_undo", {})["undone"] is True
        assert read() == original, "Final undo did not restore the original track name"
    for params in ({"trackIndex": -1, "name": "x"}, {"trackIndex": True, "name": "x"},
                   {"trackIndex": 0, "name": "a\0b"}, {"trackIndex": 0, "name": "a" * 256},
                   {"trackIndex": 0, "name": "🎵" * 64}, {"trackIndex": 0}):
        frame = request("sv_set_track_name", params)
        assert object_value(frame.get("error"))["code"] == -32602, frame
        assert read() == original, "Rejected rename changed the track"
    frame = request("sv_get_track_name", {"trackIndex": 2147483647})
    assert object_value(frame.get("error"))["code"] == -32004, frame


class NamesTest(BridgeTest):
    def run(self):
        self.result("session.status", {})
        verify_track_names(self.request)


if __name__ == "__main__":
    raise SystemExit(main(NamesTest, "sdk-names-live"))
