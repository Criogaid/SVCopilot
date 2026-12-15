"""窗口判断与截图写入边界。"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import host_window


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class WindowTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "shot.png"
        self.user = self.enterContext(patch.object(host_window.ct, "WinDLL")).return_value
        self.host = self.enterContext(patch.object(host_window, "host"))
        self.host.call_tool.return_value = {"pid": 99}
        self.host.host_processes.return_value = [99]
        self.host.titled_windows.return_value = [30]
        self.user.GetWindowTextLengthW.return_value = 8
        self.user.IsWindowEnabled.return_value = True
        self.capture = self.enterContext(patch.object(host_window, "_capture", return_value=b"png"))

    def test_enabled_window_still_needs_visual_inspection(self):
        report = host_window.snapshot(self.path)
        self.assertEqual(report["check"], "inspect_image")
        self.assertEqual(self.path.read_bytes(), b"png")

    def test_separate_dialog_or_disabled_owner_requires_inspection(self):
        for enabled, handles in [(True, [30, 31]), (False, [30])]:
            with self.subTest(enabled=enabled):
                self.user.IsWindowEnabled.return_value = enabled
                self.host.titled_windows.return_value = handles
                self.assertEqual(host_window.snapshot(self.path)["check"], "inspect_windows")
                self.path.unlink()

    def test_host_replaced_during_capture_does_not_publish_image(self):
        self.host.call_tool.side_effect = [{"pid": 99}, {"pid": 12}]
        with self.assertRaises(RuntimeError):
            host_window.snapshot(self.path)
        self.assertFalse(self.path.exists())

    def test_foreign_pid_is_not_captured(self):
        self.host.host_processes.return_value = [11]
        with self.assertRaises(RuntimeError):
            host_window.snapshot(self.path)
        self.capture.assert_not_called()
