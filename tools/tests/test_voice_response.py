"""用人工逐音测量值检查声库响应、留出句预测和判分，不启动测量进程。"""

from __future__ import annotations

import json
import unittest
from concurrent.futures import Future
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase
from tools.voice_sweep import setting

if TYPE_CHECKING or VOCAL:
    import numpy as np

    from tools.audio import voice_response as response


def measured(registers, *settings, noise=None):
    """每列为一个音，两个原样组在平均值两侧。用已完成的测量结果替代进程池。"""
    track = response.Track.__new__(response.Track)
    track.phrase = [{"register": r, "pitch": r} for r in registers]
    track.settings, track.work = [], []
    noise = noise or [0.0] * len(registers)
    bases = [({"control": None}, noise), ({"control": None}, [-n for n in noise])]
    for row, levels in [*bases, *settings]:
        track.settings.append(row)
        result = Future()
        result.set_result([{"levelDb": level, "shape": None} for level in levels])
        track.work.append(result)
    with patch.object(response, "moved", return_value=0.0):
        track.finish()
    return track


class VoiceResponseTests(VocalCase):
    def test_resonance_shift_is_signed_in_semitones(self):
        x = response.OCTAVES * 12
        envelope = np.exp(-((x - 124) / 2) ** 2) + 0.6 * np.exp(-((x - 137) / 3) ** 2)
        for semitones in (-4, 3):
            moved = np.interp(x - semitones, x, envelope)
            self.assertAlmostEqual(response.moved(envelope, moved), semitones, delta=response.SEMITONES)

    def test_tone_energy_is_confined_to_the_band_containing_it(self):
        tone = np.sin(2 * np.pi * 1500 * np.arange(RATE) / RATE)
        path = self.pitched_wav("频段.wav", tone, 1500)
        voice = response.Voice(path, 5, 5.1, 5.8)
        self.assertAlmostEqual(response.share(voice, 5.1, 5.8, 1000, 2000), 0, delta=0.01)
        self.assertLess(response.share(voice, 5.1, 5.8, 2000, 5000), -80)

    def test_only_errors_absent_from_all_baselines_are_new(self):
        a = {"register": 57, "at": 1, "expected": "a", "heard": "i"}
        b = {**a, "at": 3}
        new = {**a, "register": 66}
        settings = [{"id": "原样1", "control": None}, {"id": "强", "control": "tension"},
                    {"id": "原样2", "control": None}, {"id": "弱", "control": "tension"}]
        found = [[a], [a.copy(), b.copy(), new], [b], [b]]
        self.assertEqual(response.worsened(settings, found), {"强": [new]})

    def test_interpolation_sorts_samples_and_never_extrapolates(self):
        points: list[tuple[float, float]] = [(4, 1), (-2, -1), (0, 3)]
        for value, expected in [(-3, None), (-2, -1), (-1, 1), (0, 3), (1, 2.5), (4, 1), (5, None)]:
            self.assertEqual(response.interpolate(points, value), expected)
        self.assertIsNone(response.interpolate([], 1))
        self.assertIsNone(response.interpolate([(1, 5)], 1))

    def test_distinct_requires_all_but_one_direction_and_exceeds_the_loudest_baseline(self):
        control = setting("loudness", 3, "group")
        for values, middle, distinct in [
            ([-1, 1, 3, 2, 4], 2, True), ([-4, -3, 1, -1, -2], -2, True),
            ([-1, -2, 3, 2, 4], 2, False), ([0.5, 0.5, 2, 0.5, 4], 0.5, False),
        ]:
            with self.subTest(values=values):
                track = measured([60] * 5, (control, values), noise=[0, 0.5, 0, 0, 0])
                point = track.point(2, 60)
                self.assertEqual(point["levelDb"], {"range": [middle, min(values), max(values)], "distinct": distinct})
                self.assertNotIn("pitchCents", point)
        quiet = measured([60] * 5, (control, [0.15] * 5))
        self.assertEqual(quiet.point(2, 60)["levelDb"], {"range": [0.15] * 3, "distinct": False})

    def test_responses_group_levels_but_keep_scope_mode_and_axis_separate(self):
        controls = [setting("tension", 0.3, "group"), setting("tension", 0.6, "group"),
                    setting("tension", 0.6, "curve"), setting("vocalMode", 100, "group", "Soft"),
                    setting("vocalMode", 100, "group", "Soft", "pitch"),
                    setting("vocalMode", 100, "group", "Air", "pitch")]
        track = measured([60, 72], *((s, [i, -i]) for i, s in enumerate(controls, 1)))
        rows = response.responses(track)
        self.assertEqual(len(rows), 5)
        self.assertEqual({response.key(r) for r in rows}, {response.key(s) for s in controls})
        points = next(r["points"] for r in rows if r["control"] == "tension" and r["scope"] == "group")
        assert isinstance(points, list)
        self.assertEqual([p["value"] for p in points], [0.3, 0.6])
        self.assertEqual(points[0]["60"]["levelDb"]["range"], [1, 1, 1])
        self.assertEqual(points[1]["72"]["levelDb"]["range"], [-2, -2, -2])

    def test_predict_interpolates_levels_then_pitch_and_uses_the_control_neutral(self):
        group = setting("loudness", 3, "group")
        curve = setting("voicing", 0.6, "curve")
        sweep = measured([60, 72], (group, [1, 3]), (setting("loudness", 6, "group"), [3, 9]), (curve, [-6, -2]))
        table = {response.key(row): row for row in response.responses(sweep)}
        for control, value, pitch, expected in [
            (group, 0, 66, 0), (curve, 1, 66, 0), (group, 4.5, 66, 4), (curve, 0.8, 66, -2),
            (group, 6, 72, 9), (group, 7, 66, None), (curve, 0.5, 66, None),
            (group, 3, 59, None), (curve, 0.8, 73, None),
        ]:
            with self.subTest(control=control["control"], value=value, pitch=pitch):
                result = response.predict(table, {**control, "value": value}, pitch, "levelDb")
                if expected is None:
                    self.assertIsNone(result)
                else:
                    assert result is not None
                    self.assertAlmostEqual(result, expected)
        self.assertIsNone(response.predict(table, group, 66, "pitchCents"))
        self.assertIsNone(response.predict(table, setting("loudness", 3, "curve"), 66, "levelDb"))

    def test_single_register_prediction_accepts_any_pitch_but_stays_within_measured_levels(self):
        control = setting("voicing", 0.5, "curve")
        sweep = measured([60], (control, [-4]))
        table = {response.key(row): row for row in response.responses(sweep)}
        for pitch in (48, 60, 72.5):
            for value, expected in [(0.5, -4), (0.75, -2), (1, 0), (0.25, None)]:
                with self.subTest(pitch=pitch, value=value):
                    self.assertEqual(response.predict(table, {**control, "value": value}, pitch, "levelDb"), expected)

    def test_multi_register_prediction_requires_the_metric_in_more_than_one_register(self):
        control = setting("loudness", 3, "group")
        sweep = measured([60, 72], (control, [2, None]))
        table = {response.key(row): row for row in response.responses(sweep)}
        for pitch in (60, 66, 72):
            with self.subTest(pitch=pitch):
                self.assertIsNone(response.predict(table, control, pitch, "levelDb"))

    def test_check_uses_resolution_noise_or_prediction_and_score_is_json_safe(self):
        control = setting("loudness", 3, "group")
        places = [60, 66, 72]
        sweep = measured(places, (control, [0.75, -2, -10]))
        holdout = measured(places, (control, [0.5, -4, 8]), noise=[0.05, 0.75, 0.5])
        checks = response.check(holdout, {response.key(r): r for r in response.responses(sweep)})
        self.assertEqual([r["register"] for r in checks], places)
        self.assertEqual([r["metrics"] for r in checks], [
            {"levelDb": {"predicted": 0.75, "actual": 0.5, "tolerance": 0.4, "passed": True}},
            {"levelDb": {"predicted": -2, "actual": -4, "tolerance": 1.5, "passed": False}},
            {"levelDb": {"predicted": -10, "actual": 8, "tolerance": 3, "passed": False}},
        ])
        # 保留 numpy 产生的标量到计分之后，才能检出 bool_ 或 int64 泄漏。
        summary = response.score(checks)
        self.assertEqual(json.loads(json.dumps([checks, summary])), [checks, {"levelDb": [1, 2, 3]}])

    def test_score_counts_direction_separately_per_metric_with_numpy_values(self):
        positive = {"predicted": np.float64(5), "actual": np.float64(12), "passed": False}
        negative = {"predicted": np.float64(-1), "actual": np.float64(1), "passed": True}
        counts = response.score([{"metrics": {"levelDb": positive, "pitchCents": negative}},
                                 {"metrics": {"levelDb": negative}}, {"metrics": {}}])
        self.assertEqual(json.loads(json.dumps(counts)), {"levelDb": [1, 1, 2], "pitchCents": [1, 0, 1]})

    def test_check_uses_mean_sung_pitch_and_keeps_only_audible_predictions_or_measurements(self):
        control = setting("loudness", 3, "group")
        sweep = measured([60, 72], (control, [0, 12]))
        holdout = measured([60, 60, 62, 62], (control, [0, 0, 0, 0]))
        holdout.phrase[-1]["pitch"] = 64
        table = {response.key(r): r for r in response.responses(sweep)}
        quiet, audible = response.check(holdout, table)
        self.assertEqual(quiet["metrics"], {})
        self.assertEqual(audible["metrics"], {
            "levelDb": {"predicted": 3, "actual": 0, "tolerance": 0.9, "passed": False}})

    def test_wrong_plan_schema_is_rejected_before_starting_workers(self):
        (self.root / "plan.json").write_text('{"schema":"sv2-voice-sweep/v2"}', encoding="utf-8")
        output = self.root / "response.json"
        with patch.object(response, "ProcessPoolExecutor") as pool:
            self.reject(response, self.root, "-o", output, hint="plan.json")
            pool.assert_not_called()
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
