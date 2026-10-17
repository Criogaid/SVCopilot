"""Offline checks for live-test evidence handling; no Synthesizer V process needed."""
import ctypes
from ctypes import wintypes
import json
import unittest
from unittest.mock import Mock, patch

from test_bridge_live import BridgeTest, Process, Report, handle_value


class LiveHarnessTests(unittest.TestCase):
    def test_process_handle_wait_captures_delayed_exit(self):
        kernel = Mock()
        kernel.OpenProcess.return_value = 1234
        kernel.WaitForSingleObject.side_effect = [258, 0]

        def image_name(handle, flags, path, size):
            path.value = r"C:\fixture\synthv-studio.exe"
            return True

        def exit_code(handle, value):
            ctypes.cast(value, ctypes.POINTER(wintypes.DWORD)).contents.value = 0xC0000374
            return True

        kernel.QueryFullProcessImageNameW.side_effect = image_name
        kernel.GetExitCodeProcess.side_effect = exit_code
        with patch("test_bridge_live.ctypes.WinDLL", return_value=kernel):
            process = Process(123)
            self.assertEqual(process.state(), (True, None))
            self.assertEqual(process.state(10000), (False, 0xC0000374))
            kernel.WaitForSingleObject.assert_called_with(1234, 10000)
            process.close()
            kernel.CloseHandle.assert_called_once_with(1234)

    def test_failed_business_request_is_recorded_without_retry(self):
        process = Mock(spec=Process)
        process.state.return_value = (True, None)
        report = Report(123, "fixture", "digest")
        reset = ConnectionResetError(10054, "test reset")
        with patch("test_bridge_live.http.client.HTTPConnection") as constructor:
            connection = constructor.return_value
            connection.request.side_effect = reset
            with self.assertRaises(ConnectionResetError) as caught:
                BridgeTest(process, report).call("getLyrics", [], 1)
            self.assertIs(caught.exception, reset)
            connection.request.assert_called_once()
            connection.close.assert_called_once()
        self.assertEqual(len(report.calls), 1)
        self.assertIsNotNone(report.calls[0].failure)
        self.assertEqual(json.loads(report.calls[0].request)["params"],
                         {"method": "getLyrics", "args": [], "handle": 1})

    def test_handles_require_positive_integers_not_booleans(self):
        self.assertEqual(handle_value({"__handle__": 1}), 1)
        for value in (None, {}, {"__handle__": 0}, {"__handle__": True}, {"__handle__": "1"}):
            with self.subTest(value=value), self.assertRaises(AssertionError):
                handle_value(value)


if __name__ == "__main__":
    unittest.main()
