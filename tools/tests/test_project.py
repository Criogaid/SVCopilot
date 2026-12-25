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

    def build(self, before_save: Path, after_open: Path):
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
            "sv_project_overview": {"tracks": [lead]},
            "sv_add_audio_track": {"path": str(self.imported), "convertedFrom": str(self.backing)},
            "sv_render": {"ready": True},
            "sv_save_project": {"path": str(self.target)},
            "sv_open_project": {"path": str(self.target)},
        }

        def respond(name, arguments=None):
            if name == "sv_eval":
                return {**summary, "applied": "blankId" in arguments["args"]}
            if name == "sv_add_audio_track":
                replies["sv_project_overview"] = overview(before_save)
            if name == "sv_open_project":
                replies["sv_project_overview"] = overview(after_open)
            return replies[name]

        self.tool.side_effect = respond
        return project.build({"bpm": 120, "tracks": [vocal]}, self.target, self.backing)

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
