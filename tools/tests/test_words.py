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
    take.lines = phrases(items)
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
