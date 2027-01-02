"""Whole-song word checks on synthetic vowels with fixed phone clarity."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

from tools.phrase_audio import Syllable
from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase, harmonic

if TYPE_CHECKING or VOCAL:
    import numpy as np

    from tools.audio import diction, words
    from tools.audio.common import Clip, phrases


def phone(symbol: str, clarity: float, rival: str = "") -> dict[str, object]:
    return {"symbol": symbol, "clarity": clarity, "rival": rival}


def tone_take(items: list[Syllable]) -> words.Take:
    """Supply a tone per word and fixed scores without running the recognizer."""
    take = words.Take.__new__(words.Take)
    take.words = items
    take.phrases = take.lines = phrases(items)
    take.skipped = 0
    take.clarity = {s: [phone(p, 0.75) for p, _, _ in s.phones] for s in items}
    start = items[0].start
    take.clip = Clip(np.zeros((round((items[-1].end - start + 0.1) * RATE), 2)), start)
    tone = harmonic(400)[:, None]
    for word in items:
        samples = take.clip.cut(word.start, word.end)
        samples[:] = tone[:len(samples)]
    return take


def vowels(lyrics: str, starts: tuple[float, ...]) -> words.Take:
    return tone_take([Syllable(i, p, ((p, start, start + 0.4),))
                      for i, (p, start) in enumerate(zip(lyrics, starts, strict=True))])


def two_lines(origin: float = 10) -> words.Take:
    # A 350 ms pause after u separates the lines. Other gaps are 100 ms.
    return vowels("aiueoN", tuple(origin + t for t in (0, 0.5, 1, 1.75, 2.25, 2.75)))


class WordTests(VocalCase):
    def assert_silent_spans(self, row: dict[str, object], *expected: tuple[float, float]):
        # Smoothing can move each edge inward by one 5 ms frame.
        spans = np.asarray(row["silent"], dtype=np.float64)
        np.testing.assert_allclose(spans, expected, rtol=0, atol=0.006)
        self.assertEqual(row["silentMs"], round(1000 * float(np.diff(spans).sum())))

    def test_ctc_accepts_nasal_coda_without_losing_raw_phone_or_following_n(self):
        first = Syllable(0, "めん", (("m", 0.1, 0.15), ("e", 0.15, 0.25), ("-N", 0.25, 0.32)))
        second = Syllable(1, "ね", (("n", 0.32, 0.37), ("e", 0.37, 0.5)))
        take = tone_take([first, second])
        model = Mock()
        names = ["m", "e", "N", "n"]
        model.odds.return_value = 0.001 + 0.995 * np.eye(5)[[0, 1, 2, 3, 4, 2, 0]]
        with patch.object(diction, "recognizer", return_value=(model, names, np.eye(5))):
            heard, lines, skipped = take._listen()
            self.assertEqual((lines, skipped), ([[first, second]], 0))
            self.assertEqual([p["symbol"] for p in heard[first] + heard[second]], ["m", "e", "-N", "n", "e"])
            self.assertGreater(heard[first][2]["clarity"], 0.95)
            self.assertGreater(heard[second][0]["clarity"], 0.95)
            bad = tone_take([Syllable(0, "?", (("-n", 0.1, 0.2),))])
            self.assertEqual(bad._listen(), ({}, [], 1))
            with self.assertRaisesRegex(ValueError, "-n"):
                diction.clarity(bad, bad.words)

    def test_vowel_level_relative_to_nearby_tones(self):
        for depth, expected in ((0, []), (10, []), (19, []), (21, ["i"])):
            with self.subTest(depth=depth):
                take = two_lines()
                take.clip.cut(10.5, 10.9)[:] *= 10 ** (-depth / 20)
                self.assertEqual([r["lyric"] for r in words.silent(take)], expected)

    def test_silent_includes_exactly_twenty_db_below_nearby_vowels(self):
        take = vowels("aiue", (0, 0.75, 1.25, 1.75))
        take.clip.samples[:] = 0
        pulses = take.clip.cut(0.55, take.clip.end)[::RATE // 2000]
        pulses[:] = 1
        # Calibrate the 2 kHz reference after filtering. At +20 dB its power plus
        # the noise floor is 100 times the floor, so the signal contributes 99.
        for _ in range(5):
            levels = np.asarray(words.envelope(take.clip), dtype=np.float64)
            nearby = [np.percentile(levels[round(w.start / words.STEP):round(w.end / words.STEP)], 80)
                      for w in take.words[1:]]
            depth = float(np.median(nearby)) - levels.item(0)
            if depth == 20:
                break
            pulses[:] *= np.sqrt(99 / (10 ** (depth / 10) - 1))
        else:
            self.fail("The reference did not reach exactly 20 dB above digital silence")
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["a"])

    def test_missing_vowel_cutoff_and_interior_hole_use_project_seconds(self):
        for start, end in ((10.5, 10.9), (10.7, 10.9), (10.6, 10.8)):
            with self.subTest(start=start, end=end):
                take = two_lines()
                take.clip.cut(start, end)[:] = 0
                row, = words.silent(take)
                self.assertEqual((row["lyric"], row["start"], row["vowelMs"]), ("i", 10.5, 400))
                self.assert_silent_spans(row, (start, end))

    def test_short_losses_count_together_toward_forty_ms(self):
        take = two_lines()
        take.clip.cut(10.52, 10.55)[:] = 0
        self.assertEqual(words.silent(take), [])
        take.clip.cut(10.70, 10.73)[:] = 0
        row, = words.silent(take)
        self.assertEqual(row["silentMs"], 40)
        self.assert_silent_spans(row, (10.52, 10.55), (10.70, 10.73))

    def test_only_a_short_line_final_fade_is_ignored(self):
        take = two_lines()
        take.clip.cut(10.82, 10.9)[:] = 0
        take.clip.cut(11.32, 11.4)[:] = 0
        row, = words.silent(take)
        self.assertEqual(row["lyric"], "i")
        self.assert_silent_spans(row, (10.82, 10.9))
        take.clip.cut(11.2, 11.4)[:] = 0
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["i", "u"])

    def test_brief_uses_vowel_time_excluding_the_consonant(self):
        take = tone_take([Syllable(0, "い", (("i", 0, 0.02),)),
                          Syllable(1, "か", (("k", 0.1, 0.2), ("a", 0.2, 0.215)))])
        self.assertEqual(words.brief(take), [{"lyric": "か", "phones": "k a", "start": 0.1, "vowelMs": 15}])

    def test_prefixed_vowels_are_checked_acoustically_without_relabelling_for_japanese_ctc(self):
        for symbol in ("xsampa:i", "xsampa:ia"):
            with self.subTest(symbol=symbol):
                take = tone_take([Syllable(0, "1", (("xsampa:k", .1, .2), (symbol, .2, .215))),
                                  Syllable(1, "2", ((symbol, .25, .65),)),
                                  Syllable(2, "3", ((symbol, .7, 1.1),)),
                                  Syllable(3, "4", ((symbol, 1.2, 1.6),)),
                                  Syllable(4, "5", ((symbol, 1.7, 2.1),))])
                take.clip.cut(.25, .65)[:] = 0
                with patch.object(diction, "recognizer", return_value=(None, ["k", "i", "ia"], None)):
                    take.clarity, take.lines, take.skipped = take._listen()
                report = words.survey(take, None)
                self.assertEqual(report["clarity"]["skippedWords"], 5)
                self.assertEqual(report["briefVowels"], [
                    {"lyric": "1", "phones": "xsampa:k "+symbol, "start": .1, "vowelMs": 15}])
                self.assertEqual(report["silentCoverage"], {"checked": 4, "tooShort": 1, "insufficientNeighbors": 0})
                row, = report["silentVowels"]
                self.assertEqual((row["phones"], row["lyric"]), (symbol, "2"))

    def test_brief_uses_unrounded_durations_below_twenty_ms(self):
        take = tone_take([Syllable(0, "あ", (("a", 0, 0.019),)),
                          Syllable(1, "い", (("i", 0.25, 0.2695),)),
                          Syllable(2, "う", (("u", 0.5, 0.52),))])
        self.assertEqual([r["lyric"] for r in words.brief(take)], ["あ", "い"])

    def test_pairs_skip_an_insertion_and_keep_only_shifts_up_to_half_a_second(self):
        old = vowels("aiu", (0, 0.5, 1))
        new = vowels("aeiu", (0, 0.5, 1, 1.51))
        self.assertEqual(words.pairs(old, new), [(old.words[0], new.words[0]), (old.words[1], new.words[2])])

    def test_versus_compares_each_phone_or_the_weakest_on_each_side_of_a_change(self):
        ka = Syllable(0, "か", (("k", 0, 0.1), ("a", 0.1, 0.4)))
        si = Syllable(1, "し", (("s", 0.5, 0.6), ("i", 0.6, 0.9)))
        shi = Syllable(1, "し", (("sh", 0.6, 0.7), ("i", 0.7, 1)))
        e = Syllable(2, "え", (("e", 1.1, 1.5),))
        old, new = tone_take([ka, si, e]), tone_take([ka, shi, e])
        # か moves by exactly 0.5 in both directions. On し the minimum moves from s to i.
        old.clarity = {ka: [phone("k", 0.75), phone("a", 0.25)],
                       si: [phone("s", 0.75), phone("i", 0.95)], e: [phone("e", 0.75)]}
        new.clarity = {ka: [phone("k", 0.25), phone("a", 0.75)],
                       shi: [phone("sh", 0.2), phone("i", 0.1, "e")], e: [phone("e", 0.26)]}
        result = words.versus(old, new, words.pairs(old, new))
        self.assertEqual(result["comparedWords"], 3)
        self.assertEqual(result["better"], 1)
        self.assertEqual(result["worse"], [
            {"lyric": "か", "phone": "k", "start": 0, "old": 0.75, "new": 0.25, "heardAs": ""},
            {"lyric": "し", "phone": "i", "start": 0.6, "old": 0.75, "new": 0.1, "heardAs": "e"},
        ])

    def test_versus_counts_half_point_changes_despite_float_rounding(self):
        ka = Syllable(0, "か", (("k", 0, 0.1), ("a", 0.1, 0.4)))
        old, new = tone_take([ka]), tone_take([ka])
        old.clarity = {ka: [phone("k", 0.7), phone("a", 0.2)]}
        new.clarity = {ka: [phone("k", 0.2), phone("a", 0.7)]}
        result = words.versus(old, new, [(ka, ka)])
        self.assertEqual(result["worse"], [
            {"lyric": "か", "phone": "k", "start": 0, "old": 0.7, "new": 0.2, "heardAs": ""},
        ])
        self.assertEqual(result["better"], 1)

    def test_survey_keeps_both_lines_with_the_same_mean_clarity(self):
        take = vowels("aiueoNoeuiNa", (0, 0.5, 1, 1.5, 2, 2.5, 3.5, 4, 4.5, 5, 5.5, 6))
        clarity = words.survey(take, None)["clarity"]
        assert isinstance(clarity, dict)
        self.assertEqual(clarity["lowestLines"], [
            {"text": "aiueoN", "seconds": [0, 2.9], "mean": 0.75},
            {"text": "oeuiNa", "seconds": [3.5, 6.4], "mean": 0.75},
        ])

    def test_survey_distinguishes_a_shifted_old_loss_from_a_new_one(self):
        old, new = two_lines(9.9), two_lines()
        old.clip.cut(10.4, 10.8)[:] = 0
        new.clip.cut(10.5, 10.9)[:] = 0
        new.clip.cut(11, 11.4)[:] = 0
        single = words.survey(new, None)
        self.assertNotIn("versusOld", single)
        first, second = words.silent(new)
        self.assertEqual((first["lyric"], second["lyric"]), ("i", "u"))
        self.assertEqual(single["silentVowels"], [first, second])
        self.assertEqual(words.survey(new, old)["silentVowels"], [
            {**first, "alsoInOld": True}, {**second, "alsoInOld": False},
        ])


class SustainDropTests(VocalCase):
    @staticmethod
    def take(parts=(("k", 10.32, 10.40), ("a", 10.40, 10.90)), lyric="か"):
        return tone_take([Syllable(0, "い", (("i", 10.0, 10.25),)),
                          Syllable(1, lyric, parts),
                          Syllable(2, "え", (("e", 11.0, 11.3),))])

    def drops(self, new, old):
        rows = words.survey(new, old)["versusOld"]["sustainDrops"]
        self.assertIsInstance(rows, list)
        return rows

    def test_four_windows_in_a_vowel_report_project_seconds_and_levels(self):
        old, new = self.take(), self.take()
        new.clip.cut(10.61, 10.69)[:] *= 10 ** (-24 / 20)
        row, = self.drops(new, old)
        self.assertEqual((row["lyric"], row["phone"], row["ms"]), ("か", "a", 80))
        self.assertAlmostEqual(row["start"], 10.61, places=5)
        self.assertAlmostEqual(row["end"], 10.69, places=5)
        self.assertAlmostEqual(row["oldDb"] - row["newDb"], 24, delta=0.1)
        self.assertAlmostEqual(row["dropDb"], 24, delta=0.1)

    def test_sustain_uses_the_original_label_and_requires_matching_phone_sets(self):
        for symbol in ("xsampa:i", "xsampa:ia", "xsampa:m"):
            with self.subTest(symbol=symbol):
                parts = ((symbol, 10.40, 10.90),)
                old, new = self.take(parts), self.take(parts)
                new.clip.cut(10.61, 10.69)[:] *= .01
                row, = self.drops(new, old)
                self.assertEqual((row["phone"], row["ms"]), (symbol, 80))
                other = self.take(((symbol.removeprefix("xsampa:"), 10.40, 10.90),))
                self.assertEqual(self.drops(new, other), [])

    def test_standalone_nasal_survives_opposite_channel_polarity(self):
        parts = (("n", 10.39, 10.87),)
        old, new = self.take(parts, "ん"), self.take(parts, "ん")
        for take in (old, new):
            take.clip.samples[:, 1] *= -1
        new.clip.cut(10.62, 10.74)[:] *= 0.05
        row, = self.drops(new, old)
        self.assertEqual((row["lyric"], row["phone"], row["ms"]), ("ん", "n", 120))
        self.assertAlmostEqual(row["start"], 10.62, places=5)
        self.assertAlmostEqual(row["dropDb"], 26.02, delta=0.1)

    def test_each_take_uses_its_own_head_despite_gain_and_shared_fade(self):
        old, new = self.take(), self.take()
        for take in (old, new):
            take.clip.cut(10.63, 10.83)[:] *= 0.05
        new.clip.samples[:] *= 0.05
        self.assertEqual(self.drops(new, old), [])

    def test_first_five_window_median_ignores_two_weak_frames(self):
        old, new = self.take(), self.take()
        new.clip.samples[:] *= 0.5
        new.clip.cut(10.43, 10.47)[:] *= 0.01
        new.clip.cut(10.53, 10.63)[:] *= 10 ** (-23 / 20)
        row, = self.drops(new, old)
        self.assertAlmostEqual(row["start"], 10.53, places=5)
        self.assertAlmostEqual(row["dropDb"], 23, delta=0.1)

    def test_twenty_db_is_inclusive_and_smaller_changes_do_not_count(self):
        for depth, expected in ((19.5, 0), (20, 1)):
            with self.subTest(depth=depth):
                old, new = self.take(), self.take()
                new.clip.cut(10.61, 10.73)[:] *= 10 ** (-depth / 20)
                self.assertEqual(len(self.drops(new, old)), expected)

    def test_disjoint_short_losses_cannot_be_pooled(self):
        old, new = self.take(), self.take()
        for start, end in ((10.57, 10.63), (10.65, 10.71)):
            new.clip.cut(start, end)[:] *= 0.01
        self.assertEqual(self.drops(new, old), [])

    def test_too_few_complete_frames_for_both_head_and_loss(self):
        # Eight full frames remain after the two 30 ms margins.
        parts = (("a", 10.40, 10.62),)
        old, new = self.take(parts, "あ"), self.take(parts, "あ")
        new.clip.cut(10.51, 10.62)[:] *= 0.01
        self.assertEqual(self.drops(new, old), [])

    def test_trimmed_intersection_sets_the_frame_grid_and_last_edge(self):
        old = self.take((("a", 10.40, 10.895),), "あ")
        new = self.take((("a", 10.415, 10.95),), "あ")
        # The common interior is [10.445, 10.865). Only its last four frames fall.
        new.clip.cut(10.785, 10.95)[:] *= 0.03
        row, = self.drops(new, old)
        self.assertEqual(row["ms"], 80)
        self.assertAlmostEqual(row["start"], 10.785, places=5)
        self.assertAlmostEqual(row["end"], 10.865, places=5)

    def test_long_onset_n_fricative_closure_and_breath_are_not_sustains(self):
        for symbol, lyric in (("n", "な"), ("s", "さ"), ("cl", "っ"), ("br", "br")):
            with self.subTest(symbol=symbol):
                parts = ((symbol, 10.32, 10.80),)
                if symbol in ("n", "s"):
                    parts += (("a", 10.80, 10.95),)
                old, new = self.take(parts, lyric), self.take(parts, lyric)
                new.clip.cut(10.51, 10.67)[:] *= 0.01
                self.assertEqual(self.drops(new, old), [])

    def test_changed_consonant_disqualifies_even_an_identical_vowel(self):
        old = self.take()
        new = self.take((("g", 10.32, 10.40), ("a", 10.40, 10.90)))
        new.clip.cut(10.61, 10.75)[:] *= 0.01
        self.assertEqual(self.drops(new, old), [])

    def test_full_float_wav_does_not_lose_a_twenty_db_threshold_sample(self):
        old, new = self.take(), self.take()
        for take in (old, new):
            t = np.arange(len(take.clip.samples)) / RATE
            x = (0.1 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
            take.clip = Clip(np.column_stack((x, -x)), 10.)
        new.clip.cut(10.61, 10.73)[:] *= 0.1
        row, = self.drops(new, old)
        self.assertEqual(row["ms"], 120)
        self.assertAlmostEqual(row["dropDb"], 20, places=3)

    def test_cut_or_weak_reference_and_a_different_attack_are_excluded(self):
        old, new = self.take(), self.take()
        new.clip.cut(10.71, 10.84)[:] *= .02
        old.clip.samples[:] *= 1.e-4
        self.assertEqual(self.drops(new, old), [])
        shifted = self.take((("k", 10.32, 10.435), ("a", 10.435, 10.9)))
        self.assertEqual(self.drops(new, shifted), [])
        new.clip = Clip(new.clip.samples[round(.555 * RATE):], 10.555)
        # A partial slice cannot be labelled as if it began at the score time.
        old = self.take()
        self.assertEqual(words.sustain_drops(old, new, words.pairs(old, new))[1], [])
