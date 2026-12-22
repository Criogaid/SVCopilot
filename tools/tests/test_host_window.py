"""窗口判断与截图写入边界。"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tools import host_window


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class WindowTests(unittest.TestCase):
    def prepare(self):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "shot.png"
        user = self.enterContext(patch.object(host_window.ct, "WinDLL")).return_value
        host = self.enterContext(patch.object(host_window, "host"))
        host.call_tool.return_value = {"pid": 99}
        host.host_processes.return_value = [99]
        host.titled_windows.return_value = [30]
        user.GetWindowTextLengthW.return_value = 8
        user.IsWindowEnabled.return_value = True
        capture = self.enterContext(patch.object(host_window, "_capture", return_value=b"png"))
        return path, user, host, capture

    def test_enabled_window_still_needs_visual_inspection(self):
        path, _, _, _ = self.prepare()
        report = host_window.snapshot(path)
        self.assertEqual(report["check"], "inspect_image")
        self.assertEqual(path.read_bytes(), b"png")

    def test_engine_pid_distinct_from_launcher_is_accepted(self):
        path, _, host, _ = self.prepare()
        host.call_tool.return_value = {"pid": 202}
        host.host_processes.return_value = [101, 202]
        report = host_window.snapshot(path)
        self.assertEqual(report["pid"], 202)
        self.assertEqual(report["check"], "inspect_image")

    def test_separate_dialog_or_disabled_owner_requires_inspection(self):
        path, user, host, _ = self.prepare()
        for enabled, handles in [(True, [30, 31]), (False, [30])]:
            with self.subTest(enabled=enabled):
                user.IsWindowEnabled.return_value = enabled
                host.titled_windows.return_value = handles
                self.assertEqual(host_window.snapshot(path)["check"], "inspect_windows")
                path.unlink()

    def test_host_replaced_during_capture_does_not_publish_image(self):
        path, _, host, _ = self.prepare()
        host.call_tool.side_effect = [{"pid": 99}, {"pid": 12}]
        with self.assertRaises(RuntimeError):
            host_window.snapshot(path)
        self.assertFalse(path.exists())

    def test_foreign_pid_is_not_captured(self):
        path, _, host, capture = self.prepare()
        host.host_processes.return_value = [11]
        with self.assertRaises(RuntimeError):
            host_window.snapshot(path)
        capture.assert_not_called()

    def test_cli_selects_requested_pid_before_capturing(self):
        path, _, host, _ = self.prepare()
        host.use_instance.return_value = {"pid": 99}
        with patch.object(sys, "argv", ["host_window", str(path), "--pid", "99"]), \
             redirect_stdout(io.StringIO()) as output:
            host_window.main()
        host.use_instance.assert_called_once_with(99)
        self.assertEqual(json.loads(output.getvalue())["pid"], 99)
        self.assertEqual(path.read_bytes(), b"png")

    def test_requested_pid_mismatch_does_not_capture_other_local_host(self):
        path, _, host, capture = self.prepare()
        host.host_processes.return_value = [99, 202]
        with self.assertRaisesRegex(RuntimeError, "202.*99"):
            host_window.snapshot(path, expected_pid=202)
        capture.assert_not_called()
        self.assertFalse(path.exists())
