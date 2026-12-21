"""Offline checks for selecting, starting and stopping hosts and replacing the loaded DLL."""

import hashlib
import io
import os
import subprocess
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import call, patch

from tools import host_session as host

USER = {"pid": 41, "port": 28766, "owner": "user", "url": "http://127.0.0.1:28766/mcp"}
AGENT = {"pid": 42, "port": 28769, "owner": "agent", "url": "http://127.0.0.1:28769/mcp"}


class HostSessionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.root), "TEMP": str(self.root)}))
        self.enterContext(patch.object(host, "HOST_EXE", str(self.root / host.HOST_IMAGE)))
        self.enterContext(patch.object(host, "MCP_URL", USER["url"]))
        self.enterContext(patch.object(host, "host_processes", return_value=[USER["pid"]]))
        self.live = self.enterContext(patch.object(host.sv_instances, "live_instances", return_value=[USER, AGENT]))
        self.popen = self.enterContext(patch.object(host.subprocess, "Popen"))
        self.process = self.popen.return_value
        self.process.pid = AGENT["pid"]
        self.process.poll.return_value = None
        self.call = self.enterContext(patch.object(host, "call_tool"))
        self.windows = self.enterContext(patch.object(host, "titled_windows", return_value=[]))

    def test_use_instance_selects_the_only_host(self):
        self.live.return_value = [AGENT]
        self.assertEqual(host.use_instance(), AGENT)
        self.assertEqual(host.MCP_URL, AGENT["url"])

    def test_use_instance_selects_by_pid(self):
        self.assertEqual(host.use_instance(42), AGENT)
        self.assertEqual(host.MCP_URL, AGENT["url"])
        with self.assertRaisesRegex(RuntimeError, "pid 99"):
            host.use_instance(99)
        self.assertEqual(host.MCP_URL, AGENT["url"])

    def test_use_instance_lists_choices_when_ambiguous(self):
        with self.assertRaisesRegex(RuntimeError, "pid 41.*pid 42"):
            host.use_instance()
        self.assertEqual(host.MCP_URL, USER["url"])

    def test_use_instance_requires_a_registered_host(self):
        self.live.return_value = []
        with self.assertRaisesRegex(RuntimeError, "no registered"):
            host.use_instance()

    def test_start_host_waits_for_its_own_registration_beside_a_user_host(self):
        self.live.side_effect = [[USER], [USER, AGENT]]

        def reply(name, timeout):
            self.assertEqual(name, "sv_host_info")
            self.assertEqual(host.MCP_URL, AGENT["url"])
            return {"pid": 42}

        self.call.side_effect = reply
        with patch("time.sleep"), patch.dict(os.environ, {"SVMCP_OWNER": "user"}):
            process, info = host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
        self.popen.assert_called_once()
        self.assertEqual(self.popen.call_args.kwargs["env"]["SVMCP_OWNER"], "agent")
        self.assertIs(process, self.process)
        self.assertEqual(info, {"pid": 42})
        self.assertEqual(host.MCP_URL, AGENT["url"])

    def test_start_host_rejects_a_different_pid_at_the_registered_port(self):
        self.call.return_value = {"pid": 41}
        with self.assertRaisesRegex(RuntimeError, "pid 41.*pid 42"):
            host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})

    def test_stop_host_leaves_a_timed_out_process_running(self):
        self.windows.return_value = [123]
        self.call.side_effect = [{"pid": 42}, {}]
        self.process.wait.side_effect = subprocess.TimeoutExpired("fake host", 2)
        with patch("ctypes.windll", create=True) as libraries, redirect_stderr(io.StringIO()) as errors:
            self.assertIsNone(host.stop_host(self.process, close_seconds=2))
        self.assertEqual(self.call.call_args_list, [
            call("sv_host_info", timeout=10),
            call("sv_save_project", {"path": str(self.root / "sv2-host-session-exit.svp"), "overwrite": True},
                 timeout=30),
        ])
        self.windows.assert_called_once_with(42)
        self.assertEqual(libraries.user32.SendMessageTimeoutW.call_args.args[:2], (123, 0x0011))  # WM_QUERYENDSESSION
        self.process.wait.assert_called_once_with(timeout=2)
        self.process.terminate.assert_not_called()
        self.process.kill.assert_not_called()
        self.assertIn("pid 42", errors.getvalue())
        self.assertIn("left running", errors.getvalue())

    def test_stop_host_does_not_save_another_hosts_project(self):
        self.call.return_value = {"pid": 41}
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(host.stop_host(self.process))
        self.call.assert_called_once_with("sv_host_info", timeout=10)
        self.process.terminate.assert_not_called()
        self.process.kill.assert_not_called()

    def test_install_dll_renames_the_loaded_copy_and_tolerates_a_locked_backup(self):
        source = self.root / "build.dll"
        source.write_bytes(b"new build")
        target = self.root / "dwmapi.dll"
        target.write_bytes(b"loaded build")
        with (patch("os.replace", wraps=os.replace) as rename,
              patch.object(Path, "unlink", autospec=True, side_effect=PermissionError) as unlink):
            digest = host.install_dll(source)
        backup, = self.root.glob("dwmapi.dll.old-*")
        rename.assert_called_once_with(target, backup)
        unlink.assert_called_once_with(backup)
        self.assertEqual(backup.read_bytes(), b"loaded build")
        self.assertEqual(target.read_bytes(), source.read_bytes())
        self.assertEqual(digest, hashlib.sha256(source.read_bytes()).hexdigest())
