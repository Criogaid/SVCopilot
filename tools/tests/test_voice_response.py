"""用人工逐音测量值检查声库响应、留出句预测和叠加判分，不启动测量进程。"""

from __future__ import annotations

import json
import unittest
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.tests.audio_fixtures import RATE, VOCAL, VocalCase
from tools.voice_sweep import setting, stack

if TYPE_CHECKING or VOCAL:
    import numpy as np

    from tools.audio import voice_response as response


def measured(registers, *settings, noise=None):
    """每列为一个音，两个原样组在平均值两侧。用已完成的测量结果替代进程池。"""
    track = response.Track.__new__(response.Track)
    track.phrase = [{"register": r, "pitch": r} for r in registers]
    track.settings, track.work = [], []
    noise = noise or [0.0] * len(registers)
    bases = [({"control": None, "id": "base 1"}, noise), ({"control": None, "id": "base 2"}, [-n for n in noise])]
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

    def test_resonance_smoothing_tracks_high_pitch_and_preserves_ordinary_pitch(self):
        start, end = 0.05, 0.45

        def tone(midi: float, shift: float):
            hz = 440 * 2 ** ((midi - 69) / 12)
            partials = hz * np.arange(1, 13)[:, None]
            phase = np.random.default_rng(0).uniform(0, 2 * np.pi, partials.shape)
            # 谐波频率和相位保持不变，只平移三个共振峰的包络。
            x = partials / 2 ** (shift / 12)
            gains = sum(np.exp(-0.5 * ((x - center) / 200) ** 2) for center in (1000, 3000, 5000))
            time = np.arange(RATE // 2) / RATE
            samples = 0.2 * (gains * np.sin(2 * np.pi * partials * time + phase)).sum(axis=0)
            path = self.pitched_wav(f"共鸣 {midi} {shift}.wav", samples, hz)
            return response.Voice(path, 0, start, end)

        high, shift = 80.0, 2.0
        before = response.shape(tone(high, 0), start, end, high)
        after = response.shape(tone(high, shift), start, end, high)
        self.assertAlmostEqual(response.moved(before, after), shift, delta=0.2)

        ordinary = tone(69, 0)
        np.testing.assert_array_equal(response.shape(ordinary, start, end, 69), response.shape(ordinary, start, end, None))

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

    def test_stacked_sums_each_note_before_taking_the_register_median(self):
        places = [60, 60, 60, 72, 72, 72]
        loud, tense = setting("loudness", 3, "group"), setting("tension", 0.3, "group")
        sweep = measured(places, (loud, [1, 1, 6, -1, -2, -3]), (tense, [1, 6, 1, -2, -3, -4]))
        pair = stack([loud, tense])
        combined = measured(places, (pair, [2, 7, 7, -3, -5, -7]))
        result = response.stacked(combined, sweep)
        # 低音区逐音相加的中位数为 7，两个单项的中位数相加只有 2。
        self.assertEqual(result["rows"], [
            {"kind": "pair", "parts": pair["parts"], "register": 60, "metrics": {
                "levelDb": {"predicted": 7, "actual": 7, "tolerance": 2.1, "passed": True}}},
            {"kind": "pair", "parts": pair["parts"], "register": 72, "metrics": {
                "levelDb": {"predicted": -5, "actual": -5, "tolerance": 1.5, "passed": True}}},
        ])
        self.assertEqual(result["score"], {"pair": {"levelDb": [2, 2, 2]}, "all": {}, "same": {}})

    def test_stacked_scores_pairs_full_stacks_and_equivalent_settings_separately(self):
        loud, tense = setting("loudness", 3, "group"), setting("tension", 0.3, "group")
        breath, gender = setting("breathiness", 0.3, "group"), setting("gender", -0.3, "group")
        tone, mode = setting("toneShift", -150, "group"), setting("vocalMode", 50, "group", "Soft")
        curve, double = setting("loudness", 3, "curve"), setting("loudness", 6, "group")
        sweep = measured([60], (loud, [2]), (tense, [3]), (breath, [1]), (gender, [-1]), (tone, [-2]),
                         (mode, [-7]), (curve, [2]), (double, [9]))
        controls = [loud, tense, breath, gender, tone]
        pair, full, with_mode = stack([loud, tense]), stack(controls), stack([*controls, mode])
        assert isinstance(double["id"], str)
        same = stack([loud, curve], double["id"])
        combined = measured([60], (pair, [8]), (full, [3]), (with_mode, [-4]), (same, [9]))
        result = json.loads(json.dumps(response.stacked(combined, sweep)))
        self.assertEqual([(r["kind"], r["parts"]) for r in result["rows"]],
                         [("pair", pair["parts"]), ("all", full["parts"]), ("all", with_mode["parts"]), ("same", same["parts"])])
        self.assertEqual([r["metrics"]["levelDb"] for r in result["rows"]], [
            {"predicted": 5, "actual": 8, "tolerance": 1.5, "passed": False},
            {"predicted": 3, "actual": 3, "tolerance": 0.9, "passed": True},
            {"predicted": -4, "actual": -4, "tolerance": 1.2, "passed": True},
            {"predicted": 9, "actual": 9, "tolerance": 2.7, "passed": True},
        ])
        self.assertEqual(result["score"], {
            "pair": {"levelDb": [0, 1, 1]}, "all": {"levelDb": [2, 2, 2]}, "same": {"levelDb": [1, 1, 1]},
        })

    def test_stacked_ignores_incomplete_notes_and_skips_metrics_without_a_complete_note(self):
        places = [60, 60, 60, 60, 72, 72]
        loud, tense = setting("loudness", 3, "group"), setting("tension", 0.3, "group")
        sweep = measured(places, (loud, [1, None, 100, 3, None, 50]), (tense, [2, 100, None, 4, 50, None]))
        combined = measured(places, (stack([loud, tense]), [5, 5, 5, 5, 50, 50]))
        result = json.loads(json.dumps(response.stacked(combined, sweep)))
        low, high = result["rows"]
        self.assertEqual(low["metrics"], {"levelDb": {"predicted": 5, "actual": 5, "tolerance": 1.5, "passed": True}})
        self.assertEqual(high["metrics"], {})
        self.assertEqual(result["score"]["pair"], {"levelDb": [1, 1, 1]})

    def test_analyze_checks_only_planned_tracks_and_reports_mishearings_for_each(self):
        full, half = setting("loudness", 6, "group"), setting("loudness", 3, "group")
        assert isinstance(full["id"], str)
        same = stack([half, setting("loudness", 3, "curve")], full["id"])
        settings = {"sweep": full, "holdout": setting("loudness", 4.5, "group"), "combined": same}
        base = {"id": "base 1", "control": None}
        levels = {"sweep": 6, "holdout": 4.5, "combined": 6}

        def submit(function: object, audio: str, _items: object, notes: list[dict[str, int]] | None = None):
            name = Path(audio).stem
            future = Future[object]()
            if notes is None:
                self.assertIs(function, response.heard)
                future.set_result([[], [{"heard": name}]])
            else:
                self.assertIs(function, response.measure)
                level = levels[name] if notes[0]["onset"] else 0
                future.set_result([{**dict.fromkeys(response.METRICS), "levelDb": level, "shape": None}])
            return future

        _ = (self.root / "vocab.json").write_text("{}", encoding="utf-8")
        for names in (["sweep", "holdout"], ["sweep", "holdout", "combined"]):
            with self.subTest(tracks=names):
                tracks, groups = [], []
                for name in names:
                    rows = [base, settings[name]]
                    tracks.append({"name": name, "settings": rows, "phrase": [{"register": 60, "pitch": 60}]})
                    groups.extend({"track": name, "name": row["id"], "notes": [{"onset": i}]} for i, row in enumerate(rows))
                plan = {"schema": "sv2-voice-sweep/v1", "singer": {"name": "歌手"}, "language": "japanese",
                        "host": "2.3.1.0", "registers": [60], "tracks": tracks, "audio": {n: f"{n}.wav" for n in names}}
                _ = (self.root / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
                _ = (self.root / "take.groups.json").write_text(json.dumps({"groups": groups}), encoding="utf-8")
                with (patch.object(response, "ProcessPoolExecutor") as pool,
                      patch.object(response, "RECOGNIZER", self.root),
                      patch.object(response, "syllables", return_value=[SimpleNamespace(onset=i) for i in (0, 1)]),
                      patch.object(response, "moved", return_value=0.0)):
                    pool.return_value.__enter__.return_value.submit.side_effect = submit
                    result = json.loads(json.dumps(response.analyze(self.root)))
                self.assertEqual(result["misheard"], {n: {settings[n]["id"]: [{"heard": n}]} for n in names})
                self.assertEqual(result["responses"][0]["holdout"], {"levelDb": [1, 1, 1]})
                if "combined" in names:
                    self.assertEqual(result["combined"]["score"]["same"], {"levelDb": [1, 1, 1]})
                else:
                    self.assertNotIn("combined", result)

    def test_wrong_plan_schema_is_rejected_before_starting_workers(self):
        (self.root / "plan.json").write_text('{"schema":"sv2-voice-sweep/v2"}', encoding="utf-8")
        output = self.root / "response.json"
        with patch.object(response, "ProcessPoolExecutor") as pool:
            self.reject(response, self.root, "-o", output, hint="plan.json")
            pool.assert_not_called()
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
