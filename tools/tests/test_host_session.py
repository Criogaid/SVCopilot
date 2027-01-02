"""Offline checks for selecting, starting and stopping hosts and replacing the loaded DLL."""

import hashlib
import io
import json
import os
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr
from contextvars import Context, ContextVar, copy_context
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import ANY, Mock, call, patch

from tools import host_session as host

USER = {"pid": 41, "port": 28766, "owner": "user", "startedAt": 11, "url": "http://127.0.0.1:28766/mcp"}
AGENT = {"pid": 42, "port": 28769, "owner": "agent", "startedAt": 22, "url": "http://127.0.0.1:28769/mcp"}


class ToolCallTests(unittest.TestCase):
    def test_exit_saves_only_on_the_child_and_restores_the_callers_target(self):
        calls = []

        def respond(request, timeout):
            name = json.loads(request.data)["params"]["name"]
            calls.append((request.full_url, name))
            info = AGENT if request.full_url == AGENT["url"] else USER
            return io.BytesIO(json.dumps({"result": {"isError": False,
                                                     "content": [{"text": json.dumps(info)}]}}).encode())

        child = Mock(pid=42, sv_identity=host.sv_instances.Identity.from_entry(AGENT))
        child.poll.return_value = None
        with (patch.object(host.sv_instances, "live_instances", return_value=[USER, AGENT]),
              patch.object(host, "MCP_URL", USER["url"]), patch.object(host, "titled_windows", return_value=[]),
              patch.object(host, "_default", ContextVar("default", default=None)),
              patch("urllib.request.urlopen", side_effect=respond), redirect_stderr(io.StringIO())):
            host.use_instance(41)
            self.assertIsNone(host.stop_host(child))
            host.call_tool("sv_host_info")
        self.assertEqual(calls, [(AGENT["url"], "sv_host_info"), (AGENT["url"], "sv_save_project"),
                                 (USER["url"], "sv_host_info")])

    def test_unbound_worker_never_guesses_a_host_and_explicit_context_survives_handoff(self):
        with (patch.object(host.sv_instances, "live_instances", return_value=[USER, AGENT]),
              patch("urllib.request.urlopen") as send, patch.object(host, "MCP_URL", USER["url"]),
              patch.object(host, "_default", ContextVar("default", default=None)), ThreadPoolExecutor(1) as pool):
            send.return_value.__enter__.return_value.read.return_value = b"{}"
            host.use_instance(42)
            with self.assertRaisesRegex(RuntimeError, "绑定"):
                pool.submit(Context().run, host.rpc, "ping").result(timeout=5)
            send.assert_not_called()
            worker = copy_context()
            host.use_instance(41)
            pool.submit(worker.run, host.rpc, "ping").result(timeout=5)
            self.assertEqual(send.call_args.args[0].full_url, AGENT["url"])
            host.rpc("ping")
            self.assertEqual(send.call_args.args[0].full_url, USER["url"])

    def test_synth_changes_timeout_allows_for_synthesis_and_readback(self):
        reply = {"result": {"isError": False, "content": [{"text": "{}"}]}}
        with patch.object(host, "rpc", return_value=reply) as rpc:
            host.call_tool("sv_synth_changes", {"action": "mark"})
        rpc.assert_called_once_with("tools/call", {"name": "sv_synth_changes", "arguments": {"action": "mark"}}, 280)


class HostSessionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(self.root), "TEMP": str(self.root)}))
        self.enterContext(patch.object(host, "HOST_EXE", str(self.root / host.HOST_IMAGE)))
        self.enterContext(patch.object(host, "MCP_URL", USER["url"]))
        self.enterContext(patch.object(host, "_default", ContextVar("default", default=None)))
        self.processes = self.enterContext(patch.object(host, "host_processes", return_value=[USER["pid"]]))
        self.live = self.enterContext(patch.object(host.sv_instances, "live_instances", return_value=[USER, AGENT]))
        self.popen = self.enterContext(patch.object(host.subprocess, "Popen"))
        self.process = self.popen.return_value
        self.process.pid = AGENT["pid"]
        self.process.sv_identity = host.sv_instances.Identity.from_entry(AGENT)
        self.process.poll.return_value = None
        self.call = self.enterContext(patch.object(host, "call_tool"))
        self.windows = self.enterContext(patch.object(host, "titled_windows", return_value=[]))

    def test_default_crash_directory_is_in_the_repository_cache(self):
        expected = Path(__file__).resolve().parents[2] / ".cache/crash"
        self.assertEqual(Path(host.CRASH_DIR), expected)
        self.call.return_value = {"pid": AGENT["pid"]}
        with patch.object(os, "makedirs") as mkdir:
            host.start_host()
        mkdir.assert_called_once_with(str(expected), exist_ok=True)
        self.assertEqual(self.popen.call_args.kwargs["env"]["SVMCP_CRASH_DIR"], str(expected))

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
            self.assertEqual(host._bound.get().url, AGENT["url"])
            self.assertEqual(host.MCP_URL, USER["url"])
            return {"pid": 42}

        self.call.side_effect = reply
        with patch("time.sleep"), patch.dict(os.environ, {"SVMCP_OWNER": "user"}):
            process, info = host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
        self.popen.assert_called_once()
        self.assertEqual(self.popen.call_args.kwargs["env"]["SVMCP_OWNER"], "agent")
        self.assertIs(process, self.process)
        self.assertEqual(info, {"pid": 42})
        self.assertEqual(host.MCP_URL, AGENT["url"])

    def test_start_host_never_binds_a_mismatched_endpoint_before_stopping_its_child(self):
        self.call.return_value = {"pid": 41}

        def stop(process):
            self.assertIs(process, self.process)
            self.assertEqual(host.MCP_URL, USER["url"])
            self.assertIsNone(process.sv_identity)

        with patch.object(host, "stop_host", side_effect=stop) as stop_host:
            with self.assertRaisesRegex(RuntimeError, "pid 41.*pid 42"):
                host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
        stop_host.assert_called_once()
        self.call.assert_called_once_with("sv_host_info", timeout=40)

    def test_registration_error_only_closes_own_child_without_saving(self):
        error = OSError("registration failed")
        self.live.side_effect = error
        self.windows.return_value = [123]
        self.process.wait.return_value = 0
        with patch("ctypes.windll", create=True), self.assertRaises(OSError) as caught:
            host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
        self.assertIs(caught.exception, error)
        self.call.assert_not_called()
        self.windows.assert_called_once_with(42)
        self.process.wait.assert_called_once()

    def test_startup_error_survives_cleanup_error(self):
        self.live.side_effect = ValueError("registration failed")
        with (patch.object(host, "stop_host", side_effect=OSError("no window")) as close,
              redirect_stderr(io.StringIO()) as errors, self.assertRaisesRegex(ValueError, "registration failed")):
            host.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
        close.assert_called_once_with(self.process)
        self.assertIn("no window", errors.getvalue())
        self.assertIn("42", errors.getvalue())

    def test_stopping_rejects_a_reused_agent_pid(self):
        self.live.return_value = [dict(AGENT, startedAt=99)]
        with self.assertRaises(ConnectionError):
            host.stop_host(self.process)
        self.windows.assert_not_called()
        self.call.assert_not_called()

    def test_stop_host_waits_for_the_project_before_saving_and_requesting_exit(self):
        pending = {"pid": 42, "project": None}
        ready = {"pid": 42, "project": {"modified": False}}
        self.call.side_effect = [pending, pending, ready, {}]
        self.windows.return_value = [123]
        self.process.wait.return_value = 7
        with patch("time.sleep") as sleep, patch("ctypes.windll", create=True) as libraries:
            events = Mock()
            events.attach_mock(self.call, "tool")
            events.attach_mock(sleep, "sleep")
            events.attach_mock(libraries.user32.SendMessageTimeoutW, "send")
            self.assertEqual(host.stop_host(self.process), 7)
        self.assertEqual(events.mock_calls, [
            call.tool("sv_host_info", timeout=10),
            call.sleep(0.5),
            call.tool("sv_host_info", timeout=10),
            call.sleep(0.5),
            call.tool("sv_host_info", timeout=10),
            call.tool("sv_save_project", ANY, timeout=30),
            call.send(123, 0x0011, ANY, ANY, ANY, ANY, ANY),  # WM_QUERYENDSESSION
        ])

    def test_stop_host_attempts_to_save_when_the_project_wait_expires(self):
        pending = {"pid": 42, "project": None}
        self.call.side_effect = [pending, pending, pending, {}]

        def advance(seconds: float) -> None:
            clock.monotonic.return_value += seconds

        with patch.object(host, "time") as clock, redirect_stderr(io.StringIO()):
            clock.monotonic.return_value = 10
            clock.sleep.side_effect = advance
            self.assertIsNone(host.stop_host(self.process, close_seconds=1))
        self.assertEqual(clock.sleep.call_args_list, [call(0.5), call(0.5)])
        self.assertEqual(self.call.call_args_list, [call("sv_host_info", timeout=10)] * 3 + [
            call("sv_save_project", ANY, timeout=30),
        ])

    def test_stop_host_skips_save_if_the_pid_changes_while_waiting_for_the_project(self):
        self.call.side_effect = [{"pid": 42, "project": None}, {"pid": 41, "project": None}]
        with patch("time.sleep") as sleep, redirect_stderr(io.StringIO()):
            self.assertIsNone(host.stop_host(self.process))
        sleep.assert_called_once_with(0.5)
        self.assertEqual(self.call.call_args_list, [call("sv_host_info", timeout=10)] * 2)

    def test_stop_host_leaves_a_timed_out_process_running(self):
        self.windows.return_value = [123]
        self.call.side_effect = [{"pid": 42}, {}]
        self.process.wait.side_effect = subprocess.TimeoutExpired("fake host", 2)
        with patch("ctypes.windll", create=True) as libraries, redirect_stderr(io.StringIO()) as errors:
            self.assertIsNone(host.stop_host(self.process, close_seconds=2))
        self.assertEqual(self.call.call_args_list, [
            call("sv_host_info", timeout=10),
            call("sv_save_project", {"path": str(self.root / "sv2-host-session-exit-42.svp"), "overwrite": True},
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
        self.windows.assert_not_called()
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

    def test_install_dll_removes_partial_copy_and_restores_the_loaded_dll(self):
        source = self.root / "build.dll"
        source.write_bytes(b"new build")
        target = self.root / "dwmapi.dll"
        target.write_bytes(b"loaded build")
        failure = OSError("copy interrupted")

        def partial_copy(src, dst):
            self.assertFalse(dst.exists())
            dst.write_bytes(src.read_bytes()[:3])
            raise failure

        with (patch("shutil.copyfile", side_effect=partial_copy),
              patch.object(Path, "unlink", autospec=True, side_effect=Path.unlink) as unlink,
              self.assertRaises(OSError) as raised):
            host.install_dll(source)
        self.assertIs(raised.exception, failure)
        unlink.assert_called_once_with(target)
        self.assertEqual(target.read_bytes(), b"loaded build")
        self.assertEqual(list(self.root.glob("dwmapi.dll.old-*")), [])

    def test_install_dll_propagates_copy_error_without_renaming_when_no_host_runs(self):
        self.processes.return_value = []
        target = self.root / "dwmapi.dll"
        target.write_bytes(b"previous build")
        with patch("os.replace", wraps=os.replace) as rename, self.assertRaises(FileNotFoundError):
            host.install_dll(self.root / "missing.dll")
        rename.assert_not_called()
        self.assertEqual(target.read_bytes(), b"previous build")
