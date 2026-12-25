"""用日语促音核对采集时钟和音素槽，走离线命令入口。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BoundaryTests(unittest.TestCase):
    def invoke(self, *, note_end: float = 0.5, index: int = 1, attr: dict | None = None):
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
