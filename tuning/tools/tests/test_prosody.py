"""Synthetic single-voice captures. No SV2 session, recognizer, network or listening."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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

    def test_reference_timing_compares_only_the_selected_effective_phones(self):
        other = deepcopy(self.timed)
        other["verse"][0]["analysis"] = "metadata"
        other["verse"][1]["phonemes"][0]["start"] += .02
        ref = self.put("other.json", other)
        report = self.analyze(ref_phones=ref, phrases=[("one", "verse", 1, 1)])
        self.assertEqual(report["timing"], "shared")
        self.assertIsNone(report["phrases"][0]["notes"][0]["reference"]["timing"])
        report = self.analyze(ref_phones=ref)
        self.assertEqual(report["timing"], "mixed")
        a, b = report["phrases"][0]["notes"]
        self.assertIsNone(a["laterThanReferenceMs"])
        self.assertEqual(b["laterThanReferenceMs"], -20)
        self.assertIn("部分字界共用", prosody.show(report))

    def test_source_claims_and_identical_unbound_rows_are_not_verified_audio(self):
        g, p, dry, _ = self.files()
        for a, b in ((dry, self.put("same.json", self.dry)),
                     (self.put("a.json", dict(sha256="a"*64, frames=self.dry)),
                      self.put("b.json", dict(sha256="a"*64, frames=self.ref)))):
            r = prosody.analyze(g, p, "Solo", a, b, version="take1", ref_origin=0.)
            self.assertIsNone(r["sources"]["sameAudioBytes"])
            self.assertIsNone(r["sources"]["samePcm"])
            self.assertIsNotNone(r["sources"]["comparisonSkip"])
            self.assertEqual(r["phrases"][0]["paired"], 0)
            self.assertIsNotNone(r["phrases"][0]["notes"][0]["dry"]["medianCents"])
        self.assertTrue(r["sources"]["sameF0Source"])
        self.assertFalse(r["sources"]["sameF0Frames"])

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

    def test_submillisecond_group_edge_is_not_a_missing_vowel_or_dropout(self):
        phones = self.timed["verse"][0]["phonemes"]
        phones[0]["end"] = phones[1]["start"] = .0997934
        r = self.analyze()
        item = r["phrases"][0]["notes"][0]["dry"]
        self.assertEqual(item["valid"], item["expected"])
        self.assertEqual(item["groupTrimMs"], [0.207, 0.0])
        self.assertIn("组首", item["skip"])
        self.assertIsNone(item["thirdsCents"])
        self.assertIn("0.207 ms", prosody.show(r))

    def test_group_end_and_shared_vowel_are_different_reasons_to_skip(self):
        self.timed["verse"][2]["phonemes"][0]["end"] += .003
        result = self.analyze()
        item = result["phrases"][-1]["notes"][-1]["dry"]
        self.assertIn("组尾", item["skip"])
        self.assertEqual(item["groupTrimMs"], [0.0, 3.0])
        self.timed["verse"][0]["phonemes"][1]["end"] = .40
        self.timed["verse"][1]["phonemes"] = []
        part = self.analyze()["phrases"][0]["notes"][0]["dry"]
        self.assertNotIn("groupTrimMs", part)
        self.assertIn("归属", part["skip"])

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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_weak_mask_preserves_adjacent_vowels_on_a_cropped_native_grid(self):
        import numpy as np
        import soundfile as sf
        from tools.production_files import digest

        dry, lead, vocals = (self.root / f"{name}.wav" for name in ("dry", "lead", "vocals"))
        for rate in (44100, 48000):
            with self.subTest(rate=rate):
                # Both the weak interval and the CREPE grid start one native sample off the ms grid.
                t = np.arange(12*rate//10)/rate
                full = .08*np.cos(2*np.pi*500*t)
                first, last = round(.32*rate)+1, round(.38*rate)+1
                solo = full.copy()
                solo[first:last] *= 10**(-18/20)
                for path, data in ((dry, full/2), (lead, solo), (vocals, full)):
                    sf.write(path, data, rate, subtype="DOUBLE")
                self.ref = dict(sha256=digest(lead), frames=[[1/rate+i/100, 60.25, .99] for i in range(120)],
                                coverage=dict(sampleRate=rate, sourceFrames=len(t), first=1, last=len(t)))
                a, b = first/rate-.03, last/rate-.03
                self.timed["verse"][0]["phonemes"][1]["end"] = a
                self.timed["verse"][1]["phonemes"][0]["start"] = b
                row = self.analyze(audio=(dry, lead), ref_vocals=vocals)["phrases"][0]
                self.assertEqual(row["paired"], 2)
                self.assertEqual(row["contours"], 2)
                # Extending the previous vowel by one sample must include the first weak frame.
                self.timed["verse"][0]["phonemes"][1]["end"] = a+1/rate
                row = self.analyze(audio=(dry, lead), ref_vocals=vocals)["phrases"][0]
                self.assertEqual(row["paired"], 1)
                before = row["notes"][0]["reference"]
                self.assertIn("弱主声", before["excluded"])
                self.assertEqual(before["valid"], before["expected"]-1)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_weak_lead_survives_clip_gain_and_subframe_shift(self):
        for scale, offset in ((.04, 0), (.1, .001), (1., .009)):
            with self.subTest(scale=scale, offset=offset):
                a, b, c = self.waves(scale=scale, residual=.1, lost=(.14+offset, .20+offset))
                line = self.analyze(audio=(a, b), ref_vocals=c)["phrases"][0]
                self.assertIsNone(line["focus"]["relativeLevelGapDb"])
                self.assertIn("弱主声", line["notes"][0]["reference"]["excluded"])

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_silence_cannot_rank_an_independent_boundary(self):
        a, b, _ = self.waves(scale=0.)
        phones = table(self.doc["groups"][0])
        phones["verse"][0]["phonemes"][0]["start"] = .15
        line = self.analyze(audio=(a, b), ref_phones=self.put("independent.json", phones))["phrases"][0]
        row = line["notes"][0]
        self.assertEqual(row["reference"]["timing"]["vowelOffsetMs"], 50)
        self.assertIsNone(row["laterThanReferenceMs"])
        self.assertIsNone(line["focus"]["laterThanReferenceMs"])

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_audio_required_for_both_sides_before_ranking_a_trimmed_vowel(self):
        a, b, _ = self.waves()
        other = deepcopy(self.timed)
        other["verse"][0]["phonemes"][1]["start"] = .12
        phones = self.timed["verse"][0]["phonemes"]
        phones[0]["end"] = phones[1]["start"] = .0998
        line = self.analyze(audio=(a, b), ref_phones=self.put("other.json", other))["phrases"][0]
        item = line["notes"][0]
        self.assertIn("groupTrimMs", item["dry"])
        self.assertIsNotNone(item["reference"]["timing"])
        self.assertIsNone(item["laterThanReferenceMs"])

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_overlapping_selections_share_acoustics_but_retain_their_own_level_reference(self):
        a, b, _ = self.waves()
        with patch.object(prosody, "_acoustics", wraps=prosody._acoustics) as acoustics:
            one, two = self.analyze(audio=(a, b), phrases=[("last", "verse", 2, 2),
                                                           ("both", "verse", 1, 2)])["phrases"]
        self.assertEqual(acoustics.call_count, 4)
        self.assertNotIn("relativeDb", one["notes"][0]["dry"]["acoustics"])
        self.assertIn("relativeDb", two["notes"][1]["dry"]["acoustics"])

    def test_table_changed_while_measuring_cannot_borrow_the_new_hash(self):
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

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_copied_tables_and_vocals_cannot_confirm_independent_observations(self):
        self.doc.pop("version")
        a, b, c = self.waves()
        c.write_bytes(b.read_bytes())
        report = self.analyze(audio=(a, b), ref_vocals=c, ref_phones=self.put("copy.json", self.timed))
        self.assertEqual(report["timing"], "shared")
        self.assertTrue(report["support"]["referenceVocals"]["sameAudioBytes"])
        self.assertIn("内容相同", prosody.show(report))
        self.assertIn("调用者声明", prosody.show(report))
        self.assertEqual(len(report["sources"]["sha256"]), 5)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_same_wave_on_same_clock_cannot_rank_a_different_label_as_lateness(self):
        import soundfile as sf
        from tools.production_files import digest

        a, copy, _ = self.waves()
        signal, rate = sf.read(a)
        new = deepcopy(self.timed)
        new["verse"][0]["phonemes"][1]["start"] += .02
        labels = self.put("moved.json", new)
        for kind in ("same", "copy", "repack", "inverted"):
            b = a if kind == "same" else copy
            if kind == "copy":
                b.write_bytes(a.read_bytes())
            if kind in ("repack", "inverted"):
                sf.write(b, -signal if kind == "inverted" else signal, rate, subtype="DOUBLE")
            self.dry = dict(sha256=digest(a), frames=[[i/100, 60.25, .96] for i in range(120)])
            self.ref = dict(sha256=digest(b), frames=[[i/100, 61.25, .96] for i in range(120)])
            report = self.analyze(audio=(a, b), origin=-.03, ref_phones=labels)
            sources = report["sources"]
            self.assertEqual(sources["sameAudioBytes"], kind in ("same", "copy"))
            self.assertEqual(sources["samePcm"], kind != "inverted")
            line = report["phrases"][0]
            if kind == "inverted":
                self.assertEqual(line["paired"], 2)
                continue
            self.assertEqual(line["paired"], 0)
            self.assertIsNone(line["notes"][0]["laterThanReferenceMs"])
            self.assertTrue(all(x is None for x in line["focus"].values()))
            self.assertNotIn("早 20.0 ms", prosody.show(report))
            # Distinct excerpts in one file are still valid comparisons.
            self.assertEqual(self.analyze(audio=(a, b))["phrases"][0]["paired"], 2)

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
    def test_repacking_combined_or_reusing_dry_does_not_verify_separation(self):
        import soundfile as sf

        a, b, c = self.waves()
        data, sr = sf.read(b)
        sf.write(c, data, sr, subtype="DOUBLE")
        r = self.analyze(audio=(a, b), ref_vocals=c)
        self.assertFalse(r["support"]["referenceVocals"]["distinct"])
        self.assertFalse(r["support"]["referenceVocals"]["sameAudioBytes"])
        self.assertIn("内容相同", prosody.show(r))
        r = self.analyze(audio=(a, b), ref_vocals=a)
        self.assertTrue(r["support"]["referenceVocals"]["sameAsDry"])
        self.assertIn("与干声采样相同", prosody.show(r))

    @unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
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


@unittest.skipUnless(all(find_spec(k) for k in ("numpy", "soundfile", "scipy")), "需要 tuning/.venv 音频环境")
class StreamTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def test_threshold_and_weak_intervals_cross_blocks_on_the_file_grid(self):
        import numpy as np
        import soundfile as sf
        from tools.audio import lead_support as support

        a, b = self.root/"full.wav", self.root/"solo.wav"
        for rate in (11025, 44100, 48000):
            t = np.arange(4*rate + round(.117*rate))/rate
            tone = .2*np.cos(2*np.pi*300*t)
            full = np.column_stack((tone, -tone))
            sf.write(a, full, rate, subtype="DOUBLE")
            for length in (.059, .06):
                start = 4*rate-round(.03*rate)+1
                lead = full.copy()
                lead[start:start+round(length*rate)] *= .06
                sf.write(b, lead, rate, subtype="DOUBLE")
                x, y = (support.scan(p, split=True) for p in (a, b))
                with patch.object(support, "read_window", wraps=support.read_window) as read:
                    actual = list(support.file_ranges(x, y))
                whole = support.weak_lead(full, lead, rate, 0)
                for span in actual:
                    self.assertTrue(all(t == round(t*rate)/rate for t in span))
                self.assertEqual([[round(t, 6) for t in span] for span in actual], [w["range"] for w in whole])
                self.assertEqual(len(actual), int(length == .06))
                if length == .059:
                    self.assertEqual(read.call_count, 2)
                    for call in read.call_args_list:
                        self.assertLess(call.args[3]-call.args[2], .062)
            # Include a partial 20 ms cell and a final fraction of a millisecond.
            signal = np.random.default_rng(9).normal(0., .1, size=(4*rate+1, 1))
            sf.write(a, signal, rate, subtype="DOUBLE")
            x = support.scan(a, split=True)
            self.assertEqual(len(x.energy), 4000)
            self.assertEqual(x.limit_db, support.low_level_limit(signal, rate))
            self.assertEqual(len(x.levels), len(signal)//round(.02*rate))

    def test_windowed_samples_match_full_resampling_and_dense_notes_share_reads(self):
        import numpy as np
        import soundfile as sf
        from tools.audio import common, lead_support
        from types import SimpleNamespace

        path, rate, origin = self.root/"track.wav", 44100, -.076351
        signal = np.random.default_rng(18).normal(0., .07, size=(11*rate+17, 1))
        sf.write(path, signal, rate, subtype="FLOAT")
        full = common.load(path, origin)
        source = lead_support.scan(path)
        selected, rows = [], {}
        # Includes file boundaries, half-sample ties and a wholly uncovered word.
        starts = [-.5, 0., *(.10051*i for i in range(1, 110)), 10.99, 12.]
        for i, start in enumerate(starts):
            a = origin + (round(start*48000)+.5)/48000
            note = SimpleNamespace(onset=i, end=i+1, bounds=(i,i+1))
            selected.append(SimpleNamespace(note=note, own_vowel=True, partial_vowel=False, vowels=[("a", a, a+.062)]))
            rows[i] = {}
        check = prosody._acoustics

        def compare(clip, start, end):
            np.testing.assert_array_equal(clip.cut(start, end), full.cut(start, end))
            return check(clip, start, end)

        with patch.object(common, "read_window", wraps=common.read_window) as read, \
                patch.object(prosody, "_acoustics", side_effect=compare):
            prosody._sounds(source, origin, selected, rows)
        self.assertEqual(read.call_count, 2)
        for i, part in enumerate(selected):
            self.assertEqual(rows[i]["sound"], check(full, *part.vowels[0][1:]))
        with patch.object(common, "read_window", wraps=common.read_window) as read:
            prosody._sounds(source, origin, selected, {5: {}, 99: {}})
        self.assertEqual(read.call_count, 2)
        self.assertLessEqual(sum(c.args[3]-c.args[2] for c in read.call_args_list), 4.)
