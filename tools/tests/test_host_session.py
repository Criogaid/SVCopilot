"""Offline checks for tools/host_session.py: dual-process discovery, ownership, DLL copy, and no mouse/keyboard."""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import host_session


class HostSessionTests(unittest.TestCase):
    def test_other_installation_cannot_become_the_shutdown_target(self):
        launcher = Mock(pid=101, mcp_pid=101)
        launcher.poll.return_value = None
        info = {"pid": 202, "executable": str(Path("other") / host_session.ENGINE_IMAGE)}
        with (
            patch.object(host_session, "other_host_running", return_value=False),
            patch.object(host_session, "_host_exe", return_value=str(Path("test") / host_session.HOST_IMAGE)),
            patch.object(host_session, "_HostProcess", return_value=launcher),
            patch.object(host_session, "call_tool", return_value=info),
            patch.object(host_session, "_image_name", return_value=host_session.ENGINE_IMAGE),
            patch.object(host_session, "stop_host") as stop,
        ):
            with self.assertRaises(RuntimeError):
                host_session.start_host(extra_env={"SVMCP_CRASH_DIR": ""})
            stop.assert_called_once_with(launcher)
            self.assertFalse(host_session.owns_mcp(launcher, info["pid"]))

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

    def test_install_dll_uses_gsudo_on_permission_error_and_cleans_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "local.dll"
            dst = root / "dwmapi.dll"
            src.write_bytes(b"new-dll")
            dst.write_bytes(b"old-dll")
            created_scripts = []

            def fake_run(cmd, **_kwargs):
                if cmd[:4] == ["gsudo", "powershell", "-NoProfile", "-File"]:
                    script_path = Path(cmd[4])
                    created_scripts.append(script_path)
                    self.assertTrue(script_path.is_file())
                    dst.write_bytes(src.read_bytes())
                    return Mock(returncode=0)
                raise AssertionError(f"unexpected command: {cmd}")

            expected = hashlib.sha256(b"new-dll").hexdigest()
            with patch.object(host_session, "HOST_EXE", str(root / "synthv-flat.exe")), \
                 patch.object(host_session, "other_host_running", return_value=False), \
                 patch.object(host_session.shutil, "copyfile", side_effect=PermissionError("denied")), \
                 patch.object(host_session.subprocess, "run", side_effect=fake_run):
                self.assertEqual(host_session.install_dll(src), expected)
            self.assertEqual(len(created_scripts), 1)
            self.assertFalse(created_scripts[0].exists())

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

    def test_install_dll_creates_subdirectory_under_gsudo_on_permission_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "local-menu-fix.dll"
            dst = root / "plugins" / "menu_fix.dll"
            src.write_bytes(b"menu-fix-elevated")
            expected = hashlib.sha256(b"menu-fix-elevated").hexdigest()
            scripts = []

            real_mkdir = host_session.Path.mkdir

            def fake_run(cmd, **_kwargs):
                script_path = Path(cmd[4])
                text = script_path.read_text(encoding="utf-8")
                scripts.append(text)
                real_mkdir(dst.parent, parents=True, exist_ok=True)
                dst.write_bytes(src.read_bytes())
                return Mock(returncode=0)

            with patch.object(host_session, "HOST_EXE", str(root / "synthv-flat.exe")), \
                 patch.object(host_session, "other_host_running", return_value=False), \
                 patch.object(host_session.Path, "mkdir", side_effect=PermissionError("denied")), \
                 patch.object(host_session.subprocess, "run", side_effect=fake_run):
                self.assertEqual(host_session.install_dll(src, target_name="plugins/menu_fix.dll"), expected)
            self.assertEqual(len(scripts), 1)
            self.assertIn("New-Item -ItemType Directory -Force", scripts[0])
            self.assertIn("Copy-Item -LiteralPath", scripts[0])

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
