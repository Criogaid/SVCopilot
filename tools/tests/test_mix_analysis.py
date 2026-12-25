"""Calibrated loudness in noise and pitch against harmonic backing tracks."""

from __future__ import annotations

import math
import unittest
import warnings
from importlib.util import find_spec
from pathlib import Path
from typing import TYPE_CHECKING

from tools.tests.audio_fixtures import AUDIO, RATE, VOCAL, AudioCase, VocalCase, cli, harmonic, timing

if TYPE_CHECKING or AUDIO:
    import numpy as np
    from numpy.typing import NDArray
    from scipy.signal import butter, sosfiltfilt

    from tools.audio import masking
    from tools.audio.common import Clip

if TYPE_CHECKING or VOCAL:
    from tools.audio import blend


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
        with warnings.catch_warnings():
            # librosa has no tuning reference in this deliberately silent file.
            warnings.filterwarnings("ignore", "Trying to estimate tuning from empty frequency set", UserWarning)
            row = self.match(25, self.silence)
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_minimum_beyond_half_a_semitone_is_not_clamped_to_the_boundary(self):
        row = self.match(65, self.backing)
        self.assertIsNone(row["bestShiftCents"])
        self.assertIsNone(row["relief"])

    def test_cli_requires_backing_covering_the_note(self):
        self.reject(blend, self.vocals[25], *self.timed, hint="--backing")
        self.reject(blend, self.vocals[25], *self.timed, "--backing", self.short, hint="伴奏没有覆盖")
