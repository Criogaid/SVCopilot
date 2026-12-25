"""Whole-song word checks on synthetic vowels with fixed phone clarity."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tools.phrase_audio import Syllable
from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase, harmonic

if TYPE_CHECKING or VOCAL:
    import numpy as np

    from tools.audio import words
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

    def test_vowel_level_relative_to_nearby_tones(self):
        for depth, expected in ((0, []), (10, []), (19, []), (21, ["i"])):
            with self.subTest(depth=depth):
                take = two_lines()
                take.clip.cut(10.5, 10.9)[:] *= 10 ** (-depth / 20)
                self.assertEqual([r["lyric"] for r in words.silent(take)], expected)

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
