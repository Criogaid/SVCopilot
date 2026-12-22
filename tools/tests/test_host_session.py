"""Offline checks for tools/host_session.py: dual-process discovery, ownership, DLL copy, and no mouse/keyboard."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from email.message import Message
from functools import cached_property
from pathlib import Path
from unittest.mock import MagicMock, Mock, call, patch
from urllib.error import HTTPError

from tools import host_session


SESSION_ID = "ab" * 16
USER = {"pid": 303, "owner": "user", "port": 28761, "url": "http://127.0.0.1:28761/mcp"}
AGENT = {"pid": 202, "owner": "agent", "port": 28762, "url": "http://127.0.0.1:28762/mcp",
         "sessionId": SESSION_ID}


class ManagedFixture:
    def __init__(self, case: unittest.TestCase):
        self.root = Path(case.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.exe = self.root / host_session.HOST_IMAGE
        case.enterContext(patch.object(host_session, "HOST_EXE", str(self.exe)))
        case.enterContext(patch.object(host_session, "_selected_entry", None))
        self.token_hex = case.enterContext(patch.object(host_session.secrets, "token_hex", return_value=SESSION_ID))
        case.enterContext(patch.object(host_session, "_image_name", return_value=host_session.ENGINE_IMAGE))
        self.launcher = Mock(pid=101, mcp_pid=101, _mcp_entry=None, returncode=None)
        self.launcher.poll.return_value = None
        self.launch = case.enterContext(patch.object(host_session, "_HostProcess", return_value=self.launcher))
        self.live = case.enterContext(patch.object(host_session.sv_instances, "live_instances", return_value=[USER, AGENT]))
        self.find = case.enterContext(patch.object(host_session.sv_instances, "find", return_value=AGENT))
        self.info = {"pid": AGENT["pid"], "port": AGENT["port"], "owner": "agent",
                     "executable": str(self.root / host_session.ENGINE_IMAGE)}
        self.call_tool = case.enterContext(patch.object(host_session, "call_tool", return_value=self.info))
        self.windows = case.enterContext(patch.object(host_session, "titled_windows", return_value=[123]))
        self.close = case.enterContext(patch.object(host_session, "_request_close", return_value=True))


class ManagedHostTests(unittest.TestCase):
    @cached_property
    def fixture(self):
        return ManagedFixture(self)

    def setUp(self):
        _ = self.fixture

    def start(self):
        return host_session.start_host(extra_env={"SVMCP_CRASH_DIR": "", "SVMCP_OWNER": "user",
                                                 "SVMCP_SESSION_ID": "caller-value"},
                                       arguments=("--test",), startup_seconds=2)

    def test_selects_by_pid_and_requires_disambiguation(self):
        with self.assertRaisesRegex(RuntimeError, "pid 303.*pid 202"):
            host_session.use_instance()
        self.assertEqual(host_session.current_url(), USER["url"])
        self.assertEqual(host_session.use_instance(202), AGENT)
        self.assertEqual(self.fixture.find.call_args_list, [call(202)] * 3)
        self.assertEqual(host_session.current_url(), AGENT["url"])
        self.fixture.find.return_value = None
        with self.assertRaisesRegex(RuntimeError, "pid 999"):
            host_session.use_instance(999)
        self.assertEqual(host_session.current_url(), AGENT["url"])
        self.fixture.live.return_value = [USER]
        self.fixture.find.return_value = USER
        self.fixture.call_tool.return_value = USER
        self.assertEqual(host_session.use_instance(), USER)

    def test_start_uses_session_id_to_find_engine_beside_existing_hosts(self):
        unrelated = {**AGENT, "pid": self.fixture.launcher.pid, "sessionId": "cd" * 16}
        self.fixture.live.side_effect = [[USER, unrelated], [USER, unrelated, AGENT]]
        self.fixture.call_tool.side_effect = lambda *args, **kwargs: self.fixture.info if kwargs["url"] == AGENT["url"] else {}
        with patch.object(host_session.time, "sleep"):
            self.assertEqual(self.start(), (self.fixture.launcher, self.fixture.info))
        executable, arguments, env = self.fixture.launch.call_args.args
        self.assertEqual(executable, str(self.fixture.exe))
        self.assertEqual(arguments, ("--test",))
        self.assertEqual(env["SVMCP_OWNER"], "agent")
        self.assertEqual(env["SVMCP_SESSION_ID"], SESSION_ID)
        self.fixture.token_hex.assert_called_once_with(16)
        self.assertEqual(self.fixture.launcher.mcp_pid, 202)
        self.assertEqual(host_session.current_url(), AGENT["url"])
        self.assertEqual(host_session._selected_entry, AGENT)
        self.assertEqual(self.fixture.call_tool.call_args.kwargs["expected_pid"], 202)

    def test_start_accepts_verified_launcher_registration(self):
        self.fixture.live.return_value = [USER, {**AGENT, "pid": self.fixture.launcher.pid}]
        self.fixture.find.return_value = self.fixture.live.return_value[-1]
        self.fixture.call_tool.return_value = {**self.fixture.info, "pid": self.fixture.launcher.pid, "executable": str(self.fixture.exe)}
        _, info = self.start()
        self.assertEqual(info["pid"], self.fixture.launcher.pid)

    def test_start_rejects_mismatch_and_only_checks_launcher_window(self):
        self.fixture.windows.return_value = []
        for changes in ({"pid": USER["pid"]}, {"owner": "user"}, {"port": USER["port"]},
                        {"executable": str(self.fixture.root / "other" / host_session.ENGINE_IMAGE)}):
            with self.subTest(changes=changes):
                self.fixture.call_tool.return_value = {**self.fixture.info, **changes}
                with redirect_stderr(io.StringIO()) as errors, self.assertRaisesRegex(RuntimeError, "identity mismatch"):
                    self.start()
                self.assertIn("launcher pid 101", errors.getvalue())
                self.assertEqual(self.fixture.launcher.mcp_pid, self.fixture.launcher.pid)
                self.assertIsNone(self.fixture.launcher._mcp_entry)
                self.assertEqual(host_session.current_url(), USER["url"])
        self.assertEqual(self.fixture.windows.call_args_list, [call(self.fixture.launcher.pid)] * 4)
        self.fixture.close.assert_not_called()
        self.fixture.launcher.terminate.assert_not_called()

    def test_start_timeout_tries_normal_close_of_active_launcher_only(self):
        self.fixture.live.return_value = [USER]
        with patch.object(host_session.time, "monotonic", side_effect=[0, 0, 2, 2]), \
             redirect_stderr(io.StringIO()), self.assertRaisesRegex(RuntimeError, "did not become ready"):
            self.start()
        self.fixture.call_tool.assert_not_called()
        self.fixture.close.assert_called_once_with(123, self.fixture.launcher.pid)
        self.fixture.launcher.wait.assert_called_once_with(timeout=5)
        self.fixture.launcher.terminate.assert_not_called()

    def test_failed_start_does_not_close_a_window_if_launcher_exits_during_lookup(self):
        self.fixture.call_tool.return_value = {**self.fixture.info, "pid": USER["pid"]}
        self.fixture.launcher.poll.side_effect = [None, 0]
        with redirect_stderr(io.StringIO()), self.assertRaisesRegex(RuntimeError, "identity mismatch"):
            self.start()
        self.fixture.windows.assert_called_once_with(self.fixture.launcher.pid)
        self.fixture.close.assert_not_called()

    def test_start_rejects_extra_windows_on_verified_instance(self):
        self.fixture.call_tool.return_value = {**self.fixture.info, "window": {"otherWindows": 1}}
        with patch.object(host_session, "stop_host") as stop, self.assertRaisesRegex(RuntimeError, "extra window"):
            self.start()
        stop.assert_called_once_with(self.fixture.launcher)
        self.assertEqual(self.fixture.launcher.mcp_pid, AGENT["pid"])
        self.assertEqual(host_session.current_url(), USER["url"])

    def test_stop_uses_owned_endpoint_even_when_selection_changes_mid_shutdown(self):
        self.start()
        self.fixture.call_tool.reset_mock()
        original = self.fixture.root / "user.svp"
        original.write_bytes(b"user project")

        def reply(name, arguments=None, *, timeout, url, expected_pid=None):
            if url == USER["url"]:
                self.assertEqual(name, "sv_host_info")
                return USER
            if name == "sv_host_info":
                if host_session.current_url() != USER["url"]:
                    self.fixture.find.return_value = USER
                    host_session.use_instance(USER["pid"])
                    self.fixture.find.return_value = AGENT
                return self.fixture.info
            return {}

        self.fixture.call_tool.side_effect = reply

        def close(window, pid):
            self.fixture.launcher.poll.return_value = self.fixture.launcher.returncode = 0
            return True

        self.fixture.close.side_effect = close
        with patch.dict(os.environ, {"TEMP": str(self.fixture.root)}), \
             patch.object(host_session.sv_instances, "host_alive", return_value=False):
            self.assertEqual(host_session.stop_host(self.fixture.launcher), 0)
        temp_save = self.fixture.root / f"sv1-host-session-exit-{SESSION_ID}.svp"
        self.assertEqual(self.fixture.call_tool.call_args_list, [
            call("sv_host_info", None, timeout=10, url=AGENT["url"], expected_pid=202),
            call("sv_host_info", timeout=10, url=USER["url"], expected_pid=USER["pid"]),
            call("sv_render", {"action": "abort"}, timeout=5, url=AGENT["url"], expected_pid=202),
            call("sv_render", {"action": "status"}, timeout=5, url=AGENT["url"], expected_pid=202),
            call("sv_host_info", None, timeout=10, url=AGENT["url"], expected_pid=202),
            call("sv_save_project", {"path": str(temp_save), "overwrite": True}, timeout=30,
                 url=AGENT["url"], expected_pid=202),
        ])
        self.fixture.close.assert_called_once_with(123, AGENT["pid"])
        self.assertEqual(host_session.current_url(), USER["url"])
        self.assertEqual(original.read_bytes(), b"user project")

    def test_stop_leaves_host_running_after_timeout(self):
        self.start()
        with redirect_stderr(io.StringIO()) as errors:
            self.assertIsNone(host_session.stop_host(self.fixture.launcher, close_seconds=0))
        self.fixture.close.assert_called_once_with(123, AGENT["pid"])
        self.fixture.launcher.terminate.assert_not_called()
        self.fixture.launcher.kill.assert_not_called()
        self.assertIn("pid 202 left running", errors.getvalue())

    def test_stop_does_not_touch_window_or_project_if_registered_endpoint_changes(self):
        self.start()
        self.fixture.call_tool.reset_mock()
        self.fixture.call_tool.return_value = {**self.fixture.info, "pid": USER["pid"]}
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(host_session.stop_host(self.fixture.launcher))
        self.fixture.call_tool.assert_called_once_with("sv_host_info", None, timeout=10, url=AGENT["url"], expected_pid=202)
        self.fixture.windows.assert_not_called()
        self.fixture.close.assert_not_called()

    def test_stop_rechecks_registration_before_abort(self):
        self.start()
        self.fixture.call_tool.reset_mock()
        self.fixture.find.side_effect = [AGENT, None, None]
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(host_session.stop_host(self.fixture.launcher))
        self.fixture.call_tool.assert_called_once_with("sv_host_info", None, timeout=10, url=AGENT["url"], expected_pid=202)
        self.fixture.close.assert_not_called()


    def test_stop_checks_endpoint_again_before_saving(self):
        self.start()
        self.fixture.call_tool.reset_mock()
        self.fixture.call_tool.side_effect = [self.fixture.info, {}, {}, {**self.fixture.info, "pid": USER["pid"]}]
        with redirect_stderr(io.StringIO()):
            self.assertIsNone(host_session.stop_host(self.fixture.launcher))
        self.assertEqual([item.args[0] for item in self.fixture.call_tool.call_args_list],
                         ["sv_host_info", "sv_render", "sv_render", "sv_host_info"])
        self.fixture.close.assert_not_called()


class RoutingFixture:
    def __init__(self, case: unittest.TestCase):
        case.enterContext(patch.object(host_session, "_selected_entry", None))
        self.registrations = {USER["pid"]: USER, AGENT["pid"]: AGENT}
        self.find = case.enterContext(patch.object(host_session.sv_instances, "find", side_effect=self.registrations.get))
        self.http = case.enterContext(patch.object(host_session, "_http_rpc"))


class RoutingTests(unittest.TestCase):
    @cached_property
    def fixture(self):
        return RoutingFixture(self)

    def setUp(self):
        _ = self.fixture

    def reply(self, info):
        self.fixture.http.return_value = {"result": {"isError": False, "content": [{"text": json.dumps(info)}]}}

    def test_use_instance_rejects_wrong_pid_or_port_and_keeps_previous_selection(self):
        self.reply(USER)
        host_session.use_instance(USER["pid"])
        for info in ({**AGENT, "pid": USER["pid"]}, {**AGENT, "port": USER["port"]}):
            with self.subTest(info=info):
                self.reply(info)
                with self.assertRaisesRegex(host_session.ToolError, "identity mismatch"):
                    host_session.use_instance(AGENT["pid"])
                self.assertEqual(host_session.current_url(), USER["url"])
                self.assertEqual(host_session._selected_entry, USER)

    def test_stale_selection_refuses_before_any_http_and_can_be_replaced(self):
        self.reply(AGENT)
        selected = host_session.use_instance(AGENT["pid"])
        self.assertEqual(selected, AGENT)
        for replacement in (None, {**AGENT, "sessionId": "cd" * 16}):
            with self.subTest(replacement=replacement):
                if replacement is None:
                    self.fixture.registrations.pop(AGENT["pid"])
                else:
                    self.fixture.registrations[AGENT["pid"]] = replacement
                self.fixture.http.reset_mock()
                with self.assertRaisesRegex(host_session.ToolError, "registration changed"):
                    host_session.call_tool("sv_save_project", {"path": "user.svp"})
                self.fixture.http.assert_not_called()
        self.reply(USER)
        host_session.use_instance(USER["pid"])
        self.assertEqual(host_session.call_tool("sv_host_info"), USER)

    def test_default_rpc_carries_expected_pid_without_an_extra_info_request(self):
        self.reply(AGENT)
        host_session.use_instance(AGENT["pid"])
        self.fixture.http.reset_mock()
        mismatch = HTTPError(str(AGENT["url"]), 409, "PID mismatch", Message(), io.BytesIO())
        self.addCleanup(mismatch.close)
        self.fixture.http.side_effect = mismatch
        with self.assertRaises(HTTPError):
            host_session.call_tool("sv_render", {"action": "abort"})
        self.fixture.http.assert_called_once_with(AGENT["url"], "tools/call",
                                         {"name": "sv_render", "arguments": {"action": "abort"}},
                                         420, expected_pid=202)

    def test_write_keeps_its_captured_target_during_reselection(self):
        self.reply(AGENT)
        host_session.use_instance(AGENT["pid"])
        self.fixture.http.reset_mock()
        agent_pid = AGENT["pid"]
        user_pid = USER["pid"]

        def find(pid):
            if pid == agent_pid:
                self.reply(USER)
                host_session.use_instance(user_pid)
            return self.fixture.registrations.get(pid)

        self.fixture.find.side_effect = find
        host_session.call_tool("sv_save_project", {"path": "agent.svp"})
        self.assertEqual(self.fixture.http.call_args_list, [
            call(USER["url"], "tools/call", {"name": "sv_host_info", "arguments": {}}, 10, expected_pid=user_pid),
            call(AGENT["url"], "tools/call", {"name": "sv_save_project", "arguments": {"path": "agent.svp"}},
                 60, expected_pid=agent_pid),
        ])
        self.assertEqual(host_session.current_url(), USER["url"])


class HostSessionTests(unittest.TestCase):
    def test_default_http_endpoint_and_pinned_call_timeouts(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"result": {"content": [{"text": '{}'}], "isError": False}}).encode()
        with patch.object(host_session.urllib.request, "urlopen", return_value=response) as open_url:
            host_session.call_tool("sv_host_info")
            self.assertEqual(open_url.call_args.args[0].full_url, USER["url"])
            self.assertIsNone(open_url.call_args.args[0].get_header("X-sv1-pid"))
            for tool in ("sv_render", "sv_open_project"):
                host_session.call_tool(tool, url=AGENT["url"], expected_pid=AGENT["pid"])
                self.assertEqual(open_url.call_args.args[0].full_url, AGENT["url"])
                self.assertEqual(open_url.call_args.args[0].get_header("X-sv1-pid"), "202")
                self.assertGreaterEqual(open_url.call_args.kwargs["timeout"], 420)

    def test_host_processes_includes_launcher_and_engine(self):
        csv_out = (
            '"System Idle Process","0","Services","0","8 K"\n'
            '"synthv-flat.exe","101","Console","1","20,000 K"\n'
            '"synthv-studio.mz","202","Console","1","500,000 K"\n'
            '"notepad.exe","303","Console","1","10,000 K"\n'
        )
        completed = Mock(stdout=csv_out)
        with patch.object(host_session.subprocess, "run", return_value=completed):
            self.assertEqual(host_session.host_processes(), [101, 202])

    def test_owns_mcp_accepts_launcher_or_engine_pid(self):
        host = Mock(pid=101, mcp_pid=202)
        self.assertTrue(host_session.owns_mcp(host, 101))
        self.assertTrue(host_session.owns_mcp(host, 202))
        self.assertFalse(host_session.owns_mcp(host, 999))

    def test_install_dll_skips_copy_when_hash_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "local.dll"
            dst = root / "dwmapi.dll"
            src.write_bytes(b"identical-dll")
            dst.write_bytes(b"identical-dll")
            expected = hashlib.sha256(b"identical-dll").hexdigest()
            with patch.object(host_session, "HOST_EXE", str(root / "synthv-flat.exe")), \
                 patch.object(host_session, "other_host_running") as running, \
                 patch.object(host_session.subprocess, "run") as run:
                self.assertEqual(host_session.install_dll(src), expected)
                running.assert_not_called()
                run.assert_not_called()

    def test_install_dll_leaves_loaded_backup_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            src = root / "local.dll"
            dst = root / "dwmapi.dll"
            src.write_bytes(b"next build")
            dst.write_bytes(b"loaded build")
            unlink = Path.unlink

            def locked(path, **kwargs):
                if ".old-" in path.name:
                    raise PermissionError("DLL is mapped by a running host")
                return unlink(path, **kwargs)

            with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)), \
                 patch.object(host_session, "other_host_running", return_value=True), \
                 patch.object(Path, "unlink", autospec=True, side_effect=locked):
                digest = host_session.install_dll(src)
            self.assertEqual(dst.read_bytes(), b"next build")
            self.assertEqual(digest, hashlib.sha256(b"next build").hexdigest())
            backup, = root.glob("dwmapi.dll.old-*")
            self.assertEqual(backup.read_bytes(), b"loaded build")

    def test_install_dll_preserves_unrelated_backups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "local.dll"
            source.write_bytes(b"new")
            (root / "dwmapi.dll").write_bytes(b"old")
            unrelated = root / "dwmapi.dll.old-user-backup"
            unrelated.write_bytes(b"keep")
            with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)):
                host_session.install_dll(source)
            self.assertEqual(unrelated.read_bytes(), b"keep")
            self.assertEqual(list(root.glob("dwmapi.dll.old-*")), [unrelated])

    def test_install_dll_supports_custom_target_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "local-menu-fix.dll"
            dst = root / "plugins" / "menu_fix.dll"
            src.write_bytes(b"menu-fix-plugin-dll")
            expected = hashlib.sha256(b"menu-fix-plugin-dll").hexdigest()
            with patch.object(host_session, "HOST_EXE", str(root / "synthv-flat.exe")), \
                 patch.object(host_session, "other_host_running", return_value=False):
                self.assertEqual(host_session.install_dll(src, target_name="plugins/menu_fix.dll"), expected)
            self.assertEqual(dst.read_bytes(), b"menu-fix-plugin-dll")

    def test_install_dll_keeps_previous_build_on_copy_hash_or_publish_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "local.dll"
            source.write_bytes(b"new")
            target = root / "dwmapi.dll"
            target.write_bytes(b"old")
            rename = os.rename

            def partial_copy(src, dst):
                dst.write_bytes(b"partial")
                raise OSError("copy interrupted")

            def corrupt_copy(src, dst):
                dst.write_bytes(b"wrong bytes")

            def publish_failure(src, dst):
                if ".new-" in src.name:
                    raise OSError("publish interrupted")
                rename(src, dst)

            with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)):
                for name, replacement, error in [
                    ("copyfile", partial_copy, "copy interrupted"),
                    ("copyfile", corrupt_copy, "hash differs"),
                    ("rename", publish_failure, "publish interrupted"),
                ]:
                    module = os if name == "rename" else shutil
                    with self.subTest(error=error), patch.object(module, name, side_effect=replacement):
                        with self.assertRaisesRegex((OSError, RuntimeError), error):
                            host_session.install_dll(source)
                        self.assertEqual(target.read_bytes(), b"old")
                        self.assertEqual(list(root.glob("dwmapi.dll.*-*")), [])

    def test_interrupt_after_moving_installed_dll_restores_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source, target = root / "build.dll", root / "dwmapi.dll"
            source.write_bytes(b"new")
            target.write_bytes(b"old")
            replace = os.replace

            def interrupted(src, dst):
                replace(src, dst)
                raise KeyboardInterrupt

            with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)), \
                 patch.object(os, "replace", side_effect=interrupted), self.assertRaises(KeyboardInterrupt):
                host_session.install_dll(source)
            self.assertEqual(target.read_bytes(), b"old")
            self.assertEqual(list(root.glob("dwmapi.dll.*-*")), [])

    def test_install_dll_rejects_targets_outside_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)):
                for target in ("../dwmapi.dll", str(root.parent / "dwmapi.dll"), "dwmapi.dll:stream"):
                    with self.subTest(target=target), self.assertRaisesRegex(ValueError, "inside the host installation"):
                        host_session.install_dll(root / "local.dll", target)

    @unittest.skipUnless(shutil.which("powershell"), "Windows PowerShell unavailable")
    def test_permission_fallback_script_checks_copy_and_digest_before_replacing_dll(self):
        # Intercept gsudo and run only its unprivileged script against temporary files.
        real_run = subprocess.run
        with tempfile.TemporaryDirectory(prefix="sv1-é'test-") as tmp:
            root = Path(tmp).resolve()
            source = root / "local.dll"
            target_name = "plugins/menu_fix.dll"
            target = root / target_name
            target.parent.mkdir()
            target.write_bytes(b"original")
            unrelated = target.with_name("menu_fix.dll.old-user-backup")
            unrelated.write_bytes(b"keep")
            scripts = []
            for failure in (None, "copy", "hash"):
                source.write_bytes(b"new build" + str(failure).encode())
                expected_digest = hashlib.sha256(source.read_bytes()).hexdigest()
                with self.subTest(failure=failure):
                    def run(command, **kwargs):
                        self.assertEqual(command[:4], ["gsudo", "powershell", "-NoProfile", "-File"])
                        scripts.append(Path(command[4]))
                        if failure == "copy":
                            source.unlink()
                        elif failure == "hash":
                            source.write_bytes(b"modified after hashing")
                        return real_run(command[1:], **kwargs, capture_output=True, timeout=20)

                    with patch.object(host_session, "HOST_EXE", str(root / host_session.HOST_IMAGE)), \
                         patch.object(host_session.Path, "mkdir", side_effect=PermissionError("denied")), \
                         patch.object(subprocess, "run", side_effect=run):
                        if failure is None:
                            self.assertEqual(host_session.install_dll(source, target_name), expected_digest)
                        else:
                            with self.assertRaises(subprocess.CalledProcessError) as raised:
                                host_session.install_dll(source, target_name)
                            if failure == "hash":
                                self.assertIn(b"hash differs", raised.exception.stderr)
                    self.assertEqual(target.read_bytes(), b"new buildNone")
                    self.assertEqual(unrelated.read_bytes(), b"keep")
                    self.assertEqual(list(target.parent.glob("menu_fix.dll.*-*")), [unrelated])
                    self.assertFalse(scripts[-1].exists())

    def test_host_exe_env_override_applies_to_install_and_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom_exe = root / "custom-synthv.exe"
            src = root / "local.dll"
            dst = root / "dwmapi.dll"
            src.write_bytes(b"env-dll")
            dst.write_bytes(b"env-dll")
            expected = hashlib.sha256(b"env-dll").hexdigest()
            csv_out = (
                '"custom-synthv.exe","404","Console","1","20,000 K"\n'
                '"synthv-flat.exe","101","Console","1","20,000 K"\n'
                '"synthv-studio.mz","202","Console","1","500,000 K"\n'
                '"notepad.exe","303","Console","1","10,000 K"\n'
            )
            completed = Mock(stdout=csv_out)
            with patch.dict(host_session.os.environ, {"SVMCP_HOST_EXE": str(custom_exe)}), \
                 patch.object(host_session, "HOST_EXE", host_session.DEFAULT_HOST_EXE), \
                 patch.object(host_session.subprocess, "run", return_value=completed):
                self.assertEqual(host_session.host_processes(), [404, 101, 202])
                self.assertEqual(host_session.install_dll(src), expected)

    def test_no_direct_keyboard_or_mouse_apis(self):
        source = Path(host_session.__file__).read_text(encoding="utf-8")
        for forbidden in ("SetCursorPos", "mouse_event", "SendInput", "keybd_event", "SetForegroundWindow"):
            self.assertNotIn(forbidden, source)
