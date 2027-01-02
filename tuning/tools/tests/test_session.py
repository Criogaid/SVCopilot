"""Offline checks for Session using a temporary PID record, log, and export directory."""

import io
import json
import multiprocessing
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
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


def _process_call(pid_file, log, barrier, index):
    """Spawned workers have no inherited mock. Never invoke the real transport."""
    with patch.object(session, "host", Mock(CRASH_DIR=str(log.parent))) as api:
        def receipt(*_):
            barrier.wait(8)
            return {"index": index}
        api.call_tool.side_effect = receipt
        session.Session(pid_file, log)._call("sv_eval", index=index)


class BoundTransportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(host_session, "CRASH_DIR", str(self.root)))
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
        if name == "sv_project_overview":
            return {"tracks": []}
        if args["action"] == "start":
            self.other.check_host()
            return started(self.mix)
        return finished(self.mix)

    def test_nested_session_does_not_redirect_render_wait(self):
        self.other.log = self.client.log
        self.client.render(self.root, "v")
        self.assertEqual(self.calls, [(42, "sv_host_info"), (42, "sv_project_overview"), (42, "start"),
                                      (43, "sv_host_info"), (42, "wait")])
        events = list(map(json.loads, self.client.log.read_bytes().splitlines()))
        clients = (self.client, self.client, self.other, self.client, self.client)
        self.assertEqual([e["target"] for e in events], [c.identity._asdict() for c in clients])
        self.assertEqual([e["result"]["pid"] for e in events if e["tool"] == "sv_host_info"], [42, 43])
        self.assertEqual([e["args"]["action"] for e in events if e["tool"] == "sv_render"], ["start", "wait"])

    def test_reused_pid_is_rejected_before_the_next_request(self):
        self.client.check_host()
        self.live[0]["startedAt"] += 1
        with self.assertRaisesRegex(ConnectionError, "登记"):
            self.client.wait_synthesis()
        self.assertEqual(self.calls, [(42, "sv_host_info")])

    def capture_in_two_batches(self, on_batch, *, receipt_undo=None, live_undo=None):
        from tools.tests.test_phrase_capture import ROWS, index, timing

        def respond(pid, name, args):
            if name == "sv_host_info":
                return {"pid": pid, "project": {"fileName": "song.svp"}}
            if name == "sv_eval" and "file" in args:
                target = Path(args["args"]["output"])
                groups = [dict(g, notes=[dict(lyrics="に", onset=g["offset"], duration=9, phonemes="n i")])
                          for g in ROWS]
                target.write_text(json.dumps({"path": "song.svp", "groups": groups}), encoding="utf-8")
                if receipt_undo:
                    return dict(groups=2, notes=2, bytes=target.stat().st_size, undo=receipt_undo)
            elif name == "sv_eval":
                return dict(index(), undo=live_undo) if live_undo else index()
            elif name == "sv_phoneme_timing":
                group, = args["groups"]
                on_batch(group["groupIndex"])
                return {"groups": [{**group, **timing(group["groupIndex"])}]}
            return {"ready": True}

        self.respond = respond
        with patch("tools.phrase_capture.BATCH_SIZE", 1):
            return self.client.capture(["和声"], self.root / "take")

    def test_edit_during_the_second_synthesis_wait_cannot_pair_old_groups_with_new_phones(self):
        first = dict(position=5, mark="11")
        later = dict(first, mark="12")
        with self.assertRaisesRegex(RuntimeError, "分组采集后"):
            self.capture_in_two_batches(lambda _: None, receipt_undo=first, live_undo=later)
        self.assertEqual(self.calls.count((42, "waitSynthesis")), 2)
        self.assertNotIn((42, "sv_phoneme_timing"), self.calls)
        self.assertFalse((self.root / "take.phones.json").exists())
        receipt = next(e for e in map(json.loads, self.client.log.read_bytes().splitlines())
                       if e["tool"] == "sv_eval" and "file" in e["args"])
        self.assertEqual(receipt["result"]["undo"], first)

    def test_unchanged_capture_receipt_allows_both_batches(self):
        tx = dict(position=0, mark="0")
        groups, phones = self.capture_in_two_batches(lambda _: None, receipt_undo=tx, live_undo=tx.copy())
        self.assertNotIn("undo", json.loads(groups.read_bytes()))
        self.assertEqual(set(json.loads(phones.read_bytes())), {"group:10", "group:100"})

    def test_phoneme_batches_stay_on_one_host_during_an_interleaved_capture(self):
        def interleave(index):
            if index == 3:
                self.other.check_host()

        _, phones = self.capture_in_two_batches(interleave)
        self.assertTrue(phones.exists())
        self.assertEqual([pid for pid, name in self.calls if name == "sv_phoneme_timing"], [42, 42])
        self.assertEqual([name for pid, name in self.calls if pid == 43], ["sv_host_info"])
        events = list(map(json.loads, self.client.log.read_bytes().splitlines()))
        self.assertEqual(len(events), 12)
        self.assertEqual([e["args"]["action"] if e["tool"] == "sv_render" else e["tool"] for e in events],
                         [name for pid, name in self.calls if pid == 42])
        self.assertEqual([e["args"]["groups"][0]["groupIndex"] for e in events if e["tool"] == "sv_phoneme_timing"],
                         [3, 4])
        self.assertIsNone(host_session._bound.get())

    def test_second_phoneme_batch_failure_is_logged_and_no_partial_table_is_published(self):
        error = host_session.ToolError("第二批采集失败")

        def fail(index):
            if index == 4:
                raise error

        with self.assertRaises(host_session.ToolError) as caught:
            self.capture_in_two_batches(fail)
        self.assertIs(caught.exception, error)
        events = list(map(json.loads, self.client.log.read_bytes().splitlines()))
        self.assertEqual(len(events), len(self.calls))
        self.assertIn("result", events[-2])
        self.assertEqual(events[-1]["tool"], "sv_phoneme_timing")
        self.assertEqual(events[-1]["args"], {"groups": [{"trackIndex": 3, "groupIndex": 4}]})
        self.assertEqual(events[-1]["error"], str(error))
        self.assertNotIn("result", events[-1])
        self.assertFalse((self.root / "take.phones.json").exists())
        self.assertIsNone(host_session._bound.get())

    def test_capture_rechecks_pid_record_before_each_batch(self):
        def replace(index):
            if index == 3:
                record = self.client.pid_file.with_suffix(".pid.json")
                identity = json.loads(record.read_bytes())
                identity["startedAt"] += 1
                record.write_text(json.dumps(identity))

        with self.assertRaisesRegex(RuntimeError, "启动记录已变"):
            self.capture_in_two_batches(replace)
        self.assertEqual(self.calls.count((42, "sv_phoneme_timing")), 1)
        self.assertFalse((self.root / "take.phones.json").exists())
        self.assertIsNone(host_session._bound.get())

    def test_capture_rejects_a_consistently_wrong_endpoint_and_logs_its_actual_reply(self):
        call_tool = host_session.call_tool  # Transport is already mocked in setUp.
        wrong = {"pid": 43, "port": 31043, "owner": "user"}

        def switch(name, args):
            result = call_tool(name, args)
            if name == "sv_host_info" and self.calls.count((42, name)) > 3:
                return wrong
            return result

        with patch.object(host_session, "call_tool", side_effect=switch), self.assertRaisesRegex(RuntimeError, "PID 43"):
            self.capture_in_two_batches(lambda _: None)
        self.assertNotIn((42, "sv_phoneme_timing"), self.calls)
        self.assertFalse((self.root / "take.phones.json").exists())
        event = json.loads(self.client.log.read_bytes().splitlines()[-1])
        self.assertEqual(event["target"], self.client.identity._asdict())
        self.assertEqual(event["result"], wrong)
        self.assertNotIn("error", event)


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

    def test_simultaneous_thread_receipts_append_once_and_do_not_lock_the_host_call(self):
        clients = [session.Session(self.client.pid_file, self.client.log) for _ in range(6)]
        gate = Barrier(len(clients), timeout=5)

        def answer(_, args):
            gate.wait()
            return {"id": args["index"], "data": "x"*900}

        self.api.call_tool.side_effect = answer
        with ThreadPoolExecutor(max_workers=len(clients)) as workers:
            jobs = [workers.submit(c._call, "sv_eval", index=i) for i, c in enumerate(clients)]
            self.assertEqual([j.result()["id"] for j in jobs], list(range(len(clients))))
        self.assertEqual(sorted((e["args"]["index"], e["result"]["id"]) for e in self.events()),
                         [(i, i) for i in range(len(clients))])

    def test_spawned_sessions_can_share_a_log_without_overwriting_receipts(self):
        ctx = multiprocessing.get_context("spawn")
        gate = ctx.Barrier(3)
        jobs = [ctx.Process(target=_process_call, args=(self.client.pid_file, self.client.log, gate, i))
                for i in range(3)]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(15)
        self.assertEqual([p.exitcode for p in jobs], [0, 0, 0])
        self.assertEqual(sorted(e["result"]["index"] for e in self.events()), [0, 1, 2])

    def test_busy_log_times_out_before_request_or_marks_a_sent_call_unconfirmed(self):
        with patch.object(session, "LOG_WAIT", 0.), self.client.log.open("a+b") as stream:
            with session._locked_log(stream), self.assertRaisesRegex(TimeoutError, "日志"):
                self.client.check_host()
            self.api.call_tool.assert_not_called()
            with ExitStack() as stack:
                def busy(*_):
                    # Acquire only after preflight to simulate a busy log on return.
                    stack.enter_context(session._locked_log(stream))
                    return INFO

                self.api.call_tool.side_effect = busy
                with self.assertRaisesRegex(RuntimeError, "已发起.*日志写入未确认"):
                    self.client.check_host()
            self.api.call_tool.assert_called_once()
            self.assertEqual(self.client.log.read_bytes(), b"")

    def test_valid_replacement_or_truncation_during_a_request_is_not_an_append(self):
        for i, payload in enumerate((b"", b'{"tool":"sv_eval","time":"old","args":{},"result":0}\n'*5)):
            self.client.log = self.root / f"replacement-{i}.jsonl"
            self.api.call_tool.side_effect = None
            self.api.call_tool.return_value = INFO
            self.client.check_host()

            def replace(*_):
                self.client.log.write_bytes(payload)
                return INFO

            self.api.call_tool.side_effect = replace
            with self.assertRaisesRegex(RuntimeError, "日志写入未确认"):
                self.client.check_host()
            self.assertEqual(self.client.log.read_bytes(), payload)

    def test_log_refuses_media_project_and_pid_before_call(self):
        client = self.client
        self.api.call_tool.return_value = INFO
        for name, payload in (("Backing.wav", b"RIFF\x00\x00\xef WAVE"),
                              ("calls.jsonl", b'{"session": "another tool"}\n'),
                              ("lyrics.txt", "歌詞\n".encode()),
                              ("empty.m4a", b""), ("empty.WeBm", b""), ("empty.opus", b""),
                              ("empty.svp", b""), ("host.pid", b"42"),
                              ("host.pid.json", (self.root / "host.pid.json").read_bytes())):
            with self.subTest(name=name):
                client.log = self.root / name
                client.log.write_bytes(payload)
                with self.assertRaisesRegex(ValueError, "日志"):
                    client.check_host()
                self.api.call_tool.assert_not_called()
                self.assertEqual(client.log.read_bytes(), payload)

    def test_log_refuses_media_aliases_before_writing_or_calling(self):
        media = self.root / "empty.m4a"
        media.touch()
        alias = self.root / "alias.log"
        alias.hardlink_to(media)
        self.api.call_tool.return_value = INFO
        for name in ("new.aac", "empty.m4a.", "empty.m4a:events.jsonl", alias.name):
            with self.subTest(name=name):
                self.client.log = self.root / name
                with self.assertRaisesRegex(ValueError, "日志"):
                    self.client.check_host()
                self.api.call_tool.assert_not_called()
                self.assertEqual(media.read_bytes(), b"")
                if name in ("new.aac", "empty.m4a:events.jsonl"):
                    self.assertFalse(self.client.log.exists())

    def test_first_error_is_logged_and_reraised_without_poisoning_the_next_call(self):
        for i, error in enumerate((host_session.ToolError("错" * 70000), KeyboardInterrupt(),
                                   host_session.ToolError("bad path \udcff"))):
            with self.subTest(case=i):
                path = self.root / f"attempt-{i}.jsonl"
                self.client.log = path
                self.api.call_tool.side_effect = [error, INFO]
                with self.assertRaises(type(error)) as caught:
                    self.client.check_host()
                self.assertIs(caught.exception, error)
                self.assertEqual(session.Session(self.client.pid_file, path).check_host(), INFO)
                first, second = map(json.loads, path.read_bytes().splitlines())
                self.assertNotIn("result", first)
                self.assertTrue(first["error"].startswith((str(error) or type(error).__name__)[:10]))
                self.assertLessEqual(len(first["error"]), session.SUMMARY_CHARS + 3)
                self.assertEqual(second["result"], INFO)

    def test_logging_a_large_phoneme_batch_only_visits_the_prefix_needed_for_the_summary(self):
        from tools.tests.test_phrase_capture import timing

        class Notes(list):
            visited = 0

            def __iter__(self):
                for note in super().__iter__():
                    self.visited += 1
                    yield note

        notes = Notes(timing(1)["notes"] * 1000)
        result = {"groups": [{"notes": notes}]}
        self.api.call_tool.return_value = result
        batch = [{"trackIndex": 3, "groupIndex": 4}]
        self.assertIs(self.client._call("sv_phoneme_timing", groups=batch), result)
        self.assertLess(notes.visited, len(notes))
        expected = json.dumps(result, ensure_ascii=False)[:session.SUMMARY_CHARS] + "..."
        self.assertEqual(self.events()[0]["result"], expected)

    def test_reconnect_preserves_legacy_long_records_bom_and_crlf_without_repeated_scans(self):
        path = self.client.log = self.root / "既有会话.TXT"
        event = dict(tool="sv_host_info", time="2026-12-16", args={}, error="失敗" * 40000)
        line = json.dumps(event, ensure_ascii=False).encode() + b"\r\n"
        original = b"\xef\xbb\xbf" + line + line
        path.write_bytes(original)
        self.api.call_tool.return_value = INFO
        with patch.object(json, "loads", wraps=json.loads) as loads:
            for _ in range(3):
                self.client.check_host()
            self.assertEqual(sum(len(c.args[0]) > 65536 for c in loads.call_args_list), 2)
        self.assertTrue(path.read_bytes().startswith(original))
        self.assertEqual(len(path.read_bytes().splitlines()), 5)
        self.assertEqual(json.loads(path.read_bytes().splitlines()[-1])["target"], self.client.identity._asdict())

    def test_alternating_sessions_only_reparse_the_added_lines_after_reconnect(self):
        path = self.client.log
        old = dict(tool="sv_eval", time="old", args={}, result="x"*70000)
        path.write_bytes(json.dumps(old).encode() + b"\n")
        second = session.Session(self.client.pid_file, path)
        self.api.call_tool.return_value = INFO
        with patch.object(json, "loads", wraps=json.loads) as loads:
            for client in (self.client, second)*3:
                client.check_host()
            self.assertEqual(sum(len(c.args[0]) > 65536 for c in loads.call_args_list), 2)
        self.assertEqual(len(self.events()), 7)
        # A BOM is allowed only at the start of the entire log, not on a new suffix.
        with path.open("ab") as output:
            output.write(b"\xef\xbb\xbf" + json.dumps(old).encode() + b"\n")
        with self.assertRaisesRegex(ValueError, "第 8 行"):
            self.client.check_host()
        self.assertEqual(self.api.call_tool.call_count, 6)

    def test_incomplete_or_foreign_log_records_stop_before_any_host_call(self):
        event = dict(tool="sv_eval", time="2026-12-16", args={}, result={})
        ok = json.dumps(event).encode() + b"\r\n"
        bad = b'{"tool":"sv_eval",\n'
        both = json.dumps(dict(event, error="oops")).encode() + b"\n"
        self.api.call_tool.return_value = INFO
        for i, payload in enumerate((bad + ok, ok + bad, ok + bad + ok, ok + ok.rstrip(), ok + both,
                                     ok + b"{}\n", ok + b"\xff\n", ok + b"\xef\xbb\xbf" + ok)):
            with self.subTest(case=i):
                self.client.log.write_bytes(payload)
                with self.assertRaisesRegex(ValueError, "日志"):
                    self.client.check_host()
                self.api.call_tool.assert_not_called()
                self.assertEqual(self.client.log.read_bytes(), payload)

    def test_same_size_replacement_of_log_ends_is_detected_even_with_identical_mtime(self):
        self.api.call_tool.return_value = INFO
        self.client.check_host()
        self.client.check_host()
        path = self.client.log
        original, info = path.read_bytes(), path.stat()
        for index in (0, len(original) - 2):
            payload = original[:index] + b"?" + original[index + 1:]
            path.write_bytes(payload)
            os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
            with self.assertRaisesRegex(ValueError, "日志"):
                self.client.check_host()
            self.assertEqual(path.read_bytes(), payload)
        self.assertEqual(self.api.call_tool.call_count, 2)

    def test_log_changed_during_a_call_is_checked_before_appending(self):
        path = self.client.log
        line = json.dumps(dict(tool="sv_host_info", time="old", args={}, result=INFO)).encode() + b"\n"
        original = line * 200
        path.write_bytes(original)
        offset = 100 * len(line)
        damaged = original[:offset] + b"?" + original[offset + 1:]

        def changed(*_):
            info = path.stat()
            with path.open("r+b") as log:
                log.seek(offset)
                log.write(b"?")
            os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns + 1_000_000_000))
            return INFO

        self.api.call_tool.side_effect = changed
        with self.assertRaisesRegex(RuntimeError, "sv_host_info.*日志"):
            self.client.check_host()
        self.assertEqual(path.read_bytes(), damaged)
        with self.assertRaisesRegex(ValueError, "日志"):
            self.client.check_host()
        self.api.call_tool.assert_called_once()

    def test_damaged_log_does_not_replace_the_host_error(self):
        path = self.client.log
        failure = host_session.ToolError("宿主错误")

        def changed(*_):
            path.write_bytes(b"foreign data\n")
            raise failure

        self.api.call_tool.side_effect = changed
        with self.assertRaises(host_session.ToolError) as caught:
            self.client.check_host()
        self.assertIs(caught.exception, failure)
        self.assertIn("日志", caught.exception.__notes__[0])
        self.assertEqual(path.read_bytes(), b"foreign data\n")

    def test_failed_or_short_append_preserves_the_host_error_and_never_replays(self):
        original = host_session.ToolError("宿主错误")
        self.api.call_tool.side_effect = [original, INFO]
        with patch.object(session.os, "write", side_effect=[OSError("disk full"), 0]):
            with self.assertRaises(host_session.ToolError) as caught:
                self.client.check_host()
            self.assertIs(caught.exception, original)
            self.assertIn("disk full", caught.exception.__notes__[0])
            with self.assertRaisesRegex(RuntimeError, "日志写入未确认"):
                self.client.check_host()
        self.assertEqual(self.api.call_tool.call_count, 2)
        self.assertEqual(self.client.log.read_bytes(), b"")

    def test_interrupt_while_logging_a_receipt_warns_without_repeating_the_request_or_write(self):
        write = os.write
        self.api.call_tool.return_value = {"changed": 1}
        for written in (False, True):
            def interrupt(fd, data):
                if written:
                    write(fd, data)
                raise KeyboardInterrupt()

            self.client.log = self.root / f"interrupt-{written}.jsonl"
            with self.subTest(written=written), patch.object(session.os, "write", side_effect=interrupt) as append:
                with self.assertRaises(KeyboardInterrupt) as caught:
                    self.client._call("sv_eval", args={"apply": True})
                self.assertRegex(caught.exception.__notes__[0], "sv_eval.*日志写入未确认.*核对宿主")
                append.assert_called_once()
                rows = self.client.log.read_bytes().splitlines()
                self.assertEqual([json.loads(row)["result"] for row in rows], [{"changed": 1}] if written else [])
        self.assertEqual(self.api.call_tool.call_count, 2)

    def test_interrupt_summarizing_a_reply_preserves_the_actual_result_or_host_error(self):
        result, error = {"changed": 1}, host_session.ToolError("已拒绝")
        self.api.call_tool.side_effect = [result, error]
        for reply in (result, str(error)):
            with patch.object(session, "_summary", side_effect=[{}, KeyboardInterrupt(), reply]) as summarize:
                with self.assertRaises(KeyboardInterrupt):
                    self.client._call("sv_eval", args={"apply": True})
                self.assertEqual(summarize.call_args_list[-2:], [call(reply), call(reply)])
        self.assertEqual(self.api.call_tool.call_count, 2)
        first, second = self.events()
        self.assertEqual(first["result"], result)
        self.assertNotIn("error", first)
        self.assertEqual(second["error"], str(error))
        self.assertNotIn("result", second)

    def test_pid_record_changed_during_log_preflight_stops_the_request(self):
        check = session._check_log
        self.api.call_tool.return_value = {"changed": 1}

        def replace(*args):
            result = check(*args)
            path = self.client.pid_file.with_suffix(".pid.json")
            path.write_text(json.dumps(dict(self.client.identity._asdict(), startedAt=999)))
            return result

        with patch.object(session, "_check_log", side_effect=replace), self.assertRaisesRegex(RuntimeError, "启动记录已变"):
            self.client._call("sv_eval", args={"apply": True})
        self.api.call_tool.assert_not_called()

    def test_log_is_checked_again_when_reconnecting_and_before_every_call(self):
        self.api.call_tool.return_value = INFO
        self.client.check_host()
        path = self.client.log
        another = session.Session(self.client.pid_file, path)
        another.check_host()
        self.assertEqual(len(self.events()), 2)
        alias = self.root / "alias.jsonl"
        alias.hardlink_to(path)
        with self.assertRaisesRegex(ValueError, "日志"):
            another.check_host()
        alias.unlink()
        path.write_bytes(b"other material\n")
        with self.assertRaisesRegex(ValueError, "日志"):
            another.check_host()
        self.api.call_tool.assert_called()
        self.assertEqual(self.api.call_tool.call_count, 2)
        self.assertEqual(path.read_bytes(), b"other material\n")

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

    def test_interrupt_before_a_receipt_is_assigned_still_indicates_uncertainty(self):
        with self.client.log.open("a+b") as stream, self.assertRaises(KeyboardInterrupt) as stop:
            try:
                raise KeyboardInterrupt()
            finally:
                self.client._record_receipt(stream, (), {"tool": "sv_eval"})
        self.assertIn("回执未确认", session.error_text(stop.exception))
        self.assertEqual(self.client.log.read_bytes(), b"")

    def test_status_failure_preserves_the_original_connection_error(self):
        self.api.call_tool.side_effect = ConnectionRefusedError("host unavailable")
        self.alive.side_effect = OSError("no diagnostics")
        with self.assertRaisesRegex(ConnectionRefusedError, "host unavailable") as failure:
            self.client.check_host()
        self.assertIn("no diagnostics", session.error_text(failure.exception))
        self.assertEqual(self.events()[-1]["error"], "host unavailable")
        self.api.call_tool.assert_called_once()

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

    def test_interrupted_large_edit_retains_the_explicit_apply_request_beyond_the_preview_prefix(self):
        args = {"targets": [{"value": "a"*2000}]}
        self.api.call_tool.side_effect = [INFO, {"undo": "initial"}, INFO, KeyboardInterrupt(), INFO, {}]
        with self.assertRaises(KeyboardInterrupt):
            self.client.edit(NOTES, args)
        self.client.lua(NOTES, {**args, "apply": False})
        preview, interrupted, explicit = [e for e in self.events() if e["tool"] == "sv_eval"]
        self.assertEqual(preview["args"], interrupted["args"])
        self.assertNotIn("requestedApply", preview)
        self.assertIs(interrupted["requestedApply"], True)
        self.assertIs(explicit["requestedApply"], False)
        self.assertEqual(interrupted["error"], "KeyboardInterrupt")
        self.assertNotIn("result", interrupted)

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
                "stepSeconds": 0.01, "output": groups.as_posix(), "returnUndo": True,
            }}),
        ])
        capture_phones.assert_called_once_with(groups, phones, call=self.client._call, expected_undo=None)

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
        self.api.call_tool.side_effect = [INFO, {"tracks": [{"name": "主唱 A"}]}, started(vocal), finished(vocal)]
        self.assertEqual(self.client.render(self.root, "take", bit_depth=32), {"主唱 A": vocal})
        self.api.call_tool.assert_any_call("sv_render", {
            "action": "start", "destination": str(self.root), "filename": "take", "bitDepth": 32,
        })
        self.assertEqual(self.api.call_tool.call_args_list[1], call("sv_project_overview", {}))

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
                self.api.call_tool.side_effect = [INFO, {"tracks": []}, started(mix), finished(mix)]
                _ = self.client.render(self.root, "take", channels=channels, sample_rate=rate)
                self.api.call_tool.assert_any_call("sv_render", {
                    "action": "start", "destination": str(self.root), "filename": "take", **expected,
                })

    def test_render_rejects_ambiguous_track_names_before_starting(self):
        for tracks in (["Lead A", "Lead_A"], ["Lead A", "LEAD_a"], ["Écho", "écho"],
                       ["mix"], ["MixDown"], ["mixdown"], ["MIXDOWN"]):
            with self.subTest(tracks=tracks), self.assertRaises(ValueError):
                self.client.render(self.root, "take", tracks=tracks)
        self.api.call_tool.assert_not_called()

    def test_implicit_selection_checks_ambiguous_names_before_starting(self):
        self.api.call_tool.side_effect = [INFO, {"tracks": [{"name": name} for name in ("Lead A", "lead_a")]}]
        with self.assertRaisesRegex(ValueError, "区分"):
            self.client.render(self.root, "take")
        self.assertEqual(self.api.call_tool.call_args_list, [
            call("sv_host_info", {}), call("sv_project_overview", {}),
        ])

    def test_disk_labels_restore_original_track_names_and_keep_the_mix_separate(self):
        vocal, stem, mix = (self.root / name for name in ("TAKE_Lead_A.wav", "take_mix.wav", "take_MIXDOWN.wav"))
        for path in (vocal, stem, mix):
            path.write_bytes(b"audio")
        self.api.call_tool.side_effect = [INFO, started(vocal, stem, mix), finished(mix, stem, vocal)]
        files = self.client.render(self.root, "take", tracks=["Lead a", "Mix"], mixdown=True)
        self.assertEqual(files, {"Lead a": vocal, "Mix": stem, "mix": mix})
        self.api.call_tool.assert_any_call("sv_render", {
            "action": "start", "destination": str(self.root), "filename": "take",
            "tracks": ["Lead a", "Mix"], "mixdown": True,
        })
        # With the mix explicitly disabled the same suffix can only name the stem.
        self.api.call_tool.side_effect = [INFO, started(mix), finished(mix)]
        self.assertEqual(self.client.render(self.root, "take", tracks=["mixdown"], mixdown=False),
                         {"mixdown": mix})

    def test_render_rejects_missing_or_empty_files_marked_written(self):
        (self.root / "empty_MixDown.wav").touch()
        for name in ("missing", "empty"):
            with self.subTest(name=name):
                output = self.root / f"{name}_MixDown.wav"
                self.api.call_tool.side_effect = [INFO, {"tracks": []}, started(output), finished(output)]
                with self.assertRaisesRegex(RuntimeError, "缺失或为空"):
                    self.client.render(self.root, name, mixdown=True)

    def test_render_rejects_unfinished_or_aborted_exports_even_if_files_exist(self):
        output = self.root / "take_MixDown.wav"
        output.write_bytes(b"partial")
        for done in (finished(output, written=False), finished(output, aborted=True)):
            with self.subTest(done=done):
                self.api.call_tool.side_effect = [INFO, {"tracks": []}, started(output), done]
                with self.assertRaises(RuntimeError):
                    self.client.render(self.root, "take", mixdown=True)

    def test_render_rejects_a_different_final_manifest(self):
        output = self.root / "take_MixDown.wav"
        other = self.root / "other_MixDown.wav"
        for path in (output, other):
            path.write_bytes(b"audio")
        self.api.call_tool.side_effect = [INFO, {"tracks": []}, started(output), finished(other)]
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
