"""用日语促音核对采集时钟和音素槽，走离线命令入口。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".agents/skills/sv-phoneme-edit/scripts/boundary.py"


class BoundaryTests(unittest.TestCase):
    def invoke(self, *, note_end: float = 0.5, index: int = 1):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        rows = [
            {
                "onset": 0,
                "duration": 705600000,
                "lyrics": "きっ",
                "phonemes": "ky i cl",
                "startSeconds": 0,
                "endSeconds": 0.5,
                "attr": {"dur": [1.0, 1.0, 1.3], "strength": [1.0, 1.2]},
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
                "start": 0.5,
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
                str(SCRIPT),
                "g.json",
                "p.json",
                "--track",
                "主旋律",
                "--group",
                "サビ",
                "--note",
                str(index),
            ],
            cwd=root,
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
        self.assertEqual(a["phones"][1]["edited"], {"dur": 1.0, "strength": 1.2})
        self.assertEqual(a["phones"][2]["edited"], {"dur": 1.3})
        self.assertEqual(b["phones"][0]["relativeStartMs"], -50)

    def test_another_tempo_with_same_blicks_and_phonemes_is_rejected(self):
        result = self.invoke(note_end=0.6)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("工程秒", result.stderr)

    def test_no_selection_for_an_absent_note(self):
        result = self.invoke(index=3)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertFalse(result.stdout)
