"""Project-clock and window tests for the Pi pitch sketch. No SynthV process required."""

import base64
import json
import sys
import tempfile
import unittest
from copy import deepcopy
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


def clipped():
    # The middle note and outward-rounded grid edges carry nonzero but hidden F0.
    notes = [dict(onset=i * 100, duration=100, startSeconds=i / 10, endSeconds=(i+1) / 10,
                  lyrics=lyric, pitch=60+i, attr={"muted": i == 1}) for i, lyric in enumerate("あいう")]
    ref = dict(track="Lead", name="Verse", id="one", offset=0, pitchOffset=3, first=25, last=275,
               frame=0, step=25, count=13, seconds=[i/40 for i in range(13)],
               f0=[96] + [60]*3 + [95]*4 + [62]*3 + [97]*2, notes=notes)
    return dict(quarter=1000, tempo=[dict(position=0, bpm=60)], step=25, groups=[ref])


def with_breath():
    doc = clipped()
    doc["groups"][0]["notes"][1].update(lyrics="br", type="sing", attr={})
    return doc


class CapturedCase(unittest.TestCase):
    def chart(self, data, start=0, end=.3):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "新 副歌.json"
        _ = path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return captured_chart(path, "Lead", start, end)


class ChartTests(CapturedCase):
    def capture(self, *groups: dict[str, object], start: float = 1, end: float = 1.45):
        return self.chart({"path": "Song.svp", "groups": groups}, start, end)

    def test_pitchless_events_do_not_draw_or_supply_pitch_even_when_sv_computes_nonzero_frames(self):
        for lyric in ("br", " br ", "", "cl", "sil", "pau", "っ", "ッ", "spoken"):
            with self.subTest(lyric=lyric):
                doc = with_breath()
                doc["groups"][0]["notes"][1].update(lyrics=lyric, type="rap" if lyric == "spoken" else "sing")
                chart = self.chart(doc)
                self.assertEqual([w.lyric for w in chart.words], ["あ", "う"])
                self.assertEqual(chart.high, 64)
                self.assertEqual(len(chart.runs), 2)
                self.assertIsNone(chart.original(.15))
                self.assertEqual(chart.describe([[(.15, 63)]], "")["strokeSamples"], [[[.15, 63, None]]])
                with self.assertRaisesRegex(ValueError, "No sung"):
                    self.chart(doc, .1, .2)

    def test_a_breath_in_another_reference_does_not_hide_or_conflict_with_a_sung_tail(self):
        doc = clipped()
        voice = doc["groups"][0]
        breath = dict(voice, id="air", name="Breath", f0=[0]*13,
                      notes=[dict(lyrics="br", pitch=60, onset=50, duration=100, type="sing")])
        doc["groups"].append(breath)
        chart = self.chart(doc)
        self.assertNotIn("Breath", chart.title)
        self.assertEqual(chart.original(.0625), 60)
        self.assertIsNone(chart.original(.125))
        with self.assertRaisesRegex(ValueError, "No sung"):
            self.chart(dict(doc, groups=[breath]))

    def test_same_group_breath_conflicts_even_outside_the_view_but_not_after_a_mute_or_crop(self):
        doc = with_breath()
        ref = doc["groups"][0]
        ref["notes"][0].update(duration=101, endSeconds=.101)
        ref["notes"].reverse()  # The source order need not match the time order.
        for a, b in ((0, .3), (.025, .075)):
            with self.subTest(window=(a, b)), self.assertRaisesRegex(ValueError, "Overlapping"):
                self.chart(doc, a, b)
        self.assertEqual(self.chart(doc, .2, .275).original(.225), 62)  # Unaffected note.
        ref["notes"][1]["muted"] = True
        self.assertEqual(self.chart(doc).original(.05), 60)
        ref["notes"][1]["muted"] = False
        ref["last"] = 100
        self.assertEqual(self.chart(doc).original(.05), 60)

    def test_a_preceding_breath_can_silence_a_later_selected_note(self):
        doc = with_breath()
        ref = doc["groups"][0]
        ref["notes"][1].update(duration=101, endSeconds=.201)
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.chart(doc, .225, .275)
        self.assertEqual(self.chart(doc, .025, .075).original(.05), 60)

    def test_both_written_extensions_keep_the_sustained_vowel_line(self):
        for lyric in ("-", "+"):
            with self.subTest(lyric=lyric):
                doc = with_breath()
                ref = doc["groups"][0]
                ref["notes"][1]["lyrics"] = lyric
                ref["f0"][4:8] = [61]*4
                chart = self.chart(doc)
                self.assertEqual([w.lyric for w in chart.words], ["あ", lyric, "う"])
                self.assertEqual(len(chart.runs), 1)
                self.assertEqual(chart.original(.15), 61)

    def test_reference_cuts_and_legato_use_exact_blicks_at_115_bpm(self):
        quarter = 705600000
        edge, step = 49 * quarter // 12, quarter // 96
        start, end = edge - 4*step, edge + 4*step
        boundary = edge / (quarter * 115 / 60)
        stored = edge / quarter * 60 / 115
        self.assertLess(stored, boundary)  # Same blick, different last bit.
        left = dict(track="Lead", id="L", name="Left", first=start, last=edge, step=step,
                    frame=start//step, count=9, f0=[60]*9,
                    notes=[dict(lyrics="あ", pitch=60, onset=start, duration=5*step)])
        right = dict(left, id="R", name="Right", first=edge, last=end, f0=[62]*9,
                     notes=[dict(lyrics="い", pitch=62, onset=edge, duration=4*step,
                                 startSeconds=stored, endSeconds=end / quarter * 60 / 115)])
        doc = dict(quarter=quarter, tempo=[dict(position=0, bpm=115)], step=step, groups=[left, right])
        chart = self.chart(doc, 2, 2.2)
        self.assertEqual(len(chart.runs), 2)  # Cropped and touching, but different references.
        self.assertEqual(chart.original(boundary), 62)

        # Now the two notes share a reference. Join exactly touching notes only.
        left["last"] = end
        left["notes"][0]["duration"] = 4*step
        second = right["notes"][0]
        left["notes"].append(second)
        doc["groups"] = [left]
        self.assertEqual(len(self.chart(doc, 2, 2.2).runs), 1)
        second.update(onset=edge + 1, startSeconds=boundary)
        chart = self.chart(doc, 2, 2.2)
        self.assertEqual(len(chart.runs), 2)
        self.assertIsNone(chart.original(boundary))
        second["onset"] = edge - 1
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.chart(doc, 2, 2.2)
        second["lyrics"] = "br"
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.chart(doc, 2, 2.2)  # A single blick, even though the stored seconds touch.
        second.update(onset=edge, startSeconds=stored)
        self.assertEqual([w.lyric for w in self.chart(doc, 2, 2.2).words], ["あ"])

    def test_clipped_and_muted_slots_leave_neither_lyrics_nor_nonzero_pitch_in_the_sketch(self):
        doc = clipped()
        doc["tracks"] = [{"name": "Lead", "muted": True}]  # Mixer state is independent.
        chart = self.chart(doc)
        self.assertEqual([w.pitch for w in chart.words], [60, 62])
        self.assertEqual(chart.high, 64)
        sketch = chart.describe([[(.025, 61), (.15, 64), (.2, 63)]], "")
        self.assertEqual(sketch["lyrics"], [["あ", .025, .1], ["う", .2, .275]])
        self.assertEqual(sketch["strokeSamples"], [[[.025, 61, 60], [.15, 64, None], [.2, 63, 62]]])
        self.assertEqual([len(run) for run in chart.runs], [3, 3])
        for t in (0, .1, .1875, .275):
            self.assertIsNone(chart.original(t))
        for a, b in ((0, .025), (.1, .2), (.275, .3)):
            with self.subTest(start=a), self.assertRaisesRegex(ValueError, "No sung"):
                self.chart(doc, a, b)
        doc["groups"][0]["muted"] = True
        with self.assertRaisesRegex(ValueError, "No sung"):
            self.chart(doc)
        doc["groups"][0].update(muted=False, f0=[0]*4 + [95]*4 + [0]*5)
        with self.assertRaisesRegex(ValueError, "No sung"):
            self.chart(doc)  # The only nonzero frames are on the muted note.

    def test_adjacent_cropped_references_share_an_onset_without_joining_their_curves(self):
        doc = clipped()
        left = doc["groups"][0]
        left.update(last=150, f0=[60]*13, notes=[dict(onset=0, duration=300, pitch=60, lyrics="あ")])
        right = dict(left, first=150, last=275, id="two", name="Answer", f0=[64]*13)
        doc["groups"] = [right, dict(left, id="muted", name="Hidden", muted=True), left]
        left["notes"].append(dict(onset=0, duration=275, pitch=95, lyrics="×", muted=True))
        chart = self.chart(doc)
        self.assertNotIn("Hidden", chart.title)
        self.assertEqual([(w.start, w.end) for w in chart.words], [(.025, .15), (.15, .275)])
        self.assertEqual(chart.original(.125), 60)
        self.assertIsNone(chart.original(.14))
        self.assertEqual(chart.original(.15), 64)
        right["first"] = 140
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.chart(doc)

    def test_a_gap_shorter_than_a_frame_still_breaks_the_line_but_a_legato_join_does_not(self):
        doc = clipped()
        ref = doc["groups"][0]
        ref["notes"] = [dict(onset=a, duration=b-a, lyrics="あ", pitch=60, muted=i == 1)
                        for i, (a, b) in enumerate(((0, 85), (85, 93), (93, 130), (130, 300)))]
        ref["f0"] = [60]*13
        ref["f0"][7] = 0
        chart = self.chart(doc)
        self.assertIsNone(chart.original(.09))
        self.assertEqual(chart.original(.14), 60)
        self.assertIsNone(chart.original(.175))
        self.assertEqual(len(chart.runs), 3)

    def test_tempo_changes_use_project_blicks_for_notes_and_frames(self):
        doc = clipped()
        doc["tempo"].append(dict(position=150, positionSeconds=.15, bpm=120))
        ref = doc["groups"][0]
        ref["notes"][1]["endSeconds"] = ref["notes"][2]["startSeconds"] = .175
        ref["notes"][2]["endSeconds"] = .225
        ref["seconds"] = [i/40 if i < 6 else .15 + (i-6)/80 for i in range(13)]
        chart = self.chart(doc)
        self.assertAlmostEqual(chart.words[-1].end, .2125)
        self.assertEqual(chart.original(.175), 62)
        self.assertIsNone(chart.original(.2125))
        del ref["seconds"]
        self.assertEqual(self.chart(doc).runs, chart.runs)

    def test_a_broken_capture_never_falls_back_to_seconds_only(self):
        doc = clipped()
        for kind in ("frame time", "note time", "onset", "tempo", "quarter", "both", "mark", "step", "coverage"):
            bad = deepcopy(doc)
            ref = bad["groups"][0]
            if kind == "frame time":
                ref["seconds"][2] = .069  # Still monotone.
            elif kind == "note time":
                ref["notes"][0]["startSeconds"] = .01
            elif kind == "onset":
                del ref["notes"][1]["onset"]
            elif kind == "both":
                del bad["tempo"], bad["quarter"]
            elif kind == "mark":
                bad["tempo"] = [{}]
            elif kind == "step":
                bad["step"] += 1
            elif kind == "coverage":
                ref["count"] = 9
                del ref["seconds"][9:], ref["f0"][9:]
            else:
                del bad[kind]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.chart(bad)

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

    def test_seconds_only_archives_honor_note_and_reference_mutes(self):
        old = group()
        old["notes"] = [dict(lyrics="か", pitch=60, startSeconds=1.01, endSeconds=1.25, attr={"muted": True}),
                        dict(lyrics="ら", pitch=62, startSeconds=1.25, endSeconds=1.42)]
        chart = self.capture(old, {**old, "muted": True})
        self.assertEqual([w.lyric for w in chart.words], ["ら"])
        self.assertIsNone(chart.original(1.12))
        self.assertEqual(chart.original(1.30), 62.5)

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
class WindowTests(CapturedCase):
    def window(self, chart=None):
        import tkinter as tk

        from tools.curve_window import SketchWindow

        root = tk.Tk()
        root.withdraw()
        root.tk.call("wm", "attributes", root, "-alpha", 0)
        self.addCleanup(lambda: root.destroy() if root.tk.call("info", "commands", ".") else None)
        window = SketchWindow(root, chart or free_chart("か ら"), "")
        root.deiconify()
        root.update()
        return window

    def test_breath_gap_agrees_across_canvas_hover_and_submitted_stroke(self):
        from tools.curve_window import ORIGINAL

        w = self.window(self.chart(with_breath()))
        x, y = round(w.x(.15)), round(w.y(61))
        lines = [w.canvas.coords(item)[::2] for item in w.canvas.find_all()
                 if w.canvas.type(item) == "line" and w.canvas.itemcget(item, "fill") == ORIGINAL]
        self.assertEqual(len(lines), 2)
        self.assertFalse(any(min(line) <= x <= max(line) for line in lines))
        w.canvas.event_generate("<Motion>", x=round(w.x(.05)), y=y)
        self.assertIn("semitones", w.status.get())
        w.canvas.event_generate("<Motion>", x=x, y=y)
        self.assertNotIn("semitones", w.status.get())
        w.canvas.event_generate("<ButtonPress-1>", x=round(w.x(.05)), y=y)
        w.canvas.event_generate("<B1-Motion>", x=x, y=y)
        w.canvas.event_generate("<ButtonRelease-1>", x=round(w.x(.225)), y=y)
        w.send_btn.invoke()
        self.assertIsNotNone(w.result)
        text, _ = w.result
        stroke, = json.loads(text)["strokeSamples"]
        self.assertEqual([point[2] for point in stroke], [60, None, 62])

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
