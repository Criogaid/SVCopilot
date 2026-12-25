"""用手写的双音区报告检查声音变化估算，不读音频。"""

from __future__ import annotations

import json
import sys
import unittest
from copy import deepcopy
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar
from unittest.mock import patch

from tools.tests.audio_fixtures import VOCAL, VocalCase, cli

if TYPE_CHECKING or VOCAL:
    from tools.audio import voice_estimate


REPORT = {
    "schema": "sv2-voice-response/v1", "singer": {"name": "歌手", "version": "2", "backendType": "AI"},
    "language": "japanese", "host": "2.3.1.0", "registers": [60, 72], "resolution": {"levelDb": 0.2, "alphaDb": 0.5},
    "responses": [
        {"control": "loudness", "mode": None, "axis": None, "scope": "group", "points": [
            {"value": 3, "60": {"levelDb": [3, 2, 4]}, "72": {"levelDb": [6, 5, 7], "alphaDb": [2, 1, 3]}},
            {"value": 6, "60": {"levelDb": [9, 8, 10], "alphaDb": [2, 1, 3]}, "72": {"levelDb": [12, 11, 13]}},
        ], "holdout": {"levelDb": [2, 3, 4], "alphaDb": [1, 2, 3]}},
        {"control": "loudness", "mode": None, "axis": None, "scope": "curve", "points": [
            {"value": 6, "60": {"levelDb": [6, 5, 7]}, "72": {"levelDb": [6, 5, 7]}},
        ]},
        {"control": "mouthOpening", "mode": None, "axis": None, "scope": "curve", "points": [
            {"value": 0.6, "60": {"levelDb": [0.6, 0.5, 0.7]}, "72": {"levelDb": [1.2, 1, 1.4]}},
        ]},
        {"control": "voicing", "mode": None, "axis": None, "scope": "curve", "points": [
            {"value": 0.8, "60": {"levelDb": [-2, -3, -1]}, "72": {"levelDb": [-4, -5, -3]}},
        ], "holdout": {"levelDb": [1, 3, 5]}},
        {"control": "vocalMode", "mode": "Soft", "axis": None, "scope": "group", "points": [
            {"value": 50, "60": {"levelDb": [1, 0, 2]}, "72": {"levelDb": [3, 2, 4]}},
        ], "holdout": {"alphaDb": [1, 2, 2]}},
        {"control": "vocalMode", "mode": "Soft", "axis": "timbre", "scope": "group", "points": [
            {"value": 100, "60": {"alphaDb": [-2, -3, -1]}, "72": {"alphaDb": [-6, -7, -5]}},
        ]},
    ],
}


