"""Score facts from small synthetic captures at 120 BPM."""

import json
import subprocess
import sys
import unittest
from fractions import Fraction
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import score

Q = 480  # Blicks per quarter in these fixtures. One quarter lasts half a second.
COMMON = {"position": 0, "positionBlick": 0, "numerator": 4, "denominator": 4}


def note(start: float, pitch: int = 60, length: float = 1, lyric: str = "あ", *, detune: float = 0):
    return {
        "onset": round(start * Q), "duration": round(length * Q), "pitch": pitch, "detune": detune,
        "startSeconds": start / 2, "endSeconds": (start + length) / 2, "type": "sing", "lyrics": lyric,
    }


def capture(*notes, extra_groups: tuple[dict[str, object], ...] = ()):
    return {
        "quarter": Q, "meter": [COMMON], "tempo": [{"position": 0, "positionSeconds": 0, "bpm": 120}],
        "groups": [{"track": "主唱", "muted": False, "notes": notes}, *extra_groups],
    }


def line(*notes):
    return score.load(capture(*notes), None)["主唱"]


class HarmonyTests(unittest.TestCase):
    def test_chord_roots_and_pitch_classes(self):
        for name, root, tones in [
            ("C", 0, {0, 4, 7}), ("F#m", 6, {6, 9, 1}), ("Bdim", 11, {11, 2, 5}), ("Caug", 0, {0, 4, 8}),
            ("G7", 7, {7, 11, 2, 5}), ("Bbmaj7", 10, {10, 2, 5, 9}), ("Dm7", 2, {2, 5, 9, 0}),
            ("Bm7b5", 11, {11, 2, 5, 9}), ("Bdim7", 11, {11, 2, 5, 8}),
            ("Dsus2", 2, {2, 4, 9}), ("Dsus4", 2, {2, 7, 9}), ("Dadd9", 2, {2, 6, 9, 4}),
            ("E7/G#", 4, {4, 8, 11, 2}), ("C/Bb", 0, {0, 4, 7, 10}),
            ("C7b5", 0, {0, 4, 6, 10}), ("C7#5", 0, {0, 4, 8, 10}),
            ("C7(b9)", 0, {0, 4, 7, 10, 1}), ("C7#9", 0, {0, 4, 7, 10, 3}),
            ("C7(#11)", 0, {0, 4, 7, 10, 6}), ("C7b13", 0, {0, 4, 7, 10, 8}),
        ]:
            with self.subTest(chord=name):
                chord = score.chord(name)
                self.assertEqual((chord.root, chord.tones), (root, tones))

    def test_no_chord_has_no_root_tones_or_degree(self):
        rest = score.chord("N.C.")
        self.assertIsNone(rest.root)
        self.assertFalse(rest.tones)
        self.assertIsNone(rest.role(60))

    def test_major_and_natural_minor_intervals(self):
        self.assertEqual(score.key("Eb"), ("Eb", 3, {0, 2, 4, 5, 7, 9, 11}))
        self.assertEqual(score.key("F#m"), ("F#m", 6, {0, 2, 3, 5, 7, 8, 10}))

    def test_unknown_chord_or_key_names_the_bad_symbol(self):
        for parse, name in [(score.chord, "H7"), (score.chord, "Cxyz"), (score.key, "Hm")]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                parse(name)


