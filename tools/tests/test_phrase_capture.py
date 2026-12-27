"""在现有采集清单和宿主工具响应之间校验组的身份。"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.phrase_capture import capture, timing_batches
from tools.phrase_review import captions, read

PID = {"pid": 21}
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
    def files(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = root / "groups.json"
        data = {"path": "song.svp", "groups": [
            dict(g, notes=[dict(lyrics="に", onset=g["offset"], duration=9, phonemes="n i")]) for g in ROWS]}
        source.write_text(json.dumps(data), encoding="utf-8")
        return source, root / "phones.json", self.enterContext(patch("tools.phrase_capture.call_tool"))

    def ready(self, call, *, undo=None):
        live = index()
        if undo is not None:
            live["undo"] = undo
        call.side_effect = [PID, READY, live, batch(timing(1), timing(5)), live, PID]

    def test_same_operation_detects_a_new_or_unavailable_mark_before_the_first_batch(self):
        expected = dict(position=4, mark="112")
        for undo in (None, dict(position=4, mark="113"), dict(position=5, mark="112")):
            with self.subTest(undo=undo):
                source, output, call = self.files()
                self.ready(call, undo=undo)
                with self.assertRaisesRegex(RuntimeError, "分组采集后"):
                    capture(source, output, expected_undo=expected)
                self.assertNotIn("sv_phoneme_timing", [c.args[0] for c in call.call_args_list])
                self.assertFalse(output.exists())

    def test_standalone_capture_ignores_any_old_mark_in_the_saved_table(self):
        source, output, call = self.files()
        source.write_text(json.dumps(dict(read(source), undo=dict(position=2, mark="1"))), encoding="utf-8")
        self.ready(call, undo=dict(position=4, mark="2"))
        self.assertEqual(capture(source, output), dict(pid=21, groups=2, notes=2))
        self.assertEqual(set(read(output)), {"group:10", "group:100"})

    def test_recheck_after_dump_detects_source_swap_and_in_place_rewrite_with_the_same_metadata(self):
        dump = json.dump
        for same_file in (False, True):
            with self.subTest(same_file=same_file):
                source, output, call = self.files()
                self.ready(call)

                def change_source(data, stream, **kwargs):
                    self.assertEqual(Path(stream.name).parent, output.parent)
                    self.assertFalse(output.exists())
                    dump(data, stream, **kwargs)
                    info = source.stat()
                    replacement = source if same_file else source.with_name("new.json")
                    replacement.write_bytes(source.read_bytes().replace(b'"duration": 9', b'"duration": 8'))
                    os.utime(replacement, ns=(info.st_atime_ns, info.st_mtime_ns))
                    if not same_file:
                        replacement.replace(source)

                with patch.object(json, "dump", change_source), self.assertRaisesRegex(ValueError, "测量期间改变"):
                    capture(source, output)
                self.assertEqual(set(output.parent.iterdir()), {source})

    def test_interrupted_or_failed_dump_never_exposes_a_partial_table_and_allows_retry(self):
        for problem in (KeyboardInterrupt(), OSError("disk full")):
            with self.subTest(problem=type(problem).__name__):
                source, output, call = self.files()
                self.ready(call)

                def stop(data, stream, **kwargs):
                    stream.write('{"partial":')
                    raise problem

                with patch.object(json, "dump", stop), self.assertRaises(type(problem)):
                    capture(source, output)
                self.assertEqual(set(output.parent.iterdir()), {source})
                self.ready(call)
                self.assertEqual(capture(source, output)["notes"], 2)
                self.assertEqual(set(output.parent.iterdir()), {source, output})

    def test_existing_or_racing_destination_is_never_replaced(self):
        source, output, call = self.files()
        self.ready(call)
        dump = json.dump

        def another_writer(data, stream, **kwargs):
            dump(data, stream, **kwargs)
            output.write_bytes(b"keep")

        with patch.object(json, "dump", another_writer), self.assertRaises(FileExistsError):
            capture(source, output)
        call.reset_mock()
        with self.assertRaises(FileExistsError):
            capture(source, output)
        call.assert_not_called()
        self.assertEqual(output.read_bytes(), b"keep")
        self.assertEqual(set(output.parent.iterdir()), {source, output})

    def test_never_publish_a_timing_table_against_a_replaced_capture(self):
        source, output, call = self.files()
        values = iter([PID, READY, index(), batch(timing(1), timing(5)), index(), PID])

        def changed(tool, args=None):
            if tool == "sv_phoneme_timing":
                data = read(source)
                data["groups"][0]["notes"][0].update(lyrics="ろ", phonemes="r o")
                source.write_text(json.dumps(data) + "\n", encoding="utf-8")
            return next(values)

        call.side_effect = changed
        with self.assertRaisesRegex(ValueError, "测量期间改变"):
            capture(source, output)
        self.assertFalse(output.exists())

    def test_transaction_while_requesting_phonemes_is_not_the_same_performance(self):
        source, output, call = self.files()
        call.side_effect = [PID, READY, dict(index(), undo={"position": 4, "mark": "1"}),
                            batch(timing(1), timing(5)), dict(index(), undo={"position": 4, "mark": "2"})]
        with self.assertRaisesRegex(RuntimeError, "采集过程中"):
            capture(source, output)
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
