"""用日语促音核对采集时钟和音素槽，走离线命令入口。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BoundaryTests(unittest.TestCase):
    def invoke(self, *, note_end: float = 0.5, index: int = 1, attr: dict | None = None,
               trial: tuple[str, str] | None = None, no_clock: bool = False, cropped: bool = False,
               timing_patch: dict | None = None):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        rows = [
            {
                "onset": 0,
                "duration": 705600000,
                "lyrics": "きっ",
                "phonemes": "ky i cl",
                "startSeconds": 0,
                "endSeconds": 0.5,
                "attr": {"phonemes": [{"strength": 0}, {"strength": 0}, {"leftOffset": 0.23}]},
            },
            {
                "onset": 705600000,
                "duration": 705600000,
                "lyrics": "と",
                "phonemes": "t o",
                "startSeconds": 0.5,
                "endSeconds": 1,
            },
        ]
        if attr is not None:
            rows[0]["attr"] = attr
        schedule = [
            {
                "onset": 0,
                "duration": 705600000,
                "start": 0,
                "end": 0.505,
                "scoreStart": 0,
                "scoreEnd": note_end,
                "phonemes": [
                    {"symbol": "ky", "start": -0.095, "end": 0},
                    {"symbol": "i", "start": 0, "end": 0.245},
                    {"symbol": "cl", "start": 0.245, "end": 0.45},
                ],
            },
            {
                "onset": 705600000,
                "duration": 705600000,
                "start": 0.51,
                "end": 1,
                "scoreStart": 0.5,
                "scoreEnd": 1,
                "phonemes": [{"symbol": "t", "start": 0.45, "end": 0.5}, {"symbol": "o", "start": 0.5, "end": 1}],
            },
        ]
        data = {"groups": [{"track": "主旋律", "name": "サビ", "id": "uuid", "offset": 0, "notes": rows}]}
        if no_clock:
            for row, timed in zip(rows, schedule, strict=True):
                del row["startSeconds"], row["endSeconds"], timed["scoreStart"], timed["scoreEnd"]
        if timing_patch:
            schedule[0].update(timing_patch)
        if cropped:
            data.update(quarter=705600000, tempo=[{"position": 0, "bpm": 120}])
            data["groups"][0]["last"] = 1000000000
        (root / "g.json").write_text(json.dumps(data), encoding="utf-8")
        (root / "p.json").write_text(json.dumps({"サビ": schedule}), encoding="utf-8")
        return subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "tools.boundary",
                root / "g.json",
                root / "p.json",
                "--track",
                "主旋律",
                "--group",
                "サビ",
                "--note",
                str(index),
                *(["--try-left-offset", *trial] if trial else []),
            ],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )

    def test_consonant_closure_and_next_note_keep_distinct_boundaries(self):
        result = self.invoke(note_end=0.5000004)
        self.assertEqual(result.returncode, 0, result.stderr)
        a, b = json.loads(result.stdout)["notes"]
        self.assertEqual(a["noteEnd"], 0.505)
        self.assertEqual(a["scoreEnd"], 0.5)
        self.assertEqual(a["phones"][0]["relativeStartMs"], -95)
        self.assertEqual(a["phones"][2]["durationMs"], 205)
        self.assertEqual(a["phones"][2]["edited"], {"leftOffset": 0.23})
        self.assertEqual(b["phones"][0]["relativeStartMs"], -60)
        self.assertEqual(b["phones"][0]["relativeScoreMs"], -50)

    def test_trial_can_move_earlier_even_for_a_positive_value(self):
        before = json.loads(self.invoke().stdout)
        result = self.invoke(trial=("3", "0.06"))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        trial = report.pop("leftOffsetHypotheses")
        self.assertEqual(report, before)  # Includes the saved +0.23; the trial replaces, never adds to it.
        self.assertEqual((trial["slot"], trial["symbol"], trial["seconds"]), (3, "cl", 0.06))
        self.assertEqual(trial["fromModelNote"], {
            "at": 0.06, "shiftMs": -185, "afterPreviousStartMs": 60, "untilPhoneEndMs": 390, "untilNextStartMs": 390,
        })
        self.assertEqual(trial["fromPhone"]["shiftMs"], 60)
        self.assertEqual(trial["fromPhone"]["at"], 0.305)

    def test_trial_shows_intrusion_and_separates_clocks(self):
        trial = json.loads(self.invoke(trial=("3", "0.21")).stdout)["leftOffsetHypotheses"]
        self.assertEqual(trial["fromPhone"]["untilNextStartMs"], -5)
        self.assertEqual(trial["fromModelNote"]["untilNextStartMs"], 240)
        trial = json.loads(self.invoke(index=2, trial=("1", "-0.06")).stdout)["leftOffsetHypotheses"]
        self.assertEqual(trial["fromModelNote"]["shiftMs"], 0)
        self.assertEqual(trial["fromModelNote"]["afterPreviousStartMs"], 205)
        self.assertEqual(trial["fromScore"]["shiftMs"], -10)
        self.assertEqual(trial["fromPhone"]["shiftMs"], -60)

    def test_trial_keeps_unknown_edges_unknown_and_negative_times_visible(self):
        result = self.invoke(no_clock=True, trial=("1", "-0.1"))
        self.assertEqual(result.returncode, 0, result.stderr)
        trial = json.loads(result.stdout)["leftOffsetHypotheses"]
        self.assertIsNone(trial["fromScore"])
        self.assertIsNone(trial["fromModelNote"]["afterPreviousStartMs"])
        self.assertEqual(trial["fromModelNote"]["at"], -0.1)
        trial = json.loads(self.invoke(index=2, trial=("2", "0")).stdout)["leftOffsetHypotheses"]
        self.assertIsNone(trial["fromPhone"]["untilNextStartMs"])

    def test_trial_rejects_disjoint_or_reversed_times_only_in_preview(self):
        for patch in ({"start": 2.0, "end": 2.5}, {"start": 0.4, "end": 0.2},
                      {"phonemes": [{"symbol": "ky", "start": -0.095, "end": 0},
                                    {"symbol": "i", "start": 0.1, "end": 0.25},
                                    {"symbol": "cl", "start": 0.05, "end": 0.45}]}):
            with self.subTest(patch=patch):
                self.assertEqual(self.invoke(timing_patch=patch).returncode, 0)
                result = self.invoke(trial=("3", "0.1"), timing_patch=patch)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)

    def test_same_value_still_shows_shift_from_model_not_from_saved_edit(self):
        trial = json.loads(self.invoke(trial=("3", "0.23")).stdout)["leftOffsetHypotheses"]
        self.assertEqual(trial["fromModelNote"]["shiftMs"], -15)
        self.assertEqual(trial["fromPhone"]["shiftMs"], 230)

    def test_trial_rejects_bad_slot_nonfinite_seconds_or_cropped_context(self):
        for args in (("0", "0"), ("4", "0.02"), ("2.5", "0"), ("1", "nan"), ("2", "inf")):
            with self.subTest(args=args):
                result = self.invoke(trial=args)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
        result = self.invoke(cropped=True, trial=("2", "0.03"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("裁切", result.stderr)
        self.assertFalse(result.stdout)

    def test_empty_lua_table_is_not_an_edit_and_keeps_later_slots_in_place(self):
        result = self.invoke(attr={"phonemes": [[], {"strength": 0.25}]})
        self.assertEqual(result.returncode, 0, result.stderr)
        phones = json.loads(result.stdout)["notes"][0]["phones"]
        self.assertEqual([p["edited"] for p in phones], [None, {"strength": 0.25}, None])

    def test_legacy_arrays_cannot_be_interpreted_as_sv2_slot_edits(self):
        for field in ("dur", "strength", "alt"):
            with self.subTest(field=field):
                result = self.invoke(attr={field: [1, 1, 1]})
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("旧版音素数组", result.stderr)

    def test_invalid_slots_are_rejected_before_reporting(self):
        for slots, reason in [
            ([[1]], "槽应为对象"),
            ([{"strength": float("nan")}], "有限数"),
            ([{"leftOffset": float("inf")}], "有限数"),
            ([{}, {}, {}, {"strength": 0.2}], "逐槽属性"),
        ]:
            with self.subTest(slots=slots):
                result = self.invoke(attr={"phonemes": slots})
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(reason, result.stderr)
                self.assertFalse(result.stdout)

    def test_another_tempo_with_same_blicks_and_phonemes_is_rejected(self):
        result = self.invoke(note_end=0.6)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("工程秒", result.stderr)

    def test_no_selection_for_an_absent_note(self):
        result = self.invoke(index=3)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertFalse(result.stdout)
