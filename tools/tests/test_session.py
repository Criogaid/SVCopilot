"""Offline checks for Session using a temporary PID record, log, and export directory."""

import json
import unittest
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch
from urllib.error import URLError

from tools import host_session, session

INFO = {"pid": 42}


def started(*paths: Path):
    return {"files": [str(path) for path in paths]}


def finished(*paths: Path, written: bool = True, aborted: bool = False):
    files = [{"path": str(path), "written": written} for path in paths]
    return {"state": "idle", "lastExport": {"aborted": aborted, "files": files}}


class SessionTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())).resolve()

    @cached_property
    def api(self) -> Mock:
        return Mock(spec=host_session, CRASH_DIR=str(self.root))

    @cached_property
    def alive(self) -> Mock:
        return Mock(return_value=False)

    def setUp(self):
        self.enterContext(patch.object(session, "host", self.api))
        self.enterContext(patch.object(session, "host_alive", self.alive))

    @cached_property
    def client(self) -> session.Session:
        pid_file = self.root / "host.pid"
        pid_file.write_text("42", encoding="ascii")
        return session.Session(pid_file, self.root / "calls.jsonl")

    def events(self):
        log = self.root / "calls.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    def test_each_tool_call_appends_one_json_line_even_on_error(self):
        result = {"ready": True}
        failure = host_session.ToolError("合成失败")
        self.api.call_tool.side_effect = [INFO, result, INFO, failure]
        self.assertEqual(self.client.wait_synthesis(15), result)
        with self.assertRaises(host_session.ToolError):
            self.client.wait_synthesis(30)

        events = self.events()
        self.assertEqual([event["tool"] for event in events], ["sv_host_info", "sv_render"] * 2)
        self.assertEqual([call(e["tool"], e["args"]) for e in events], self.api.call_tool.call_args_list)
        self.assertEqual([e["result"] for e in events[:3]], [INFO, result, INFO])
        self.assertEqual(events[3]["args"], {"action": "waitSynthesis", "timeoutSeconds": 30})
        self.assertEqual(events[3]["error"], str(failure))
        self.assertNotIn("result", events[3])

    def test_changed_pid_file_stops_the_next_operation_before_connecting(self):
        self.api.call_tool.return_value = INFO
        self.client.check_host()
        (self.root / "host.pid").write_text("43", encoding="ascii")
        with self.assertRaisesRegex(RuntimeError, "42.*43"):
            self.client.wait_synthesis()
        self.api.use_instance.assert_called_once_with(42)
        self.api.call_tool.assert_called_once_with("sv_host_info", {})

    def test_mismatched_endpoint_never_receives_the_project(self):
        self.api.call_tool.return_value = {"pid": 43}
        with self.assertRaisesRegex(RuntimeError, "42.*43"):
            self.client.open_project(self.root / "demo.svp")
        self.api.use_instance.assert_called_once_with(42)
        self.api.call_tool.assert_called_once_with("sv_host_info", {})

    def refused_connection(self, error: OSError) -> str:
        self.api.call_tool.side_effect = error
        with self.assertRaises(ConnectionError) as raised:
            self.client.check_host()
        self.alive.assert_called_once_with(42)
        event = self.events()[-1]
        self.assertEqual(event["error"], str(error))
        status = event["host"]
        assert isinstance(status, str)
        self.assertIn(status, str(raised.exception))
        self.assertIn("42", status)
        return status

    def test_refused_connection_to_a_running_host(self):
        self.alive.return_value = True
        status = self.refused_connection(URLError(ConnectionRefusedError("refused")))
        self.assertIn("仍在运行", status)

    def test_refused_connection_reports_only_new_crashes_for_the_session_pid(self):
        old = self.root / "synthv-42-20260101-100000.txt"
        old.touch()
        self.api.call_tool.return_value = INFO
        self.client.check_host()
        fresh = self.root / "synthv-42-20260101-101500.txt"
        fresh.touch()
        other = self.root / "synthv-43-20260101-101501.txt"
        other.touch()
        status = self.refused_connection(URLError(ConnectionRefusedError("refused")))
        self.assertIn("崩溃摘要", status)
        self.assertIn(str(fresh), status)
        self.assertNotIn(old.name, status)
        self.assertNotIn(other.name, status)

    def test_refused_connection_after_exit_without_a_new_crash(self):
        status = self.refused_connection(ConnectionRefusedError("refused"))
        self.assertIn("没有崩溃记录", status)

    def test_open_project_checks_groups_and_notes_by_track_name(self):
        source = self.root / "demo.svp"
        opened = {"path": str(source)}
        tracks = [{"name": "Reply", "groups": 1, "notes": 3}, {"name": "Lead", "groups": 2, "notes": 7}]
        self.api.call_tool.side_effect = [INFO, opened, {"tracks": tracks}]
        expected = {"Lead": (2, 7), "Reply": (1, 3)}
        self.assertEqual(self.client.open_project(source, expected=expected), opened)
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}),
            call("sv_open_project", {"path": str(source), "noteCleanup": "keep", "discardChanges": False}),
            call("sv_project_overview", {}),
        ])

    def test_open_project_rejects_changed_or_duplicate_tracks(self):
        source = self.root / "demo.svp"
        lead = {"name": "Lead", "groups": 2, "notes": 7}
        for tracks in ([{**lead, "name": "Reply"}], [{**lead, "groups": 1}], [{**lead, "notes": 6}], [lead, lead]):
            with self.subTest(tracks=tracks):
                self.api.call_tool.side_effect = [INFO, {"path": str(source)}, {"tracks": tracks}]
                with self.assertRaisesRegex(RuntimeError, "轨道结构"):
                    self.client.open_project(source, expected={"Lead": (2, 7)})

    def test_render_waits_for_idle_and_matches_filenames_instead_of_track_order(self):
        lead = self.root / "take_1_Lead_Vocal.wav"
        reply = self.root / "take_1_Reply.wav"
        mix = self.root / "take_1_MixDown.wav"
        for path in (lead, reply, mix):
            path.write_bytes(b"audio")
        self.api.call_tool.side_effect = [
            INFO, started(mix, reply, lead), {"state": "waiting"}, {"state": "rendering"}, finished(lead, reply, mix),
        ]
        tracks = ["Lead Vocal", "Reply"]
        files = self.client.render(self.root, "take 1", tracks=tracks, mixdown=True, range_seconds=(1, 3))
        self.assertEqual(files, {"Lead Vocal": lead, "Reply": reply, "mix": mix})
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}),
            call("sv_render", {"action": "start", "destination": str(self.root), "filename": "take 1",
                               "tracks": tracks, "mixdown": True, "range": [1, 3]}),
            call("sv_render", {"action": "wait"}),
            call("sv_render", {"action": "wait"}),
            call("sv_render", {"action": "wait"}),
        ])

    def test_render_resolves_unselected_tracks_from_the_project_overview(self):
        vocal = self.root / "take_主唱_A.wav"
        vocal.write_bytes(b"audio")
        self.api.call_tool.side_effect = [INFO, started(vocal), finished(vocal), {"tracks": [{"name": "主唱 A"}]}]
        self.assertEqual(self.client.render(self.root, "take"), {"主唱 A": vocal})
        self.api.call_tool.assert_called_with("sv_project_overview", {})

    def test_render_rejects_ambiguous_track_names_before_starting(self):
        for tracks in (["Lead A", "Lead_A"], ["mix"], ["MixDown"]):
            with self.subTest(tracks=tracks), self.assertRaises(ValueError):
                self.client.render(self.root, "take", tracks=tracks)
        self.api.call_tool.assert_not_called()

    def test_render_rejects_missing_or_empty_files_marked_written(self):
        (self.root / "empty_MixDown.wav").touch()
        for name in ("missing", "empty"):
            with self.subTest(name=name):
                output = self.root / f"{name}_MixDown.wav"
                self.api.call_tool.side_effect = [INFO, started(output), finished(output)]
                with self.assertRaisesRegex(RuntimeError, "缺失或为空"):
                    self.client.render(self.root, name, mixdown=True)

    def test_render_rejects_unfinished_or_aborted_exports_even_if_files_exist(self):
        output = self.root / "take_MixDown.wav"
        output.write_bytes(b"partial")
        for done in (finished(output, written=False), finished(output, aborted=True)):
            with self.subTest(done=done):
                self.api.call_tool.side_effect = [INFO, started(output), done]
                with self.assertRaises(RuntimeError):
                    self.client.render(self.root, "take", mixdown=True)

    def test_render_rejects_a_different_final_manifest(self):
        output = self.root / "take_MixDown.wav"
        other = self.root / "other_MixDown.wav"
        for path in (output, other):
            path.write_bytes(b"audio")
        self.api.call_tool.side_effect = [INFO, started(output), finished(other)]
        with self.assertRaisesRegex(RuntimeError, "清单"):
            self.client.render(self.root, "take", mixdown=True)

    def test_render_checks_the_result_against_requested_tracks_and_mixdown(self):
        lead = self.root / "take_Lead.wav"
        lead.write_bytes(b"audio")
        for tracks, mixdown in ((["Lead", "Reply"], False), (["Lead"], True)):
            with self.subTest(tracks=tracks, mixdown=mixdown):
                self.api.call_tool.side_effect = [INFO, started(lead), finished(lead)]
                with self.assertRaisesRegex(RuntimeError, "清单"):
                    self.client.render(self.root, "take", tracks=tracks, mixdown=mixdown)

    def test_save_as_refuses_to_overwrite_an_existing_file(self):
        target = self.root / "existing.svp"
        target.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            self.client.save_as(target)
        self.api.call_tool.assert_not_called()
        self.assertEqual(target.read_bytes(), b"original")
