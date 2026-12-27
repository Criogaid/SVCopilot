"""Compare small SVP documents in project seconds without a host or audio dependencies."""

import json
import subprocess
import sys
import unittest
from collections.abc import Mapping
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.project_diff import Project, diff, singer, visible_notes
from tools.tests.project_fixtures import Q, note, project, reference, track, write_project


class ProjectDiffTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory()))

    @property
    def path(self) -> Path:
        return self.root / "工程.svp"

    def test_each_required_section_must_be_present(self):
        for key in ("library", "tracks", "time"):
            with self.subTest(key=key):
                data = project()
                del data[key]
                with self.assertRaises(ValueError):
                    _ = Project(write_project(self.path, data))

    def run_cli(self, other: Path):
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.project_diff", self.path, other],
                              capture_output=True, encoding="utf-8")

    def test_duplicate_tracks_are_ambiguous_and_cli_exits_cleanly(self):
        _ = write_project(self.path, project(track("主唱"), track("主唱")))
        with self.assertRaisesRegex(ValueError, "同名"):
            _ = Project(self.path)
        result = self.run_cli(write_project(self.root / "新版.svp", project(track("主唱"))))
        self.assertEqual(result.returncode, 1)
        self.assertIn("同名", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_unplaced_groups_have_no_audible_window_but_survive_as_material(self):
        singer = track("Singer", mute=True)
        singer["groups"].append(reference("linked"))
        data = project(singer)
        data["library"] = [dict(uuid=k, name="same name", notes=[note(k)]) for k in ("linked", "old", "edit", "now")]
        a = Project(write_project(self.path, data))
        self.assertEqual(a.unplaced(), {"old", "edit", "now"})
        self.assertNotIn("unplacedGroups", diff(a, a))
        del data["library"][1]
        data["library"][1]["notes"][0]["pitch"] += 1
        singer["groups"].append(reference("now"))
        data["library"].append(dict(uuid="extra", notes=[]))
        b = Project(write_project(self.root / "other.svp", data))
        changed = diff(a, b)
        self.assertEqual([(r["uuid"], r["before"], r["after"], r["contentChanged"])
                          for r in changed["unplacedGroups"]], [
            ("edit", "unplaced", "unplaced", True), ("extra", "absent", "unplaced", None),
            ("now", "unplaced", "placed", False), ("old", "unplaced", "absent", None)])
        self.assertEqual([set(row["fields"]) for row in changed["edits"]], [{"added"}])

    def test_duplicate_library_id_cannot_establish_placement(self):
        data = project(track("Singer"))
        data["library"] = [dict(uuid="duplicate", notes=[])] * 2
        with self.assertRaisesRegex(ValueError, "重复组"):
            Project(write_project(self.path, data))

    def test_cli_reads_bom_and_trailing_nul_and_reports_renamed_tracks(self):
        lead = track("旧名")
        data = project(lead)
        _ = self.path.write_text(json.dumps(data, ensure_ascii=False) + "\0", encoding="utf-8-sig")
        lead["name"] = "新名"
        data["time"] = {"tempo": [{"position": 0, "bpm": 90}]}
        data["projectMixer"] = {"gain": -3}
        result = self.run_cli(write_project(self.root / "新版.svp", data))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "project": ["time", "projectMixer"], "tracksAdded": ["新名"], "tracksRemoved": ["旧名"], "edits": [],
        })

    def test_audible_includes_main_notes_references_and_audio_but_respects_mute_and_solo(self):
        lead = track("主唱")
        lead["groups"] = [reference("verse")]
        backing = track("伴奏", audio="track.wav")
        data = project(lead, track("主组", note("a")), track("静音", note("b"), mute=True), track("空轨"), backing)
        data["library"] = [{"uuid": "verse", "name": "歌", "notes": [note("c")]}]
        self.assertEqual(Project(write_project(self.path, data)).audible(), ["主唱", "主组", "伴奏"])
        lead["mixer"]["solo"] = backing["mixer"]["solo"] = True
        self.assertEqual(Project(write_project(self.path, data)).audible(), ["主唱", "伴奏"])

    def test_singer_uses_database_override_independently_of_mode_inheritance(self):
        main = dict(database=dict(name="A"))
        self.assertEqual(singer(main), "A")
        for ref in ({}, dict(database=None), dict(database={}), dict(database=dict(name=""))):
            self.assertEqual(singer(ref), "")
            self.assertEqual(singer(ref, main), "A")
        self.assertEqual(singer(dict(database=dict(name="B"), voice=dict(vocalModeInherited=True)), main), "B")

    def test_visible_notes_keep_source_objects_through_crops_and_independent_repeats(self):
        breath = dict(note("breath", 1), lyrics="br")
        first, last = note("first"), note("last", 2)
        group = {"notes": [last, first, breath, dict(note("silent", 1), attributes={"muted": True})]}
        cut = dict(reference("g", 3, end_blick=5 * Q), blickAbsoluteBegin=3 * Q + Q // 2)
        rows = list(visible_notes(cut, group))
        self.assertEqual(rows, [(first, 3 * Q + Q // 2, 4 * Q), (breath, 4 * Q, 5 * Q)])
        self.assertIs(rows[0][0], first)
        self.assertEqual(first, note("first"))
        self.assertEqual(list(visible_notes(reference("g", 8), group)),
                         [(last, 10 * Q, 11 * Q), (first, 8 * Q, 9 * Q), (breath, 9 * Q, 10 * Q)])
        for hidden in (dict(mute=True), dict(isInstrumental=True), dict(blickAbsoluteBegin=5 * Q)):
            self.assertEqual(list(visible_notes({**cut, **hidden}, group)), [])

    def test_audio_paths_are_relative_to_each_project(self):
        revision = self.root / "修订"
        revision.mkdir()
        for folder in (self.root, revision):
            (folder / "伴奏.wav").touch()

        def backing(path: Path, filename: str) -> Project:
            audio = track("伴奏", audio=filename)
            audio["mainRef"]["blickOffset"] = Q
            return Project(write_project(path, project(audio)))

        old = backing(self.path, "伴奏.wav")
        new_path = revision / "新版.svp"
        self.assertEqual(diff(old, backing(new_path, "../伴奏.wav"))["edits"], [])
        self.assertEqual(diff(old, backing(new_path, "伴奏.wav"))["edits"], [
            {"track": "伴奏", "group": None, "fields": {"audio": [[0.5, 1.0]]}},
        ])

    @cached_property
    def group(self) -> dict[str, object]:
        return {"uuid": "g", "name": "歌", "notes": [note("n", 1, 2)]}

    @cached_property
    def lead(self):
        lead = track("主唱")
        lead["groups"] = [reference("g", 2)]
        return lead

    @cached_property
    def data(self):
        data = project(self.lead)
        data["library"] = [self.group]
        return data

    def snapshot(self, name: str = "旧.svp") -> Project:
        return Project(write_project(self.root / name, self.data))

    def edits(self, old: Project):
        return diff(old, self.snapshot("新.svp"))["edits"]

    def assert_group_fields(self, old: Project, fields: Mapping[str, object]):
        self.assertEqual(self.edits(old), [{"track": "主唱", "group": "歌", "fields": fields}])

    def test_reopen_metadata_and_empty_curves_do_not_count_as_edits(self):
        self.lead["mainRef"]["uuid"] = "before"
        point = {"id": 1, "pos": Q, "pitch": 60}
        self.group["pitchControls"] = [point]
        self.group["vocalModes"] = {"Soft": {"points": [], "mode": "linear"}}
        old = self.snapshot()
        self.lead["mainGroup"]["uuid"] = "new-main"
        self.lead["mainRef"].update(uuid="after", groupID="new-main", timestampLMR=12)
        self.lead["groups"][0].update(uuid="new-ref", timestampLRSR=34)
        self.group["display"] = {"color": "red"}
        point["id"] = 2
        self.group["parameters"] = {"pitchDelta": {"points": [], "mode": "cubic"}}
        del self.group["vocalModes"]
        self.assertEqual(diff(old, self.snapshot("重开.svp")), {
            "project": [], "tracksAdded": [], "tracksRemoved": [], "edits": [],
        })

    def test_reissued_note_uuid_matches_by_onset_and_pitch(self):
        old = self.snapshot()
        other = note("replacement", 1, 2)
        self.group["notes"] = [other]
        self.assertEqual(self.edits(old), [])
        other["lyrics"] = "い"
        self.assert_group_fields(old, {"notes.lyrics": [[1.5, 2.5]]})

    def test_moved_note_keeps_its_identity_and_reports_both_extents(self):
        old = self.snapshot()
        self.group["notes"] = [note("n", 6, 1, pitch=62)]
        spans = [[1.5, 2.5], [4, 4.5]]
        self.assert_group_fields(old, {"notes.onset": spans, "notes.duration": spans, "notes.pitch": spans})

    def test_unrounded_positions_are_opt_in_for_sample_coverage(self):
        self.data["time"]["tempo"][0]["bpm"] = 115
        self.lead["groups"][0]["blickOffset"] = 0
        self.group["notes"] = [note("n", 1)]
        old = self.snapshot()
        self.group["notes"][0]["pitch"] = 62
        new = self.snapshot("新.svp")
        self.assertEqual(diff(old, new)["edits"][0]["fields"]["notes.pitch"], [[.522, 1.043]])
        self.assertEqual(diff(old, new, exact=True)["edits"][0]["fields"]["notes.pitch"],
                         [[60 / 115, 120 / 115]])

    def test_unmatched_notes_are_removed_and_added_even_if_one_coordinate_matches(self):
        old = self.snapshot()
        for start, pitch, added in ((1, 62, [1.5, 2]), (5, 60, [3.5, 4])):
            with self.subTest(start=start, pitch=pitch):
                self.group["notes"] = [note("other", start, pitch=pitch)]
                self.assert_group_fields(old, {"notes.removed": [[1.5, 2.5]], "notes.added": [added]})

    def test_added_and_changed_points_stop_at_nearest_unchanged_neighbors(self):
        self.group["notes"] = [note("n", 1, 8)]
        pitch = {"points": [Q, 0, 2 * Q, 0, 3 * Q, 10, 4 * Q, 0, 5 * Q, 0, 7 * Q, 0, 8 * Q, 0]}
        soft = {"points": [3 * Q, 0.0, 6 * Q, 0.0]}
        self.group["parameters"] = {"pitchDelta": pitch}
        self.group["vocalModes"] = {"Soft": soft}
        old = self.snapshot()
        pitch["points"] = [Q, 0, 2 * Q, 0, 3 * Q, 20, 4 * Q, 0, 5 * Q, 0, 6 * Q, 5, 7 * Q, 0, 8 * Q, 0]
        soft["points"] = [3 * Q, 0, 5 * Q, 0.5, 6 * Q, 0]
        self.assert_group_fields(old, {"pitchDelta": [[2, 3], [3.5, 4.5]], "vocalMode_Soft": [[2.5, 4]]})

    def test_curve_mode_change_covers_the_notes_beyond_the_control_points(self):
        tension = {"mode": "linear", "points": [2 * Q, 0, 5 * Q // 2, 0.5]}
        self.group["parameters"] = {"tension": tension}
        old = self.snapshot()
        tension["mode"] = "cubic"
        self.assert_group_fields(old, {"tension": [[1.5, 2.5]]})

    def test_removing_a_coincident_control_is_a_change_but_new_ids_are_not(self):
        point = dict(type="point", pos=Q, pitch=60)
        self.group["pitchControls"] = [dict(point, id="0"), dict(point, id="1")]
        old = self.snapshot()
        self.group["pitchControls"] = [dict(point, id="3")]
        self.assert_group_fields(old, {"pitchControls": [[1.5, 1.5]]})

    def test_pitch_point_and_curve_use_control_position_and_group_offset(self):
        self.group["notes"] = [note("n", 1, 8)]
        point = {"pos": 2 * Q, "pitch": 60}
        curve = {"pos": 6 * Q, "points": [-Q, 0, Q, 10]}
        self.group["pitchControls"] = [point, curve]
        old = self.snapshot()
        point["pitch"] = 61
        curve["points"] = [0, 10, 2 * Q, 0]
        self.assert_group_fields(old, {"pitchControls": [[2, 2], [3.5, 5]]})

    def test_reference_move_reports_old_and_new_project_positions(self):
        old = self.snapshot()
        self.lead["groups"][0]["blickOffset"] = 8 * Q
        self.assert_group_fields(old, {"blickOffset": [[1.5, 2.5], [4.5, 5.5]]})

    def test_notes_keep_both_clocks_when_the_reference_moves(self):
        self.lead["groups"][0]["blickOffset"] = 8 * Q
        self.group["notes"] = [note("removed", 1), note("changed", 3)]
        old = self.snapshot()
        self.lead["groups"][0]["blickOffset"] = 0
        self.group["notes"] = [note("added", 1, pitch=62), note("changed", 3, pitch=64)]
        self.assert_group_fields(old, {"blickOffset": [[.5, 2.], [4.5, 6.]],
                                       "notes.removed": [[4.5, 5.]], "notes.added": [[.5, 1.]],
                                       "notes.pitch": [[1.5, 2.], [5.5, 6.]]})

    def test_curve_edits_and_pitch_controls_use_their_own_offset_and_tempo(self):
        self.lead["groups"][0]["blickOffset"] = 8 * Q
        self.group["parameters"] = {"tension": {"points": [Q, .2]}}
        self.group["pitchControls"] = [{"pos": Q, "pitch": 61}]
        old = self.snapshot()
        self.lead["groups"][0]["blickOffset"] = 0
        self.data["time"]["tempo"][0]["bpm"] = 60
        self.group["parameters"] = {"pitchDelta": {"points": [2*Q, 5]}}
        self.group["pitchControls"] = [{"pos": 2*Q, "pitch": 62}]
        self.assert_group_fields(old, {"blickOffset": [[1., 3.], [4.5, 5.5]],
                                       "tension": [[4.5, 5.5]], "pitchDelta": [[1., 3.]],
                                       "pitchControls": [[2., 2.], [4.5, 4.5]]})

    def test_replacing_a_reference_reports_each_groups_own_extent(self):
        self.data["library"] = [self.group, {"uuid": "h", "name": "答", "notes": [note("other", 2)]}]
        old = self.snapshot()
        self.lead["groups"] = [reference("h", 6)]
        self.assertEqual(self.edits(old), [
            {"track": "主唱", "group": "歌", "fields": {"removed": [[1.5, 2.5]]}},
            {"track": "主唱", "group": "答", "fields": {"added": [[4, 4.5]]}},
        ])

    def test_repeated_group_uses_each_offset_and_integrates_across_tempo_change(self):
        self.lead["groups"].append(reference("g", 8))
        self.data["time"] = {"tempo": [{"position": 0, "bpm": 120}, {"position": 4 * Q, "bpm": 60}]}
        old = self.snapshot()
        self.group["notes"] = [{**note("n", 1, 2), "lyrics": "う"}]
        # Quarters 3..5 straddle the change at 2 s. Quarters 9..11 are entirely at 60 BPM.
        self.assertEqual(self.edits(old), [
            {"track": "主唱", "group": "歌", "fields": {"notes.lyrics": [[1.5, 3]]}},
            {"track": "主唱", "group": "歌", "fields": {"notes.lyrics": [[7, 9]]}},
        ])

    def test_mixer_and_main_singer_cover_every_reference_on_the_track(self):
        self.lead["groups"].append(reference("g", 8))
        self.lead["mainRef"]["database"] = {"name": "A"}
        old = self.snapshot()
        self.lead["mixer"]["gain"] = -3
        self.lead["mainRef"]["database"] = {"name": "B"}
        spans = [[1.5, 2.5], [4.5, 5.5]]
        self.assertEqual(self.edits(old), [
            {"track": "主唱", "group": None, "fields": {"mixer.gain": spans}},
            {"track": "主唱", "group": None, "fields": {"database": spans}},
        ])
