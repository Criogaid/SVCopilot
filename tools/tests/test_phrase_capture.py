"""在现有采集清单和宿主工具响应之间校验组的身份。"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.phrase_capture import capture, main, timing_batches
from tools.phrase_review import captions, read

PID = {"pid": 21, "project": {"fileName": "song.svp"}}
READY = {"ready": True, "synthesisJobs": 0, "waitedMs": 500}
ROWS = [{"name": "同一句", "id": "group", "offset": i, "track": "和声"} for i in (10, 100)]


def index(lyric: str = "に"):
    return {"path": "song.svp", "groups": [
        dict(g, lyrics=[lyric], trackIndex=3, groupIndex=i) for i, g in enumerate(ROWS, 3)]}


def timing(t: float, consonant: str = "n", *, consonant_end: float | None = None):
    return {
        "computed": True,
        "pending": 0,
        "notes": [
            {
                "onset": 0,
                "duration": 9,
                "phonemes": [
                    {"symbol": consonant, "start": t, "end": t + 0.1 if consonant_end is None else consonant_end},
                    {"symbol": "i", "start": t + 0.1, "end": t + 0.2},
                ],
            }
        ],
    }


def batch(*rows):
    return {"groups": [dict(row, trackIndex=3, groupIndex=i) for i, row in enumerate(rows, 3)]}


class CaptureTests(unittest.TestCase):
    def test_cli_uses_the_requested_host_before_capture(self):
        with patch("sys.argv", ["phrase_capture", "groups.json", "phones.json", "--pid", "234"]), \
             patch("tools.phrase_capture.use_instance") as select, \
             patch("tools.phrase_capture.capture", return_value=PID) as run, patch("builtins.print"):
            main()
        select.assert_called_once_with(234)
        run.assert_called_once_with(Path("groups.json"), Path("phones.json"))

    def files(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = root / "groups.json"
        data = {"path": "song.svp", "groups": [
            dict(g, notes=[dict(lyrics="に", onset=g["offset"], duration=9, phonemes="n i")]) for g in ROWS]}
        source.write_text(json.dumps(data), encoding="utf-8")
        return source, root / "phones.json", self.enterContext(patch("tools.phrase_capture.call_tool"))

    def test_different_project_is_rejected_before_waiting_for_synthesis(self):
        source, output, call = self.files()
        call.return_value = {"pid": 21, "project": {"fileName": "another.svp"}}
        with self.assertRaisesRegex(ValueError, "工程路径"):
            capture(source, output)
        call.assert_called_once_with("sv_host_info")
        self.assertFalse(output.exists())

    def test_repeated_group_uses_each_real_reference_index(self):
        source, output, call = self.files()
        call.side_effect = [PID, READY, index(), batch(timing(1), timing(5)), index(), PID]
        self.assertEqual(capture(source, output)["notes"], 2)
        notes = captions(read(source), read(output))["和声"]
        self.assertEqual([notes[i].start for i in (10, 100)], [1, 5])
        self.assertEqual([c.args[1] for c in call.call_args_list if c.args[0] == "sv_phoneme_timing"],
                         [{"groups": [{"trackIndex": 3, "groupIndex": 3}, {"trackIndex": 3, "groupIndex": 4}]}])
        self.assertEqual(call.call_args_list[1].args, ("sv_render", {"action": "waitSynthesis"}))

    def test_consonant_before_project_zero_preserves_signed_model_times(self):
        source, output, call = self.files()
        call.side_effect = [PID, READY, index(), batch(timing(-0.125), timing(5)), index(), PID]
        capture(source, output)
        notes = captions(read(source), read(output))["和声"]
        self.assertEqual(notes[10].start, -0.125)
        self.assertAlmostEqual(notes[10].phones[0][2], -0.025)

    def test_signed_times_still_reject_nonfinite_and_reversed_boundaries(self):
        for end in (float("nan"), float("inf"), True, -0.2):
            with self.subTest(end=end):
                source, output, call = self.files()
                row = timing(-0.125, consonant_end=end)
                call.side_effect = [PID, READY, index(), batch(row, timing(5)), index(), PID]
                with self.assertRaises(ValueError):
                    capture(source, output)
                self.assertFalse(output.exists())

    def test_same_blicks_after_tempo_change_do_not_publish_stale_timings(self):
        source, output, call = self.files()
        data = read(source)
        for group in data["groups"]:
            group["notes"][0].update(startSeconds=1, endSeconds=1.2)
        source.write_text(json.dumps(data), encoding="utf-8")
        live = {
            "path": "song.svp",
            "groups": [
                dict(g, lyrics=["に"], trackIndex=3, groupIndex=i, bounds=[[1.0, end]])
                for i, (g, end) in enumerate(zip(ROWS, (1.2, 1.3), strict=True), 3)
            ],
        }
        call.side_effect = [PID, READY, live, batch(timing(1), timing(1)), live, PID]
        with self.assertRaisesRegex(ValueError, "工程秒"):
            capture(source, output)
        self.assertFalse(output.exists())

    def test_note_budget_splits_before_group_count_limit(self):
        self.assertEqual(list(timing_batches([1_048_575, 1, 7, 12])), [(0, 2), (2, 4)])
        self.assertEqual(list(timing_batches([4097] * 256)), [(0, 255), (255, 256)])
        with self.assertRaises(ValueError):
            list(timing_batches([1_048_577]))

    def test_large_capture_splits_at_the_protocol_limit(self):
        source, output, call = self.files()
        count = 257
        groups = [dict(ROWS[0], offset=i * 10) for i in range(count)]
        live = {"path": "song.svp", "groups": [
            dict(g, lyrics=["に"], trackIndex=3, groupIndex=i) for i, g in enumerate(groups, 2)]}
        source.write_text(json.dumps({"path": live["path"], "groups": [
            dict(g, notes=[dict(lyrics="に", onset=g["offset"], duration=9, phonemes="n i")])
            for g in groups]}), encoding="utf-8")
        results = [dict(timing(i), trackIndex=3, groupIndex=i) for i in range(2, count + 2)]
        call.side_effect = [PID, READY, live, {"groups": results[:256]}, {"groups": results[256:]}, live, PID]
        self.assertEqual(capture(source, output)["groups"], count)
        self.assertEqual([len(c.args[1]["groups"]) for c in call.call_args_list if c.args[0] == "sv_phoneme_timing"],
                         [256, 1])

    def test_stale_host_or_lyrics_do_not_publish_timings(self):
        source, output, call = self.files()
        call.side_effect = [PID, READY, index(), batch(timing(1), timing(5)), index(), {"pid": 2}]
        with self.assertRaises(RuntimeError):
            capture(source, output)
        call.side_effect = [PID, READY, index("よ")]
        with self.assertRaises(ValueError):
            capture(source, output)
        self.assertFalse(output.exists())

    def test_missing_or_reordered_batch_does_not_publish_timings(self):
        source, output, call = self.files()
        swapped = batch(timing(1), timing(5))
        swapped["groups"].reverse()
        for result in (swapped, batch(timing(1))):
            call.side_effect = [PID, READY, index(), result]
            with self.assertRaises(RuntimeError):
                capture(source, output)
            self.assertFalse(output.exists())

    def test_pending_or_mismatched_phones_do_not_publish_timings(self):
        source, output, call = self.files()
        call.side_effect = [PID, READY, index(), batch(dict(timing(1), pending=1), timing(5))]
        with self.assertRaises(RuntimeError):
            capture(source, output)
        call.side_effect = [PID, READY, index(), batch(timing(1, "b"), timing(5)), index(), PID]
        with self.assertRaises(ValueError):
            capture(source, output)
        self.assertFalse(output.exists())
