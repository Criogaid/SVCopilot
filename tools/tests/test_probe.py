"""专用宿主生命周期与端点核对，不对桌面上的宿主发送写请求。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import host_session as host
from tools.probe import run_probe


class ProbeTests(unittest.TestCase):
    def prepare(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        script = root / "example.lua"
        script.write_text("return 7", encoding="utf-8")
        process = Mock(pid=42)
        process.poll.return_value = None
        stop = self.enterContext(patch.object(host, "stop_host"))
        call = self.enterContext(patch.object(host, "call_tool"))
        return script, process, stop, call

    def test_existing_host_never_gets_a_probe_or_stop(self):
        script, _, stop, call = self.prepare()
        with patch.object(host, "host_processes", return_value=[42]), self.assertRaises(RuntimeError):
            run_probe(script)
        stop.assert_not_called()
        call.assert_not_called()

    def test_changed_endpoint_never_gets_the_script(self):
        script, process, stop, call = self.prepare()
        call.return_value = {"pid": 41}
        with patch.object(host, "start_host", return_value=(process, {})), self.assertRaises(RuntimeError):
            run_probe(script)
        call.assert_called_once_with("sv_host_info")
        stop.assert_called_once_with(process)

    def test_error_does_not_resend_the_script(self):
        script, process, stop, call = self.prepare()
        call.side_effect = [{"pid": 42}, {}, host.ToolError("bad script")]
        with patch.object(host, "start_host", return_value=(process, {})), self.assertRaises(host.ToolError):
            run_probe(script)
        self.assertEqual([c.args[0] for c in call.call_args_list].count("sv_eval"), 1)
        stop.assert_called_once_with(process)

    def test_startup_waits_for_the_document_and_binds_the_request_to_its_child(self):
        script, process, stop, call = self.prepare()
        call.side_effect = [{"pid": 42}, host.ToolError("No project window is available in the host yet."),
                                 {"pid": 42}, {}, 7]
        with patch.object(host, "start_host", return_value=(process, {})) as start, patch("time.sleep"):
            self.assertEqual(run_probe(script), 7)
        args = call.call_args.args[1]["args"]
        self.assertEqual(start.call_args.kwargs["extra_env"][args["key"]], args["ticket"])
        self.assertEqual(args["source"], script.read_text(encoding="utf-8"))
        stop.assert_called_once_with(process)
