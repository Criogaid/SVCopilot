"""Known vowel spectra, pitch contours and phoneme posteriors."""

from __future__ import annotations

import math
import unittest
from collections import defaultdict
from importlib.util import find_spec
from itertools import groupby, product
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase, cli, harmonic, phoneme_network, timing

if TYPE_CHECKING or VOCAL:
    import numpy as np
    from numpy.typing import NDArray

    from tools.audio import diction, pitch_gesture as gesture, reference_prep as ref, voice_features, voice_timbre
    from tools.audio.pitch_gesture import Note
    from tools.audio.voice_features import Voice


class TimbreTests(VocalCase):
    FORMANTS = (600, 1500, 2700)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        t = np.arange(RATE) / RATE

        def vowel(hz: int):
            freq = np.arange(hz, 8000, hz)
            distance = (freq[:, None] - cls.FORMANTS) / 125
            level = 0.2 + np.exp(-0.5 * distance ** 2).sum(axis=1)
            return freq, 0.025 * level[:, None] * np.sin(2 * np.pi * freq[:, None] * t)

        def measure(name: str, samples: NDArray[np.float64], hz: int = 120):
            audio = cls.pitched_wav(name, samples, hz)
            return cli(voice_timbre, audio, "--range", 0.25, 0.75)

        freq, parts = vowel(120)
        clean = parts.sum(axis=0)
        audio = cls.pitched_wav("元音.wav", clean, 120)
        cls.identical = cli(voice_timbre, audio, "--range", 0.25, 0.75, "--compare", audio)
        cls.clean = cls.identical["A"]
        cls.darker = measure("暗.wav", clean - 0.5 * parts[freq > 1000].sum(axis=0))
        cls.stronger = measure("基频.wav", clean + parts[0])
        noise = np.random.default_rng(27).normal(size=len(t))
        cls.noisy = measure("噪声.wav", clean + 0.4 * clean.std() * noise)
        cls.sparse = measure("高音.wav", vowel(300)[1].sum(axis=0), 300)
        tone = harmonic(220)
        cls.tone = measure("谐波.wav", tone, 220)
        # The added component has one tenth of the harmonic signal's RMS, i.e. -20 dB.
        half = 0.1 * np.sqrt(2) * tone.std() * np.sin(2 * np.pi * 110 * t)
        cls.doubled = measure("双周期.wav", tone + half, 220)

    def test_dense_harmonics_locate_all_formants(self):
        peaks = self.clean["resonances"]
        for center in self.FORMANTS:
            with self.subTest(hz=center):
                self.assertTrue(any(abs(p["hz"] - center) <= 50 for p in peaks), peaks)

    def test_harmonics_over_250_hz_apart_do_not_resolve_peaks(self):
        self.assertAlmostEqual(self.sparse["hz"], 300, delta=1)
        self.assertTrue(self.sparse["envelopeDb"])
        self.assertEqual(self.sparse["resonances"], [])

    def test_halving_upper_amplitudes_reduces_alpha_by_six_db(self):
        self.assertAlmostEqual(self.darker["alphaDb"] - self.clean["alphaDb"], 20 * math.log10(0.5), delta=0.5)
        self.assertGreater(voice_timbre.contrast(self.clean, self.darker)["distanceDb"], 0)

    def test_doubling_the_fundamental_raises_h1_minus_h2_by_six_db(self):
        self.assertAlmostEqual(self.stronger["h1h2Db"] - self.clean["h1h2Db"], 20 * math.log10(2), delta=0.5)

    def test_noise_reduces_cepstral_peak_prominence(self):
        self.assertLess(self.noisy["cppDb"], self.clean["cppDb"])

    def test_half_rate_component_stands_out_above_the_floor(self):
        sub = self.doubled["subharmonic"]
        self.assertGreater(sub["halfDb"], self.tone["subharmonic"]["halfDb"])
        self.assertAlmostEqual(sub["halfDb"], -20, delta=1)
        self.assertGreater(sub["halfAboveFloorDb"], 0)

    def test_identical_vowel_has_zero_distance_and_zero_deltas(self):
        result = self.identical
        self.assertEqual(result["A"], result["B"])
        self.assertEqual(result["distanceDb"], 0)
        self.assertIn("envelopeDb", result["delta"])
        for key, value in result["delta"].items():
            with self.subTest(field=key):
                if isinstance(value, dict):
                    self.assertEqual(set(value.values()), {0})
                else:
                    self.assertEqual(value, 0)


