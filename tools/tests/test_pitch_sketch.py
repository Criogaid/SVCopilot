"""Project-clock and window tests for the Pi pitch sketch. No SynthV process required."""

import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

from tools.pitch_sketch import captured_chart, free_chart


def group() -> dict[str, object]:
    # Frame 0 and the last frame lie outside the reference, not in the singer's range.
    return {
        "name": "C3 回答",
        "track": "Lead",
        "first": 101,
        "last": 160,
        "frame": 10,
        "step": 10,
        "count": 7,
        "seconds": [1.0, 1.08, 1.16, 1.24, 1.30, 1.36, 1.42],
        "f0": [97, 60, 61, 0, 62.5, 62, 96],
        "notes": [
            {"lyrics": "か", "startSeconds": 1.01, "endSeconds": 1.25, "pitch": 60, "detune": 8},
            {"lyrics": "ら", "startSeconds": 1.25, "endSeconds": 1.42, "pitch": 62},
        ],
    }


class ChartTests(unittest.TestCase):
    def capture(self, *groups: dict[str, object], start: float = 1, end: float = 1.45):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "新 副歌.json"
        data = {"path": "Song.svp", "groups": groups}
        _ = path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return captured_chart(path, "Lead", start, end)

    def test_uses_project_clock_and_never_connects_a_missing_frame(self):
        chart = self.capture(group(), {**group(), "track": "Harmony"})
        self.assertIn("Song", chart.title)
        self.assertEqual([w.lyric for w in chart.words], ["か", "ら"])
        self.assertEqual(chart.words[0].pitch, 60.08)
        self.assertEqual(chart.high, 65)
        self.assertIsNone(chart.original(1.0))
        midpoint = chart.original(1.12)
        if midpoint is None:
            self.fail("Missing reference between voiced frames")
        self.assertAlmostEqual(midpoint, 60.5)
        self.assertIsNone(chart.original(1.24))
        self.assertEqual(chart.original(1.30), 62.5)
        self.assertIsNone(chart.original(1.42))
        self.assertEqual(len(chart.runs), 2)

    def test_partial_window_keeps_disjoint_strokes_in_drawing_order(self):
        chart = self.capture(group(), start=1.25, end=1.42)
        self.assertEqual([w.lyric for w in chart.words], ["ら"])
        data = chart.describe([[(1.36, 62), (1.30, 63)], [(1.28, 61)]], "先低后高")
        self.assertEqual(data["comment"], "先低后高")
        self.assertEqual(data["lyrics"], [["ら", 1.25, 1.42]])
        self.assertEqual(data["strokeSamples"], [[[1.36, 62, 62], [1.30, 63, 62.5]], [[1.28, 61, None]]])

    def test_rejects_incomplete_ambiguous_or_unvoiced_references(self):
        for bad in ({"count": 4}, {"seconds": [1] * 7}, {"seconds": None}, {"f0": [0] * 7},
                    {"step": False}, {"f0": [60] * 6 + [float("nan")]}, {"track": "Harmony"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                _ = self.capture({**group(), **bad})
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            _ = self.capture(group(), group())
        for start, end in [(2, 2), (2, 1), (0, 13), (1.24, 1.25)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                _ = self.capture(group(), start=start, end=end)

    def test_free_sketch_has_no_fake_midi_or_time_and_preserves_the_peak(self):
        chart = free_chart("きゃ ら")
        self.assertEqual([w.lyric for w in chart.words], ["きゃ", "ら"])
        self.assertEqual([w.lyric for w in free_chart("から").words], ["か", "ら"])
        self.assertEqual(free_chart("").words, ())
        samples = chart.describe([[(x, 95 if x == 17 else 40) for x in range(101)]], "")
        self.assertIn([17, 95], samples["strokeSamples"][0])
        self.assertLessEqual(len(samples["strokeSamples"][0]), 12)
        with self.assertRaises(ValueError):
            _ = free_chart("ら" * 33)


@unittest.skipUnless(sys.platform == "win32", "Native Tk canvas export is Windows-only")
class WindowTests(unittest.TestCase):
    def window(self):
        import tkinter as tk

        from tools.curve_window import SketchWindow

        root = tk.Tk()
        root.withdraw()
        root.tk.call("wm", "attributes", root, "-alpha", 0)
        self.addCleanup(lambda: root.destroy() if root.tk.call("info", "commands", ".") else None)
        window = SketchWindow(root, free_chart("か ら"), "")
        root.deiconify()
        root.update()
        return window

    def test_draw_undo_redo_resize_and_submit_only_the_canvas(self):
        import tkinter as tk

        w = self.window()
        w.send_btn.invoke()
        self.assertIsNone(w.result)
        w.canvas.event_generate("<ButtonPress-1>", x=round(w.x(10)), y=round(w.y(20)))
        w.canvas.event_generate("<B1-Motion>", x=round(w.x(40)), y=round(w.y(80)))
        w.canvas.event_generate("<ButtonRelease-1>", x=round(w.x(70)), y=round(w.y(60)))
        w.undo_btn.invoke()
        self.assertEqual(w.strokes, [])
        w.redo_btn.invoke()
        self.assertEqual(len(w.strokes), 1)
        before = w.strokes[0].copy()
        w.root.geometry("720x470")
        w.root.update()
        self.assertEqual(w.strokes, [before])
        w.comment.insert(0, "轻一点")
        size = w.canvas.winfo_width(), w.canvas.winfo_height()
        w.send_btn.invoke()
        if w.result is None:
            self.fail("Submit did not return a sketch")
        text, data = w.result
        self.assertEqual(json.loads(text)["comment"], "轻一点")
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        reader = tk.Tk()
        reader.withdraw()
        self.addCleanup(reader.destroy)
        image = tk.PhotoImage(master=reader, data=base64.b64encode(data), format="png")
        self.assertEqual((image.width(), image.height()), size)
        # Check for actual ink, not just a syntactically valid blank PNG.
        x, y = round(w.x(40)), round(w.y(80))
        self.assertIn((255, 183, 101), [image.get(x+i, y+j) for i in range(-2, 3) for j in range(-2, 3)])

    def test_close_discards_drawing(self):
        w = self.window()
        w.canvas.event_generate("<ButtonPress-1>", x=180, y=100)
        w.canvas.event_generate("<ButtonRelease-1>", x=210, y=140)
        w.root.tk.call(w.root.protocol("WM_DELETE_WINDOW"))
        self.assertIsNone(w.result)


if __name__ == "__main__":
    _ = unittest.main()
