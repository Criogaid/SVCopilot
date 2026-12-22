"""Offline checks for the PID file shared by tools.host start and stop."""

import subprocess
import unittest
from functools import cached_property
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from tools import host, host_session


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
        self.api.start_host.return_value = SimpleNamespace(pid=42), {"productVersion": "2.3.1.0"}
        self.api.call_tool.return_value = {"catalog": "ready"}
        self.api.use_instance.return_value = {"owner": "agent"}
        self.api.stop_host.return_value = 0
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

        def launch():
            self.assertFalse(self.pid_file.exists())
            return self.api.start_host.return_value

        self.api.start_host.side_effect = launch
        self.assertEqual(host.start(self.pid_file), {"pid": 42, "productVersion": "2.3.1.0"})
        self.alive.assert_called_once_with(41)
        self.api.start_host.assert_called_once()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "42")

    def test_start_records_pid_before_the_first_catalog_request(self):
        def catalog(_tool: str):
            self.assertEqual(self.pid_file.read_text(encoding="ascii"), "42")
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

    def test_stop_refuses_a_pid_now_owned_by_the_user(self):
        self.pid_file.write_text("41", encoding="ascii")
        self.api.use_instance.return_value = {"owner": "user"}
        with self.assertRaisesRegex(RuntimeError, "41.*用户"):
            host.stop(self.pid_file)
        self.api.use_instance.assert_called_once_with(41)
        self.api.stop_host.assert_not_called()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "41")

    def test_stop_keeps_pid_when_the_host_does_not_exit(self):
        self.pid_file.write_text("41", encoding="ascii")
        self.api.stop_host.return_value = None
        with self.assertRaisesRegex(RuntimeError, "41.*没有正常退出"):
            host.stop(self.pid_file)
        self.api.stop_host.assert_called_once()
        self.assertEqual(self.pid_file.read_text(encoding="ascii"), "41")

    def test_stop_removes_pid_after_normal_exit(self):
        self.pid_file.write_text("41", encoding="ascii")
        self.assertEqual(host.stop(self.pid_file), {"pid": 41, "stopped": True})
        self.api.use_instance.assert_called_once_with(41)
        self.api.stop_host.assert_called_once()
        recorded, = self.api.stop_host.call_args.args
        self.assertIsInstance(recorded, host.Recorded)
        self.assertEqual(recorded.pid, 41)
        self.assertFalse(self.pid_file.exists())

    def test_recorded_has_no_forced_exit_and_wait_times_out(self):
        recorded = host.Recorded(41)
        self.assertFalse(hasattr(recorded, "terminate"))
        self.assertFalse(hasattr(recorded, "kill"))
        with self.assertRaises(subprocess.TimeoutExpired):
            recorded.wait(timeout=1)
        self.alive.assert_called_with(41)
        self.alive.return_value = False
        self.assertEqual(recorded.wait(timeout=1), 0)
