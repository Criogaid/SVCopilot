"""Offline arrangement CLI checks."""

import json
import subprocess
import sys
import tempfile
import unittest
from functools import cached_property
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / ".agents/skills/sv2-vocal-arrangement"


class ArrangementTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @property
    def plan(self) -> Path:
        return self.root / "plan.json"

    @cached_property
    def doc(self):
        return json.loads((SKILL / "references/example.json").read_text(encoding="utf-8"))

    @property
    def parts(self):
        return self.doc["tracks"][1]["parts"]

    @property
    def third(self):
        return self.parts[1]

    def generate(self, error=None):
        score = self.root / "score.json"
        score.write_text(json.dumps(self.doc), encoding="utf-8")
        existed = self.plan.exists()
        result = subprocess.run(
            [sys.executable, "-X", "utf8", SKILL / "scripts/arrange.py", score, self.plan],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        if error:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(error, result.stderr)
            if not existed:
                self.assertFalse(self.plan.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stderr

    def test_cast_order_octaves_thirds_double_and_reply(self):
        self.doc["tracks"].append(
            {
                "name": "Double",
                "singer": "MEDIUM5·Stardust",
                "language": "japanese",
                "parts": [{"name": "Support", "phrase": "b", "role": "double"}],
            }
        )
        self.assertEqual(self.generate(), "")
        a, b, c = json.loads(self.plan.read_text(encoding="utf-8"))["tracks"]
        self.assertEqual(set(a), {"name", "singer", "language", "groups"})
        self.assertEqual(a["groups"][1]["notes"][0]["onset"], 4.5)
        self.assertEqual([n["pitch"] for n in b["groups"][0]["notes"]], [60, 62])
        self.assertEqual(b["groups"][1]["notes"][0]["pitch"], 55)
        self.assertEqual(c["groups"][0]["notes"], self.doc["phrases"]["b"])

    def test_sustained_upper_third_reports_only_dissonant_window(self):
        self.third["role"] = "upper"
        self.third["chords"][0]["duration"] = 0.5
        self.third["chords"][1].update(onset=1.5, duration=1.5, pcs=[5, 9, 0])
        warning = self.generate()
        self.assertIn("[1.5, 2) MIDI 67", warning)
        self.assertEqual(len(warning.splitlines()), 1)

    def test_chord_gap_and_chromatic_source(self):
        self.third["chords"][0]["duration"] = 0.5
        self.generate("缺少和弦")
        self.doc["phrases"]["a"][0]["pitch"] = 63
        self.generate("不在调内")

    def test_duplicate_and_missing_assignment(self):
        self.parts.append(dict(self.parts[0], name="again"))
        self.generate("重复分唱")
        self.parts.pop()
        self.parts[0]["role"] = "double"
        self.generate("未分唱")

    def test_collision_across_groups(self):
        self.doc["tracks"][0]["parts"][1]["at"] = 2.5
        self.generate("重叠")

    def test_pitch_limits_and_invalid_times(self):
        note = self.doc["phrases"]["b"][0]
        for pitch in (True, 127.0, 128, 11):
            note["pitch"] = pitch
            self.generate("pitch")
        note["pitch"] = 12
        for duration in (0, -1, float("inf")):
            note["duration"] = duration
            self.generate("拍")
        note["duration"] = 1
        self.generate()
        self.assertEqual(
            json.loads(self.plan.read_text(encoding="utf-8"))["tracks"][1]["groups"][1]["notes"][0]["pitch"], 0
        )

    def test_fractional_beats_touch_without_overlap(self):
        first, second = self.doc["phrases"]["a"]
        first.update(onset=1.1, duration=0.2)
        second.update(onset=1.3, duration=0.7)
        self.generate()

    def test_demo_lead_in_is_not_applied_to_other_scores(self):
        first, second = self.doc["phrases"]["a"]
        answer = self.doc["phrases"]["b"][0]
        self.assertEqual([n["onset"] for n in (first, second, answer)], [1, 2, 3.25])
        self.assertEqual([n["duration"] for n in (first, second, answer)], [1, 1, 1])
        self.assertEqual([c["onset"] for c in self.third["chords"]], [1, 2])
        first["onset"] = 0
        self.third["chords"][0].update(onset=0, duration=2)
        self.generate()
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        for track in plan["tracks"]:
            self.assertEqual(track["groups"][0]["notes"][0]["onset"], 0)

    def test_japanese_build_plan_preserves_tempo_rests_and_note_overrides(self):
        self.doc["phrases"]["b"][0].update(language="japanese", phonemes="n e")
        self.generate()
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        self.assertEqual(
            plan,
            {
                "bpm": 120,
                "tempo": [{"beat": 4, "bpm": 108}],
                "tracks": [
                    {
                        "name": "Lead",
                        "singer": "MEDIUM5·Stardust",
                        "language": "japanese",
                        "groups": [
                            {"name": "Call", "notes": self.doc["phrases"]["a"]},
                            {"name": "Echo", "notes": [dict(self.doc["phrases"]["b"][0], onset=4.5)]},
                        ],
                    },
                    {
                        "name": "Reply",
                        "singer": "AVER AI 2",
                        "language": "japanese",
                        "groups": [
                            {
                                "name": "Third",
                                "notes": [
                                    dict(self.doc["phrases"]["a"][0], pitch=60),
                                    dict(self.doc["phrases"]["a"][1], pitch=62),
                                ],
                            },
                            {"name": "Answer", "notes": [dict(self.doc["phrases"]["b"][0], pitch=55)]},
                        ],
                    },
                ],
            },
        )

    def test_optional_tempo_and_bpm_limits(self):
        self.doc.pop("tempo")
        self.doc["bpm"] = 20
        self.generate()
        self.assertNotIn("tempo", json.loads(self.plan.read_text(encoding="utf-8")))
        self.plan.unlink()
        self.doc.update(bpm=400, tempo=[{"beat": 0.125, "bpm": 96.5}])
        self.generate()
        self.assertEqual(json.loads(self.plan.read_text(encoding="utf-8"))["tempo"], self.doc["tempo"])

    def test_invalid_speed_or_colliding_marks(self):
        self.doc.pop("bpm")
        self.generate("bpm")
        for value in (True, 19.9, 401, "120"):
            self.doc["bpm"] = value
            self.generate("bpm")
        self.doc["bpm"] = 120
        self.doc["tempo"] = [{"beat": 1, "bpm": 0}]
        self.generate("bpm")
        for positions in ([0], [2, 1], [1, 1], [1, 1.0000000001]):
            self.doc["tempo"] = [{"beat": p, "bpm": 100} for p in positions]
            self.generate("tempo")

    def test_build_rejects_sub_blick_notes_and_interleaved_groups(self):
        self.doc["phrases"]["b"][0]["duration"] = 0.0000000001
        self.generate("blick")
        self.doc["phrases"]["b"][0]["duration"] = 0.25
        self.doc["phrases"]["a"][0]["duration"] = 0.5
        self.doc["tracks"][0]["parts"][1]["at"] = 1.5
        self.generate("乱序")

    def test_existing_output_is_preserved(self):
        self.plan.write_bytes(b"keep")
        self.generate("Errno 17")
        self.assertEqual(self.plan.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
