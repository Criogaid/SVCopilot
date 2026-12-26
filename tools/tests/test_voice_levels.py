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
from tools.voice_levels import levels, report, value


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
            {"file": "工程.svp", "track": "主唱", "group": "起", "seconds": [1.5, 3], "notes": 2,
             "levels": {"loudness": [-2, -2, -2, 1]}},
            {"file": "工程.svp", "track": "主唱", "group": "歌", "seconds": [6, 7], "notes": 1, "levels": {}},
            {"file": "工程.svp", "track": "主唱", "group": "起", "seconds": [9, 11], "notes": 2, "levels": {}},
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
