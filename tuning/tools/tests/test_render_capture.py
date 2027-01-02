"""用临时谱面、分组表和音素表验证导出批次。全程不连接宿主。"""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.phrase_captions import captions
from tools.project_diff import Project
from tools.render_capture import check_capture_phones, check_capture_score
from tools.tests.project_fixtures import Q, note, project, reference, track, write_project


class RenderCaptureTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "case.svp"
        lead = track("Lead")
        self.ref = dict(reference("phrase", offset=1, end_blick=3 * Q), pitchOffset=2,
                        blickAbsoluteBegin=Q, mute=False)
        lead["groups"].append(self.ref)
        self.saved = project(lead)
        self.saved["time"]["tempo"].append(dict(position=2 * Q, bpm=60))
        self.notes = [dict(note("a"), lyrics="か", phonemes="k a", detune=-12),
                      dict(note("b", start=1, pitch=62), lyrics="い")]
        self.saved["library"].append(dict(uuid="phrase", name="verse", notes=self.notes))
        self.group = dict(track="Lead", name="verse", id="phrase", offset=Q, first=Q, last=3 * Q,
                          pitchOffset=2, muted=False, notes=[
                              dict(onset=Q, duration=Q, pitch=62, lyrics="か", detune=-12, override="k a",
                                   phonemes="k a", startSeconds=.5, endSeconds=1),
                              dict(onset=2 * Q, duration=Q, pitch=64, lyrics="い", override="", phonemes="i",
                                   startSeconds=1, endSeconds=2)])
        self.groups = dict(quarter=Q, groups=[self.group], tempo=deepcopy(self.saved["time"]["tempo"]))
        self.rows = [dict(onset=0, duration=Q, scoreStart=.5, scoreEnd=1, start=.498, end=1.002,
                          phonemes=[dict(symbol="k", start=.38, end=.5), dict(symbol="a", start=.5, end=.98)]),
                     dict(onset=Q, duration=Q, scoreStart=1, scoreEnd=2, start=1.002, end=2,
                          phonemes=[dict(symbol="i", start=.98, end=2)])]
        self.phones = {"verse": self.rows}

    def checked_capture(self):
        saved = Project(write_project(self.path, self.saved))
        return check_capture_score(saved, saved.audible(), self.groups)

    def verify(self, duration=None):
        return check_capture_phones(self.groups, self.phones, capture=self.checked_capture(), duration=duration)

    def test_project_seconds_and_synthesis_frames_are_distinct(self):
        before = deepcopy((self.groups, self.phones))
        result = self.verify()["Lead"]
        self.assertEqual((result[Q].start, result[Q].source.seconds), (.38, (.5, 1)))
        self.assertEqual(before, (self.groups, self.phones))

    def test_agreeing_tables_can_both_use_another_projects_tempo(self):
        self.groups["tempo"][0]["bpm"] = 60
        for index, (left, right) in enumerate(((1, 2), (2, 3))):
            self.group["notes"][index].update(startSeconds=left, endSeconds=right)
            self.rows[index].update(scoreStart=left, scoreEnd=right, start=left, end=right)
        self.rows[0]["phonemes"] = [dict(symbol="k", start=.88, end=1), dict(symbol="a", start=1, end=2)]
        self.rows[1]["phonemes"] = [dict(symbol="i", start=2, end=3)]
        captions(self.groups, self.phones)
        with self.assertRaisesRegex(ValueError, "速度"):
            self.verify()
        del self.groups["tempo"]
        with self.assertRaisesRegex(ValueError, "速度"):
            self.verify()

    def test_project_clock_includes_tempo_changes_quarter_and_frame_seconds(self):
        self.groups["tempo"].append(dict(position=5 * Q, bpm=180))
        with self.assertRaisesRegex(ValueError, "速度"):
            self.verify()
        self.groups["tempo"].pop()
        self.groups["quarter"] //= 2
        with self.assertRaisesRegex(ValueError, "速度"):
            self.verify()
        self.groups["quarter"] = Q
        self.group.update(frame=1, count=2, step=Q, seconds=[.5, 1])
        self.verify()
        self.group["seconds"][1] += .01
        with self.assertRaisesRegex(ValueError, "速度"):
            self.verify()

    def test_false_silence_cannot_hide_an_empty_phone_table(self):
        self.group["muted"] = True
        for row in self.rows:
            row["phonemes"] = []
        self.assertFalse(captions(self.groups, self.phones)["Lead"])
        with self.assertRaisesRegex(ValueError, "静音"):
            self.verify()

    def test_automatic_reference_end_cannot_hide_a_whole_group(self):
        self.ref["blickAbsoluteEnd"] = -1
        self.verify()
        self.group["last"] = self.group["first"]
        for row in self.rows:
            row["phonemes"] = []
        with self.assertRaisesRegex(ValueError, "裁剪"):
            self.verify()

    def test_when_supplied_mixer_state_also_comes_from_the_project(self):
        mixer = dict(name="Lead", solo=False, muted=False)
        self.groups["tracks"] = [mixer]
        self.verify()
        for field in ("solo", "muted"):
            mixer[field] = True
            with self.assertRaisesRegex(ValueError, "静音或独奏"):
                self.verify()
            mixer[field] = False

    def test_muted_note_must_be_muted_in_the_saved_score(self):
        n = self.group["notes"][1]
        self.rows[1]["phonemes"] = None
        for field in (dict(muted=True), dict(attr=dict(muted=True))):
            n.update(field)
            with self.assertRaisesRegex(ValueError, "静音"):
                self.verify()
            n.pop(next(iter(field)))
        self.notes[1]["attributes"] = {"muted": True}
        n["attr"] = {"muted": True}
        self.assertEqual(list(self.verify()["Lead"]), [Q])

    def test_real_reference_crops_and_muted_repeats_preserve_original_slots(self):
        self.ref.update(blickAbsoluteBegin=Q + Q // 2, blickAbsoluteEnd=2 * Q)
        self.group.update(first=Q + Q // 2, last=2 * Q)
        self.rows[1]["phonemes"] = None
        self.saved["tracks"][0]["groups"].append(dict(self.ref, mute=True, blickOffset=4 * Q,
                                                      blickAbsoluteBegin=4 * Q, blickAbsoluteEnd=6 * Q))
        second = deepcopy(self.group)
        second.update(offset=4 * Q, first=4 * Q, last=6 * Q, muted=True)
        for i, n in enumerate(second["notes"]):
            n.update(onset=(4 + i) * Q, startSeconds=3 + i, endSeconds=4 + i)
        self.groups["groups"].insert(0, second)
        self.phones = {f"phrase:{Q}": self.rows, f"phrase:{4 * Q}": [
            dict(onset=i * Q, duration=Q, phonemes=None) for i in range(2)]}
        self.assertEqual(self.verify()["Lead"][Q].start, .75)
        for field, wrong in (("first", Q), ("last", 3 * Q)):
            old = self.group[field]
            self.group[field] = wrong
            with self.assertRaisesRegex(ValueError, "裁剪"):
                self.verify()
            self.group[field] = old

    def test_override_is_checked_separately_from_computed_symbols(self):
        n = self.group["notes"][0]
        n["override"] = "s a"
        with self.assertRaisesRegex(ValueError, "指定读音"):
            self.verify()
        self.notes[0]["phonemes"] = "s a"
        self.verify()  # The synthesized sequence need not equal the override.
        self.rows[0]["phonemes"][0]["symbol"] = "s"
        with self.assertRaisesRegex(ValueError, "发音不匹配"):
            self.verify()

    def old_tables(self):
        self.groups = dict(groups=[self.group])
        for key in ("first", "last", "pitchOffset", "muted"):
            self.group.pop(key)
        for n, row in zip(self.group["notes"], self.rows):
            for key in ("override", "startSeconds", "endSeconds"):
                n.pop(key)
            row.pop("scoreStart")
            row.pop("scoreEnd")
            row.pop("start")
            row.pop("end")

    def test_old_tables_still_pair_by_blick_and_computed_phone(self):
        self.old_tables()
        # An unbound historical call still works. A checked export also gets the saved tempo map.
        self.assertIsNone(check_capture_phones(self.groups, self.phones)["Lead"][Q].source.seconds)
        self.assertEqual(self.verify()["Lead"][2 * Q].source.seconds, (1, 2))
        self.rows[0]["onset"] += 1
        with self.assertRaisesRegex(ValueError, "时间"):
            self.verify()

    def test_pitch_and_reference_identity_remain_required(self):
        for item, key in ((self.group, "offset"), (self.group, "pitchOffset"),
                          (self.group["notes"][0], "pitch"), (self.group["notes"][0], "detune")):
            with self.subTest(key=key):
                item[key] += 1
                with self.assertRaises(ValueError):
                    self.verify()
                item[key] -= 1

    def test_missing_group_duplicate_slot_and_hole_in_phone_coverage(self):
        with self.assertRaisesRegex(ValueError, "覆盖"):
            check_capture_phones(self.groups, {})
        with self.assertRaisesRegex(ValueError, "覆盖"):
            check_capture_phones(self.groups, {"verse": self.rows * 2})
        self.group["notes"][1]["phonemes"] = ""
        self.rows[1]["phonemes"] = []
        with self.assertRaisesRegex(ValueError, "音素"):
            self.verify()
        for lyric in ("-", "+"):
            self.notes[1]["lyrics"] = self.group["notes"][1]["lyrics"] = lyric
            self.rows[0]["phonemes"][-1]["end"] = 2
            self.assertEqual(list(self.verify()["Lead"]), [Q])

    def test_silently_shifted_phones_or_frames_cannot_borrow_correct_score_seconds(self):
        for kind in ("音素", "合成帧"):
            for indices in ((0,), (1,), (0, 1)):
                with self.subTest(kind=kind, indices=indices):
                    rows = deepcopy(self.rows)
                    for index in indices:
                        row = rows[index]
                        for p in row["phonemes"] if kind == "音素" else [row]:
                            p.update(start=p["start"] + 60, end=p["end"] + 60)
                    with self.assertRaisesRegex(ValueError, f"#{indices[0] + 1}.*{kind}"):
                        check_capture_phones(self.groups, {"verse": rows}, duration=90)

    def test_old_tables_cannot_place_just_one_word_a_minute_late(self):
        self.old_tables()
        self.rows[1]["phonemes"][0].update(start=61, end=62)
        # Without the score clock the word is still demonstrably beyond this render.
        with self.assertRaisesRegex(ValueError, "#2.*导出"):
            check_capture_phones(self.groups, self.phones, duration=2)
        # No WAV duration required once the saved clock has been supplied.
        with self.assertRaisesRegex(ValueError, "#2.*音素"):
            self.verify()

    def test_actual_export_duration_covers_the_visible_notes(self):
        self.verify(duration=2)
        for duration in (0, -1, True, float("nan"), float("inf"), .9, 1, 1.5):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                self.verify(duration=duration)
        self.ref["blickAbsoluteEnd"] = self.group["last"] = 2 * Q + Q // 2
        # The model and underlying word continue beyond the reference, but the visible part ends on time.
        self.assertEqual(self.verify(duration=1.5)["Lead"][2 * Q].end, 1.5)

    def test_project_supplies_missing_clip_bounds_without_rewriting_a_legacy_table(self):
        self.old_tables()
        self.ref["blickAbsoluteEnd"] = 2 * Q
        self.rows[1]["phonemes"] = None
        before = deepcopy((self.groups, self.phones))
        self.assertEqual(list(self.verify(duration=1)["Lead"]), [Q])
        self.assertEqual(before, (self.groups, self.phones))

    def test_negative_preroll_and_slightly_late_frame_release_are_retained(self):
        self.ref.update(blickOffset=0, blickAbsoluteBegin=0, blickAbsoluteEnd=Q)
        self.group.update(offset=0, first=0, last=Q)
        self.group["notes"][0].update(onset=0, startSeconds=0, endSeconds=.5, phonemes="k")
        self.group["notes"][1].update(onset=Q, startSeconds=.5, endSeconds=1)
        self.rows[0].update(scoreStart=0, scoreEnd=.5, start=.002, end=.503,
                            phonemes=[dict(symbol="k", start=-.11, end=-.01)])
        self.rows[1]["phonemes"] = None
        self.assertEqual(self.verify(duration=.5)["Lead"][0].end, -.01)
        self.rows[0]["phonemes"][0].update(start=-75, end=-74.9)
        with self.assertRaisesRegex(ValueError, "#1.*音素"):
            self.verify(duration=.5)

    def test_a_single_slot_after_export_or_wholly_before_its_predecessor_is_reported(self):
        self.old_tables()
        self.rows[1]["phonemes"][0].update(start=.2, end=.3)
        with self.assertRaisesRegex(ValueError, "#2.*顺序"):
            self.verify()
        self.rows[1]["phonemes"][0].update(start=1, end=2)
        self.rows[0]["phonemes"][1].update(start=2, end=3)
        with self.assertRaisesRegex(ValueError, "#1.*导出"):
            self.verify(duration=2)

    def test_empty_noise_or_link_slots_do_not_need_a_separate_synthesis_frame(self):
        for lyric in ("br", "cl", "pau", "-", "+"):
            with self.subTest(lyric=lyric):
                self.notes[1]["lyrics"] = self.group["notes"][1]["lyrics"] = lyric
                self.group["notes"][1]["phonemes"] = ""
                self.rows[1].update(start=0, end=0, phonemes=[])
                self.assertEqual(list(self.verify(duration=2)["Lead"]), [Q])

    def test_an_ordinary_melisma_can_cross_the_next_slot_without_an_independent_attack(self):
        self.notes[1]["lyrics"] = self.group["notes"][1]["lyrics"] = "-"
        self.group["notes"][1]["phonemes"] = ""
        self.rows[1]["phonemes"] = []
        self.rows[0]["phonemes"][1]["end"] = 2
        self.assertEqual(self.verify(duration=2)["Lead"][Q].end, 2)

    def test_a_checked_capture_cannot_be_reused_for_another_voice(self):
        checked = self.checked_capture()
        self.group["track"] = "Reply"
        with self.assertRaisesRegex(ValueError, "轨道|引用"):
            check_capture_phones(self.groups, self.phones, capture=checked)

    def test_same_onset_on_another_track_cannot_prove_coverage(self):
        other = track("Reply")
        other["groups"].append(dict(self.ref, groupID="answer"))
        self.saved["tracks"].append(other)
        self.saved["library"].append(dict(uuid="answer", name="answer", notes=deepcopy(self.notes)))
        self.groups["groups"].append(dict(deepcopy(self.group), track="Reply", name="answer", id="answer"))
        self.phones["answer"] = deepcopy(self.rows)
        self.verify(duration=2)
        self.phones["answer"][1]["phonemes"][0].update(start=2.1, end=2.35)
        with self.assertRaisesRegex(ValueError, "Reply / answer #2.*音素"):
            self.verify(duration=3)

    def test_a_wholly_early_consonant_and_a_zero_length_closure_are_not_missing_words(self):
        self.group["notes"][0]["phonemes"] = "k cl"
        self.rows[0]["phonemes"] = [dict(symbol="k", start=.35, end=.48), dict(symbol="cl", start=.48, end=.48)]
        self.verify()
        self.rows[0]["phonemes"][0]["start"] = .48
        with self.assertRaisesRegex(ValueError, "实际合成音素"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