class VoiceEstimateTests(VocalCase):
    path: ClassVar[Path]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.path = cls.root / "声库响应.json"
        _ = cls.path.write_text(json.dumps(REPORT, ensure_ascii=False), encoding="utf-8")

    @cached_property
    def report(self):
        return deepcopy(REPORT)

    def test_load_table_fills_missing_metrics_without_changing_the_report(self):
        table = voice_estimate.load_table(self.report)
        self.assertEqual(self.report, REPORT)
        self.assertIn(("loudness", None, None, "curve"), table)
        points = table["loudness", None, None, "group"]["points"]
        self.assertEqual(points[0]["60"], {"levelDb": {"range": [3, 2, 4]}, "alphaDb": {"range": [0.0]}})
        self.assertEqual(points[1]["72"]["alphaDb"], {"range": [0.0]})

    def test_find_prefers_groups_and_distinguishes_curves_modes_and_axes(self):
        table = voice_estimate.load_table(self.report)
        for text, control, mode, axis, scope, value in [
            ("loudness=2", "loudness", None, None, "group", 2),
            ("mouthOpening=0.4", "mouthOpening", None, None, "curve", 0.4),
            ("voicing=0.9", "voicing", None, None, "curve", 0.9),
            ("Soft=30", "vocalMode", "Soft", None, "group", 30),
            ("Soft.timbre=30", "vocalMode", "Soft", "timbre", "group", 30),
        ]:
            with self.subTest(text=text):
                setting, row = voice_estimate.find(table, text)
                self.assertEqual(setting, {"control": control, "mode": mode, "axis": axis,
                                           "scope": scope, "value": value})
                self.assertEqual(row, table[control, mode, axis, scope])

    def test_estimate_interpolates_levels_and_pitch_with_omitted_metrics_at_zero(self):
        result = voice_estimate.estimate(self.report, ["loudness=4"], [72, 63, 60])
        # 档位 4 处，两个音区的 alphaDb 分别为 2/3 和 4/3，MIDI 63 处为 5/6。
        expected = [(72, {"levelDb": 8, "alphaDb": 1.33}), (63, {"levelDb": 5.75, "alphaDb": 0.83}),
                    (60, {"levelDb": 5, "alphaDb": 0.67})]
        self.assertEqual(result["estimates"], [{"midi": p, "change": values, "parts": {"loudness=4": values}}
                                               for p, values in expected])

    def test_cli_sums_from_neutral_and_combines_holdout_counts_once_across_pitches(self):
        settings = ["loudness=2", "voicing=.9", "Soft=30.0", "Soft.timbre=30"]
        result = cli(voice_estimate, self.path, *settings, "--midi", 60, 66)
        self.assertEqual(result, {
            "singer": REPORT["singer"], "language": "japanese", "host": "2.3.1.0",
            "estimates": [
                {"midi": 60, "change": {"levelDb": 1.6, "alphaDb": -0.6}, "parts": {
                    "loudness=2": {"levelDb": 2}, "voicing=.9": {"levelDb": -1},
                    "Soft=30.0": {"levelDb": 0.6}, "Soft.timbre=30": {"alphaDb": -0.6}}},
                {"midi": 66, "change": {"levelDb": 2.7, "alphaDb": -0.53}, "parts": {
                    "loudness=2": {"levelDb": 3, "alphaDb": 0.67}, "voicing=.9": {"levelDb": -1.5},
                    "Soft=30.0": {"levelDb": 1.2}, "Soft.timbre=30": {"alphaDb": -1.2}}},
            ],
            "holdout": {"levelDb": [3, 9], "alphaDb": [2, 5]},
        })

    def test_small_parts_add_up_before_rounding_and_visible_parts_can_cancel(self):
        for parts, change in [
            ({"loudness=0.196": {}, "mouthOpening=0.116": {}}, {"levelDb": 0.31}),
            ({"loudness=1": {"levelDb": 1}, "voicing=0.9": {"levelDb": -1}}, {}),
            ({"loudness=0.196": {}, "Soft.timbre=24.8": {}}, {}),
            ({"loudness=0.2": {"levelDb": 0.2}, "Soft.timbre=25": {"alphaDb": -0.5}},
             {"levelDb": 0.2, "alphaDb": -0.5}),
        ]:
            with self.subTest(parts=parts):
                result = voice_estimate.estimate(self.report, list(parts), [60])
                self.assertEqual(result["estimates"], [{"midi": 60, "change": change, "parts": parts}])

    def test_invalid_settings_and_pitches_raise_value_error_and_exit_with_code_two(self):
        cases: list[tuple[list[str], list[float]]] = [
            (["loudness"], [60]), (["loudness=bad"], [60]), (["loudness=nan"], [60]),
            (["Soft=inf"], [60]), (["voicing=-inf"], [60]), (["Unknown=1"], [60]),
            (["Soft.volume=30"], [60]), (["Soft.=30"], [60]),
            (["loudness=6.1"], [60]), (["voicing=0.79"], [60]), (["voicing=1.01"], [60]), (["Soft=51"], [60]),
            (["loudness=2"], [59.9]), (["loudness=2"], [60, 72.1]),
            (["loudness=2"], [float("nan")]), (["loudness=2"], [float("inf")]),
            (["loudness=2", "loudness=2"], [60]), (["Soft.timbre=10", "Soft.timbre=20"], [60]),
        ]
        for settings, pitches in cases:
            with self.subTest(settings=settings, pitches=pitches):
                with self.assertRaises(ValueError) as error:
                    _ = voice_estimate.estimate(self.report, settings, pitches)
                self.reject(voice_estimate, self.path, *settings, "--midi", *pitches, hint=f"输入无效：{error.exception}")

    def test_cli_rejects_the_wrong_report_schema(self):
        path = self.root / "版本错误.json"
        _ = path.write_text(json.dumps({**REPORT, "schema": "sv2-voice-response/v2"}), encoding="utf-8")
        self.reject(voice_estimate, path, "Soft=30", "--midi", 66, hint="输入无效：")

    def test_cli_writes_a_new_file_and_never_overwrites_it(self):
        output = self.root / "估算.json"
        argv = [voice_estimate.__name__, str(self.path), "loudness=0", "voicing=1", "--midi", "60", "-o", str(output)]
        with patch.object(sys, "argv", argv):
            voice_estimate.main()
        before = output.read_bytes()
        self.assertEqual(json.loads(before)["estimates"], [
            {"midi": 60, "change": {}, "parts": {"loudness=0": {}, "voicing=1": {}}},
        ])
        self.reject(voice_estimate, self.path, "Soft=30", "--midi", 66, "-o", output, hint="输入无效：")
        self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
