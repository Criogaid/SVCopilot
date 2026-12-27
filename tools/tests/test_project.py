"""Check the backing track that project.build sees before saving and after reopening."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import call, patch

from tools import project


class ProjectBackingTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.target = root / "song.svp"
        self.backing = root / "伴奏.mp3"
        self.backing.touch()
        self.imported = root / "伴奏 (2).wav"
        self.tool = self.enterContext(patch.object(project.host, "call_tool"))

    def build(self, before_save: Path, after_open: Path, blank_copy=None, states=None, *, switch_at=None):
        note = {"onset": 0, "duration": 1, "pitch": 60, "lyrics": "la"}
        vocal = {"name": "Lead", "singer": "Singer", "language": "english",
                 "groups": [{"name": "Verse", "notes": [note]}]}
        database = {"name": vocal["singer"], "language": vocal["language"], "languageOverride": ""}
        summary = {"blankId": "blank", "tracks": 1, "groups": 1, "notes": 1}
        lead = {"name": vocal["name"], "instrumental": False, "displayOrder": 0, "groups": 2, "notes": 1}

        def overview(path: Path):
            audio = {"instrumental": True, "audioExists": True, "audioPath": str(path)}
            return {"fileName": str(self.target), "tracks": [lead, audio]}

        replies = {
            "sv_list_singers": {"installed": [database], "tracks": [{"trackName": lead["name"], "database": database}]},
            "sv_set_singer": {"database": database},
            "sv_project_overview": {"fileName": str(blank_copy or ""), "tracks": [lead]},
            "sv_add_audio_track": {"path": str(self.imported), "convertedFrom": str(self.backing)},
            "sv_render": {"ready": True},
            "sv_save_project": {"path": str(self.target)},
            "sv_open_project": {"path": str(self.target)},
        }

        def respond(name, arguments=None):
            if name == "sv_host_info":
                return next(states)
            if name == "sv_eval":
                if switch_at == name and "blankId" in arguments["args"]:
                    replies["sv_project_overview"]["fileName"] = "different.svp"
                if blank_copy:
                    summary.update(blankPath=str(blank_copy), undo={"position": 0, "mark": "0"})
                return {**summary, "applied": "blankId" in arguments["args"]}
            if name == "sv_add_audio_track":
                replies["sv_project_overview"] = {**overview(before_save), "fileName": str(blank_copy or "")}
            if name == switch_at:
                replies["sv_project_overview"]["fileName"] = "different.svp"
            if name == "sv_open_project":
                replies["sv_project_overview"] = overview(after_open)
            return replies[name]

        self.tool.side_effect = respond
        return project.build({"bpm": 120, "tracks": [vocal]}, self.target, self.backing, blank_copy=blank_copy)

    def test_explicit_blank_copy_rechecks_agent_before_applying_and_only_saves_the_new_path(self):
        copy = self.target.with_name("blank-copy.svp")
        copy.touch()
        state = {"pid": 7, "owner": "agent", "project": {"fileName": str(copy), "modified": False},
                 "window": {"enabled": True, "otherWindows": 0}}
        self.build(self.imported, self.imported, copy, iter([state, state]))
        calls = self.tool.call_args_list
        preview, commit = [c.args[1]["args"] for c in calls if c.args[0] == "sv_eval"]
        self.assertEqual(preview["blankPath"], str(copy))
        self.assertNotIn("blankId", preview)
        self.assertEqual(commit["blankId"], "blank")
        self.assertEqual(commit["expected"]["blankPath"], str(copy))
        self.assertEqual(commit["expected"]["undo"], {"position": 0, "mark": "0"})
        self.assertEqual([c.args[1]["path"] for c in calls if c.args[0] in ("sv_open_project", "sv_save_project")],
                         [str(self.target)] * 2)

    def test_rejects_wrong_owner_path_uncommitted_state_and_switched_host(self):
        copy = self.target.with_name("expected.svp")
        copy.touch()
        good = {"pid": 7, "owner": "agent", "project": {"fileName": str(copy), "modified": False},
                "window": {"enabled": True, "otherWindows": 0}}
        for change in ({"owner": "user"}, {"pid": 8}, {"window": {"enabled": False, "otherWindows": 1}},
                       {"project": {"fileName": str(self.target), "modified": False}},
                       {"project": {"fileName": str(copy), "modified": True}}):
            with self.subTest(change=change):
                self.tool.reset_mock()
                with self.assertRaisesRegex(RuntimeError, "空白副本"):
                    self.build(self.imported, self.imported, copy, iter([good, good | change]))
                self.assertEqual([c.args[0] for c in self.tool.call_args_list],
                                 ["sv_host_info", "sv_eval", "sv_list_singers", "sv_host_info"])

    def test_switches_while_building_do_not_rebind_or_save_another_project(self):
        copy = self.target.with_name("named.svp")
        copy.touch()
        good = {"pid": 7, "owner": "agent", "project": {"fileName": str(copy), "modified": False},
                "window": {"enabled": True, "otherWindows": 0}}
        for at, forbidden in (("sv_eval", "sv_set_singer"), ("sv_set_singer", "sv_add_audio_track"),
                              ("sv_render", "sv_save_project")):
            with self.subTest(at=at):
                self.tool.reset_mock()
                with self.assertRaisesRegex(RuntimeError, "空白副本"):
                    self.build(self.imported, self.imported, copy, iter([good, good]), switch_at=at)
                self.assertNotIn(forbidden, [c.args[0] for c in self.tool.call_args_list])

    def test_rejects_a_copy_replaced_between_preflight_and_write(self):
        copy = self.target.with_name("copy.svp")
        copy.touch()
        good = {"pid": 7, "owner": "agent", "project": {"fileName": str(copy), "modified": False},
                "window": {"enabled": True, "otherWindows": 0}}

        def states():
            yield good
            _ = copy.write_bytes(b"changed")
            yield good

        with self.assertRaisesRegex(RuntimeError, "空白副本已变化"):
            self.build(self.imported, self.imported, copy, states())
        self.assertEqual([c.args[0] for c in self.tool.call_args_list],
                         ["sv_host_info", "sv_eval", "sv_list_singers", "sv_host_info"])

    def test_plan_cannot_opt_into_saved_project_or_supply_an_approval(self):
        for key in ("blankPath", "blankId", "expected"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                project.build({"tracks": [], key: "saved.svp"}, self.target, None)
        self.tool.assert_not_called()

    def test_accepts_converted_path_before_save_and_after_reopen(self):
        result = self.build(self.imported, self.imported)
        self.assertEqual(result["path"], str(self.target))
        self.tool.assert_any_call("sv_add_audio_track", {"path": str(self.backing)})
        self.tool.assert_any_call("sv_open_project", {"path": str(self.target)})

    def test_rejects_original_mp3_instead_of_imported_wav_before_save(self):
        with self.assertRaisesRegex(RuntimeError, "伴奏路径复核失败"):
            self.build(self.backing, self.imported)
        self.assertNotIn(call("sv_save_project", {"path": str(self.target)}), self.tool.call_args_list)

    def test_rejects_different_wav_after_reopen(self):
        with self.assertRaisesRegex(RuntimeError, "伴奏路径复核失败"):
            self.build(self.imported, self.backing.with_suffix(".wav"))
        self.tool.assert_any_call("sv_open_project", {"path": str(self.target)})
