"""Offline checks for tools/host_session.py: dual-process discovery, ownership, DLL copy, and no mouse/keyboard."""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import host_session


class HostSessionTests(unittest.TestCase):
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
