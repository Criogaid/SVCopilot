"""专用宿主生命周期与端点核对，不对桌面上的宿主发送写请求。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import host_session as host
from tools.probe import run_probe


class ProbeTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.script = root / "example.lua"
        self.script.write_text("return 7", encoding="utf-8")
        self.process = Mock(pid=42)
        self.process.poll.return_value = None
        self.stop = self.enterContext(patch.object(host, "stop_host"))
        self.call = self.enterContext(patch.object(host, "call_tool"))

    def test_existing_host_never_gets_a_probe_or_stop(self):
        with patch.object(host, "host_processes", return_value=[42]), self.assertRaises(RuntimeError):
            run_probe(self.script)
        self.stop.assert_not_called()
        self.call.assert_not_called()

    def test_changed_endpoint_never_gets_the_script(self):
        self.call.return_value = {"pid": 41}
        with patch.object(host, "start_host", return_value=(self.process, {})), self.assertRaises(RuntimeError):
            run_probe(self.script)
        self.call.assert_called_once_with("sv_host_info")
        self.stop.assert_called_once_with(self.process)

    def test_error_does_not_resend_the_script(self):
        self.call.side_effect = [{"pid": 42}, {}, host.ToolError("bad script")]
        with patch.object(host, "start_host", return_value=(self.process, {})), self.assertRaises(host.ToolError):
            run_probe(self.script)
        self.assertEqual([c.args[0] for c in self.call.call_args_list].count("sv_eval"), 1)
        self.stop.assert_called_once_with(self.process)

    def test_startup_waits_for_the_document_and_binds_the_request_to_its_child(self):
        self.call.side_effect = [{"pid": 42}, host.ToolError("No project window is available in the host yet."),
                                 {"pid": 42}, {}, 7]
        with patch.object(host, "start_host", return_value=(self.process, {})) as start, patch("time.sleep"):
            self.assertEqual(run_probe(self.script), 7)
        args = self.call.call_args.args[1]["args"]
        self.assertEqual(start.call_args.kwargs["extra_env"][args["key"]], args["ticket"])
        self.assertEqual(args["source"], self.script.read_text(encoding="utf-8"))
        self.stop.assert_called_once_with(self.process)
