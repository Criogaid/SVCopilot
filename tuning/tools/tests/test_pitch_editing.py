"""Offline checks for pitch editing using only synthetic captures."""

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tools import pitch

FIXTURES = Path(__file__).resolve().parent / "fixtures/pitch"


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class PitchEditingTests(unittest.TestCase):
    def cli(self, action, *names, options=()):
        paths = [FIXTURES / f"{name}.json" for name in names]
        command = [sys.executable, "-X", "utf8", "-m", "tools.pitch", action, *paths, *options]
        return json.loads(subprocess.check_output(command))

    def test_normal_vs_pitch_retake_with_shifted_frame_origin(self):
        target, neighbor = self.cli("compare", "normal", "retake")
        self.assertEqual(target["all"]["paired"], 5)
        self.assertEqual(target["central"]["frames"], 3)
        self.assertAlmostEqual(target["central"]["median_cents"], 10)
        self.assertEqual(neighbor["all"]["max_abs_cents"], 0)
        self.assertEqual(self.cli("compare", "normal", "normal")[0]["all"]["max_abs_cents"], 0)

    def test_different_frame_times_without_tempo_cannot_match(self):
        base = fixture("transition")
        del base["tempo"]
        del base["quarter"]
        candidate = copy.deepcopy(base)
        candidate["groups"][0]["seconds"][8] += 0.001
        with self.assertRaisesRegex(ValueError, "seconds"):
            pitch.compare(base, candidate)

    def test_seconds_align_by_project_frame_with_different_group_origins(self):
        base, candidate = fixture("normal"), fixture("retake")
        for doc in (base, candidate):
            group = doc["groups"][0]
            group["seconds"] = [(group["frame"] + i) / 100 for i in range(group["count"])]
        self.assertAlmostEqual(pitch.compare(base, candidate)[0]["central"]["median_cents"], 10)

    def test_one_sided_seconds_are_rejected_even_with_equal_tempo(self):
        base, candidate = fixture("transition"), fixture("transition")
        del candidate["groups"][0]["seconds"]
        for left, right in [(base, candidate), (candidate, base)]:
            with self.assertRaisesRegex(ValueError, "seconds"):
                pitch.compare(left, right)

    def test_identically_malformed_seconds_cannot_match(self):
        for invalid in (None, "0", [], [0] * 17, [0, 0.02, 0.01] + list(range(1, 15))):
            doc = fixture("transition")
            doc["groups"][0]["seconds"] = invalid
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "seconds"):
                pitch.compare(doc, doc)
        for invalid in (False, float("nan"), float("inf"), "0.32"):
            doc = fixture("transition")
            doc["groups"][0]["seconds"][-1] = invalid
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "seconds"):
                pitch.compare(doc, doc)

    def test_attack_defect_missed_by_median(self):
        base = fixture("normal")
        bad = copy.deepcopy(base)
        bad["groups"][0]["f0"][1] -= 0.75
        row = pitch.compare(base, bad)[0]
        self.assertEqual(row["all"]["max_abs_cents"], 75)
        self.assertEqual(row["all"]["median_cents"], 0)
        self.assertEqual(row["central"]["max_abs_cents"], 0)

    def test_missing_both_and_one_sided_are_not_zero_deltas(self):
        a, b = fixture("normal"), fixture("retake")
        a["groups"][0]["f0"][2:5] = [0, 0, 0]
        b["groups"][0]["f0"][1] = 0
        self.assertEqual(
            pitch.compare(a, b)[0]["central"],
            {"frames": 3, "paired": 0, "one_sided": 2, "median_cents": None, "max_abs_cents": None},
        )

    def test_refuse_truncated_duplicate_or_changed_reference(self):
        for change in ({"frame": 3}, {"count": 9}, {"offset": 30}, {"step": 9}, {"first": 21}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                b = fixture("retake")
                b["groups"][0].update(change)
                pitch.compare(fixture("normal"), b)
        b = fixture("normal")
        b["groups"] *= 2
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            pitch.compare(b, b)

    def test_compare_rejects_a_changed_meter_even_if_frames_match(self):
        base = fixture("normal")
        base["meter"] = [{"position": 0, "positionBlick": 0, "numerator": 4, "denominator": 4}]
        candidate = copy.deepcopy(base)
        candidate["meter"][0]["numerator"] = 3
        with self.assertRaisesRegex(ValueError, "meter"):
            pitch.compare(base, candidate)

    def test_compare_rejects_changes_to_the_same_midi_note(self):
        base = fixture("normal")
        base["groups"][0]["notes"][0].update(detune=10, lyrics="あ", type="sing")
        for field, value in (("detune", 11), ("lyrics", "い"), ("type", "rap")):
            with self.subTest(field=field):
                candidate = copy.deepcopy(base)
                candidate["groups"][0]["notes"][0][field] = value
                with self.assertRaisesRegex(ValueError, field):
                    pitch.compare(base, candidate)

    def test_transition_crosses_note_boundary_and_returns_after_overshoot(self):
        result = self.cli(
            "transition", "transition", options=["--track", "Lead", "--first", "0", "--last", "479808000"]
        )
        for field, expected in [
            ("t10_s", 0.088),
            ("t90_s", 0.152),
            ("rise_ms", 64),
            ("overshoot_cents", 30),
            ("settled_s", 0.22),
            ("return_after_90_ms", 68),
        ]:
            self.assertAlmostEqual(result[field], expected)

    def test_downward_transition_uses_direction_and_final_return(self):
        g = fixture("transition")["groups"][0]
        g["f0"] = [122 - v for v in g["f0"]]
        g["f0"][12] = 60.2
        result = pitch.transition({"seconds": g["seconds"], "f0": g["f0"]})
        self.assertAlmostEqual(result["overshoot_cents"], 30)
        self.assertAlmostEqual(result["settled_s"], 0.26)

    def test_transition_abstains_on_gap_bad_clock_unstable_or_same_plateau(self):
        for field, i, value in [("f0", 6, 0), ("seconds", 6, 0.1), ("f0", 15, 61.7), ("f0", 1, 60.3)]:
            g = fixture("transition")["groups"][0]
            g[field][i] = value
            with self.subTest(field=field, index=i), self.assertRaises(ValueError):
                pitch.transition(g)
        g = fixture("transition")["groups"][0]
        g["f0"] = [60] * g["count"]
        with self.assertRaisesRegex(ValueError, "50 cents"):
            pitch.transition(g)

    def test_vibrato_over_tempo_change(self):
        result = self.cli("vibrato", "vowel", options=["--track", "Lead", "--first", "0", "--last", "1072512000"])
        self.assertEqual(result["frames"], 76)
        self.assertEqual(result["hz"], 5)
        self.assertAlmostEqual(result["peak_to_peak_cents"], 40, places=4)
        self.assertAlmostEqual(result["drift_cents_s"], 10, places=4)
        self.assertGreater(result["gain"], 0.999)

    def test_group_seconds_or_complete_tempo_required(self):
        doc = fixture("vowel")
        del doc["tempo"]
        with self.assertRaisesRegex(ValueError, "tempo"):
            pitch.vibrato(doc, "Lead", 0, 1072512000)
        doc["groups"][0]["seconds"] = [(i + max(0, i - 50)) / 100 for i in range(76)]
        self.assertEqual(pitch.vibrato(doc, "Lead", 0, 1072512000)["hz"], 5)

    def test_tempo_change_between_frames(self):
        doc = {"quarter": 100, "tempo": [{"position": 0, "bpm": 60}, {"position": 15, "bpm": 120}]}
        self.assertEqual(pitch.project_seconds(doc, [10, 20]), [0.1, 0.175])

    def test_drift_alone_has_no_period(self):
        window = pitch.select_window(fixture("vowel"), "Lead", 0, 1072512000)
        window["f0"] = [60 - t / 2 for t in window["seconds"]]
        result = pitch.vibrato(window)
        self.assertIsNone(result["hz"])
        drift = result["drift_cents_s"]
        assert isinstance(drift, (int, float))
        self.assertAlmostEqual(drift, -50)

    def test_missing_clock_or_pitch_cannot_be_fitted(self):
        for field, value in [("seconds", None), ("seconds", 0), ("seconds", 1), ("f0", 0)]:
            window = pitch.select_window(fixture("vowel"), "Lead", 0, 1072512000)
            if value is None:
                del window[field]
            else:
                window[field][10] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                pitch.vibrato(window)


if __name__ == "__main__":
    unittest.main()
