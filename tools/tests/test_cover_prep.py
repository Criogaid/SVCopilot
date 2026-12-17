import json
import subprocess
import sys
import tempfile
import unittest
from functools import cached_property
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".agents/skills/sv2-cover-prep/scripts/cover_prep.py"
UST = """[#SETTING]
Tempo=120
Tracks=1
[#0000]
Length=240
Lyric=あ
NoteNum=60
[#0001]
Length=480
Lyric=R
Tempo=60
[#0002]
Length=240
Lyric=あ
NoteNum=62
[#0003]
Length=120
Lyric=-
NoteNum=62
Tempo=120
[#TRACKEND]
"""
ANCHORS = "occurrence,base_s,ref_s\nA1,0,1\nA1,2,3.02\nA2,6,7.06\nA2,8,9.08\n"


class CoverPrepTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @property
    def output(self) -> Path:
        return self.root / "score.json"

    def prepare(self, expected, score=UST, anchors=None, encoding="cp932", tolerance="5", output=None):
        source = self.root / "part.ust"
        source.write_bytes(score.encode(encoding))
        command = [
            sys.executable,
            "-X",
            "utf8",
            str(SCRIPT),
            str(source),
            str(output or self.output),
            "--encoding",
            encoding,
        ]
        if anchors is not None:
            path = self.root / "anchors.csv"
            path.write_text(anchors, encoding="utf8")
            command.extend(["--anchors", str(path), "--tolerance-ms", tolerance])
        result = subprocess.run(command, check=False, capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, expected, result.stderr)
        return output or self.output

    def test_cp932_rest_and_tempo_changes_preserve_repeated_lyrics(self):
        score = json.loads(self.prepare(0).read_text(encoding="utf8"))
        self.assertEqual(
            score["tempos"], [{"tick": 0, "bpm": 120}, {"tick": 240, "bpm": 60}, {"tick": 960, "bpm": 120}]
        )
        self.assertEqual(
            [(n["id"], n["tick"], n["pitch"], n["lyric"], n["start_s"], n["end_s"]) for n in score["notes"]],
            [
                (0, 0, 60, "あ", 0, 0.25),
                (1, 240, None, "R", 0.25, 1.25),
                (2, 720, 62, "あ", 1.25, 1.75),
                (3, 960, 62, "-", 1.75, 1.875),
            ],
        )

    def test_ambiguous_or_invalid_source_leaves_no_file(self):
        for old, new in [
            ("0002", "0001"),
            ("0002", "INSERT"),
            ("Tracks=1", "Tracks=2"),
            ("Length=240", "Length=0"),
            ("Tempo=60", "Tempo=NaN"),
            ("Tempo=120", ""),
            ("Lyric=R", "Lyric="),
            ("NoteNum=60", "NoteNum=128"),
            ("[#TRACKEND]", ""),
            ("NoteNum=60", "NoteNum=60\nnotenum=61"),
            ("NoteNum=60", "NoteNum=60\nTempo=90"),
        ]:
            with self.subTest(new=new):
                self.prepare(2, UST.replace(old, new))
                self.assertFalse(self.output.exists())

    def test_new_json_only(self):
        self.prepare(0, encoding="utf-8-sig")
        before = self.output.read_bytes()
        self.prepare(2)
        self.assertEqual(before, self.output.read_bytes())
        project = self.root / "project.svp"
        self.prepare(2, output=project)
        self.assertFalse(project.exists())

    def test_independent_checks_on_two_occurrences(self):
        clock = json.loads(self.prepare(0, anchors=ANCHORS).read_text(encoding="utf8"))["clock"]
        self.assertTrue(clock["passed"])
        self.assertAlmostEqual(clock["rate"], 1.01)
        self.assertAlmostEqual(clock["offset_s"], 1)
        self.assertEqual([p["role"] for p in clock["points"]], ["fit", "check", "check", "fit"])
        self.assertAlmostEqual(clock["points"][2]["raw_ms"], 1060)

    def test_exact_tolerance_in_both_directions_passes(self):
        anchors = "occurrence,base_s,ref_s\nA1,0,0\nA1,1,1.012\nA2,2,1.988\nA2,3,3\n"
        clock = json.loads(self.prepare(0, anchors=anchors, tolerance="12").read_text(encoding="utf8"))["clock"]
        self.assertTrue(clock["passed"])
        self.assertEqual([p["residual_ms"] for p in clock["points"]], [0, 12, -12, 0])

    def test_just_over_tolerance_fails(self):
        anchors = "occurrence,base_s,ref_s\nA1,0,0\nA1,1,1.012000000001\nA2,2,2\nA2,3,3\n"
        clock = json.loads(self.prepare(1, anchors=anchors, tolerance="12").read_text(encoding="utf8"))["clock"]
        self.assertFalse(clock["passed"])
        self.assertGreater(clock["points"][1]["residual_ms"], 12)

    def test_second_occurrence_drift_preserves_failed_report(self):
        clock = json.loads(self.prepare(1, anchors=ANCHORS.replace("7.06", "7.16")).read_text(encoding="utf8"))["clock"]
        self.assertFalse(clock["passed"])
        self.assertAlmostEqual(clock["points"][2]["residual_ms"], 100)
        self.assertEqual(clock["points"][2]["occurrence"], "A2")

    def slice_score(self, expected, *ranges):
        target = self.root / "phrases.json"
        command = [sys.executable, "-X", "utf8", str(SCRIPT.with_name("slice_ust.py")), str(self.output), str(target)]
        for name, first, last in ranges:
            command.extend(["--phrase", name, str(first), str(last)])
        result = subprocess.run(command, check=False, capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected == 2:
            self.assertFalse(target.exists())
        return target

    def test_japanese_phrases_keep_absolute_beats_source_and_tempo(self):
        path = self.prepare(0, UST.replace("Lyric=あ\nNoteNum=62", "Lyric=ん\nNoteNum=62"))
        score = json.loads(path.read_text(encoding="utf8"))
        result = json.loads(self.slice_score(0, ("前", 0, 0), ("後", 1, 3)).read_text(encoding="utf8"))
        self.assertEqual(result["bpm"], 120)
        self.assertEqual(result["tempo"], [{"beat": 0.5, "bpm": 60}, {"beat": 2, "bpm": 120}])
        self.assertEqual(
            result["phrases"]["後"],
            [
                {"onset": 1.5, "duration": 0.5, "pitch": 62, "lyrics": "ん"},
                {"onset": 2, "duration": 0.25, "pitch": 62, "lyrics": "-"},
            ],
        )
        self.assertEqual(result["source"]["sha256"], score["sha256"])
        events = result["source"]["events"]["後"]
        self.assertEqual([(e["id"], e["noteIndex"]) for e in events], [(1, None), (2, 0), (3, 1)])
        self.assertEqual(result["pending"], [])

    def test_aliases_and_closures_stay_visible_in_draft(self):
        lyrics = ["-", "っ", "cl", "a か", "ん", "空", "R", "-", "きゃ"]
        score = (
            "[#SETTING]\nTempo=100\n"
            + "".join(f"[#{i:04d}]\nLength=160\nLyric={lyric}\nNoteNum=60\n" for i, lyric in enumerate(lyrics))
            + "[#TRACKEND]\n"
        )
        self.prepare(0, score)
        result = json.loads(self.slice_score(1, ("A", 0, 8)).read_text(encoding="utf8"))
        notes = result["phrases"]["A"]
        self.assertEqual([n["lyrics"] for n in notes], [s for s in lyrics if s != "R"])
        self.assertEqual([p["id"] for p in result["pending"]], [0, 1, 2, 3, 5, 7])
        self.assertEqual(notes[6]["onset"], 2.333333333)
        self.assertEqual(notes[1]["duration"], 0.333333334)

    def test_slice_rejects_ambiguous_ranges_and_broken_timeline(self):
        score = json.loads(self.prepare(0).read_text(encoding="utf8"))
        for ranges in [
            [("A", 0, 2), ("B", 2, 3)],
            [("A", 0, 0), ("A", 2, 3)],
            [("A", 1, 1)],
            [("A", 2, 0)],
            [("A", -1, 0)],
            [("A", 0, 4)],
        ]:
            with self.subTest(ranges=ranges):
                self.slice_score(2, *ranges)
        score["notes"][2]["tick"] -= 1
        self.output.write_text(json.dumps(score), encoding="utf8")
        self.slice_score(2, ("A", 0, 3))

    def test_slice_rejects_failed_clock(self):
        self.prepare(1, anchors=ANCHORS.replace("7.06", "7.16"))
        self.slice_score(2, ("A", 0, 3))

    def test_reversed_or_insufficient_anchors(self):
        for anchors in [ANCHORS.replace("7.06", "2"), ANCHORS.replace("A1,2,3.02\n", "")]:
            self.prepare(2, anchors=anchors)
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
