"""Calibrated loudness in noise and pitch against harmonic backing tracks."""

from __future__ import annotations

import math
import unittest
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, VocalCase, cli, harmonic, timing

if TYPE_CHECKING or AUDIO:
    import numpy as np
    from numpy.typing import NDArray
    from scipy.signal import butter, sosfiltfilt

    from tools.audio import blend, masking, pitch_gesture
    from tools.audio.common import Clip


class MaskingTests(AudioCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ear = masking.Ear()
        t = np.arange(RATE) / RATE
        white = np.random.default_rng(2).standard_normal(len(t))
        cls.tones, cls.noise = {}, {}
        for hz in (700, 1000):
            cls.tones[hz] = np.sin(2 * np.pi * hz * t)
            band = butter(4, (0.9 * hz, 1.1 * hz), btype="bandpass", fs=RATE, output="sos")
            noise = sosfiltfilt(band, white)
            # Unit total mean square across the two identical channels, just like the sine.
            cls.noise[hz] = noise / np.sqrt(2 * np.mean(noise ** 2))
        cls.zero = np.zeros_like(t)
        cls.silent = cls.wav("静音.wav", cls.zero)
        vocal = cls.wav("主唱.wav", 0.09 * cls.tones[1000])
        # The noise stops at the transition from the consonant to the vowel.
        backing = cls.wav("伴奏.wav", 0.15 * cls.noise[1000] * (t < 0.3))
        cls.stems = ("--vocal", vocal, "--backing", backing)
        cls.timed = timing(cls.root)

    def measure(self, vocal: NDArray[np.float64], backing: NDArray[np.float64], level: float = 60):
        voice, masker = (Clip(np.column_stack((x, x)), 0) for x in (vocal, backing))
        found = masking.measure(self.ear, voice, masker, 10 ** (level / 10), 0, 0.5)
        # Keep the tapered frames at either end out of the SPL calibration.
        return masking.summary(self.ear, found, 0.05, 0.45, False)

    def audible_loss(self, tone: int, masker: int, db: float) -> float:
        backing = self.noise[masker] * 10 ** ((db - 60) / 20)
        loss = self.measure(self.tones[tone], backing)["lostPhon"]
        assert isinstance(loss, float)
        return loss

    def test_one_khz_reference_in_quiet_and_doubling_per_ten_db(self):
        previous = None
        for level in range(40, 91, 10):
            with self.subTest(db_spl=level):
                row = self.measure(self.tones[1000], self.zero, level)
                self.assertEqual(row["lostPhon"], 0)
                sones = row["sones"]
                assert isinstance(sones, float)
                if level <= 60:
                    expected = 2 ** ((level - 40) / 10)
                    self.assertAlmostEqual(sones, expected, delta=0.2 * expected)
                if previous is not None:
                    self.assertAlmostEqual(sones / previous, 2, delta=0.3)
                previous = sones

    def test_increasing_masker_level_increases_loss(self):
        losses = [self.audible_loss(1000, 1000, db) for db in (30, 40, 50, 60, 70)]
        for low, high in zip(losses, losses[1:]):
            self.assertGreater(high, low, losses)

    def test_high_level_noise_masks_upward_more_than_downward(self):
        # Hold the tone at 60 dB SPL and the noise at 85 dB SPL, then swap the frequencies.
        self.assertGreater(self.audible_loss(1000, 700, 85), self.audible_loss(700, 1000, 85))

    def test_silent_vocal_has_no_measurable_loss(self):
        row = self.measure(self.zero, self.noise[1000])
        self.assertEqual(row["sones"], 0)
        self.assertIsNone(row["lostPhon"])

    def test_step_mode_uses_playback_level_and_local_backing(self):
        soft, loud = [cli(masking, *self.stems, "--step", 0.5, "--level", db)["phrases"] for db in (55, 75)]
        self.assertEqual([row["seconds"] for row in loud], [[0, 0.5], [0.5, 1]])
        self.assertGreater(loud[0]["lostPhon"], 0)
        self.assertEqual(loud[1]["lostPhon"], 0)
        for a, b in zip(soft, loud, strict=True):
            self.assertAlmostEqual(b["sones"] / a["sones"], 4, delta=0.8)

    def test_note_mode_separates_consonant_from_vowel(self):
        phrase, = cli(masking, *self.stems, *self.timed)["phrases"]
        self.assertEqual(phrase["seconds"], [0.2, 0.8])
        note, = phrase["notes"]
        self.assertEqual(note["lyric"], "か")
        self.assertGreater(note["consonantLostPhon"], note["vowelLostPhon"])

    def test_cli_rejects_silence_and_uncovered_range(self):
        self.reject(masking, "--vocal", self.silent, "--backing", self.silent, hint="静音")
        self.reject(masking, *self.stems, "--range", 0.5, 1.2, hint="--range")

    def test_cli_rejects_incomplete_timing(self):
        for i in range(0, len(self.timed), 2):
            with self.subTest(missing=self.timed[i]):
                partial = self.timed[:i] + self.timed[i + 2:]
                self.reject(masking, *self.stems, *partial, hint=str(self.timed[i]))


def cancelled_pair(hz):
    primary = harmonic(hz)
    residual = 0.03 * harmonic(hz * 2 ** (45 / 1200))
    return np.column_stack((primary + residual, -primary + residual))


class BlendWindowTests(AudioCase):
    @staticmethod
    def sounding(cents, origin=0.0):
        """Synthesize the voiced motion. Only the decoder output is supplied directly."""
        voice = blend.Voice.__new__(blend.Voice)
        grid = np.arange(len(cents)) / 100
        voice.times = origin + grid
        voice.midi = 69 + np.asarray(cents, dtype=float) / 100
        known = np.isfinite(voice.midi)
        midi = np.interp(np.arange(RATE) / RATE, grid[known], voice.midi[known])
        phase = 2 * np.pi * np.cumsum(440 * 2 ** ((midi - 69) / 12)) / RATE
        vocal = sum(0.2 * np.sin(k * phase) / k for k in range(1, 13))
        voice.clip = Clip(np.column_stack((vocal, vocal)), origin)
        voice.backing = Clip(np.repeat(harmonic(220)[:, None], 2, axis=1), origin)
        end = origin + len(cents) / 100
        note = blend.Note("あ", (("a", origin, end),), origin, origin, end, 69, origin)
        return voice, note

    def assert_unmeasured(self, row, reason):
        self.assertIsNone(row["tuningCents"])
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])
        self.assertIn(reason, row["issue"])

    def test_a_moving_or_periodic_pitch_is_not_a_detuned_held_note(self):
        for values, reason in ((np.linspace(-127, 150, 50), "平台"),
                               (25 + 30 * np.sin(2 * np.pi * 5 * np.arange(80) / 100), "颤音")):
            with self.subTest(reason=reason):
                voice, note = self.sounding(values)
                with patch.object(blend, "demodulate", wraps=blend.demodulate) as measure:
                    self.assert_unmeasured(blend.match(voice, note, note.end, 0), reason)
                    measure.assert_not_called()

    def test_two_short_voiced_islands_never_supply_one_pitch_center(self):
        voice, note = self.sounding([20] * 10 + [None] * 10 + [-30] * 10)
        for missing in ("values", "timestamps"):
            with self.subTest(missing=missing):
                if missing == "timestamps":
                    keep = np.isfinite(voice.midi)
                    voice.times, voice.midi = voice.times[keep], voice.midi[keep]
                self.assert_unmeasured(blend.match(voice, note, note.end, 0), "150 ms")

    def test_an_unlabelled_phone_gap_separates_pitch_even_between_decoder_frames(self):
        voice, note = self.sounding([25] * 27)
        voice.periodicity, voice.periodicity_threshold = np.full(27, .9), .35
        for stop, resume, counts in ((.12, .16, [12, 11]), (.125, .126, [13, 14])):
            with self.subTest(stop=stop, resume=resume):
                test = replace(note, phones=(("a", 0., stop), ("i", resume, .27)))
                row = pitch_gesture.gesture(voice, test, None, None)
                self.assertEqual([s["periodicitySummary"]["frames"] for s in row["islands"]], counts)
                self.assertEqual(row["f0Coverage"]["voiced"], sum(counts))
                self.assertEqual(row["islands"][0]["platform"]["audioWindow"][1], stop)
                with patch.object(blend, "partials") as backing:
                    self.assert_unmeasured(blend.match(voice, test, test.end, 0), "150 ms")
                    backing.assert_not_called()
        joined = replace(note, phones=(("a", 0., .12), ("i", .12, .27)))
        self.assertEqual(blend.match(voice, joined, joined.end, 0)["platformSeconds"], [0., .27])

    def test_a_blank_in_the_phone_table_is_not_a_request_to_refill_pitch(self):
        voice, note = self.sounding([25] * 12 + [None] * 4 + [25] * 11)
        test = replace(note, phones=(("a", 0., .12), ("i", .16, .27)))
        with patch.object(pitch_gesture, "crepe_pitch") as decoder:
            row, = pitch_gesture.analyze(voice, 0., .27, [[test]])["phrases"][0]["notes"]
        decoder.assert_not_called()
        self.assertNotIn("refilledFrames", row)
        self.assertEqual(row["used"], 12)

    def test_a_prebeat_voiced_onset_can_carry_a_glide_only_without_a_gap(self):
        voice, note = self.sounding(np.interp(np.arange(80), [31, 39], [0, 300]))
        before = replace(note, phones=(("a", 0., .3),), end=.3)
        for resume in (.345, .346):
            with self.subTest(resume=resume):
                phones = (("m", .3, .345), ("n", resume, .4), ("a", .4, .8))
                after = replace(note, phones=phones, start=.3, onset=.4, pitch=72, score=.41)
                row = pitch_gesture.gesture(voice, after, before, None)
                self.assertEqual(row["scoreOffsetMs"], -10)
                if resume == .345:
                    self.assertEqual(row["transition"]["glideMs"], 64)
                else:
                    self.assertIsNone(row["transition"])

    def test_the_measurement_requires_f0_and_both_audio_sources(self):
        voice, note = self.sounding([25] * 50)
        for name in ("clip", "backing"):
            with self.subTest(source=name):
                clipped = Clip(getattr(voice, name).samples[:RATE // 4], 0)
                with patch.object(voice, name, clipped):
                    self.assert_unmeasured(blend.match(voice, note, note.end, 0), "未覆盖")
        voice.midi[7:] = np.nan
        self.assert_unmeasured(blend.match(voice, note, note.end, 0), "不足 8 帧")
        voice.midi[:] = np.nan
        self.assert_unmeasured(blend.match(voice, note, note.end, 0), "无有效帧")

    def test_an_inverted_main_signal_cannot_leave_the_pitch_reference_to_a_residual(self):
        for source, hz, label in (("backing", 220, "伴奏"), ("clip", 440, "人声")):
            with self.subTest(source=source):
                voice, note = self.sounding([25] * 50)
                samples = getattr(voice, source).samples
                # The later half is intact. Whole-file energy would miss the cancellation.
                samples[:RATE // 2] = cancelled_pair(hz)[:RATE // 2]
                result = blend.match(voice, note, note.end, 0)
                self.assert_unmeasured(result, "抵消")
                self.assertIn(label, result["issue"])
                if source == "backing":
                    self.assertIsNone(blend.partials(voice.backing, 0, note.end))

    def test_a_hard_pan_still_has_a_reliable_mono_projection(self):
        voice, note = self.sounding([25] * 50)
        voice.backing.samples[:, 0] = 0
        voice.clip.samples[:, 1] = 0
        row = blend.match(voice, note, note.end, 0)
        self.assertAlmostEqual(row["bestShiftCents"], -25, delta=2)

    def test_an_exact_150_ms_platform_survives_translation_and_a_cut_does_not(self):
        for origin in (0.2, 112.0):
            with self.subTest(origin=origin):
                voice, note = self.sounding([25] * 15, origin)
                row = blend.match(voice, note, note.end, 0)
                self.assertAlmostEqual(row["tuningCents"], 25)
                self.assertAlmostEqual(row["bestShiftCents"], -25, delta=2)
                self.assert_unmeasured(blend.match(voice, note, note.end - 0.001, 0), "150 ms")

    def test_a_partial_last_frame_cannot_extend_a_plateau_into_a_closure(self):
        for origin in (0., 112.):
            voice, note = self.sounding([25] * 25, origin)
            for stop, label in ((.145, "cl"), (.15, "cl"), (.155, "xsampa:tS")):
                with self.subTest(origin=origin, stop=stop):
                    end = origin + stop
                    test = replace(note, phones=(("a", origin, end), (label, end, origin + .16),
                                                 ("i", origin + .16, note.end)))
                    platform = pitch_gesture.gesture(voice, test, None, None)["islands"][0]["platform"]
                    self.assertLess(platform["window"][1], end)
                    np.testing.assert_allclose(platform["audioWindow"], [origin, end], rtol=0, atol=1e-9)
                    with (patch.object(blend, "demodulate", wraps=blend.demodulate) as pitch,
                          patch.object(blend, "tracked", wraps=blend.tracked) as vocal,
                          patch.object(blend, "partials", wraps=blend.partials) as backing):
                        row = blend.match(voice, test, test.end, 0)
                    if stop < .15:
                        self.assert_unmeasured(row, "150 ms")
                        self.assertIsNone(row["platformSeconds"])
                        for measure in (pitch, vocal, backing):
                            measure.assert_not_called()
                    else:
                        self.assertEqual(row["platformSeconds"], [origin, end])
                        self.assertAlmostEqual(row["tuningCents"], 25)
                        for measure in (pitch, vocal, backing):
                            np.testing.assert_allclose(measure.call_args.args[-2:], [origin, end], rtol=0, atol=1e-9)

    def test_a_later_vowel_has_its_own_boundaries(self):
        voice, note = self.sounding([25] * 34)
        test = replace(note, phones=(("a", 0., .085), ("cl", .085, .097), ("i", .097, .285),
                                     ("xsampa:k", .285, .31), ("a", .31, .34)))
        row = blend.match(voice, test, test.end, 0)
        self.assertEqual(row["platformSeconds"], [.1, .285])
        self.assertAlmostEqual(row["tuningCents"], 25)

    @staticmethod
    def extensions(phones, *, separate=False):
        from tools.tests.test_vocal_design import capture, table

        rows = [(0, 800, 69, "あ"), (800, 1200, 69, "-"), (1200, 1600, 69, "+")]
        doc = capture(rows[:1] if separate else rows)
        timed = table(doc["groups"][0])
        if separate:
            doc["groups"][0]["last"] = 1600  # The phone is not trimmed at the group boundary.
            right = capture(rows[1:])["groups"][0]
            right.update(name="tail", id="B")
            doc["groups"].append(right)
            timed.update(table(right))
        timed["verse"][0]["phonemes"] = [dict(symbol=s, start=a, end=b) for s, a, b in phones]
        for n in timed["tail"] if separate else timed["verse"][1:]:
            n["phonemes"] = []
        with patch("tools.audio.common.read", side_effect=[doc, timed]):
            return blend.gather(None, None, "Solo")

    def test_untimed_extensions_require_a_vowel_from_the_same_group(self):
        voice, _ = self.sounding([25] * 80)
        for phones, separate in (([("a", 0., .399999)], False), ([("a", 0., .4)], False),
                                 ([("a", 0., .39), ("cl", .39, .45), ("i", .45, .58)], False),
                                 ([("a", 0., .39), ("i", .45, .58)], False),
                                 ([("a", 0., .78)], True)):
            with self.subTest(phones=phones, separate=separate):
                notes = self.extensions(phones, separate=separate)
                report = pitch_gesture.analyze(voice, 0, .8, [notes])
                first, *rest = report["phrases"][0]["notes"]
                self.assertAlmostEqual(first["centerCents"], 25)
                self.assertFalse(first["joined"])
                for note, observed in zip(notes[1:], rest, strict=True):
                    self.assertFalse(observed["joined"])
                    self.assertIsNone(observed["scoreOffsetMs"])
                    self.assertIsNone(observed["centerCents"])
                    self.assertIn("元音", observed["issue"])
                    self.assertEqual(observed["islands"], [])
                    self.assertEqual(observed["f0Coverage"]["frames"], 0)
                    self.assert_unmeasured(blend.match(voice, note, note.end, 0), "元音")

    def test_only_the_actual_remainder_of_the_vowel_can_supply_a_platform(self):
        voice, _ = self.sounding([25] * 80)
        for tail in (.400001, .58):
            with self.subTest(tail=tail):
                first, mid, last = self.extensions([("a", 0., tail)])
                self.assertAlmostEqual(mid.end, tail)
                self.assertTrue(pitch_gesture.gesture(voice, first, None, mid)["joined"])
                self.assertFalse(pitch_gesture.gesture(voice, mid, first, last)["joined"])
                self.assert_unmeasured(blend.match(voice, last, last.end, 0), "元音")
                row = blend.match(voice, mid, mid.end, 0)
                if tail == .58:
                    self.assertEqual(row["platformSeconds"], [.4, .58])
                else:
                    self.assert_unmeasured(row, "150 ms")
        first, mid, last = self.extensions([("a", 0., .46), ("xsampa:i", .46, .78)])
        self.assertEqual([n.end for n in (first, mid, last)], [.4, .6, .78])
        self.assertEqual(blend.match(voice, last, last.end, 0)["platformSeconds"], [.6, .78])

    def test_the_vocal_and_backing_use_the_same_sustained_sound_after_the_motion(self):
        vibrato = 25 + 30 * np.sin(2 * np.pi * 5 * np.arange(75) / 100)
        for values, start in ((np.r_[np.linspace(-370, 20, 50), [25] * 20], 0.5),
                              (np.r_[vibrato, [25] * 25], 0.8),
                              ([10] * 20 + [None] * 10 + [25] * 35, 0.3)):
            with self.subTest(start=start):
                voice, note = self.sounding(values)
                # A different chord before the platform must not determine the adjustment.
                cut = round(start * RATE)
                voice.backing.samples[:cut] = harmonic(260)[:cut, None]
                with (patch.object(blend, "demodulate", wraps=blend.demodulate) as pitch,
                      patch.object(blend, "tracked", wraps=blend.tracked) as vocal,
                      patch.object(blend, "partials", wraps=blend.partials) as backing):
                    row = blend.match(voice, note, note.end, 0)
                self.assertEqual(row["seconds"], [0.0, note.end])
                self.assertEqual(row["platformSeconds"], [start, note.end])
                self.assertAlmostEqual(row["tuningCents"], 25)
                self.assertAlmostEqual(row["bestShiftCents"], -25, delta=2)
                for measured in (pitch, vocal, backing):
                    np.testing.assert_allclose(measured.call_args.args[-2:], [start, note.end], rtol=0, atol=1e-9)

    def report(self, values):
        voice, note = self.sounding(values)
        row = blend.match(voice, note, note.end, 0)
        return {"phrases": [{"text": note.lyric, "notes": [row]}]}

    def test_ab_keeps_both_local_measurements_without_subtracting_different_windows(self):
        a = self.report([10] * 70)
        b = self.report(np.r_[np.linspace(-370, 20, 50), [25] * 20])
        row, = blend.compare(a, b)["phrases"][0]["notes"]
        self.assertAlmostEqual(row["A"]["tuningCents"], 10)
        self.assertAlmostEqual(row["B"]["tuningCents"], 25)
        self.assertIsNone(row["delta"])
        self.assertIn("同窗", row["issue"])

    def test_ab_pitch_change_does_not_wrap_at_a_new_nearest_semitone(self):
        for a, b in ((49, 51), (-49, -51), (22, 122)):
            with self.subTest(a=a, b=b):
                comparison = blend.compare(self.report([a] * 50), self.report([b] * 50))
                row, = comparison["phrases"][0]["notes"]
                self.assertNotIn("tuningCents", row["delta"])
                self.assertAlmostEqual(row["delta"]["centerCents"], b - a)
                self.assertIn("半音", row["issue"])


@unittest.skipUnless(find_spec("librosa"), "Requires librosa")
class BlendTests(VocalCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.timed = timing(cls.root)
        cls.brief = timing(cls.root, end=0.449)  # Vowel starts at 0.3 s.
        # Tuning the whole backing up tests that the pitch reference comes from the recording.
        root = 220 * 2 ** (12 / 1200)
        backing = harmonic(root)
        cls.backing = cls.wav("伴奏 あ.wav", backing)
        cls.short = cls.wav("短伴奏.wav", backing[:RATE // 2])
        cls.fifth = cls.wav("根音与五度.wav", backing + harmonic(root * 1.5))
        cls.silence = cls.wav("静音.wav", np.zeros(RATE))
        cls.vocals = {}
        for cents in (-22, 25, 65, 400):
            hz = 2 * root * 2 ** (cents / 1200)
            cls.vocals[cents] = cls.pitched_wav(f"人声 {cents}.wav", harmonic(hz), hz)

    def match(self, cents: int, backing: Path, *, brief: bool = False):
        timed = self.brief if brief else self.timed
        result = cli(blend, self.vocals[cents], "--backing", backing, *timed)
        return result["phrases"][0]["notes"][0]

    def test_compare_recovers_relative_detuning_and_the_opposite_shift(self):
        result = cli(blend, self.vocals[-22], "--compare", self.vocals[25], "--backing", self.backing, *self.timed)
        row, = result["phrases"][0]["notes"]
        for side, cents in (("A", -22), ("B", 25)):
            with self.subTest(side=side):
                self.assertAlmostEqual(row[side]["tuningCents"], cents, delta=3)
                self.assertAlmostEqual(row[side]["bestShiftCents"], -cents, delta=2)
                self.assertGreater(row[side]["relief"], 0)
        self.assertAlmostEqual(row["delta"]["tuningCents"], 47, delta=0.1)
        self.assertAlmostEqual(row["delta"]["bestShiftCents"], -47, delta=2)

    def test_open_fifth_pulls_equal_tempered_third_toward_five_to_four(self):
        row = self.match(400, self.fifth)
        self.assertAlmostEqual(row["bestShiftCents"], 1200 * math.log2(5 / 4) - 400, delta=2)

    def test_note_shorter_than_150_ms_is_unmeasured(self):
        row = self.match(25, self.backing, brief=True)
        self.assertIsNone(row["tuningCents"])
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_silent_backing_has_no_shift_or_relief(self):
        result = cli(blend, self.vocals[25], "--backing", self.silence, *self.timed)
        self.assertIsNone(result["backingTuningCents"])
        row, = result["phrases"][0]["notes"]
        self.assertIn("伴奏", row["issue"])
        self.assertIsNone(row["tuningCents"])
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_unreliable_global_downmix_cannot_tune_a_clean_local_note(self):
        voice, note = BlendWindowTests.sounding([25] * 20)
        voice.backing.samples[RATE // 5:] = 3 * cancelled_pair(220)[RATE // 5:]
        report = blend.analyze(voice, 0, 1, [[note]])
        self.assertIsNone(report["backingTuningCents"])
        self.assertIn("抵消", report["issue"])
        self.assertEqual(blend.compare(report, report)["issue"], report["issue"])
        row, = report["phrases"][0]["notes"]
        self.assertIsNone(row["tuningCents"])
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_minimum_beyond_half_a_semitone_is_not_clamped_to_the_boundary(self):
        row = self.match(65, self.backing)
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_cli_requires_backing_covering_the_note(self):
        self.reject(blend, self.vocals[25], *self.timed, hint="--backing")
        self.reject(blend, self.vocals[25], *self.timed, "--backing", self.short, hint="伴奏没有覆盖")
