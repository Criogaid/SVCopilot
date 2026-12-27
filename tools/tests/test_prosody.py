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

    def test_bound_f0_requires_matching_bytes_without_following_paths_in_the_table(self):
        from tools.pitch_frames import frames
        from tools.production_files import digest

        wav = self.root / "source.wav"
        wav.write_bytes(b"source")
        info = dict(source="moved.wav", sha256=digest(wav), frames=self.dry)
        path = self.put("trace.json", info)
        self.assertFalse(frames(path)[1]["matched"])
        self.assertEqual(frames(path, wav)[0], self.dry)
        self.assertTrue(frames(path, wav)[1]["matched"])
        wav.write_bytes(b"other source, same name")
        with self.assertRaisesRegex(ValueError, "来源"):
            frames(path, wav)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            frames(self.put("bad.json", dict(info, sha256="unknown")))

    def test_separation_requires_audio_and_labels_unverified_evidence(self):
        with self.assertRaisesRegex(ValueError, "--audio"):
            self.analyze(ref_vocals=self.root / "vocals.wav")
        report = self.analyze()
        self.assertIn("--ref-vocals", prosody.show(report))
        self.assertFalse(report["sources"]["referenceBinding"]["matched"])

    def waves(self, scale=1., residual=1., lost=(.14, .22)):
        import numpy as np
        import soundfile as sf

        rate = 44100
        t = np.arange(round(1.24*rate))/rate
        tone = .1*np.sin(2*np.pi*400*t)
        merged = np.column_stack((tone, -tone))*scale
        lead = merged.copy()
        lead[(lost[0] <= t) & (t < lost[1])] *= residual
        files = [self.root / (label+".wav") for label in ("take", "reference", "combined")]
        for f, data in zip(files, (tone, lead, merged), strict=True):
            sf.write(f, data, rate, subtype="FLOAT")
        return files

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_separated_voice_mask_is_half_open_in_project_time(self):
        # A periodic residue can still be fairly loud. RMS alone is insufficient.
        a, b, merged = self.waves(residual=.1)
        separate = self.put("independent.json", self.timed)
        report = self.analyze(audio=(a, b), ref_vocals=merged, ref_phones=separate)
        self.assertEqual(report["support"]["weakLeadProject"], [[.11, .19]])
        line = report["phrases"][0]
        x, y = line["notes"]
        self.assertIn("弱主声", x["reference"]["excluded"])
        self.assertIsNotNone(x["reference"]["acoustics"]["rmsDb"])
        self.assertIsNotNone(x["dry"]["thirdsCents"])
        self.assertIsNone(x["reference"]["medianCents"])
        self.assertIsNone(x["laterThanReferenceMs"])
        self.assertEqual(y["medianGapCents"], 0)
        self.assertEqual(line["levelPairs"], 1)
        self.assertTrue(all(value is None for value in line["focus"].values()))
        self.assertIn("弱主声", prosody.show(report))
        self.waves(residual=.01, lost=(.32, .38))  # ends exactly at second vowel
        line = self.analyze(audio=(a, b), ref_vocals=merged)["phrases"][0]
        self.assertEqual(line["paired"], 2)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_relative_floor_preserves_a_quiet_recording_and_is_selection_independent(self):
        for scale in (.0001, .1, 4):
            a, b, c = self.waves(scale=scale)
            line = self.analyze(audio=(a, b), ref_vocals=c)["phrases"][0]
            self.assertEqual(line["paired"], 2)
            self.assertAlmostEqual(line["notes"][0]["relativeLevelGapDb"], 0, delta=.02)
        a, b, _ = self.waves(residual=.0001, lost=(.08, .34))
        for selected in ((), [("one", "verse", 1, 1)]):
            line = self.analyze(audio=(a, b), phrases=selected)["phrases"][0]
            self.assertIn("极弱", line["notes"][0]["reference"]["excluded"])
            self.assertIsNone(line["focus"]["relativeLevelGapDb"])

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_refuse_wrong_clock_or_same_stem(self):
        import soundfile as sf

        a, b, c = self.waves()
        with self.assertRaisesRegex(ValueError, "合并人声"):
            self.analyze(audio=(a, b), ref_vocals=b)
        data, rate = sf.read(c)
        for wrong, sr in ((data[:-1], rate), (data, 48000)):
            sf.write(c, wrong, sr)
            with self.assertRaisesRegex(ValueError, "采样率和长度"):
                self.analyze(audio=(a, b), ref_vocals=c)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_weak_lead_survives_clip_gain_and_subframe_shift(self):
        for scale, offset in ((.04, 0), (.1, .001), (1., .009)):
            with self.subTest(scale=scale, offset=offset):
                a, b, c = self.waves(scale=scale, residual=.1, lost=(.14+offset, .20+offset))
                line = self.analyze(audio=(a, b), ref_vocals=c)["phrases"][0]
                self.assertIsNone(line["focus"]["relativeLevelGapDb"])
                self.assertIn("弱主声", line["notes"][0]["reference"]["excluded"])

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_silence_cannot_rank_an_independent_boundary(self):
        a, b, _ = self.waves(scale=0.)
        phones = table(self.doc["groups"][0])
        phones["verse"][0]["phonemes"][0]["start"] = .15
        line = self.analyze(audio=(a, b), ref_phones=self.put("independent.json", phones))["phrases"][0]
        row = line["notes"][0]
        self.assertEqual(row["reference"]["timing"]["vowelOffsetMs"], 50)
        self.assertIsNone(row["laterThanReferenceMs"])
        self.assertIsNone(line["focus"]["laterThanReferenceMs"])

    def test_table_changed_while_measuring_cannot_borrow_the_new_hash(self):
        from unittest.mock import patch
        original = prosody._summarize
        def mutate(*args):
            self.put("phones.json", {})
            return original(*args)
        with patch.object(prosody, "_summarize", side_effect=mutate):
            with self.assertRaisesRegex(ValueError, "测量期间改变"):
                self.analyze()

    def test_mask_edges_compare_samples_not_fractional_seconds(self):
        weak = [(.1, .35)]
        self.assertFalse(prosody._overlap(.349999, .48, weak, -.03, 44100))
        self.assertTrue(prosody._overlap(.34997, .48, weak, -.03, 44100))
        self.assertFalse(prosody._overlap(.01, .1, weak, -.03, 44100))

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_copied_tables_and_vocals_cannot_confirm_independent_observations(self):
        self.doc.pop("version")
        a, b, c = self.waves()
        c.write_bytes(b.read_bytes())
        report = self.analyze(audio=(a, b), ref_vocals=c, ref_phones=self.put("copy.json", self.timed))
        self.assertEqual(report["timing"], "shared")
        self.assertIn("内容相同", prosody.show(report))
        self.assertIn("调用者声明", prosody.show(report))
        self.assertEqual(len(report["sources"]["sha256"]), 5)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要根目录音频环境")
    def test_split_near_sixty_ms_and_at_the_power_ratio_limit(self):
        import numpy as np
        from tools.audio.lead_support import weak_lead

        for rate in (44100, 48000):
            t = np.arange(rate)/rate
            vocals = .1*np.cos(2*np.pi*500*t)[:,None]
            for size in (.059,.06):
                for delta in (0, 1, rate//2000, round(rate/1000)-1):
                    for gain in (-18., -20.):
                        start = round(rate*.30)+delta
                        lead = vocals.copy()
                        lead[start:start+round(rate*size)] *= 10**(gain/20)
                        spans = weak_lead(vocals,lead,rate,0)
                        with self.subTest(rate=rate,shift=delta,duration=size,gain=gain):
                            self.assertEqual(len(spans), int(size>=.06))
            self.assertFalse(weak_lead(vocals, vocals*10**(-17.999/20), rate, 0))
