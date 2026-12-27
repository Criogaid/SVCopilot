"""Check harmony reports on short phrases and synthetic SVP documents."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.harmony import Note, compare, sounds, spoken, sung
from tools.project_diff import Project
from tools.tests.project_fixtures import Q, Track, note, project, reference, track, write_project


def tone(lyric: str, start: float = 0, stop: float = 0.5, pitch: int = 60, *,
         phonemes: str = "", track: str = "主唱") -> Note:
    # At 120 BPM there are two quarter notes per second.
    return Note(round(start * 2 * Q), round(stop * 2 * Q), start, stop, pitch, lyric, phonemes, track)


def beats(lyrics: str) -> list[Note]:
    return [tone(char, i / 2, (i + 1) / 2) for i, char in enumerate(lyrics)]


class PronunciationTests(unittest.TestCase):
    def test_explicit_phones_override_lyrics_and_drop_glides_only_before_i(self):
        n = tone("て", phonemes=".-ky.  i- ny i ky a")
        self.assertEqual(sounds(n), ["k", "i", "n", "i", "ky", "a"])

    def test_kana_and_fallback_letters(self):
        for lyric, expected in [
            ("し", ["sh", "i"]), ("きゃ", ["ky", "a"]), ("しゃ", ["sh", "a"]),
            ("ふぁ", ["f", "a"]), ("うぉ", ["w", "o"]), ("っ", ["cl"]),
            ("ん", ["N"]), ("を", ["o"]), ("ー", []), ("キ'ャット", ["ky", "a", "cl", "t", "o"]),
            ("R-aiN'2!", ["r", "a", "i", "n"]),
        ]:
            with self.subTest(lyric=lyric):
                self.assertEqual(sounds(tone(lyric)), expected)

    def test_spoken_keeps_note_indices_and_repeated_consonants_but_merges_long_vowels(self):
        self.assertEqual(spoken(beats("おおういいっっき")), [
            ("o", 0), ("i", 3), ("cl", 5), ("cl", 6), ("k", 7), ("i", 7),
        ])


class WordTests(unittest.TestCase):
    def test_equivalent_readings_ignore_spelling_note_splits_and_delayed_syllables(self):
        for lead, line in [
            (beats("はい"), [tone("はい", 0, 1)]),
            ([tone("Rain", phonemes="r e i")], [tone("れい")]),
            ([tone("じょ"), tone("う", 0.5, 1)], [tone("じょ", 0, 1)]),
            (beats("いお"), [tone("い", 0, 1, phonemes="i o")]),
            (beats("さくら"), [tone("さ", 0, 0.7), tone("く", 0.7, 1), tone("ら", 1, 1.5)]),
        ]:
            with self.subTest(lead=lead, line=line):
                self.assertEqual(compare(lead, line, [])["words"], [])

    def test_different_readings_show_whole_lyrics_and_explicit_phones(self):
        self.assertEqual(compare([tone("まっ")], [tone("ま")], [])["words"], [[0, "まっ", "ま"]])
        self.assertEqual(compare([tone("て")], [tone("で")], [])["words"], [[0, "て", "で"]])
        self.assertEqual(compare([tone("い", phonemes="i o")], [tone("い", phonemes="i u")], [])["words"],
                         [[0, "い[i o]", "い[i u]"]])
        self.assertEqual(compare(beats("きみ"), [tone("ooh", 0, 1)], [])["words"], [[0, "きみ", "ooh"]])

    def test_extra_syllable_is_paired_with_the_word_sounding_on_the_other_side(self):
        held = [tone("は"), tone("て", 0.5, 1.5)]
        extra = beats("はいて")
        self.assertEqual(compare(held, extra, [])["words"], [[0.5, "て", "い"]])
        self.assertEqual(compare(extra, held, [])["words"], [[0.5, "い", "て"]])

    def test_only_a_harmony_gap_of_at_least_a_quarter_second_splits_the_phrase(self):
        lead = beats("きみ")
        self.assertEqual(compare(lead, [tone("さ"), tone("た", 0.749, 1)], [])["words"], [[0, "きみ", "さた"]])
        self.assertEqual(compare(lead, [tone("さ"), tone("た", 0.75, 1)], [])["words"], [[0, "き", "さ"], [0.5, "み", "た"]])

    def test_words_require_more_than_a_quarter_of_the_shorter_note_in_common(self):
        lead = [tone("し", 0, 0.5)]
        self.assertEqual(compare(lead, [tone("ま", 0.4, 0.9)], [])["words"], [])
        self.assertEqual(compare(lead, [tone("ま", 0.375, 0.875)], [])["words"], [])
        self.assertEqual(compare(lead, [tone("ま", 0.3, 0.8)], [])["words"], [[0, "し", "ま"]])

    def test_early_release_on_a_long_note_still_compares_the_shorter_word(self):
        lead = [tone("て", 0, 2)]
        row = compare(lead, [tone("て", 0, 0.4)], [])
        self.assertEqual(row["words"], [])
        self.assertEqual(row["ends"], [[0, "て", 2, -1600]])
        self.assertEqual(compare(lead, [tone("で", 0, 0.4)], [])["words"], [[0, "て", "で"]])


class PhraseTests(unittest.TestCase):
    def test_holes_report_only_one_to_four_missing_notes_between_covered_notes(self):
        for lyric, expected in [("あいう", [[0.5, "い"]]), ("あいうえおか", [[0.5, "いうえお"]]), ("あいうえおかき", [])]:
            with self.subTest(lyric=lyric):
                lead = beats(lyric)
                self.assertEqual(compare(lead, [lead[0], lead[-1]], [])["holes"], expected)
        lead = beats("かきくけこ")
        self.assertEqual(compare(lead, [lead[1], lead[3]], [])["holes"], [[1, "く"]])

    def test_holes_count_125_ms_of_a_500_ms_note_as_covered_but_not_124_ms(self):
        lead = beats("かきく")
        for stop, expected in [(0.625, []), (0.624, [[0.5, "き"]])]:
            with self.subTest(stop=stop):
                line = [lead[0], tone("き", 0.5, stop), lead[2]]
                self.assertEqual(compare(lead, line, [])["holes"], expected)

    def test_holes_sum_partial_overlaps_against_a_quarter_of_the_lead_note(self):
        lead = beats("かきく")
        # The middle note needs 125 ms. The two ends together cover 65 + 65 ms.
        self.assertEqual(compare(lead, [tone("か", 0, 0.624), lead[2]], [])["holes"], [[0.5, "き"]])
        self.assertEqual(compare(lead, [tone("か", 0, 0.565), tone("く", 0.935, 1.5)], [])["holes"], [])

    def test_holes_stop_at_a_quarter_second_break_even_inside_the_missing_run(self):
        for start, expected in [(1.249, [[0.5, "きく"]]), (1.25, [])]:
            with self.subTest(start=start):
                lead = [tone("か"), tone("き", 0.5, 1), tone("く", start, 1.5), tone("け", 1.5, 2)]
                self.assertEqual(compare(lead, [lead[0], lead[-1]], [])["holes"], expected)

    def test_holes_require_both_neighbors_to_belong_to_the_same_phrase(self):
        for start, stop in [(0.75, 1.5), (0.5, 1.25)]:
            with self.subTest(start=start, stop=stop):
                lead = [tone("か"), tone("き", start, stop), tone("く", 1.5, 2)]
                self.assertEqual(compare(lead, [lead[0], lead[2]], [])["holes"], [])

    def test_ends_exclude_onsets_50_ms_apart_but_include_releases_50_ms_apart(self):
        self.assertEqual(compare([tone("え", 0, 0.1)], [tone("え", 0, 0.05)], [])["ends"], [[0, "え", 0.1, -50]])
        self.assertEqual(compare([tone("え")], [tone("え", 0, 0.549)], [])["ends"], [])
        self.assertEqual(compare([tone("え")], [tone("え", 0.049, 0.6)], [])["ends"], [[0, "え", 0.5, 100]])
        self.assertEqual(compare([tone("え")], [tone("え", 0.05, 0.6)], [])["ends"], [])

    def test_ends_preserve_the_50_ms_boundary_at_fractional_times(self):
        row = compare([tone("え", 0, 0.5)], [tone("え", 0, 0.45)], [])
        self.assertEqual(row["ends"], [[0, "え", 0.5, -50]])
        self.assertEqual(compare([tone("え", 0.25, 1)], [tone("え", 0.30, 0.5)], [])["ends"], [])

    def test_ends_require_a_phrase_end_on_both_sides(self):
        for lead_start, line_start, expected in [
            (0.75, 0.875, [[0, "き", 0.5, 125]]), (0.749, 0.875, []), (0.75, 0.874, []), (0.5, 0.625, []),
        ]:
            with self.subTest(lead_start=lead_start, line_start=line_start):
                lead = [tone("き"), tone("み", lead_start, 1.5)]
                line = [tone("き", 0, 0.625), tone("み", line_start, 1.5)]
                self.assertEqual(compare(lead, line, [])["ends"], expected)


class ComparisonTests(unittest.TestCase):
    def test_coverage_and_intervals_use_shared_duration_and_include_exactly_two_percent(self):
        # Five seconds overlap out of 10 on lead and 6.25 on harmony. The last 0.05 s is only 1%.
        line = [tone("あ", 5, 8, 63), tone("あ", 8, 9.85, 48), tone("あ", 9.85, 9.95), tone("あ", 9.95, 11.25, 62)]
        row = compare([tone("あ", 0, 10)], line, [])
        self.assertEqual(row["notes"], 4)
        self.assertEqual(row["covered"], 0.5)
        self.assertEqual(row["alone"], 0.2)
        self.assertEqual(row["intervals"], {"+3": 0.6, "-12": 0.37, "0": 0.02})

    def test_independent_answer_touching_the_lead_has_no_words_or_shared_time(self):
        row = compare([tone("は")], [tone("ooh", 0.5, 1, 61)], [])
        self.assertEqual(row["covered"], 0)
        self.assertEqual(row["alone"], 1)
        self.assertEqual(row["intervals"], {})
        self.assertEqual(row["words"], [])
        self.assertEqual(row["clashes"], [])

    def test_lead_clashes_use_overlap_in_beats_and_preserve_signed_compound_intervals(self):
        lead = [tone("か"), tone("き", 1, 1.5), tone("く", 2, 2.5), tone("け", 3, 3.5)]
        # The first and last overlaps are 125 ms (one quarter of a beat) and 124 ms.
        line = [tone("あ", 0.375, 0.75, 73), tone("い", 0.75, 1.25, 47),
                tone("う", 2, 2.5, 66), tone("え", 3.376, 3.75, 61)]
        self.assertEqual(compare(lead, line, [])["clashes"], [
            [0.38, "主唱", "か/あ", 13, 0.12], [1, "主唱", "き/い", -13, 0.25], [2, "主唱", "く/う", 6, 0.5],
        ])

    def test_held_harmony_clashes_with_each_new_lead_syllable_at_the_same_pitch(self):
        line = [tone("ら", 0, 1, 61, track="和声")]
        self.assertEqual(compare(beats("かき"), line, [])["clashes"], [
            [0, "主唱", "か/ら", 1, 0.5], [0.5, "主唱", "き/ら", 1, 0.5],
        ])

    def test_unison_harmonies_share_one_clash_per_onset_and_opposing_pitch(self):
        lead = [tone("こ", 0, 0.5, 65)]
        line = [tone("あ", 0, 0.5, 64, track="和声C"), tone("い", 0.5, 1, 64, track="和声C")]
        others = [tone("う", 0, 1, 63, track="和声A"), tone("う", 0, 1, 63, track="和声B")]
        self.assertEqual(compare(lead, line, others)["clashes"], [
            [0, "主唱", "こ/あ", -1, 0.5], [0, "和声A", "う/あ", 1, 0.5], [0.5, "和声A", "う/い", 1, 0.5],
        ])

    def test_other_harmonies_add_seconds_and_sevenths_but_no_tritone_or_duplicate(self):
        lead = [tone("は", 0, 1)]
        line = [tone("ら", 0, 1, 61)]
        others = [tone("は", 0, 1, track="叠唱"), tone("り", 0.25, 0.5, 62, track="上"),
                  tone("る", 0.5, 0.75, 55, track="中"), tone("れ", 0.75, 1, 50, track="下")]
        self.assertEqual(compare(lead, line, others)["clashes"], [
            [0, "主唱", "は/ら", 1, 1], [0.25, "上", "り/ら", -1, 0.25], [0.75, "下", "れ/ら", 11, 0.25],
        ])

    def test_late_includes_40_ms_and_excludes_150_ms_away_from_time_zero(self):
        lead = [tone("し", 0.25, 0.75), tone("ま", 1, 1.5)]
        line = [tone("し", 0.29, 0.75), tone("ま", 1.15, 1.5)]
        self.assertEqual(compare(lead, line, [])["late"], [[0.25, "し", 40]])

    def test_late_matches_pronunciation_from_40_ms_up_to_but_excluding_150_ms(self):
        for start, expected in [(0.039, []), (0.04, [[0, "シ", 40]]), (0.149, [[0, "シ", 149]]), (0.15, [])]:
            with self.subTest(start=start):
                self.assertEqual(compare([tone("し")], [tone("シ", start, 0.5)], [])["late"], expected)
        self.assertEqual(compare([tone("し", 0.1, 0.5)], [tone("し")], [])["late"], [[0.1, "し", -100]])
        self.assertEqual(compare([tone("て")], [tone("て", 0.1, 0.5, phonemes="d e")], [])["late"], [])


class HarmonyProjectTests(unittest.TestCase):
    def save(self, data: dict[str, object]) -> Path:
        root = Path(self.enterContext(TemporaryDirectory()))
        return write_project(root / "合唱.svp", data)

    def run_cli(self, path: Path, *args: str):
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.harmony", path, *args],
                              capture_output=True, encoding="utf-8")

    def test_sung_orders_references_across_tracks_and_applies_offsets_before_tempo_conversion(self):
        first = track("甲", note("a"), {**note("b", 1), "lyrics": " br "}, note("c", 5))
        second = track("乙")
        second["groups"] = [{**reference("g"), "mute": True}, {**reference("g", 2), "pitchOffset": -3}]
        data = project(first, second, track("伴奏", note("audio"), audio="伴奏.wav"))
        data["library"] = [{"uuid": "g", "name": "歌", "notes": [
            {**note("d", 1, 2, 65), "lyrics": " Rain ", "phonemes": " r e i "},
        ]}]
        data["time"] = {"tempo": [{"position": 0, "bpm": 120}, {"position": 4 * Q, "bpm": 60}]}
        source = Project(self.save(data))
        self.assertEqual(sung(source, ["乙", "伴奏", "甲"]), [
            Note(0, Q, 0, 0.5, 60, "あ", "", "甲"),
            Note(3 * Q, 5 * Q, 1.5, 3, 62, "Rain", "r e i", "乙"),
            Note(5 * Q, 6 * Q, 3, 4, 60, "あ", "", "甲"),
        ])

    def test_harmony_excludes_muted_and_trimmed_clashes_and_clips_across_tempo_change(self):
        lead = track("主唱", note("lead", 3, 2))
        harmony = track("和声")
        harmony["groups"] = [dict(reference("g", 2, end_blick=4 * Q + Q // 2),
                                  blickAbsoluteBegin=3 * Q + Q // 2)]
        data = project(lead, harmony)
        data["time"]["tempo"].append({"position": 4 * Q, "bpm": 60})
        data["library"] = [{"uuid": "g", "notes": [
            dict(note("outside", 1, pitch=61), duration=Q // 2),
            note("third", 1, pitch=64),
            dict(note("silent", 2, pitch=61), attributes={"muted": True}),
            note("fifth", 2, pitch=67),
            dict(note("after", 2, pitch=61), onset=2 * Q + Q // 2),
        ]}]
        path = self.save(data)
        line = sung(Project(path), ["和声"])
        self.assertEqual([(n.start, n.stop, n.pitch) for n in line], [(1.75, 2, 64), (2, 2.5, 67)])
        result = self.run_cli(path, "--lead", "主唱")
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual((row["notes"], row["clashes"], row["covered"]), (2, [], 0.5))
        self.assertEqual(row["intervals"], {"+4": 0.33, "+7": 0.67})

    def test_crop_edges_cannot_become_attacks_or_releases_but_still_contribute_pitch(self):
        lead = track("主唱", dict(note("lead", length=2), lyrics="か"))
        harmony = track("和声")
        data = project(lead, harmony)
        data["library"] = [{"uuid": "g", "notes": [dict(note("part", length=2, pitch=61), lyrics="か")]}]
        for first, last in ((Q // 5, 2 * Q), (0, 2 * Q - Q // 5)):
            harmony["groups"] = [dict(reference("g", end_blick=last), blickAbsoluteBegin=first)]
            saved = Project(self.save(data))
            full, part = sung(saved, ["主唱"]), sung(saved, ["和声"])
            for a, b in ((full, part), (part, full)):
                row = compare(a, b, [])
                self.assertEqual((row["late"], row["ends"]), ([], []))
                self.assertEqual(row["clashes"][0][-1], 0.9)
            self.assertEqual(compare(full, part, [])["covered"], 0.9)

    def test_incomplete_lyrics_do_not_claim_a_difference_or_hide_the_next_whole_word(self):
        for edge in ("attack_cut", "release_cut"):
            lead = beats("かさ")
            line = beats("たな")
            line[0] = line[0]._replace(**{edge: True})
            self.assertEqual(compare(lead, line, [])["words"], [[0.5, "さ", "な"]])
            self.assertEqual(compare(line, lead, [])["words"], [[0.5, "な", "さ"]])
        # A genuine attack offset remains measurable if only the release was trimmed.
        late = tone("か", 0.1, 0.3)._replace(release_cut=True)
        self.assertEqual(compare([tone("か")], [late], [])["late"], [[0, "か", 100]])

    def compare_across_tempo_change(self, lead: Track, line: Track) -> dict[str, object]:
        # The first beat lasts 0.5 seconds and the second lasts 1 second.
        data = project(lead, line)
        data["time"] = {"tempo": [{"position": 0, "bpm": 120}, {"position": Q, "bpm": 60}]}
        source = Project(self.save(data))
        return compare(sung(source, [lead["name"]]), sung(source, [line["name"]]), [])

    def test_covered_counts_the_short_first_beat_as_one_third_of_the_lead(self):
        row = self.compare_across_tempo_change(track("主唱", note("a", length=2)), track("和声", note("b")))
        self.assertEqual(row["covered"], 0.33)

    def test_alone_counts_the_long_second_beat_as_two_thirds_of_the_harmony(self):
        row = self.compare_across_tempo_change(track("主唱", note("a")), track("和声", note("b", length=2)))
        self.assertEqual(row["alone"], 0.67)

    def test_interval_shares_follow_seconds_when_each_interval_lasts_one_beat(self):
        lead = track("主唱", note("a", length=2))
        line = track("和声", note("b", pitch=63), note("c", 1, pitch=64))
        row = self.compare_across_tempo_change(lead, line)
        self.assertEqual(row["intervals"], {"+3": 0.33, "+4": 0.67})

    def test_same_150_ms_overlap_is_a_clash_at_120_bpm_but_not_at_60_bpm(self):
        lead = track("主唱", note("a"), note("b", 1))
        line = track("和声", {**note("c", pitch=71), "duration": 3 * Q // 10},
                     {**note("d", 1, pitch=71), "duration": 3 * Q // 20})
        row = self.compare_across_tempo_change(lead, line)
        self.assertEqual(row["clashes"], [[0, "主唱", "あ/あ", 11, 0.15]])

    def test_cli_combines_alternating_leads_and_reports_each_audible_harmony_once(self):
        data = project(track("甲", note("a")), track("乙", note("b", 1, pitch=62)),
                       track("高", note("h", length=2, pitch=63)), track("静音", note("m"), mute=True),
                       track("空"), track("气口", {**note("br"), "lyrics": "br"}), track("伴奏", audio="伴奏.wav"),
                       track("更高", {**note("j", 1, 2, 64), "lyrics": "か"}))
        result = self.run_cli(self.save(data), "--lead", "甲", "--lead", "乙")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
            {"track": "高", "notes": 1, "covered": 1, "alone": 0, "intervals": {"+3": 0.5, "+1": 0.5},
             "clashes": [[0.5, "乙", "あ/あ", 1, 0.5]], "holes": [], "words": [], "late": [], "ends": []},
            {"track": "更高", "notes": 1, "covered": 0.5, "alone": 0.5, "intervals": {"+2": 1},
             "clashes": [[0.5, "高", "あ/か", 1, 0.5]], "holes": [], "words": [[0.5, "あ", "か"]], "late": [],
             "ends": [[0.5, "あ", 0.5, 500]]},
        ])

    def test_cli_solo_limits_defaults_and_repeated_harmony_selects_named_tracks(self):
        solo = track("独奏", note("s"))
        solo["mixer"]["solo"] = True
        path = self.save(project(track("主唱", note("a")), solo, track("上", note("b")), track("下", note("c"))))
        for args, expected in [((), ["独奏"]), (("--harmony", "下", "--harmony", "上"), ["下", "上"])]:
            with self.subTest(args=args):
                result = self.run_cli(path, "--lead", "主唱", *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([json.loads(line)["track"] for line in result.stdout.splitlines()], expected)

    def test_cli_rejects_unknown_tracks_and_empty_lead(self):
        path = self.save(project(track("主唱", note("a")), track("空")))
        for args, reason in [
            (("--lead", "缺席"), "没有轨道 缺席"),
            (("--lead", "主唱", "--harmony", "缺席"), "没有轨道 缺席"),
            (("--lead", "空"), "主唱轨没有音符"),
        ]:
            with self.subTest(args=args):
                result = self.run_cli(path, *args)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("无法读取：" + reason), result.stderr)

    def test_cli_requires_lead(self):
        path = self.save(project(track("主唱", note("a"))))
        result = self.run_cli(path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--lead", result.stderr)