class MeterTests(unittest.TestCase):
    def test_accents_and_bar_lengths_use_the_meter_denominator(self):
        for top, bottom, unit, levels in [
            (4, 4, Q, [3, 1, 2, 1]), (3, 4, Q, [3, 1, 1]), (6, 8, Q // 2, [3, 1, 1, 2, 1, 1]),
        ]:
            with self.subTest(meter=(top, bottom)):
                meter = score.Meter([{**COMMON, "numerator": top, "denominator": bottom}], Q)
                self.assertEqual([meter.level(i * unit) for i in range(top)], levels)
                self.assertEqual(meter.level(unit // 2), 0)
                self.assertEqual(meter.place(top * unit)[:2], (2, 1))
                with self.assertRaises(ValueError):
                    meter.blick(1, Fraction(top + 1))

    def test_round_trip_across_change_from_common_time_to_six_eight(self):
        change = {"position": 2, "positionBlick": 8 * Q, "numerator": 6, "denominator": 8}
        meter = score.Meter([COMMON, change], Q)
        for at, bar, beat in [(7 * Q, 2, 4), (8 * Q, 3, 1), (9 * Q + Q // 4, 3, Fraction(7, 2)),
                              (11 * Q, 4, 1)]:
            with self.subTest(at=at):
                self.assertEqual(meter.place(at)[:2], (bar, beat))
                self.assertEqual(meter.blick(bar, Fraction(beat)), at)

    def test_align_moves_the_nearest_bar_line_in_either_direction(self):
        for at, bar in [(Q // 2, 1), (4 * Q - Q // 2, 2)]:
            with self.subTest(at=at):
                meter = score.Meter([COMMON], Q)
                meter.align(at)
                self.assertEqual(meter.place(at)[:2], (bar, 1))
                self.assertEqual(meter.blick(bar + 1, Fraction(1)), at + 4 * Q)


class AnnotationTests(unittest.TestCase):
    def annotate(self, *notes, changes=((0, "C"),)):
        melody = line(*notes)
        chords = [(start * Q, score.chord(name)) for start, name in changes]
        score.annotate(melody, score.Meter([COMMON], Q), chords, [], known=True)
        return melody

    def test_non_chord_tones_by_approach_departure_and_accent(self):
        for pitches, start, kind in [
            ((60, 62, 64), 0, "经过"), ((64, 65, 64), 0, "辅助"),
            ((60, 62, 64), 1.5, "强位，级进离开（倚音类）"),  # D lands on beat 3.
            ((60, 62, 67), 0, "级进进入后跳离"), ((60, 62), 0, "未级进解决"),
        ]:
            with self.subTest(kind=kind):
                melody = self.annotate(*(note(start + i / 2, p, 0.5) for i, p in enumerate(pitches)))
                self.assertEqual(melody[0].kind, "和弦音")
                self.assertEqual(melody[1].kind, kind)

    def test_repeated_syllables_share_the_strongest_accent_and_resolution(self):
        melody = self.annotate(note(1, 60, 0.5), note(1.5, 62, 0.5, "き"),
                               note(2, 62, 0.5, "み"), note(2.5, 64, 0.5))
        self.assertEqual([n.kind for n in melody[1:3]], ["强位，级进离开（倚音类）"] * 2)

    def test_repeated_pitch_across_chord_change_can_suspend_or_anticipate(self):
        suspended = self.annotate(note(1, 62), note(2, 62, 0.5), note(2.5, 60), changes=[(0, "G"), (2, "C")])
        self.assertEqual([n.kind for n in suspended], ["和弦音", "挂留（重唱）", "和弦音"])
        ahead = self.annotate(note(1, 60, 0.5), note(1.5, 62, 0.5), note(2, 62), changes=[(0, "C"), (2, "G")])
        self.assertEqual([n.kind for n in ahead], ["和弦音", "先现", "和弦音"])

    def test_syncopation_requires_at_least_as_much_time_after_the_stronger_beat(self):
        changes = [(0, "C"), (2, "G")]
        early, = self.annotate(note(1.5, 62), changes=changes)
        self.assertTrue(early.early)
        self.assertEqual((early.chord, early.role, early.kind), ("G", "5", "和弦音"))
        short, = self.annotate(note(1.5, 62, 0.75), changes=changes)
        self.assertFalse(short.early)
        self.assertEqual((short.chord, short.kind), ("C", "未级进解决"))

    def test_held_note_lists_changes_inside_but_not_at_its_end(self):
        held, = self.annotate(note(0, 64, 3), changes=[(0, "C"), (1, "G"), (2, "Am"), (3, "F")])
        self.assertEqual((held.chord, held.role), ("C", "3"))
        self.assertEqual(held.later, ["G 6，外音", "Am 5"])


class ScoreTests(unittest.TestCase):
    def test_load_filters_tracks_and_muted_groups_and_applies_detune_in_cents(self):
        doc = capture(note(1, 64, detune=-80), note(0, 60, detune=75), extra_groups=(
            {"track": "主唱", "muted": True, "notes": [note(2)]},
            {"track": "和声", "muted": False, "notes": [note(0)]},
        ))
        parts = score.load(doc, ["主唱"])
        self.assertEqual(list(parts), ["主唱"])
        self.assertEqual([n.pitch for n in parts["主唱"]], [61, 63])

    def test_overlap_tolerance_includes_exactly_one_sixteenth_of_a_beat(self):
        for overlap, count in [(Q // 16 - 1, 0), (Q // 16, 0), (Q // 16 + 1, 1)]:
            with self.subTest(overlap=overlap):
                self.assertEqual(score.overlaps(line(note(0), note(1 - overlap / Q)), Q), count)

    def test_thirty_percent_on_beats_or_half_beats_is_enough(self):
        meter = score.Meter([COMMON], Q)
        for aligned, offgrid in [(2, True), (3, False)]:
            notes = [note(0, length=0.25), note(1.5, length=0.25), note(2.5, length=0.25)][:aligned]
            notes.extend(note(i + 0.25, length=0.25) for i in range(aligned, 10))
            self.assertEqual(score.offgrid(line(*notes), meter), offgrid)

    def test_scale_shares_weight_duration_and_pair_relative_keys(self):
        # Seven full beats of C major and half a beat of F#. G major loses F but gains F#.
        notes = [note(i, p) for i, p in enumerate((60, 62, 64, 65, 67, 69, 71))]
        fits = score.scales(line(*notes, note(7, 66, 0.5)))
        self.assertEqual(fits[:2], [
            {"scale": "C 大调 / A 小调", "share": round(7 / 7.5, 3)},
            {"scale": "G 大调 / E 小调", "share": round(6.5 / 7.5, 3)},
        ])


def melody(*starts: float, pitches: tuple[int, ...] = (60, 62, 64, 67)):
    return line(*(note(at, pitch, 0.5) for at, pitch in zip(starts, pitches, strict=True)))


class RhythmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meter = score.Meter([COMMON], Q)
        cls.first = melody(0, 1, 2, 3)

    def test_transposed_repeat_starts_one_sixteenth_late(self):
        repeat = melody(4.25, 5, 6, 7, pitches=(65, 67, 69, 72))
        self.assertEqual(score.rhythm([self.first, repeat], 1, self.meter), {
            "phrase": 1, "samePitches": 1, "different": [{"notes": [1, 1], "start": 2.125, "beats": 0.25}],
        })

    def test_early_downbeat_wraps_and_consecutive_late_notes_merge(self):
        repeat = melody(3.75, 5.25, 6.25, 7.29)
        self.assertEqual(score.spans(self.first, repeat, self.meter), [
            {"notes": [1, 1], "start": 1.875, "beats": -0.25},
            {"notes": [2, 4], "start": 2.625, "beats": 0.25},
        ])

    def test_small_delay_does_not_hide_the_next_late_note(self):
        repeat = melody(4, 5.11, 6.13, 7)
        self.assertEqual(score.spans(self.first, repeat, self.meter), [
            {"notes": [3, 3], "start": 3.065, "beats": 0.13},
        ])

    def test_delay_is_checked_before_rounding_to_hundredths(self):
        # 56 of 480 blicks rounds to 0.12 beat but falls below the threshold.
        repeat = melody(4, 5 + 56 / Q, 6, 7)
        self.assertEqual(score.spans(self.first, repeat, self.meter), [])

    def test_two_beat_shift_leaves_only_the_extra_sixteenth(self):
        self.assertEqual(score.spans(self.first, melody(6, 7, 8, 9), self.meter), [])
        self.assertEqual(score.spans(self.first, melody(6.1, 7, 8.25, 9), self.meter), [
            {"notes": [3, 3], "start": 4.125, "beats": 0.25},
        ])

    def test_eighty_percent_match_numbers_the_late_note_after_an_insertion(self):
        repeat = line(note(4, 60), note(5, 62, 0.5), note(5.5, 63, 0.5),
                      note(6.25, 64, 0.5), note(6.75, 65, 0.25), note(7, 67))
        self.assertEqual(score.rhythm([self.first, repeat], 1, self.meter), {
            "phrase": 1, "samePitches": 0.8, "different": [{"notes": [4, 4], "start": 3.125, "beats": 0.25}],
        })

    def test_short_phrases_different_melodies_and_different_bar_lengths_do_not_match(self):
        repeat = melody(4, 5, 6, 7)
        self.assertIsNone(score.rhythm([self.first[:3], repeat], 1, self.meter))
        self.assertIsNone(score.rhythm([self.first, repeat[:3]], 1, self.meter))
        changed = melody(4, 5, 6, 7, pitches=(60, 62, 64, 65))
        self.assertIsNone(score.rhythm([self.first, changed], 1, self.meter))
        triple = {**COMMON, "position": 1, "positionBlick": 4 * Q, "numerator": 3}
        self.assertIsNone(score.rhythm([self.first, repeat], 1, score.Meter([COMMON, triple], Q)))

    def test_identical_rhythm_wins_before_recency(self):
        lines = [self.first, melody(4.25, 5, 6, 7), melody(8, 9, 10, 11), melody(12, 13, 14, 15)]
        self.assertEqual(score.rhythm(lines, 2, self.meter), {"phrase": 1, "samePitches": 1, "different": []})
        self.assertEqual(score.rhythm(lines, 3, self.meter), {"phrase": 3, "samePitches": 1, "different": []})


def onsets(*positions: float, beats: int = 8, offset: float = 0):
    return [round((beat + offset + p) * Q) for beat in range(1, beats + 1) for p in positions]


def fixed(place: float, count: int):
    return {"place": place, "middleHalf": [place, place], "count": count}


class OffbeatTests(unittest.TestCase):
    meter = score.Meter([COMMON], Q)

    def test_straight_and_swung_sixteenths_keep_eighths_straight(self):
        # 62% of an eighth rounds to 149 of the fixture's 240 blicks.
        for place, expected in [(0.5, 0.5), (0.62, 0.621), (2 / 3, 0.667), (0.75, 0.75)]:
            with self.subTest(place=place):
                hits = onsets(0, place / 2, 0.5, 0.5 + place / 2)
                self.assertEqual(score.offbeats(hits, self.meter), {
                    "eighth": fixed(0.5, 8), "sixteenth": fixed(expected, 16),
                })

    def test_swung_eighths_and_triplets_do_not_imply_sixteenth_swing(self):
        for positions, place in [((0, 0.25, 0.625), 0.625), ((0, 1 / 3, 2 / 3), 0.667)]:
            with self.subTest(positions=positions):
                found = score.offbeats(onsets(*positions), self.meter)
                self.assertEqual(found, {"eighth": fixed(place, 8), "sixteenth": None})

    def test_common_offset_is_removed_in_either_direction(self):
        for offset in (-0.03, 0.03):
            with self.subTest(offset=offset):
                hits = onsets(0, 1 / 3, 0.5, 5 / 6, offset=offset)
                found = score.offbeats(hits, self.meter)
                self.assertEqual(found, {"eighth": fixed(0.5, 8), "sixteenth": fixed(0.667, 16)})

    def test_weights_distinguish_a_late_beat_from_the_nearer_weak_sixteenth(self):
        hits = onsets(0, 0.375, 0.5, 0.875, offset=0.09)
        found = score.offbeats(hits, self.meter, weights=[1, 0.1, 0.5, 0.1] * 8)
        self.assertEqual(found, {"eighth": fixed(0.5, 8), "sixteenth": fixed(0.75, 16)})

    def test_middle_half_exactly_one_tenth_wide_keeps_the_median(self):
        hits = onsets(0, 0.30, 0.5, 0.85, beats=4)
        self.assertEqual(score.offbeats(hits, self.meter)["sixteenth"], {
            "place": 0.65, "middleHalf": [0.6, 0.7], "count": 8,
        })

    def test_mixed_offbeats_keep_the_middle_half_without_a_fixed_place(self):
        for kind, hits in [("eighth", onsets(0, 0.5, 0.7)), ("sixteenth", onsets(0, 0.25, 0.5, 0.85))]:
            with self.subTest(kind=kind):
                self.assertEqual(score.offbeats(hits, self.meter)[kind], {
                    "place": None, "middleHalf": [0.5, 0.7], "count": 16,
                })

    def test_each_subdivision_needs_eight_offbeats_in_quarter_note_meter(self):
        empty = {"eighth": None, "sixteenth": None}
        self.assertEqual(score.offbeats([], self.meter), empty)
        self.assertEqual(score.offbeats(onsets(0, 0.25, 0.5, beats=7), self.meter), empty)
        self.assertEqual(score.offbeats(onsets(0, 0.25, 0.5, beats=8), self.meter), {
            "eighth": fixed(0.5, 8), "sixteenth": fixed(0.5, 8),
        })
        six_eight = score.Meter([{**COMMON, "numerator": 6, "denominator": 8}], Q)
        self.assertEqual(score.offbeats(onsets(0, 0.125, 0.25, 0.375), six_eight), empty)


class ChartTests(unittest.TestCase):
    @cached_property
    def path(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())) / "和弦 さび.txt"

    def chart(self, text):
        self.path.write_text(text, encoding="utf-8")
        return score.chart(self.path, score.Meter([COMMON], Q))

    def test_unordered_changes_comments_sharps_and_default_first_beat(self):
        chords, keys = self.chart("# 前奏\n2:2.5 E7/G# # 转位\n1 key F#m # 调\n1 F#m\n")
        self.assertEqual([(at, c.name) for at, c in chords], [(0, "F#m"), (5 * Q + Q // 2, "E7/G#")])
        self.assertEqual([(at, k[0]) for at, k in keys], [(0, "F#m")])

    def test_duplicate_positions_within_chords_or_keys_are_rejected(self):
        for text in ("1 C\n1:1 G", "1 key C\n1:1 key Am"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "同一位置"):
                self.chart(text)

    def test_chart_errors_identify_file_and_physical_line(self):
        for bad in ("2 Cxyz", "2:5 C", "no position"):
            with self.subTest(bad=bad), self.assertRaises(ValueError) as caught:
                self.chart("# 标题\n1 C\n\n" + bad)
            self.assertIn(self.path.name, str(caught.exception))
            self.assertIn("第 4 行", str(caught.exception))


class ScoreCliTests(unittest.TestCase):
    @cached_property
    def groups(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())) / "主唱 あ.groups.json"

    @property
    def chart(self) -> Path:
        return self.groups.with_name("和弦 サビ.txt")

    def setUp(self):
        self.chart.write_text("1 key C\n1 C\n2:3 D\n", encoding="utf-8")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.score", self.groups,
                               "--chords", self.chart, *args], capture_output=True, encoding="utf-8")

    def report(self, *args):
        result = self.run_cli("--json", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["主唱"]

    def write_notes(self, *notes):
        self.groups.write_text(json.dumps(capture(*notes), ensure_ascii=False), encoding="utf-8")

    def test_breath_and_custom_gap_split_phrases_at_the_threshold(self):
        self.write_notes(note(0, lyric="君"), note(1, length=0.25, lyric="br"), note(1.25, lyric="を"),
                         note(2.75, lyric="待"), note(4.75, lyric="つ"))
        # Gaps after を and 待 are 0.25 and 0.5 seconds respectively.
        rows = self.report("--gap", "0.5")["phrases"]
        self.assertEqual([row["text"] for row in rows], ["君", "を待", "つ"])

    def test_summary_and_range_keep_the_full_phrase_and_earlier_transposed_match(self):
        self.write_notes(note(0, 67, 1, "春"), note(1, 64, 2, "の"), note(3, 67, 1, "空"), note(4, 60, 1, "に"),
                         note(6, 69, 1, "夏"), note(7, 66, 2, "の"), note(9, 69, 1, "海"), note(10, 62, 1, "に"))
        first, _ = self.report("--track", "主唱")["phrases"]
        self.assertEqual((first["high"], first["highest"], first["longest"]), (67, [1, 3], 2))
        self.assertEqual(first["largestLeap"], {"note": 4, "semitones": -7})
        self.assertEqual(first["gapAfter"], 0.5)
        # A window inside F# still shows the entire second phrase, compared with the hidden first one.
        second, = self.report("--range", "3.6", "3.8")["phrases"]
        self.assertEqual((second["phrase"], second["start"], second["end"]), (2, 3, 5.5))
        self.assertIsNone(second["gapAfter"])
        self.assertEqual(second["repeats"], {"phrase": 1, "similarity": 1, "transposed": 2,
                                             "sameText": False, "sameChords": False})
        self.assertEqual(second["text"], "夏の海に")
        self.assertEqual([n["pitch"] for n in second["notes"]], [69, 66, 69, 62])
        self.assertIs(second["notes"][1]["diatonic"], False)  # F# is outside C major.
        text = self.run_cli("--range", "3.6", "3.8")
        self.assertEqual(text.returncode, 0, text.stderr)
        for fact in ("主唱", "夏の海に", "移调 +2", "F#4", "和弦音"):
            self.assertIn(fact, text.stdout)
        self.assertNotIn("春の空に", text.stdout)

    def write_repeated_phrase(self, offset: float = 0):
        # Eight straight eighth offbeats across both phrases, with mixed sixteenths at 50% and 70%.
        first = (0, 0.5, 0.75, 1, 1.5, 1.75, 2, 2.25, 2.5, 2.85, 3, 3.5, 3.85)
        repeat = (0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2, *first[8:])
        self.write_notes(*(note(start + beat + offset, 60 + i, 0.125)
                           for start, phrase in [(0, first), (8, repeat)] for i, beat in enumerate(phrase)))

    def test_track_offbeats_and_phrase_differences_in_json_and_text(self):
        self.write_repeated_phrase()
        report = self.report()
        self.assertEqual(report["offbeats"]["eighth"], fixed(0.5, 8))
        self.assertEqual(report["offbeats"]["sixteenth"], {"place": None, "middleHalf": [0.5, 0.7], "count": 11})
        first, second = report["phrases"]
        self.assertNotIn("rhythm", first)
        self.assertEqual(second["rhythm"]["different"], [
            {"notes": [1, 1], "start": 4.125, "beats": 0.25},
            {"notes": [5, 8], "start": 4.625, "beats": -0.25},
        ])
        text = self.run_cli()
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("八分反拍落在两个正拍之间的 50% 处", text.stdout)
        self.assertIn("十六分反拍没有固定位置", text.stdout)
        self.assertIn("与句 1 同旋律但起音位置不同：#1 晚 0.25 拍，#5–#8 早 0.25 拍", text.stdout)

    def test_offgrid_suppresses_offbeats_and_phrase_differences(self):
        self.write_repeated_phrase(offset=0.1)
        report = self.report()
        self.assertFalse(report["gridAligned"])
        self.assertIsNone(report.get("offbeats"))
        for row in report["phrases"]:
            self.assertNotIn("rhythm", row)
        text = self.run_cli()
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertNotIn("反拍", text.stdout)
        self.assertNotIn("起音位置不同", text.stdout)

    def test_offgrid_suppresses_accents_and_harmony_until_downbeat_is_given(self):
        self.write_notes(note(0.25), note(1.25, 62), note(2.25, 64))
        report = self.report()
        self.assertFalse(report["gridAligned"])
        for n in report["phrases"][0]["notes"]:
            self.assertIsNone(n["level"])
            self.assertIsNone(n["kind"])
        # An explicit downbeat remains authoritative even if most onsets still miss the grid.
        forced = self.report("--downbeat", "0")
        self.assertFalse(forced["gridAligned"])
        middle = forced["phrases"][0]["notes"][1]
        self.assertEqual((middle["level"], middle["kind"]), (0, "经过"))
        fixed = self.report("--downbeat", "0.125")
        self.assertTrue(fixed["gridAligned"])
        notes = fixed["phrases"][0]["notes"]
        self.assertEqual([n["level"] for n in notes], [3, 1, 2])
        self.assertEqual([n["kind"] for n in notes], ["和弦音", "经过", "和弦音"])

    def test_unknown_track_and_invalid_capture_exit_cleanly(self):
        self.write_notes(note(0))
        missing = self.run_cli("--track", "不存在")
        self.assertIn("不存在", missing.stderr)
        self.groups.write_text("{", encoding="utf-8")
        for result in (missing, self.run_cli()):
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