def vowel_note(start: float, end: float, pitch: float = 69) -> Note:
    return Note("あ", (("a", start, end),), start, start, end, pitch, start)


class GestureTests(VocalCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.audio = cls.pitched_wav("歌.wav", harmonic(440), 440)
        cls.frames = np.arange(100)  # 10 ms per frame.

    def notes(self, cents: NDArray[np.float64], *line: Note):
        voice = Voice(self.audio, 0, 0, 1)
        voice.midi = 69 + cents / 100
        phrases = gesture.analyze(voice, 0, 1, [line])["phrases"]
        assert isinstance(phrases, list)
        return phrases[0]["notes"]

    def test_scoop_and_fall_are_relative_to_the_held_center(self):
        cents = np.interp(self.frames, [2, 11, 85, 97], [-120, 0, 0, -150])
        row, = self.notes(cents + 15, vowel_note(0, 1))
        self.assertEqual(row["centerCents"], 15)
        self.assertEqual(row["startCents"], -120)
        self.assertEqual(row["endCents"], -150)
        self.assertAlmostEqual(row["settleMs"], 100, delta=30)
        self.assertAlmostEqual(row["leaveMs"], 120, delta=30)

    def test_glide_measures_ten_to_ninety_percent_and_excursions(self):
        # A linear 500 cent step over 100 ms crosses 10% and 90% at 460 and 540 ms.
        cents = np.interp(self.frames, [40, 43, 45, 55, 57, 60], [0, -50, 0, 500, 575, 500])
        first, second = self.notes(cents, vowel_note(0, 0.5), vowel_note(0.5, 1, 74))
        self.assertTrue(first["joined"])
        move = second["transition"]
        self.assertEqual(move["fromCents"], -500)
        self.assertEqual(move["glideMs"], 80)
        self.assertEqual(move["midpointMs"], 0)
        self.assertEqual(move["preparationCents"], 50)
        self.assertEqual(move["overshootCents"], 75)

    def test_unvoiced_consonant_breaks_the_glide(self):
        cents = np.where(self.frames < 46, 0.0, 500.0)
        cents[46:54] = np.nan
        second = Note("か", (("k", 0.46, 0.54), ("a", 0.54, 1)), 0.46, 0.54, 1, 74, 0.5)
        first, last = self.notes(cents, vowel_note(0, 0.46), second)
        self.assertTrue(first["joined"])
        self.assertIsNone(last["transition"])

    def test_higher_following_note_is_outside_the_overshoot_window(self):
        cents = np.interp(self.frames, [45, 55, 61, 62], [0, 500, 500, 900])
        _, short, _ = self.notes(cents, vowel_note(0, 0.5), vowel_note(0.5, 0.62, 74), vowel_note(0.62, 1, 78))
        self.assertEqual(short["transition"]["overshootCents"], 0)

    def test_no_measured_tail_is_not_a_flat_release(self):
        cents = np.zeros(100)
        cents[4:] = np.nan
        short, = self.notes(cents, vowel_note(0, .13))
        self.assertIsNone(short["centerCents"])
        self.assertEqual(short["f0Coverage"], {"frames": 13, "voiced": 4, "headMissing": 0, "tailMissing": 9})
        cents[:65] = 0
        row, = self.notes(cents, vowel_note(0, 1))
        self.assertEqual(row["centerCents"], 0)
        self.assertEqual(row["startCents"], 0)
        self.assertIsNone(row["endCents"])
        self.assertIsNone(row["leaveMs"])
        self.assertEqual(row["f0Coverage"]["tailMissing"], 35)
        reverse, = self.notes(cents[::-1], vowel_note(0, 1))
        self.assertIsNone(reverse["startCents"])
        self.assertIsNone(reverse["settleMs"])
        self.assertEqual(reverse["endCents"], 0)
        none, = self.notes(np.full(100, np.nan), vowel_note(0, 1))
        self.assertEqual(none["f0Coverage"]["voiced"], 0)
        self.assertEqual(none["f0Coverage"]["tailMissing"], 100)

    def test_three_missing_edge_frames_suppress_only_that_edge(self):
        for head, tail in ((2, 3), (3, 2)):
            cents = np.zeros(100)
            cents[:head] = np.nan
            cents[-tail:] = np.nan
            row, = self.notes(cents, vowel_note(0, 1))
            self.assertEqual(row["startCents"], 0 if head < 3 else None)
            self.assertEqual(row["endCents"], 0 if tail < 3 else None)
            self.assertEqual(row["centerCents"], 0)

    def test_mid_note_bend_has_the_injected_peak_and_width(self):
        cents = np.interp(self.frames, [43, 50, 57], [0, 140, 0])
        row, = self.notes(cents, vowel_note(0, 1))
        bend, = row["bends"]
        self.assertEqual(bend["cents"], 140)
        self.assertAlmostEqual(bend["seconds"], 0.5, delta=0.01)
        self.assertAlmostEqual(bend["ms"], 140, delta=20)

    def test_regular_vibrato_does_not_count_as_bends(self):
        row, = self.notes(80 * np.sin(2 * np.pi * 6 * self.frames / 100), vowel_note(0, 1))
        self.assertEqual(row["bends"], [])

    def test_leap_decoder_can_recover_a_bend_inside_a_vowel(self):
        cents = np.zeros(100)
        cents[47:54] = np.nan
        recovered = [[i / 100, 72, 1] for i in range(47, 54)]
        with patch.object(gesture, "crepe_pitch", return_value=recovered) as decode:
            row, = self.notes(cents, vowel_note(0, 1))
        self.assertTrue(decode.call_args.kwargs["leaps"])
        bend, = row["bends"]
        self.assertEqual(bend["cents"], 300)


def alignment_totals(odds: NDArray[np.float64]) -> defaultdict[tuple[int, ...], float]:
    totals: defaultdict[tuple[int, ...], float] = defaultdict(float)
    for path in product(range(np.size(odds, axis=1)), repeat=len(odds)):
        # Collapse repeats before dropping blanks, so (1, 0, 1) still gives two phones.
        phones = tuple(label for label, _ in groupby(path) if label)
        totals[phones] += math.prod(odds.item(t, label) for t, label in enumerate(path))
    return totals


class DictionAndCommandTests(VocalCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.timed = timing(cls.root)
        cls.audio = cls.pitched_wav("主唱 あ.wav", harmonic(440), 440)
        t = np.arange(RATE) / RATE
        tone = 0.2 * np.sin(2 * np.pi * 1000 * t)
        # Half amplitude at 315 ms, distinct from both the score (250 ms) and the vowel (300 ms).
        cls.attack = cls.wav("起音.wav", tone * np.clip((t - 0.295) / 0.04, 0, 1))
        cls.steady = cls.wav("持续.wav", tone)
        cls.burst = harmonic(165) * ((t > 0.2) & (t < 0.8))

    def posterior(self, labels: list[int]):
        # CTC frames use 0 for blank. Leave a small nonzero probability for every alternative.
        model = Mock(names={1: "k", 2: "a", 3: "i"})
        model.odds.return_value = 0.001 + 0.996 * np.eye(4)[labels]
        return patch.object(ref, "Recognizer", return_value=model)

    def heard(self, labels: list[int], audio: Path | None = None):
        with self.posterior(labels):
            result = cli(diction, audio or self.audio, *self.timed)
        return result["phrases"][0]["notes"][0]

    @unittest.skipUnless(find_spec("onnxruntime"), "Requires onnxruntime")
    def test_recognizer_decodes_the_same_probabilities_and_times(self):
        self.enterContext(phoneme_network(self.root))
        model = ref.Recognizer()
        samples = np.column_stack((self.burst, self.burst))
        odds = model.odds(samples)
        np.testing.assert_allclose(odds.sum(axis=1), 1, atol=1e-6)
        runs = groupby(enumerate(odds.argmax(axis=1)), key=lambda item: item[1])
        expected = [(next(frames)[0], label) for label, frames in runs if label in model.names]
        heard = model.run(samples, 10)
        self.assertTrue(heard)
        for item, (frame, label) in zip(heard, expected, strict=True):
            self.assertEqual(item["symbol"], model.names[label])
            confidence, seconds = item["confidence"], item["seconds"]
            assert isinstance(confidence, float) and isinstance(seconds, float)
            self.assertAlmostEqual(confidence, odds[frame, label], delta=0.00051)
            # 200 ms of left padding, 25 ms analysis window, 20 ms stride.
            self.assertAlmostEqual(seconds, 10 - 0.2 + 0.0125 + 0.02 * frame, delta=0.00051)

    def test_judge_matches_all_ctc_alignments_for_substitutions_and_deletions(self):
        symbols = 3
        for seed, frames in enumerate((1, 2, 3, 5, 6)):
            odds = np.random.default_rng(seed).dirichlet(np.ones(symbols + 1), size=frames)
            totals = alignment_totals(odds)
            for wanted in ((1,), (2, 3), (1, 1), (1, 2, 1), (1, 1, 2), (3, 2, 2)):
                with self.subTest(frames=frames, wanted=wanted), np.errstate(invalid="raise"):
                    actual = diction.judge(odds, list(wanted), symbols)
                    self.assertEqual(len(actual), len(wanted))
                    for i, (share, rival) in enumerate(actual):
                        left, right = wanted[:i], wanted[i + 1:]
                        scores = [totals[left + right]]  # Rival 0 deletes this phone.
                        scores.extend(totals[left + (p,) + right] for p in range(1, symbols + 1))
                        own = scores[wanted[i]]
                        expected = math.log(own / sum(scores)) if own else -math.inf
                        self.assertAlmostEqual(share, expected, delta=1e-12)
                        scores[wanted[i]] = -1
                        self.assertEqual(rival, scores.index(max(scores)))

    def test_correct_phones_score_high(self):
        row = self.heard([0, 1, 1, 0, 2, 2, 0])
        self.assertGreater(row["clarity"]["1 k"], 0.95)
        self.assertGreater(row["clarity"]["2 a"], 0.95)

    def test_substitution_names_the_actual_vowel(self):
        row = self.heard([0, 1, 1, 0, 3, 3, 0])
        self.assertLess(row["clarity"]["2 a"], 0.05)
        self.assertEqual(row["rivals"][1], "i")

    def test_missing_consonant_prefers_deletion(self):
        row = self.heard([0, 0, 0, 0, 2, 2, 0])
        self.assertLess(row["clarity"]["1 k"], 0.05)
        self.assertEqual(row["rivals"][0], "")

    def test_attack_halfway_time_is_relative_to_score_and_rise_is_capped(self):
        row = self.heard([0, 1, 2, 0], self.attack)
        self.assertEqual(row["consonantMs"], 100)
        self.assertAlmostEqual(row["onset"]["halfMs"], 65, delta=4)
        self.assertAlmostEqual(row["onset"]["riseMs"], 32, delta=5)
        self.assertEqual(row["onset"]["riseDb"], 60)

    def test_steady_level_has_no_onset(self):
        self.assertIsNone(self.heard([0, 1, 2, 0], self.steady)["onset"])

    def test_pitch_in_capture_is_already_transposed(self):
        row = cli(gesture, self.audio, *self.timed)["phrases"][0]["notes"][0]
        self.assertEqual(row["centerCents"], -12)  # Only the score's 12 cent detune remains.
        self.assertEqual(row["scoreOffsetMs"], 50)

    def test_vocal_commands_accept_unicode_paths_without_backing_and_reject_backing(self):
        for module in (voice_features, voice_timbre, gesture, diction):
            with self.subTest(command=module.__name__), self.posterior([0, 1, 2, 0]):
                result = cli(module, self.audio, *self.timed)
                self.assertEqual(result["phrases"][0]["notes"][0]["lyric"], "か")
                self.reject(module, self.audio, *self.timed, "--backing", self.audio, hint="--backing")

    def test_vocal_commands_preserve_existing_output(self):
        output = self.root / "结果 い.json"
        _ = output.write_bytes(b"preserve")
        for module in (voice_features, voice_timbre, gesture, diction):
            with self.subTest(command=module.__name__), self.posterior([0, 1, 2, 0]):
                self.reject(module, self.audio, *self.timed, "-o", output, hint=output.name)
                self.assertEqual(output.read_bytes(), b"preserve")
