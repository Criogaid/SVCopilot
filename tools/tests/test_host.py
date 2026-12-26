"""Offline checks for the PID file shared by tools.host start and stop."""

import io
import json
import subprocess
import unittest
from contextlib import redirect_stderr
from functools import cached_property
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from tools import host, host_session, sv_instances


class HostTests(unittest.TestCase):
    @cached_property
    def pid_file(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())) / "host.pid"

    @cached_property
    def api(self) -> Mock:
        return Mock(spec=host_session, ToolError=host_session.ToolError)

    @cached_property
    def alive(self) -> Mock:
        return Mock(return_value=True)

    def setUp(self):
        self.enterContext(patch.object(host, "host", self.api))
        self.enterContext(patch.object(host, "host_alive", self.alive))
        self.api.at_instance = host_session.at_instance
        self.identity = host.Identity(42, 31042, "agent", 123)
        self.process = SimpleNamespace(pid=42, sv_identity=self.identity)
        self.api.start_host.return_value = self.process, {"productVersion": "2.3.1.0"}
        self.api.call_tool.return_value = {"catalog": "ready"}
        self.live = self.enterContext(patch.object(sv_instances, "find", return_value=self.identity._asdict()))
        self.api.stop_host.return_value = 0
        self.api.close_owned.return_value = 0
        clock = self.enterContext(patch.object(host, "time"))
        clock.monotonic.side_effect = count()

    def test_start_refuses_a_running_host_without_replacing_its_pid(self):
        self.pid_file.write_text("41", encoding="ascii")
        with self.assertRaisesRegex(RuntimeError, "41.*仍在运行"):
            host.start(self.pid_file)
        self.alive.assert_called_once_with(41)
        self.api.start_host.assert_not_called()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "41")

    def test_start_removes_a_stale_pid_before_launch(self):
        self.pid_file.write_text("41", encoding="ascii")
        self.alive.return_value = False

        def launch(*, bind):
            self.assertFalse(bind)
            self.assertEqual(self.pid_file.read_bytes(), b"")
            return self.api.start_host.return_value

        self.api.start_host.side_effect = launch
        self.assertEqual(host.start(self.pid_file), {"pid": 42, "productVersion": "2.3.1.0"})
        self.alive.assert_called_once_with(41)
        self.api.start_host.assert_called_once()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "42")

    def test_start_records_pid_before_the_first_catalog_request(self):
        def catalog(_tool: str):
            self.assertEqual(self.pid_file.read_text(encoding="ascii"), "42")
            self.assertEqual(host.read_identity(self.pid_file), self.identity)
            if self.api.call_tool.call_count == 1:
                raise host_session.ToolError("No project window yet")
            return {"catalog": "ready"}

        self.api.call_tool.side_effect = catalog
        self.assertEqual(host.start(self.pid_file)["pid"], 42)
        self.assertEqual(self.api.call_tool.call_args_list, [call("sv_list_singers"), call("sv_list_singers")])
        self.api.start_host.assert_called_once()

    def test_start_keeps_pid_after_catalog_timeout(self):
        self.api.call_tool.return_value = {"catalog": "scanning"}
        with self.assertRaisesRegex(RuntimeError, "42.*声库"):
            host.start(self.pid_file)
        self.api.call_tool.assert_called_with("sv_list_singers")
        self.api.stop_host.assert_not_called()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "42")

    def test_stop_only_clears_the_record_of_an_exited_host(self):
        self.pid_file.write_text("41", encoding="ascii")
        self.alive.return_value = False
        self.assertFalse(host.stop(self.pid_file)["stopped"])
        self.alive.assert_called_once_with(41)
        self.api.use_instance.assert_not_called()
        self.api.stop_host.assert_not_called()
        self.assertFalse(self.pid_file.exists())

    def test_legacy_pid_is_not_permission_to_take_over_a_running_agent(self):
        self.pid_file.write_text("41", encoding="ascii")
        with self.assertRaisesRegex(RuntimeError, "41.*身份"):
            host.stop(self.pid_file)
        self.api.stop_host.assert_not_called()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "41")

    def test_stop_refuses_a_changed_instance_even_if_agent_and_pid_match(self):
        host.start(self.pid_file)
        for changed in ({"owner": "user"}, {"startedAt": 999}, {"port": 31041}):
            with self.subTest(change=changed):
                self.live.return_value = {**self.identity._asdict(), **changed}
                with self.assertRaises(ConnectionError):
                    host.stop(self.pid_file)
                self.api.stop_host.assert_not_called()
                self.assertEqual(host.read_identity(self.pid_file), self.identity)

    def test_stop_keeps_pid_when_the_host_does_not_exit(self):
        host.start(self.pid_file)
        self.api.stop_host.return_value = None
        with self.assertRaisesRegex(RuntimeError, "42.*没有正常退出"):
            host.stop(self.pid_file)
        self.api.stop_host.assert_called_once()
        self.assertEqual(host.read_identity(self.pid_file), self.identity)

    def test_stop_removes_pid_after_normal_exit(self):
        host.start(self.pid_file)
        self.assertEqual(host.stop(self.pid_file), {"pid": 42, "stopped": True})
        self.api.use_instance.assert_not_called()
        self.api.stop_host.assert_called_once()
        recorded, = self.api.stop_host.call_args.args
        self.assertIsInstance(recorded, host.Recorded)
        self.assertEqual(recorded.sv_identity, self.identity)
        self.assertFalse(self.pid_file.exists())
        self.assertFalse(self.pid_file.with_suffix(".pid.json").exists())

    def test_temporary_timeout_closes_its_own_process_not_a_recorded_pid(self):
        self.api.call_tool.return_value = {"catalog": "scanning"}
        with self.assertRaisesRegex(RuntimeError, "声库"), host.temporary(self.pid_file):
            self.fail("not ready")
        self.api.close_owned.assert_called_once_with(self.process)
        self.assertFalse(self.pid_file.exists())
        self.assertFalse(self.pid_file.with_suffix(".pid.json").exists())

    def test_temporary_never_replaces_an_unrelated_record(self):
        self.pid_file.write_bytes(b"41")
        with self.assertRaises(FileExistsError), host.temporary(self.pid_file):
            self.fail("record occupied")
        self.api.start_host.assert_not_called()
        self.api.close_owned.assert_not_called()
        self.assertEqual(self.pid_file.read_bytes(), b"41")

    def test_cleanup_preserves_a_replaced_identity_and_original_error(self):
        other = self.identity._replace(startedAt=500)
        with (redirect_stderr(io.StringIO()) as errors, self.assertRaisesRegex(RuntimeError, "render"),
              host.temporary(self.pid_file)):
            self.pid_file.with_suffix(".pid.json").write_text(json.dumps(other._asdict()))
            raise RuntimeError("render")
        self.api.close_owned.assert_called_once_with(self.process)
        self.assertIn("替换", errors.getvalue())
        self.assertEqual(host.read_identity(self.pid_file), other)

    def test_failed_identity_write_still_releases_only_the_child(self):
        with patch.object(host.json, "dump", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                host.start(self.pid_file)
        self.api.close_owned.assert_called_once_with(self.process)
        self.assertFalse(self.pid_file.exists())
        self.assertFalse(self.pid_file.with_suffix(".pid.json").exists())
        self.assertEqual(host.start(self.pid_file)["pid"], 42)

    def test_concurrent_lifecycle_cannot_stop_a_temporary_host(self):
        with host.temporary(self.pid_file):
            for operation in (host.stop, host.start):
                with self.assertRaises(OSError):
                    operation(self.pid_file)
            self.assertEqual(host.read_identity(self.pid_file), self.identity)
        self.api.stop_host.assert_not_called()
        self.api.close_owned.assert_called_once_with(self.process)
        self.assertFalse(self.pid_file.with_suffix(".pid.lock").exists())

    def test_stale_cleanup_checks_the_record_it_examined(self):
        self.pid_file.write_text("41")

        def replaced(_pid):
            self.pid_file.write_text("42")
            self.pid_file.with_suffix(".pid.json").write_text(json.dumps(self.identity._asdict()))
            return False

        self.alive.side_effect = replaced
        with self.assertRaisesRegex(RuntimeError, "替换"):
            host.stop(self.pid_file)
        self.assertEqual(host.read_identity(self.pid_file), self.identity)

    def test_recorded_has_no_forced_exit_and_wait_times_out(self):
        recorded = host.Recorded(self.identity)
        self.assertFalse(hasattr(recorded, "terminate"))
        self.assertFalse(hasattr(recorded, "kill"))
        with self.assertRaises(subprocess.TimeoutExpired):
            recorded.wait(timeout=1)
        self.alive.assert_called_with(42)
        self.alive.return_value = False
        self.assertEqual(recorded.wait(timeout=1), 0)
