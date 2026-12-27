"""Synthetic single-voice captures. No SV2 session, recognizer, network or listening."""

import json
import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.audio import prosody
from tools.tests.test_vocal_design import capture, table


class ProsodyTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        # Two syllables followed by a second, independent phrase.
        self.doc = capture([(200, 560, 60, "ka"), (700, 1060, 60, "ki"), (1800, 2160, 60, "ko")], 120)
        self.doc.update(version="take1", step=20)
        group = self.doc["groups"][0]
        group.update(frame=0, count=120, step=20, f0=[60.25]*120)
        for n in group["notes"]:
            n["detune"] = 25
        self.timed = table(group)
        self.timed["verse"][0]["phonemes"].insert(0, dict(symbol="k", start=.05, end=.10))
        self.dry = [[i/100, 60.25, .96] for i in range(120)]
        self.ref = [[(i+3)/100, 60.25, .99] for i in range(120)]

    def put(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf8")
        return path

    def files(self):
        return [self.put(k, v) for k, v in (("groups.json", self.doc), ("phones.json", self.timed),
                                           ("dry.json", self.dry), ("ref.json", self.ref))]

    def analyze(self, **args):
        groups, phones, dry, ref = self.files()
        return prosody.analyze(groups, phones, "Solo", dry, ref, version="take1", ref_origin=-.03, **args)

    def test_contour_is_invariant_to_register_and_distinguishes_a_turn(self):
        for t in self.ref:
            t[1] -= 12
        for t in self.ref[16:22]:
            t[1] += 1.5
        result = self.analyze()
        self.assertFalse(result["heard"])
        self.assertEqual(result["timing"], "shared")
        first, second = result["phrases"]
        a, b = first["notes"]
        self.assertEqual(first["contours"], 2)
        self.assertEqual(first["focus"]["contourGapCents"], 200)
        self.assertEqual(a["svThirdsCents"], [0, 0, 0])
        self.assertEqual(a["dry"]["thirdsCents"], [0, 0, 0])
        self.assertEqual(a["reference"]["thirdsCents"], [-1200, -1050, -1200])
        self.assertEqual(a["reference"]["motionCents"], 0)
        self.assertEqual(a["contourGapCents"], 150)
        self.assertEqual(b["medianGapCents"], 1200)
        self.assertEqual(b["contourGapCents"], 0)
        self.assertEqual(second["notes"][0]["index"], 3)
        self.assertIn("转折", prosody.show(result))

    def test_scoop_vs_fall_and_missing_calculated_pitch(self):
        self.doc["groups"][0].pop("f0")
        for i in range(10, 28):
            self.ref[i][1] += 2 - (i-10)//6
            self.dry[i][1] -= 2 - (i-10)//6
        result = self.analyze(phrases=[("first", "verse", "1", "1")])
        note = result["phrases"][0]["notes"][0]
        self.assertIsNone(note["svThirdsCents"])
        self.assertEqual(note["dry"]["motionCents"], 200)
        self.assertEqual(note["reference"]["motionCents"], -200)
        self.assertEqual(note["contourGapCents"], 400)
        self.assertIn("方向不同", prosody.show(result))

    def test_earlier_consonant_is_not_early_vowel(self):
        note = self.analyze()["phrases"][0]["notes"][0]
        self.assertEqual(note["dry"]["timing"]["attackOffsetMs"], -50)
        self.assertEqual(note["dry"]["timing"]["vowelOffsetMs"], 0)
        self.assertIsNone(note["reference"]["timing"])
        self.assertIsNone(note["laterThanReferenceMs"])
        new = table(self.doc["groups"][0])
        new["verse"][0]["phonemes"][0]["start"] = .12
        result = self.analyze(ref_phones=self.put("reference.json", new))
        note = result["phrases"][0]["notes"][0]
        self.assertEqual(note["laterThanReferenceMs"], -20)
        self.assertIn("早 20.0 ms", prosody.show(result))
        with self.assertRaisesRegex(ValueError, "独立参考"):
            self.analyze(ref_phones=self.root/"phones.json")

    def test_unreliable_missing_and_octave_jump_frames_do_not_form_a_gesture(self):
        for case in ("unvoiced", "threshold", "hole", "octave", "cut"):
            with self.subTest(case=case):
                saved = [row.copy() for row in self.ref]
                if case == "unvoiced":
                    self.ref[14][1] = None
                elif case == "threshold":
                    self.ref[14][2] = .60
                elif case == "hole":
                    del self.ref[14]
                elif case == "octave":
                    self.ref[14][1] += 12
                else:
                    self.ref = self.ref[12:]
                item = self.analyze()["phrases"][0]["notes"][0]
                self.assertIsNone(item["medianGapCents"])
                self.assertIsNone(item["contourGapCents"])
                self.assertIsNotNone(item["dry"]["thirdsCents"])
                self.assertEqual(item["reference"]["expected"], 18)
                self.ref = saved

    def test_short_or_multiple_vowels_do_not_produce_thirds(self):
        notes = self.timed["verse"]
        notes[0]["phonemes"][1]["end"] = .16
        notes[1]["phonemes"] = [dict(symbol="e", start=.35, end=.43), dict(symbol="i", start=.43, end=.53)]
        result = self.analyze()
        a, b = result["phrases"][0]["notes"]
        self.assertEqual(a["medianGapCents"], 0)
        self.assertIsNone(a["contourGapCents"])
        self.assertIsNone(b["medianGapCents"])
        self.assertIn("缺可比", prosody.show(result))

    def test_rejects_ambiguous_scope_and_wrong_clock(self):
        item = ("1", "verse", 1, 2)
        for scope in ([item, item], [("2", "verse", 0, 2)], [("2", "other", 1, 1)], [("2", "verse", 1, 4)]):
            with self.assertRaises(ValueError):
                self.analyze(phrases=scope)
        self.timed["verse"][0]["scoreStart"] += .02
        with self.assertRaisesRegex(ValueError, "工程秒"):
            self.analyze()
        self.doc["version"] = "another"
        with self.assertRaisesRegex(ValueError, "版本"):
            self.analyze()

    def test_early_phone_at_group_edge_keeps_timing_without_extending_pitch_window(self):
        self.doc["groups"][0]["first"] = 200
        phones = self.timed["verse"][0]["phonemes"]
        phones[0]["end"] = phones[1]["start"] = .098
        row = self.analyze()["phrases"][0]["notes"][0]
        self.assertIsNone(row["contourGapCents"])
        self.assertEqual(row["dry"]["timing"]["attackOffsetMs"], -50)
        self.assertEqual(row["dry"]["timing"]["vowelOffsetMs"], -2)

    def test_selection_keeps_original_index_and_rejects_cut_vowel(self):
        group = self.doc["groups"][0]
        group["first"] = 300
        note = self.analyze(phrases=[("one", "verse", 1, 1)])["phrases"][0]["notes"][0]
        self.assertIsNone(note["dry"]["thirdsCents"])
        self.assertIsNone(note["dry"]["timing"])
        group["first"] = 560
        with self.assertRaisesRegex(ValueError, "缺音"):
            self.analyze(phrases=[("one", "verse", 1, 1)])
        phrase = self.analyze(phrases=[("second", "verse", 2, 2)])["phrases"][0]
        self.assertEqual(phrase["notes"][0]["index"], 2)

    def test_frame_grid_and_mismatched_reference_vowel(self):
        ref = table(self.doc["groups"][0])
        ref["verse"][0]["phonemes"][0]["symbol"] = "o"
        item = self.analyze(ref_phones=self.put("other.json", ref))["phrases"][0]["notes"][0]
        self.assertIsNone(item["contourGapCents"])
        self.assertIsNone(item["laterThanReferenceMs"])
        self.assertIn("配对", item["skip"])
        self.dry[9][0] += .002
        with self.assertRaisesRegex(ValueError, "步长"):
            self.analyze()

    def test_cli_no_audio_dependencies_and_never_overwrites(self):
        g, p, dry, ref = self.files()
        dest = self.root/"两字.json"
        cli = [sys.executable, "-B", "-S", "-X", "utf8", "-m", "tools.audio.prosody", g, p, "--track", "Solo",
               "--version", "take1", "--dry-f0", dry, "--ref-f0", ref, "--ref-origin", "-.03",
               "--phrase", "a", "verse", "2", "2", "--phrase", "b", "verse", "3", "3", "--text", "-o", dest]
        result = subprocess.run(cli, cwd=Path(__file__).resolve().parents[2], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("未听审", result.stdout.decode("utf8"))
        data = dest.read_bytes()
        self.assertEqual([p["notes"][0]["index"] for p in json.loads(data)["phrases"]], [2, 3])
        repeat = subprocess.run(cli, cwd=Path(__file__).resolve().parents[2], capture_output=True)
        self.assertNotEqual(repeat.returncode, 0)
        self.assertEqual(dest.read_bytes(), data)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_relative_level_cancels_fader_and_preserves_emphasis_and_spectrum(self):
        import numpy as np
        import soundfile as sf

        rate = 48000
        t = np.arange(120*480)/rate
        low, high = (np.sin(2*np.pi*hz*t) for hz in (400, 3200))
        src = .1*low+.01*high
        take = self.root/"take.wav"
        ref = self.root/"ref.wav"
        sf.write(take, src, rate, subtype="FLOAT")

        def compare(wave):
            sf.write(ref, np.pad(wave, (1440, 0)), rate, subtype="FLOAT")
            return self.analyze(audio=(take, ref))["phrases"][0]["notes"]

        a, b = compare(src/4)
        self.assertAlmostEqual(a["dry"]["acoustics"]["brightnessDb"], -20, delta=.1)
        self.assertAlmostEqual(a["relativeLevelGapDb"], 0, delta=.02)
        self.assertAlmostEqual(b["relativeLevelGapDb"], 0, delta=.02)
        a, b = compare(np.where(t < .30, src*2, src))
        self.assertAlmostEqual(a["relativeLevelGapDb"], -3.01, delta=.02)
        self.assertAlmostEqual(b["relativeLevelGapDb"], 3.01, delta=.02)
        a, b = compare(np.where(t < .30, np.zeros_like(src), src))
        self.assertIsNone(a["reference"]["acoustics"])
        self.assertIsNone(a["contourGapCents"])
        self.assertIsNone(b["relativeLevelGapDb"])
