"""Check the remote reader against a wrapping, concurrently published ring."""

import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from menu_fix.tests.menu_trace import HEADER, PREFIX_SIZE, format_trace, read_trace  # noqa: E402


def event(name: bytes, ms: int, result: int = 0) -> bytes:
    return struct.pack("<QQ5Ii8I16s11B5x", 0x1234, 0, ms, ms + 2, 1, 2, 3, result,
                       0x15A700, 0x15D61D, 0, 0, 0, 0, 0, 0, name,
                       1, 0, 1, 1, 1, 1, 2, 0, 1, 0, 1)


class MenuTraceTests(unittest.TestCase):
    def test_c_writer_coalesces_repeated_moves_and_preserves_transitions_on_wrap(self):
        tests = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "trace_fixture.exe"
            _ = subprocess.run(["gcc", "-O2", "-Wall", "-Wextra", "-I", str(tests.parent / "src"),
                                str(tests / "trace_fixture.c"), "-o", str(exe)], check=True)
            blob = bytes(PREFIX_SIZE) + subprocess.check_output([str(exe)])
        events = read_trace(lambda addr, size: blob[addr:addr + size], 0)
        self.assertEqual([(e.sequence, e.name) for e in events],
                         [(2, "move.out"), (3, "move.in"), (4, "open"), (5, "up.out")])
        self.assertEqual(events[1].was_down, 1)
        self.assertEqual(events[-1].result, -1)
        self.assertEqual(events[-1].callers, (0x15A700, 0x15D61D))
        lines = list(format_trace(events))
        self.assertIn("Overwritten events: 1", lines)
        self.assertIn("5 +53 4 up.out -2", lines[-1])

    def test_busy_then_torn_snapshot_is_retried(self):
        epochs = iter([1, 2, 4, 4, 4])
        payloads = iter([event(b"stale", 3), event(b"open", 5) + event(b"hide", 6)])

        def read(addr: int, size: int) -> bytes:
            if addr == PREFIX_SIZE:
                return HEADER.pack(1, 104, 2, 1, next(epochs))
            data = next(payloads)
            self.assertEqual(len(data), size)
            return data

        self.assertEqual([e.name for e in read_trace(read, 0)], ["open", "hide"])

    def test_wrong_layout_or_disabled_trace_stops_before_reading_payload(self):
        for fields in [(2, 104, 2, 1), (1, 96, 2, 1), (1, 104, 0, 1), (1, 104, 2, 0)]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                _ = read_trace(lambda addr, size: HEADER.pack(*fields, 2), 0)


if __name__ == "__main__":
    _ = unittest.main()
