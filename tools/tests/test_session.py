"""Offline checks for Session using a temporary PID record, log, and export directory."""

import io
import json
import unittest
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch
from urllib.error import URLError

from tools import host_session, session

INFO = {"pid": 42}
NOTES = Path(__file__).resolve().parents[1] / "lua/notes.lua"


def started(*paths: Path):
    return {"files": [str(path) for path in paths]}


def finished(*paths: Path, written: bool = True, aborted: bool = False):
    files = [{"path": str(path), "written": written} for path in paths]
    return {"state": "idle", "lastExport": {"aborted": aborted, "files": files}}


class BoundTransportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.live = [{"pid": pid, "port": port, "owner": "agent", "startedAt": pid,
                      "url": host_session.sv_instances.url_of(port)}
                     for pid, port in [(42, 31042), (43, 31043)]]
        self.enterContext(patch.object(host_session.sv_instances, "live_instances", return_value=self.live))
        self.enterContext(patch.object(host_session, "MCP_URL", self.live[1]["url"]))
        self.enterContext(patch.object(session, "host_alive", return_value=True))
        self.enterContext(patch("urllib.request.urlopen", side_effect=self.send))
        self.calls = []
        self.client = self.make_session(42)
        self.other = self.make_session(43)
        self.mix = self.root / "v_MixDown.wav"
        self.mix.write_bytes(b"test")

    def make_session(self, pid):
        path = self.root / f"{pid}.pid"
        path.write_text(str(pid))
        identity = next(row.copy() for row in self.live if row["pid"] == pid)
        del identity["url"]
        path.with_suffix(".pid.json").write_text(json.dumps(identity))
        return session.Session(path, path.with_suffix(".log"))

    def send(self, request, timeout):
        params = json.loads(request.data)["params"]
        name, args = params["name"], params["arguments"]
        pid = next(row["pid"] for row in self.live if row["url"] == request.full_url)
        self.calls.append((pid, args.get("action", name)))
        result = self.respond(pid, name, args)
        return io.BytesIO(json.dumps({"result": {"content": [{"text": json.dumps(result)}],
                                                "isError": False}}).encode())

    def respond(self, pid, name, args):
        if name == "sv_host_info":
            return {"pid": pid}
        if args["action"] == "start":
            self.other.check_host()
            return started(self.mix)
        return finished(self.mix)

    def test_nested_session_does_not_redirect_render_wait(self):
        self.client.render(self.root, "v")
        self.assertEqual(self.calls, [(42, "sv_host_info"), (42, "start"), (43, "sv_host_info"), (42, "wait")])

    def test_reused_pid_is_rejected_before_the_next_request(self):
        self.client.check_host()
        self.live[0]["startedAt"] += 1
        with self.assertRaisesRegex(ConnectionError, "登记"):
            self.client.wait_synthesis()
        self.assertEqual(self.calls, [(42, "sv_host_info")])

    def test_phoneme_batches_stay_on_one_host_during_an_interleaved_capture(self):
        from tools.tests.test_phrase_capture import ROWS, index, timing

        def respond(pid, name, args):
            if name == "sv_host_info":
                return {"pid": pid, "project": {"fileName": "song.svp"}}
            if name == "sv_eval" and "file" in args:
                target = Path(args["args"]["output"])
                groups = [dict(g, notes=[dict(lyrics="に", onset=g["offset"], duration=9, phonemes="n i")])
                          for g in ROWS]
                target.write_text(json.dumps({"path": "song.svp", "groups": groups}), encoding="utf-8")
            elif name == "sv_eval":
                return index()
            elif name == "sv_phoneme_timing":
                group, = args["groups"]
                if group["groupIndex"] == 3:
                    self.other.check_host()
                return {"groups": [{**group, **timing(group["groupIndex"])}]}
            return {"ready": True}

        self.respond = respond
        with patch("tools.phrase_capture.BATCH_SIZE", 1):
            _, phones = self.client.capture(["和声"], self.root / "take")
        self.assertTrue(phones.exists())
        self.assertEqual([pid for pid, name in self.calls if name == "sv_phoneme_timing"], [42, 42])
        self.assertEqual([name for pid, name in self.calls if pid == 43], ["sv_host_info"])
        self.assertIsNone(host_session._bound.get())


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
        (self.root / "host.pid.json").write_text(json.dumps(
            {"pid": 42, "port": 31042, "owner": "agent", "startedAt": 42}))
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
        self.api.use_instance.assert_not_called()
        self.api.call_tool.assert_called_once_with("sv_host_info", {})

    def test_mismatched_endpoint_never_receives_the_project(self):
        self.api.call_tool.return_value = {"pid": 43}
        with self.assertRaisesRegex(RuntimeError, "42.*43"):
            self.client.open_project(self.root / "demo.svp")
        self.api.use_instance.assert_not_called()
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

    def test_overview_checks_the_host_before_returning_the_project_summary(self):
        summary = {"tracks": [{"name": "伴奏", "instrumental": True, "audioExists": False}]}
        self.api.call_tool.side_effect = [INFO, summary]
        self.assertEqual(self.client.overview(), summary)
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}), call("sv_project_overview", {}),
        ])

    def test_singer_calls_check_the_host_and_forward_the_language_override(self):
        installed = [{"name": "歌手", "vocalModes": ["Soft"]}]
        changed = {"trackIndex": 2}
        self.api.call_tool.side_effect = [INFO, {"installed": installed}, INFO, changed, INFO, changed]
        self.assertEqual(self.client.singers(), installed)
        self.assertEqual(self.client.set_singer(2, "歌手"), changed)
        self.assertEqual(self.client.set_singer(2, "歌手", "japanese"), changed)
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}), call("sv_list_singers", {}),
            call("sv_host_info", {}),
            call("sv_set_singer", {"trackIndex": 2, "singer": "歌手", "languageOverride": ""}),
            call("sv_host_info", {}),
            call("sv_set_singer", {"trackIndex": 2, "singer": "歌手", "languageOverride": "japanese"}),
        ])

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

    def test_edit_previews_then_writes_against_the_entire_preview(self):
        args: dict[str, object] = {
            "field": "lyrics", "targets": [{"track": "主唱", "group": "歌", "index": 1, "value": "あ"}],
        }
        preview = {"path": "demo.svp", "edits": [{"before": {"lyrics": "い"}, "value": "あ"}]}
        result = {"field": "lyrics", "changed": 1}
        self.api.call_tool.side_effect = [INFO, preview, INFO, result]
        self.assertEqual(self.client.edit(NOTES, args), {"preview": preview, "result": result})
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}),
            call("sv_eval", {"file": str(NOTES), "args": args}),
            call("sv_host_info", {}),
            call("sv_eval", {"file": str(NOTES), "args": {**args, "apply": True, "expected": preview}}),
        ])
        self.assertEqual(set(args), {"field", "targets"})

    def test_edit_rejects_caller_supplied_write_controls_before_connecting(self):
        cases: tuple[dict[str, object], ...] = ({"apply": False}, {"expected": {}})
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.client.edit(NOTES, args)
        self.api.use_instance.assert_not_called()
        self.api.call_tool.assert_not_called()

    def test_failed_preview_never_sends_a_write(self):
        self.api.call_tool.side_effect = [INFO, host_session.ToolError("目标已变化")]
        with self.assertRaises(host_session.ToolError):
            self.client.edit(NOTES, {"field": "lyrics"})
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}),
            call("sv_eval", {"file": str(NOTES), "args": {"field": "lyrics"}}),
        ])

    def test_capture_checks_both_destinations_before_connecting(self):
        capture_phones = self.enterContext(patch.object(session, "capture_phones"))
        for suffix in ("groups", "phones"):
            with self.subTest(suffix=suffix):
                prefix = self.root / f"take.{suffix}"
                existing = self.root / f"{prefix.name}.{suffix}.json"
                existing.write_bytes(b"preserve")
                with self.assertRaises(FileExistsError):
                    self.client.capture(["主唱"], prefix)
                self.assertEqual(existing.read_bytes(), b"preserve")
        self.api.use_instance.assert_not_called()
        self.api.call_tool.assert_not_called()
        capture_phones.assert_not_called()

    def test_capture_waits_then_uses_open_project_and_complete_dotted_prefix(self):
        source = str(self.root / "当前工程.svp")
        groups = self.root / "take.2.groups.json"
        phones = self.root / "take.2.phones.json"
        self.api.call_tool.side_effect = [
            INFO, {"ready": True}, {**INFO, "project": {"fileName": source}}, INFO, {"groups": 1},
        ]
        with patch.object(session, "capture_phones") as capture_phones:
            paths = self.client.capture(("主唱",), self.root / "take.2", params=("pitchDelta",), step_seconds=0.01)
        self.assertEqual(paths, (groups, phones))
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}),
            call("sv_render", {"action": "waitSynthesis", "timeoutSeconds": 180}),
            call("sv_host_info", {}),
            call("sv_host_info", {}),
            call("sv_eval", {"file": str(NOTES.with_name("capture.lua")), "args": {
                "path": source, "tracks": ["主唱"], "params": ["pitchDelta"],
                "stepSeconds": 0.01, "output": groups.as_posix(),
            }}),
        ])
        capture_phones.assert_called_once_with(groups, phones)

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
        self.assertEqual(self.client.render(self.root, "take", bit_depth=32), {"主唱 A": vocal})
        self.api.call_tool.assert_any_call("sv_render", {
            "action": "start", "destination": str(self.root), "filename": "take", "bitDepth": 32,
        })
        self.api.call_tool.assert_called_with("sv_project_overview", {})

    def test_render_forwards_only_the_requested_channel_and_sample_rate_overrides(self):
        mix = self.root / "take_MixDown.wav"
        _ = mix.write_bytes(b"audio")
        for channels, rate, expected in (
            (1, None, {"channels": 1}),
            (None, 44100, {"sampleRate": 44100}),
            (2, 48000, {"channels": 2, "sampleRate": 48000}),
        ):
            with self.subTest(channels=channels, rate=rate):
                self.api.call_tool.reset_mock()
                self.api.call_tool.side_effect = [INFO, started(mix), finished(mix)]
                _ = self.client.render(self.root, "take", channels=channels, sample_rate=rate)
                self.api.call_tool.assert_any_call("sv_render", {
                    "action": "start", "destination": str(self.root), "filename": "take", **expected,
                })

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
