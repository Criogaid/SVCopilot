"""Check voice statistics and JSON lines on small synthetic SVP documents."""

import json
import math
import subprocess
import sys
import unittest
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.project_diff import Project
from tools.tests.project_fixtures import Q, Track, note, project, reference, track, write_project
from tools.voice_levels import depths, drawing, levels, report, value


class VoiceLevelsTests(unittest.TestCase):
    def test_curve_uses_default_only_when_empty_and_holds_both_endpoints(self):
        self.assertEqual(value([], 5, 0.75), 0.75)
        points = [3, -0.25, 7, 0.25, 9, -0.5]
        self.assertEqual([value(points, x, 0) for x in (2, 4, 7, 8, 10)], [-0.25, -0.125, 0.25, -0.125, -0.5])

    def test_movement_includes_exactly_five_thousandths_in_either_direction(self):
        self.assertEqual(levels({
            "tension": [(-0.005, 1), (-0.0049, 1), (0.0049, 1), (0.005, 1)],
            "breathiness": [(-0.0049, 1), (0.0049, 1)],
        }), {"tension": [0, -0.01, 0.01, 0.5]})

    def test_small_negative_mean_rounds_to_positive_zero(self):
        row = levels({"tension": [(-0.02, 1), (0, 4)]})["tension"]
        self.assertEqual(row, [0, -0.02, 0, 0.2])
        self.assertEqual(math.copysign(1, row[0]), 1)

    def test_pitch_depth_includes_zero_for_shifts_and_spans_both_sides_of_a_slide(self):
        for points, expected in (([0, 30], 30), ([0, 0, Q, -100], 98), ([Q // 5, -200, 4 * Q // 5, 20], 220)):
            with self.subTest(points=points):
                group = {"notes": [note("n")], "parameters": {"pitchDelta": {"points": points}}}
                self.assertEqual(depths(group), [expected])

    def test_pitch_curve_is_interpolated_at_eleven_positions_relative_to_the_note(self):
        step = 2 * Q // 100
        for percent in (2, 10, 20, 30, 40, 50, 60, 70, 80, 90, 98):
            with self.subTest(percent=percent):
                at = Q + percent * step
                # Only this sample hits the ramp, halfway to a peak one percent later.
                points = [at - step, 0, at + step, 100, at + 2 * step, 0]
                group = {"notes": [note("n", 1, 2)], "parameters": {"pitchDelta": {"points": points}}}
                self.assertEqual(depths(group), [50])

    def test_point_controls_use_the_pitch_of_the_note_starting_at_each_boundary(self):
        group: dict[str, object] = {
            "notes": [note("a", 1, pitch=62), note("b", 2, pitch=65)], "parameters": {},
            "pitchControls": [
                {"type": "point", "pos": Q, "pitch": 62.25},
                {"type": "point", "pos": 2 * Q, "pitch": 64.5},
                {"type": "point", "pos": 3 * Q, "pitch": 67},
            ],
        }
        self.assertEqual(depths(group), [25, 50])

    def test_curve_control_offsets_from_its_position_and_pitch_combine_with_pitch_delta(self):
        group = {
            "notes": [note("a", 1, pitch=63), note("b", 2, pitch=65)],
            "parameters": {"pitchDelta": {"points": [0, 20]}},
            "pitchControls": [{"type": "curve", "pos": 3 * Q // 2, "pitch": 64,
                               "points": [0, -1.5, Q // 2, 1.25, Q, 0.25]}],
        }
        # The first note spans -50 to +20 cents, the second -75 to +25.
        self.assertEqual(depths(group), [70, 100])

    def test_drawing_includes_five_and_checks_under_fifty_before_rounding(self):
        self.assertIsNone(drawing([0, 4.9], 2))
        # Of the eight drawn notes, the 2nd, 4th and 6th are 20.4, 49.9 and 60.7 cents.
        self.assertEqual(drawing([50, 4.9, 5, 49.9, 20.4, 30, 60.7, 90, 100], 2), {
            "drawn": 0.89, "cents": [20, 50, 61], "under50": 0.5, "controls": 2,
        })


def vocal_track(name: str, *notes: dict[str, object], mute: bool = False) -> Track:
    lead = track(name, *notes, mute=mute)
    lead["mainRef"].update(voice={}, database={"name": "A"})
    lead["mainGroup"]["parameters"] = {}
    return lead


class VoiceReportTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory()))

    @cached_property
    def group(self) -> dict[str, object]:
        return {"uuid": "g", "name": "歌", "notes": [note("n")], "parameters": {}}

    @cached_property
    def lead(self):
        lead = vocal_track("主唱")
        lead["groups"] = [{**reference("g"), "voice": {}}]
        return lead

    @cached_property
    def data(self):
        data = project(self.lead)
        data.update(version=180, library=[self.group])
        return data

    def save(self, name: str = "工程.svp") -> Path:
        return write_project(self.root / name, self.data)

    def run_cli(self, *args: str | Path):
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.voice_levels", *args],
                              capture_output=True, encoding="utf-8")

    def group_levels(self):
        row, = report(Project(self.save()), None, True)
        return row["levels"]

    def test_empty_main_group_does_not_own_a_visible_override(self):
        self.lead["groups"][0].update(database={"name": "B"}, blickAbsoluteEnd=2 * Q)
        self.group["notes"] = [
            note("one"), dict(note("breath", 1), lyrics="br", attributes={"muted": True}), note("out", 3),
        ]
        self.group["parameters"] = {
            "tension": {"points": [0, 0, Q, 0, Q + 1, 0.75]},
            "pitchDelta": {"points": [0, 0, Q, 0, Q + 1, 80]},
        }
        saved = Project(self.save())
        whole, = report(saved, None, False)
        group, = report(saved, None, True)
        for row in whole, group:
            self.assertEqual((row["singer"], row["notes"], row["levels"]), ("B", 1, {}))
            self.assertNotIn("pitch", row)
        self.assertEqual(whole["trackSinger"], "A")
        self.assertEqual(group["seconds"], [0.0, 0.5])

    def test_mix_resolves_each_occurrence_and_does_not_count_silent_singers(self):
        self.lead["groups"] = [
            {**reference("g", 3), "voice": {}, "database": {"name": ""}},
            {**reference("g"), "voice": {"vocalModeInherited": True}, "database": {"name": "B"}},
            {**reference("g", 2), "voice": {}, "database": {"name": "B"}},
            {**reference("g", 4, end_blick=4 * Q), "voice": {}, "database": {"name": "C"}},
            {**reference("g", 5), "voice": {}, "database": {"name": "D"}, "mute": True},
        ]
        saved = Project(self.save())
        whole, = report(saved, None, False)
        self.assertEqual((whole["singer"], whole["singers"], whole["trackSinger"]), ("", ["B", "A"], "A"))
        self.assertEqual([row["singer"] for row in report(saved, None, True)], ["B", "B", "A"])

    def test_unset_singer_stays_unknown_even_next_to_a_resolved_occurrence(self):
        self.lead["mainRef"].pop("database")
        saved = Project(self.save())
        for groups in False, True:
            row, = report(saved, None, groups)
            self.assertEqual(row["singer"], "")
        self.lead["groups"].append({**reference("g", 2), "voice": {}, "database": {"name": "B"}})
        whole, = report(Project(self.save()), None, False)
        self.assertEqual((whole["singer"], whole["singers"]), ("", ["", "B"]))

    def test_no_row_if_every_note_is_muted_or_outside_the_reference(self):
        self.lead["groups"][0]["blickAbsoluteEnd"] = Q
        self.group["notes"] = [dict(note("muted"), attributes={"muted": True}), note("out", 1)]
        self.group["pitchControls"] = [{"type": "point", "pos": 0, "pitch": 59}]
        saved = Project(self.save())
        for groups in False, True:
            for name in None, "主唱":
                self.assertEqual(list(report(saved, name, groups)), [])

    def test_equal_notes_keep_quantiles_when_repeated_at_nonintegral_seconds(self):
        self.data["time"]["tempo"] = [{"position": 0, "bpm": 115}]
        self.group["notes"] = [note(str(i), i) for i in range(10)]
        self.group["parameters"] = {"tension": {"points": [0, 0, 9 * Q - 1, 0, 9 * Q, 1]}}
        self.lead["groups"] = [{**reference("g", pos), "voice": {}} for pos in (0, 17, 250)]
        # Exactly nine of ten equal quarters are at zero. The 90th percentile is zero at any offset.
        saved = Project(self.save())
        for row in [*report(saved, None, True), *report(saved, None, False)]:
            self.assertEqual(row["levels"], {"tension": [0.1, 0, 0, 0.1]})
        # One real extra blick breaks the tie, even at the last occurrence.
        self.group["notes"][-1]["duration"] += 1
        for row in report(Project(self.save()), None, True):
            self.assertEqual(row["levels"], {"tension": [0.1, 0, 1, 0.1]})

    def test_within_note_tempo_change_samples_in_elapsed_time(self):
        self.data["time"]["tempo"].append({"position": 3 * Q, "bpm": 60})
        self.lead["groups"][0]["blickOffset"] = 2 * Q
        self.group["notes"] = [note("long", 0, 2)]
        self.group["parameters"] = {"loudness": {"points": [0, 0, 2 * Q, 2]}}
        # At 10, 30, 50, 70 and 90% of 1.5 seconds, local quarters are .3, .9, 1.25, 1.55 and 1.85.
        self.assertEqual(self.group_levels(), {"loudness": [1.17, 0.3, 1.85, 1]})

    def test_unmuted_breath_and_subcentisecond_clip_keep_their_score_coordinates(self):
        self.lead["groups"][0].update(blickOffset=3 * Q, blickAbsoluteEnd=4 * Q + Q // 125)
        self.group["notes"] = [dict(note("breath", 1), lyrics="br"), note("first")]
        row, = report(Project(self.save()), None, True)
        self.assertEqual((row["seconds"], row["notes"]), ([1.5, 2.004], 2))

    def test_partial_reference_uses_project_seconds_but_samples_local_controls(self):
        self.data["time"]["tempo"].append({"position": 4 * Q, "bpm": 60})
        self.lead["groups"][0].update(blickOffset=2 * Q, blickAbsoluteBegin=3 * Q, blickAbsoluteEnd=5 * Q)
        self.group["notes"] = [note("first", 0, 2), note("last", 2, 2)]
        self.group["parameters"] = {
            "tension": {"points": [Q, 0, 2 * Q - 1, 0, 2 * Q, 0.6, 3 * Q, 0.6, 4 * Q, 1]},
            "pitchDelta": {"points": [0, 200, Q, 0, 3 * Q, 0, 4 * Q, 100]},
        }
        self.group["pitchControls"] = [
            {"type": "point", "pos": Q - 1, "pitch": 58},
            {"type": "point", "pos": 3 * Q, "pitch": 62},
        ]
        saved = Project(self.save())
        row, = report(saved, None, True)
        self.assertEqual((row["seconds"], row["notes"]), ([1.5, 3], 2))
        # The two visible quarters last 0.5 s and 1 s. Both saved controls lie just outside.
        self.assertEqual(row["levels"], {"tension": [0.4, 0, 0.6, 0.67]})
        self.assertNotIn("pitch", row)
        self.assertEqual(row["storedControls"], 2)
        self.group["pitchControls"].append({"type": "point", "pos": Q, "pitch": 60.25})
        changed, = report(Project(self.save()), None, True)
        self.assertEqual(changed["pitch"], {"drawn": 0.5, "cents": [25, 25, 25], "under50": 1, "controls": 3})
        self.assertEqual(row, next(report(saved, None, True)))

    def test_five_samples_add_group_bases_to_curves_and_skip_pitch_parameters(self):
        self.lead["groups"][0]["voice"] = {"paramTension": 0.25, "vocalModeParams": {"Soft": {"timbre": 20}}}
        self.group["notes"] = [note("n", 1, 10)]
        self.group["parameters"] = {
            "tension": {"points": [3 * Q, -0.25, 7 * Q, 0.25]},
            "pitchDelta": {"points": [0, 100]}, "vibratoEnv": {"points": [0, 0.5]},
        }
        self.group["vocalModes"] = {"Soft": {"points": [Q, 0, 11 * Q, 10]}}
        # At quarters 2, 4, 6, 8 and 10, tension is 0, 0.125, 0.375, 0.5 and 0.5.
        self.assertEqual(self.group_levels(), {
            "tension": [0.3, 0, 0.5, 0.8], "vocalMode_Soft": [25, 21, 29, 1],
        })

    def test_track_and_group_omit_pitch_without_drawing(self):
        cases: list[dict[str, object]] = [{}, {"pitchControls": None}, {"pitchControls": []},
                                          {"parameters": {"pitchDelta": {"points": []}}}]
        for fields in cases:
            with self.subTest(fields=fields):
                self.data["library"] = [{**self.group, **fields}]
                saved = Project(self.save())
                for by_group in (False, True):
                    row, = report(saved, None, by_group)
                    self.assertNotIn("pitch", row)

    def test_held_endpoints_count_as_drawn_and_the_flat_middle_note_stays_in_the_total(self):
        self.group["notes"] = [note("before"), note("flat", 2, 2), note("after", 5)]
        self.group["parameters"] = {"pitchDelta": {"points": [Q, -20, 2 * Q, 0, 4 * Q, 0, 5 * Q, 80]}}
        self.assertEqual(depths(self.group), [20, 0, 80])
        row, = report(Project(self.save()), None, True)
        self.assertEqual(row["pitch"], {"drawn": 0.67, "cents": [20, 20, 80], "under50": 0.5, "controls": 0})
        self.assertEqual(row["levels"], {})

    def test_track_pools_notes_and_controls_only_from_audible_vocal_groups(self):
        self.group["notes"] = [note("a"), note("b", 1), note("c", 2)]
        self.group["pitchControls"] = [
            {"type": "point", "pos": 0, "pitch": 60.25},
            {"type": "point", "pos": Q // 2, "pitch": 60.125},
        ]
        other = {
            "uuid": "h", "name": "答", "notes": [note("d"), note("e", 1)],
            "parameters": {"pitchDelta": {"points": [0, -10]}},
            "pitchControls": [{"type": "curve", "pos": 0, "pitch": 60, "points": [0, 0.5, Q, 1]}],
        }
        self.data["library"] = [self.group, other]
        # A control on the original pitch counts toward the track total without marking the note as drawn.
        self.lead["mainGroup"]["notes"] = [note("plain", 5)]
        self.lead["mainGroup"]["pitchControls"] = [{"type": "point", "pos": 5 * Q, "pitch": 60}]
        self.lead["groups"].extend([
            {**reference("h", 3), "voice": {}},
            {**reference("g", 6), "voice": {}, "mute": True},
            {**reference("h", 9), "voice": {}, "isInstrumental": True},
        ])
        saved = Project(self.save())
        first, second, plain = report(saved, None, True)
        self.assertEqual((first["group"], second["group"], plain["group"]), ("歌", "答", "main"))
        self.assertEqual(first["pitch"], {"drawn": 0.33, "cents": [25, 25, 25], "under50": 1, "controls": 2})
        self.assertEqual(second["pitch"], {"drawn": 1, "cents": [60, 60, 110], "under50": 0, "controls": 1})
        self.assertNotIn("pitch", plain)
        row, = report(saved, None, False)
        self.assertEqual(row["notes"], 6)
        self.assertEqual(row["pitch"], {"drawn": 0.5, "cents": [25, 60, 110], "under50": 0.33, "controls": 4})

    def test_note_duration_weights_mean_both_percentiles_and_share(self):
        self.group["notes"] = [note("short"), note("long", 2, 10)]
        self.group["parameters"] = {"loudness": {"points": [0, -3, Q, 7, 2 * Q, 0]}}
        # The first beat samples -2, 0, 2, 4, 6 dB. Ten more beats at 0 give mean 2/11 and share 4/55.
        self.assertEqual(self.group_levels(), {"loudness": [0.18, 0, 0, 0.07]})

    def test_inheritance_switches_only_the_mode_table_and_uses_timbre(self):
        self.lead["mainRef"]["voice"] = {
            "paramTension": 0.9, "vocalModeParams": {"Soft": {"pitch": 10, "timbre": 20, "pronunciation": 30}},
        }
        voice = {"paramTension": 0.25, "paramBreathiness": -0.1, "paramGender": 0.2, "paramToneShift": 3,
                 "vocalModeParams": {"Powerful": {"pitch": 40, "timbre": 50, "pronunciation": 60}}}
        for inherited, mode in ((True, {"vocalMode_Soft": [20, 20, 20, 1]}),
                                (False, {"vocalMode_Powerful": [50, 50, 50, 1]})):
            with self.subTest(inherited=inherited):
                self.lead["groups"][0]["voice"] = {**voice, "vocalModeInherited": inherited}
                self.assertEqual(self.group_levels(), {
                    "tension": [0.25, 0.25, 0.25, 1], "breathiness": [-0.1, -0.1, -0.1, 1],
                    "gender": [0.2, 0.2, 0.2, 1], "toneShift": [3, 3, 3, 1], **mode,
                })

    def test_voicing_is_unlisted_at_one_and_counts_only_the_lowered_samples(self):
        for points in ([], [0, 1]):
            with self.subTest(points=points):
                self.group["parameters"] = {"voicing": {"points": points}}
                self.assertEqual(self.group_levels(), {})
        self.group["parameters"] = {"voicing": {"points": [Q // 2, 1, 7 * Q // 10, 0.5]}}
        self.assertEqual(self.group_levels(), {"voicing": [0.8, 0.5, 1, 0.4]})

    def test_track_uses_defaults_for_absent_curves_and_lists_main_voice_separately(self):
        self.lead["mainRef"]["voice"] = {"paramTension": 0.246, "paramGender": 0,
                                         "vocalModeParams": {"Powerful": {"timbre": 90}}}
        self.group["parameters"] = {"voicing": {"points": [0, 0.6]}}
        other: dict[str, object] = {"uuid": "h", "name": "答", "notes": [note("m", 0, 3)], "parameters": {}}
        self.data["library"] = [self.group, other]
        self.lead["groups"].append({**reference("h", 1), "voice": {"vocalModeParams": {"Soft": {"timbre": 40}}}})
        self.assertEqual(list(report(Project(self.save()), None, False)), [{
            "file": "工程.svp", "track": "主唱", "singer": "A", "notes": 2, "trackVoice": {"tension": 0.25},
            "levels": {"vocalMode_Soft": [30, 0, 40, 0.75], "voicing": [0.9, 0.6, 1, 0.25]},
        }])

    def test_missing_mute_is_audible_but_muted_references_and_audio_are_skipped(self):
        self.lead["groups"].append({**reference("g", 2), "voice": {}, "mute": True})
        # Give the audio reference a note so the empty-group filter alone cannot exclude it.
        self.data["tracks"] = [self.lead, track("伴奏", note("placeholder"), audio="伴奏.wav")]
        self.assertEqual(list(report(Project(self.save()), None, False)), [
            {"file": "工程.svp", "track": "主唱", "singer": "A", "notes": 1, "levels": {}},
        ])

    def test_implicit_tracks_follow_mute_and_solo_but_named_tracks_are_selectable(self):
        harmony = vocal_track("和声", note("h"))
        self.data["tracks"] = [self.lead, vocal_track("静音", note("m"), mute=True), harmony]
        self.assertEqual([r["track"] for r in report(Project(self.save()), None, False)], ["主唱", "和声"])
        harmony["mixer"]["solo"] = True
        solo = Project(self.save())
        self.assertEqual([r["track"] for r in report(solo, None, False)], ["和声"])
        self.assertEqual([r["track"] for r in report(solo, "静音", False)], ["静音"])

    def test_cli_pitch_fields_and_json_types_for_tracks_and_groups(self):
        self.group["parameters"] = {"pitchDelta": {"points": [0, 30]}}
        self.group["pitchControls"] = [{"type": "point", "pos": Q // 2, "pitch": 59.75}]
        path = self.save()
        for args in ((), ("--groups",)):
            with self.subTest(args=args):
                result = self.run_cli(path, *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["pitch"], {
                    "drawn": 1.0, "cents": [55, 55, 55], "under50": 0.0, "controls": 1,
                })
                # Python considers 1.0, 1 and True equal. Decode number types separately.
                self.assertEqual(json.loads(result.stdout, parse_int=lambda _: int, parse_float=lambda _: float)["pitch"],
                                 {"drawn": float, "cents": [int, int, int], "under50": float, "controls": int})

    def test_cli_groups_sort_by_project_time_across_a_tempo_change(self):
        self.data["tracks"] = [vocal_track("和声", note("h")), self.lead]
        self.data["time"] = {"tempo": [{"position": 0, "bpm": 120}, {"position": 4 * Q, "bpm": 60}]}
        self.group["notes"] = [note("n", 7)]
        early: dict[str, object] = {"uuid": "e", "name": "起", "notes": [note("a", 1), note("b", 2)], "parameters": {}}
        self.data["library"] = [self.group, early]
        self.lead["groups"] = [
            {**reference("g", 1), "voice": {}},
            {**reference("e", 2), "voice": {"paramLoudness": -2}},
            {**reference("e", 10), "voice": {}},
        ]
        result = self.run_cli(self.save(), "--track", "主唱", "--groups")
        self.assertEqual(result.returncode, 0, result.stderr)
        # Quarters 3..5 cross the tempo change at 2 s. Quarters 8..9 and 11..13 are at 60 BPM.
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
            {"file": "工程.svp", "track": "主唱", "group": "起", "singer": "A", "seconds": [1.5, 3], "notes": 2,
             "levels": {"loudness": [-2, -2, -2, 1]}},
            {"file": "工程.svp", "track": "主唱", "group": "歌", "singer": "A", "seconds": [6, 7], "notes": 1,
             "levels": {}},
            {"file": "工程.svp", "track": "主唱", "group": "起", "singer": "A", "seconds": [9, 11], "notes": 2,
             "levels": {}},
        ])

    def test_cli_emits_one_json_line_per_track_in_project_order(self):
        first = self.save("旧版.svp")
        self.data["tracks"] = [self.lead, vocal_track("和声", note("h"))]
        self.group["parameters"] = {"breathiness": {"points": [0, 0.234]}}
        result = self.run_cli(first, self.save("新版.svp"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
            {"file": "旧版.svp", "track": "主唱", "singer": "A", "notes": 1, "levels": {}},
            {"file": "新版.svp", "track": "主唱", "singer": "A", "notes": 1,
             "levels": {"breathiness": [0.23, 0.23, 0.23, 1]}},
            {"file": "新版.svp", "track": "和声", "singer": "A", "notes": 1, "levels": {}},
        ])

    def assert_cli_error(self, args: list[str | Path], *details: str):
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        for detail in details:
            self.assertIn(detail, result.stderr)

    def test_unknown_track_lists_available_names_in_report_and_cli(self):
        self.data["tracks"] = [self.lead, vocal_track("和声", note("h"))]
        path = self.save()
        with self.assertRaises(ValueError) as error:
            _ = list(report(Project(path), "缺席", False))
        for name in ("缺席", "主唱", "和声"):
            self.assertIn(name, str(error.exception))
        self.assert_cli_error([path, "--track", "缺席"], "缺席", "主唱", "和声")

    def test_cli_rejects_versions_below_180(self):
        self.data["version"] = 179
        self.assert_cli_error([self.save()], "工程.svp", "Synthesizer V Studio 1")

    def test_cli_reports_the_missing_file(self):
        self.assert_cli_error([self.root / "missing.svp"], "missing.svp")
