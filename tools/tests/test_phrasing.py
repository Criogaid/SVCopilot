"""Check phrasing reports on synthetic SVP projects."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.harmony import Note, sung
from tools.phrasing import Breath, describe, runs, scan
from tools.project_diff import Project
from tools.tests.project_fixtures import Q, note, project, reference, track, write_project


class PhrasingTests(unittest.TestCase):
    def save(self, data: dict[str, object]) -> Path:
        root = Path(self.enterContext(TemporaryDirectory()))
        return write_project(root / "断句.svp", data)

    def phrase(self, bpm: int, *events: tuple[str, int, int]) -> tuple[list[Note], list[Breath], list[list[float | str]]]:
        # Each event gives a lyric and two millisecond positions. Both tempos have integral blicks per ms.
        blicks_per_ms = Q * bpm // 60_000
        notes = [{**note(str(i)), "lyrics": lyric, "onset": start * blicks_per_ms,
                  "duration": (stop - start) * blicks_per_ms}
                 for i, (lyric, start, stop) in enumerate(events)]
        data = project(track("主唱", *notes))
        data["time"] = {"tempo": [{"position": 0, "bpm": bpm}]}
        source = Project(self.save(data))
        return sung(source, ["主唱"]), *scan(source, "主唱")

    def test_scan_reports_one_blick_and_five_ms_but_not_touching_notes(self):
        lead = track("主唱", {**note("a"), "lyrics": " 甲 ", "duration": Q + 1},
                     {**note("b", 1), "lyrics": "乙"},
                     {**note("c", 2), "lyrics": "丙", "duration": Q + Q // 100},
                     {**note("d", 3), "lyrics": " 丁 "})
        source = Project(self.save(project(lead)))
        self.assertEqual(scan(source, "主唱"), ([], [[0.5, "甲/乙", 0.0], [1.5, "丙/丁", 5.0]]))

    def test_scan_compares_both_short_notes_with_the_longest_reaching_note(self):
        notes, breaths, dropped = self.phrase(120, ("短", 500, 600), ("长", 0, 2000), ("后", 1200, 1500))
        self.assertEqual(dropped, [[0.5, "长/短", 100.0], [1.2, "长/后", 300.0]])
        self.assertEqual(describe(notes, breaths, dropped)["runs"], {"count": 1, "median": 2, "p90": 2, "max": 2})

    def test_scan_ignores_overlaps_between_groups(self):
        lead = track("主唱", note("a", length=4))
        lead["groups"] = [reference("g", 1)]
        data = project(lead)
        data["library"] = [{"uuid": "g", "name": "叠唱", "notes": [note("b")]}]
        self.assertEqual(scan(Project(self.save(data)), "主唱"), ([], []))

    def test_scan_sorts_repeated_breaths_and_overlaps_and_skips_muted_and_audio_references(self):
        lead = track("主唱")
        lead["groups"] = [reference("g", 6), {**reference("g", 10), "mute": True},
                          {**reference("g", 14), "isInstrumental": True}, reference("g", 2)]
        data = project(lead)
        data["library"] = [{"uuid": "g", "name": "换气", "notes": [
            {**note("b", length=2), "lyrics": " br "}, {**note("a", 1), "lyrics": "唱"},
        ]}]
        self.assertEqual(scan(Project(self.save(data)), "主唱"), (
            [(1, 2), (3, 4)], [[1.5, "br/唱", 500.0], [3.5, "br/唱", 500.0]],
        ))

    def test_scan_applies_reference_offset_before_converting_both_ends_across_tempo_change(self):
        lead = track("主唱")
        lead["groups"] = [reference("g", 2)]
        data = project(lead)
        data["time"] = {"tempo": [{"position": 0, "bpm": 120}, {"position": 4 * Q, "bpm": 60}]}
        data["library"] = [{"uuid": "g", "name": "变速", "notes": [
            {**note("b", 1, 3), "lyrics": "br"}, {**note("a", 3, 2), "lyrics": "歌", "onset": 3 * Q + Q // 7},
        ]}]
        # The breath spans beats 3–6. Beat 4 is at 2 s and each subsequent beat lasts 1 s.
        # The next note starts 1/7 s after beat 5, leaving 6/7 s of overlap.
        self.assertEqual(scan(Project(self.save(data)), "主唱"), ([(1.5, 4)], [[3.14, "br/歌", 857.1]]))

    def test_runs_split_at_100_ms(self):
        for bpm in (120, 137):
            with self.subTest(bpm=bpm):
                notes, breaths, _ = self.phrase(bpm, ("甲", 0, 200), ("乙", 299, 500),
                                                ("丙", 600, 800), ("丁", 901, 1100))
                self.assertEqual(["".join(n.lyric for n in run) for run in runs(notes, breaths)], ["甲乙", "丙", "丁"])

    def test_only_a_breath_between_onsets_splits_touching_notes(self):
        notes, breaths, dropped = self.phrase(120, ("br", 0, 200), ("甲", 300, 500), ("乙", 500, 800),
                                             ("br", 600, 800), ("丙", 800, 1100), ("丁", 1100, 1400), ("br", 1500, 1700))
        self.assertEqual(dropped, [[0.6, "乙/br", 200.0]])
        self.assertEqual(["".join(n.lyric for n in run) for run in runs(notes, breaths)], ["甲乙", "丙丁"])

    def test_long_runs_exceed_six_seconds_before_rounding(self):
        # Durations of 6, 5.999 and 6.001 s all display as 6.00. Only the last one contributes.
        for bpm in (120, 137):
            with self.subTest(bpm=bpm):
                row = describe(*self.phrase(bpm, ("甲", 2550, 8550), ("乙", 9000, 14999),
                                            ("丙", 16000, 19000), ("丁", 19020, 22001)))
                self.assertEqual(row["long"], 0.33)
                self.assertEqual(row["longRuns"], [[16, 6, 2, "丙丁"]])

    def test_run_percentiles_and_long_share_use_elapsed_phrase_time(self):
        # Nine short runs of 0.1 to 0.9 s total 4.5 s. The two long runs total 15.609 s including a 90 ms gap.
        short = [(str(i), start, start + i * 100) for i, start in enumerate(range(10000, 19000, 1000), 1)]
        row = describe(*self.phrase(120, ("长", 123, 4000), ("音", 4090, 8630), *short, ("久", 20247, 27349)))
        self.assertEqual(row["notes"], 12)
        self.assertEqual(row["runs"], {"count": 11, "median": 0.6, "p90": 7.1, "max": 8.51})
        self.assertEqual(row["long"], 0.78)
        self.assertEqual(row["longRuns"], [[0.12, 8.51, 2, "长音"], [20.25, 7.1, 1, "久"]])

    def test_tiny_gaps_are_positive_and_under_50_ms(self):
        for bpm in (120, 137):
            with self.subTest(bpm=bpm):
                row = describe(*self.phrase(bpm, ("甲", 0, 204), ("乙", 253, 450), ("丙", 500, 700),
                                            ("丁", 751, 900), ("戊", 900, 1040), ("己", 1030, 1150)))
                self.assertEqual(row["tinyGaps"], [[0.2, "甲/乙", 49.0]])

    def test_rests_count_filled_gaps_of_at_least_300_ms_once_each(self):
        # The 299 ms gap is too short. Both breaths fill the 300 ms gap and the 301 ms gap stays empty.
        for bpm in (120, 137):
            with self.subTest(bpm=bpm):
                row = describe(*self.phrase(bpm, ("甲", 0, 200), ("乙", 499, 650), ("br", 660, 720),
                                            ("br", 750, 890), ("丙", 950, 1100), ("丁", 1401, 1550)))
                self.assertEqual(row["breaths"], {"count": 2, "median": 0.1, "beforeNext": 145, "rests": 0.5})

    def test_before_next_uses_gaps_under_one_second_from_breath_end(self):
        for bpm in (120, 137):
            for onset, expected in [(1899, 999), (1900, None), (1901, None)]:
                with self.subTest(bpm=bpm, onset=onset):
                    row = describe(*self.phrase(bpm, ("br", 700, 900), ("唱", onset, 2300)))
                    self.assertEqual(row["breaths"], {"count": 1, "median": 0.2, "beforeNext": expected, "rests": None})

    def test_before_next_includes_leading_breath_but_ignores_distant_and_trailing_breaths(self):
        row = describe(*self.phrase(120, ("br", 0, 100), ("甲", 200, 400), ("br", 500, 700), ("乙", 1000, 1300),
                                    ("br", 1400, 1900), ("丙", 2700, 2900), ("br", 3000, 3600),
                                    ("丁", 34000, 34500), ("br", 35000, 36000)))
        # Only the 100, 300 and 800 ms waits have a nearby note. All five breaths count towards duration.
        self.assertEqual(row["breaths"], {"count": 5, "median": 0.5, "beforeNext": 300, "rests": 1})

    def describe_with_separate_breath(self, *notes: dict[str, object]) -> dict[str, object]:
        # At 120 BPM the separate group places the breath at 1.0–1.5 s.
        lead = track("主唱", *notes)
        lead["groups"] = [reference("g", 2)]
        data = project(lead)
        data["library"] = [{"uuid": "g", "name": "换气", "notes": [{**note("breath"), "lyrics": "br"}]}]
        source = Project(self.save(data))
        return describe(sung(source, ["主唱"]), *scan(source, "主唱"))

    def test_before_next_skips_a_long_note_already_sounding_when_the_breath_starts(self):
        row = self.describe_with_separate_breath(note("held", length=4), note("next", 4))
        self.assertEqual(row["breaths"], {"count": 1, "median": 0.5, "beforeNext": 500, "rests": None})

    def test_before_next_preserves_the_overlap_when_the_next_note_starts_during_the_breath(self):
        # Move the onset back 5 ms to 1.495 s while keeping the end at 2 s.
        overlap = Q // 100
        following = {**note("next"), "onset": 3 * Q - overlap, "duration": Q + overlap}
        row = self.describe_with_separate_breath(following)
        self.assertEqual(row["breaths"], {"count": 1, "median": 0.5, "beforeNext": -5, "rests": None})

    def run_cli(self, path: Path, *args: str):
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.phrasing", path, *args],
                              capture_output=True, encoding="utf-8")

    def test_cli_prints_one_complete_row_per_audible_vocal_track_with_sung_notes(self):
        lead = track("主唱", {**note("a", length=13), "lyrics": "冬"}, {**note("br", 14), "lyrics": " br "},
                     {**note("b", 15), "lyrics": "春"})
        harmony = track("和声", {**note("c"), "lyrics": "和", "duration": Q + Q // 90},
                        {**note("d", 1), "lyrics": "声", "duration": Q - Q // 30}, {**note("f", 2), "lyrics": "起"})
        data = project(lead, track("静音", note("m"), mute=True), track("空"), track("气口", {**note("e"), "lyrics": "br"}),
                       track("伴奏", note("audio"), audio="伴奏.wav"), harmony)
        result = self.run_cli(self.save(data))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
            {"track": "主唱", "notes": 2, "runs": {"count": 2, "median": 3.5, "p90": 6.5, "max": 6.5},
             "long": 0.93, "longRuns": [[0, 6.5, 1, "冬"]], "tinyGaps": [], "dropped": [],
             "breaths": {"count": 1, "median": 0.5, "beforeNext": 0, "rests": 1}},
            {"track": "和声", "notes": 3, "runs": {"count": 1, "median": 1.5, "p90": 1.5, "max": 1.5},
             "long": 0, "longRuns": [], "tinyGaps": [[0.98, "声/起", 16.7]], "dropped": [[0.5, "和/声", 5.6]],
             "breaths": {"count": 0}},
        ])

    def test_cli_solo_limits_defaults_and_repeated_track_selects_in_argument_order(self):
        solo = track("独奏", note("s"))
        solo["mixer"]["solo"] = True
        path = self.save(project(track("上", note("a")), solo, track("下", note("b"))))
        for args, expected in [((), ["独奏"]), (("--track", "下", "--track", "上"), ["下", "上"])]:
            with self.subTest(args=args):
                result = self.run_cli(path, *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([json.loads(line)["track"] for line in result.stdout.splitlines()], expected)

    def test_cli_rejects_missing_or_empty_tracks_and_non_svp_documents(self):
        path = self.save(project(track("主唱", note("a")), track("空"), track("气口", {**note("b"), "lyrics": "br"})))
        for source, args, reason in [
            (path, ("--track", "缺席"), "没有轨道 缺席"),
            (path, ("--track", "空"), "轨道 空 没有音符"),
            (path, ("--track", "气口"), "轨道 气口 没有音符"),
            (self.save({}), (), "不是 Synthesizer V Studio 2 工程"),
        ]:
            with self.subTest(reason=reason):
                result = self.run_cli(source, *args)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("无法读取："), result.stderr)
                self.assertIn(reason, result.stderr)
