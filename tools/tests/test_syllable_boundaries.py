"""Vowel attribution and natural phrase boundaries on synthetic audio."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.phrase_captions import Syllable
from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase

if TYPE_CHECKING or VOCAL:
    import numpy as np

    from tools.audio import common, diction, words
    from tools.audio.pitch_gesture import Note


def fixed_clarity(sound, line):
    return {w: [{"symbol": p, "clarity": 0.8, "rival": ""} for p, _, _ in w.phones] for w in line}


class VowelRiseTests(VocalCase):
    def sound(self, *attacks: tuple[float, float]) -> diction.Sound:
        t = np.arange(RATE) / RATE
        gain = sum(height * np.clip((t - at) / 0.008 + 0.5, 0, 1) for at, height in attacks)
        signal = 0.2 * np.sin(2 * np.pi * 1000 * t) * gain
        sound = diction.Sound.__new__(diction.Sound)
        sound.clip = common.Clip(np.column_stack((signal, signal)), 0)
        return sound

    @staticmethod
    def vowel(start=0.3, end=0.46):
        return Note("い", (("i", start, end),), start, start, end, 64, start)

    def test_acoustic_rise_normalizes_the_host_prefix_only(self):
        sound = self.sound((0.3, 1.))
        base = self.vowel()
        expected = diction.rise(sound, base)
        self.assertIsNotNone(expected)
        for label in ("xsampa:i", "xsampa:ia", "xsampa:m"):
            note = replace(base, phones=((label, .3, .46),))
            self.assertEqual(diction.rise(sound, note), expected)
            self.assertEqual(note.phones[0][0], label)
        unknown = replace(base, phones=(("other:i", .3, .46),))
        self.assertIsNone(diction.rise(sound, unknown))

    def test_previous_vowel_has_one_attack_even_when_both_notes_are_short(self):
        sound = self.sound((0.17, 1))
        self.assertIsNotNone(diction.rise(sound, self.vowel(0.17, 0.3)))
        self.assertIsNone(diction.rise(sound, self.vowel(0.3, 0.36)))

    def test_a_very_short_previous_vowel_cannot_supply_the_attack_margin(self):
        previous, this = self.vowel(0.28, 0.3), self.vowel()
        sound = self.sound((0.286, 1))
        with patch.object(diction, "clarity", fixed_clarity):
            for lines in ([[previous, this]], [[previous], [this]]):
                with self.subTest(lines=lines):
                    rows = diction.analyze(sound, 0.2, 0.5, lines)
                    self.assertIsNone(rows["phrases"][-1]["notes"][-1]["onset"])

    def test_gather_keeps_the_preceding_vowel_when_only_its_successor_is_selected(self):
        notes, phones = [], []
        for a, b in ((0.28, 0.30), (0.30, 0.46)):
            span = dict(onset=round(a * 1_411_200_000), duration=round((b - a) * 1_411_200_000))
            notes.append(dict(**span, lyrics="い", pitch=64, startSeconds=a, endSeconds=b))
            phones.append(dict(**span, scoreStart=a, scoreEnd=b, phonemes=[dict(symbol="i", start=a, end=b)]))
        group = dict(name="G", track="M", offset=0, pitchOffset=0, muted=False, notes=notes)
        with patch.object(common, "read", side_effect=[dict(groups=[group]), dict(G=phones)]):
            all_notes = diction.gather(Path("groups"), Path("phones"), "M")
        selected, = [n for n in all_notes if n.start >= 0.3]
        self.assertEqual(selected.previous_end, 0.3)
        with patch.object(diction, "clarity", fixed_clarity):
            result = diction.analyze(self.sound((0.286, 1)), 0.3, 0.5, [[selected]])
        self.assertIsNone(result["phrases"][0]["notes"][0]["onset"])

    def test_independent_reattack_between_vowels_survives(self):
        note = replace(self.vowel(), previous_end=0.3)
        for fall, depth, at in ((0.27, 0.9, 0.32), (0.295, 0.8, 0.34)):
            with self.subTest(at=at):
                sound = self.sound((0.17, 1), (fall, -depth), (at, depth))
                self.assertAlmostEqual(diction.rise(sound, note)["halfMs"], (at - note.score) * 1000, delta=3)

    def test_an_unbroken_rise_on_the_previous_vowel_is_not_a_second_attack(self):
        previous, current = self.vowel(0.17, 0.30), self.vowel()
        t = np.arange(RATE) / RATE
        for at, length in ((0.25, 0.07), (0.27, 0.08), (0.28, 0.09)):
            with self.subTest(at=at):
                sound = self.sound((0.15, 1))
                sound.clip.samples[:] *= np.clip((t - at) / length, 0, 1)[:, None]
                with patch.object(diction, "clarity", fixed_clarity):
                    report = diction.analyze(sound, 0.17, 0.46, [[previous, current]])
                first, second = report["phrases"][0]["notes"]
                self.assertIsNotNone(first["onset"])
                self.assertIsNone(second["onset"])
                self.assertIsNone(diction.rise(sound, replace(current, previous_end=0.3)))

    def test_body_swell_after_an_established_attack_does_not_move_the_onset(self):
        for head in (0.2, 0.6):
            with self.subTest(head=head):
                attack = diction.rise(self.sound((0.30, head)), self.vowel())
                swell = diction.rise(self.sound((0.30, head), (0.40, 1 - head)), self.vowel())
                self.assertAlmostEqual(swell["halfMs"], attack["halfMs"], delta=2)
                self.assertAlmostEqual(swell["riseMs"], attack["riseMs"], delta=2)
                self.assertEqual(swell["riseDb"], attack["riseDb"])

    def test_a_single_slow_rise_can_still_take_most_of_the_vowel(self):
        sound = self.sound((0.17, 1))
        t = np.arange(RATE) / RATE
        sound.clip.samples[:] *= np.clip((t - 0.3) / 0.14, 0, 1)[:, None]
        row = diction.rise(sound, self.vowel())
        self.assertAlmostEqual(row["halfMs"], 70, delta=3)
        self.assertAlmostEqual(row["riseMs"], 112, delta=4)

    def test_opposite_channel_polarity_preserves_the_attack(self):
        sound = self.sound((0.30, 1))
        normal = diction.rise(sound, self.vowel())
        self.assertIsNotNone(normal)
        sound.clip.samples[:, 1] *= -1
        self.assertEqual(diction.rise(sound, self.vowel()), normal)

    def test_early_voiced_consonant_and_isolated_vowel_keep_their_lead(self):
        note = Note("ま", (("m", 0.2, 0.3), ("a", 0.3, 0.46)), 0.2, 0.3, 0.46, 64, 0.34)
        for at, syllable in ((0.252, note), (0.252, replace(note, previous_end=0.2)), (0.293, self.vowel())):
            with self.subTest(at=at):
                row = diction.rise(self.sound((at, 1)), syllable)
                self.assertAlmostEqual(row["halfMs"], 1000 * (at - syllable.score), delta=3)

    def test_swell_or_nasal_coda_inside_the_note_is_not_a_vowel_attack(self):
        coda = Note("いん", (("i", 0.3, 0.35), ("-N", 0.35, 0.46)), 0.3, 0.3, 0.46, 64, 0.3)
        self.assertIsNone(diction.rise(self.sound((0.17, 0.2), (0.425, 0.8)), self.vowel()))
        late = self.sound((0.365, 1))
        self.assertIsNone(diction.rise(late, coda))
        self.assertAlmostEqual(diction.rise(late, self.vowel())["halfMs"], 65, delta=3)

    def test_standalone_nasal_but_not_a_bare_fricative_can_carry_the_attack(self):
        for symbol, valid in (("s", False), ("n", True)):
            note = Note(symbol, ((symbol, 0.3, 0.46),), 0.3, 0.3, 0.46, 64, 0.3)
            self.assertEqual(diction.rise(self.sound((0.3, 1)), note) is not None, valid)

    def test_next_attack_does_not_leak_into_a_short_silent_vowel(self):
        for end in (0.315, 0.34):
            with self.subTest(end=end):
                self.assertIsNone(diction.rise(self.sound((end, 1)), self.vowel(end=end)))
        self.assertIsNotNone(diction.rise(self.sound((0.3, 1)), self.vowel(end=0.315)))


class WordPhraseTests(VocalCase):
    @staticmethod
    def events():
        return [Syllable(i, p, ((p, t, t + 0.4),)) for i, (p, t) in enumerate(
            zip("aiueo", (10, 10.5, 11, 11.5, 12), strict=True))]

    def take(self, events, span=None, origin=10):
        # The fourth vowel has a short fade. It is exempt only at a real phrase end.
        t = np.arange(round(RATE * 2.5)) / RATE
        tone = np.sin(2 * np.pi * 1000 * t) * ((t < 1.82) | (t >= 2))
        clip = common.Clip(np.column_stack((tone, tone)), origin)
        with (
            patch.object(common, "syllables", return_value=events),
            patch.object(common, "load", return_value=clip),
            patch.object(diction, "recognizer", return_value=(None, list("aiueo"), None)),
            patch.object(diction, "clarity", fixed_clarity),
        ):
            return words.Take(Path("a.wav"), Path("g"), Path("p"), "歌", origin, span)

    def test_quarter_second_break_survives_translation_in_both_clocks(self):
        from types import SimpleNamespace
        from tools import score

        for offset in (0., .01, 11., 125.):
            for gap, count in ((.24999, 1), (.25, 2), (.25001, 2)):
                a = (offset, offset+.1)
                b = (a[1]+gap, a[1]+gap+.1)
                sung = [Syllable(i, "a", (("a", *p),)) for i,p in enumerate((a,b))]
                notes = [SimpleNamespace(sounding=p) for p in (a,b)]
                self.assertEqual(len(common.phrases(sung)), count)
                self.assertEqual(len(score.phrases(notes, [])), count)

    def test_short_breath_splits_recognition_and_preserves_true_final_fade(self):
        events = self.events()
        breath = Syllable(8, "br", (("br", 11.9, 12),))
        take = self.take([*events[:4], breath, events[4]])
        self.assertEqual(take.words, events)
        self.assertEqual(take.lines, [events[:4], events[4:]])
        self.assertEqual((take.skipped, len(take.clarity)), (0, 5))
        self.assertEqual(words.silent(take), [])
        self.assertEqual(words.survey(take, None)["clarity"]["lowestLines"], [])

    def test_breath_only_sections_do_not_affect_skip_counts_or_create_empty_lines(self):
        events = self.events()
        breaths = [Syllable(i, "br", (("br", t, t + 0.05),)) for i, t in enumerate((11.9, 11.95, 12.4), 6)]
        take = self.take([*events[:4], *breaths[:2], events[4], breaths[2]])
        self.assertEqual(take.lines, [events[:4], events[4:]])
        self.assertEqual((take.skipped, take.words), (0, events))
        with self.assertRaisesRegex(ValueError, "没有完整的音符"):
            self.take(breaths)

    def test_range_boundary_does_not_turn_a_medial_word_into_a_final(self):
        events = self.events()
        take = self.take(events, [10, 11.9])
        self.assertEqual(take.lines, [events[:4]])
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["e"])

    def test_foreign_word_splits_recognition_but_not_a_sung_phrase(self):
        events = self.events()
        foreign = Syllable(6, "?", (("zzz", 11.9, 12),))
        take = self.take([*events[:4], foreign, events[4]])
        self.assertEqual(take.lines, [events[:4], events[4:]])
        self.assertEqual(take.skipped, 1)
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["e"])

    def test_cut_release_cannot_establish_a_natural_fade(self):
        events = self.events()[:4]
        events[-1] = Syllable(3, "e", (("e", 11.5, 11.9),), original=(("e", 11.5, 12.2),))
        self.assertEqual([r["lyric"] for r in words.silent(self.take(events))], ["e"])

    def test_a_partial_polarity_inversion_does_not_silence_a_word(self):
        take = self.take(self.events())
        take.clip.cut(10.5, 10.9)[:, 1] *= -1
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["e"])
        take.clip.samples[:, 1] *= -1
        self.assertEqual([r["lyric"] for r in words.silent(take)], ["e"])

    def test_half_grid_tie_and_span_positions_are_consistent_across_file_origins(self):
        events = [Syllable(i, p, ((p, a, b),)) for i, (p, a, b) in enumerate((
            ("a", 0.2, 0.3), ("i", 0.5025, 0.5925), ("u", 0.8, 0.95), ("e", 1.1, 1.2)))]
        take = words.Take.__new__(words.Take)
        take.words, take.phrases = events, common.phrases(events)
        t = np.arange(2 * RATE) / RATE
        for cut, expected in ((0.55, [[0.555, 0.595]]), (0.555, [])):
            tone = np.sin(2 * np.pi * 1000 * t) * ((t < cut) | (t >= 0.62))
            for origin in (0, 0.1):
                with self.subTest(cut=cut, origin=origin):
                    take.clip = common.Clip(np.column_stack((tone, tone))[round(origin * RATE):], origin)
                    rows = words.silent(take)
                    self.assertEqual([r["silent"] for r in rows], [expected] if expected else [])
                    if rows:
                        self.assertEqual(rows[0]["silentMs"], 40)

    def test_missing_context_is_reported_and_cannot_clear_the_old_take(self):
        events = self.events()
        take = self.take(events)
        short = Syllable(5, "a", (("a", 12.4, 12.425),))
        old = self.take([*events[1:4], short])
        survey = words.survey(old, None)
        self.assertEqual(survey["silentVowels"], [])
        self.assertEqual(survey["silentCoverage"], {"checked": 0, "tooShort": 1, "insufficientNeighbors": 3})
        report = words.survey(take, old)
        self.assertEqual(report["silentCoverage"], {"checked": 5, "tooShort": 0, "insufficientNeighbors": 0})
        self.assertEqual(report["versusOld"]["silentCoverage"], survey["silentCoverage"])
        row, = report["silentVowels"]
        self.assertEqual(row["lyric"], "e")
        self.assertIsNone(row["alsoInOld"])

    def test_fifty_ms_reference_vowels_are_eligible_at_any_project_time(self):
        for origin in (0, 10, 100):
            for duration, count in ((0.05, 4), (0.04999, 0)):
                with self.subTest(origin=origin, duration=duration):
                    events = [Syllable(i, p, ((p, origin + s, origin + s + duration),))
                              for i, (p, s) in enumerate(zip("aiue", (0.2, 0.5, 0.8, 1.1), strict=True))]
                    report = words.survey(self.take(events, origin=origin), None)
                    self.assertEqual(report["silentCoverage"]["checked"], count)
