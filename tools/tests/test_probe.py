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
        process = Mock(pid=42, mcp_pid=99)
        process.poll.return_value = None
        stop = self.enterContext(patch.object(host, "stop_host", return_value=0))
        call = self.enterContext(patch.object(host, "call_tool"))
        return script, process, stop, call

    def test_existing_host_never_gets_a_probe_or_stop(self):
        script, child, stop, call = self.prepare()
        call.side_effect = [{"pid": child.mcp_pid}, {}, 7]
        with patch.object(host, "host_processes", return_value=[62]), \
             patch.object(host, "start_host", return_value=(child, {"pid": child.mcp_pid})) as start:
            self.assertEqual(run_probe(script), 7)
        start.assert_called_once_with()
        stop.assert_called_once_with(child)
        self.assertEqual([c.args[0] for c in call.call_args_list],
                         ["sv_host_info", "sv_project_overview", "sv_eval"])

    def test_failed_launch_never_falls_back_to_an_open_host(self):
        script, _, stop, call = self.prepare()
        with patch.object(host, "start_host", side_effect=RuntimeError("no registration")), \
             self.assertRaisesRegex(RuntimeError, "no registration"):
            run_probe(script)
        stop.assert_not_called()
        call.assert_not_called()

    def test_changed_endpoint_never_gets_the_script(self):
        script, process, stop, call = self.prepare()
        call.return_value = {"pid": 41}
        with patch.object(host, "start_host", return_value=(process, {})), self.assertRaises(RuntimeError):
            run_probe(script)
        call.assert_called_once_with("sv_host_info", timeout=10)
        stop.assert_called_once_with(process)

    def test_error_does_not_resend_the_script(self):
        script, process, stop, call = self.prepare()
        stop.return_value = None
        call.side_effect = [{"pid": 99}, {}, host.ToolError("bad script")]
        with patch.object(host, "start_host", return_value=(process, {})), self.assertRaises(host.ToolError):
            run_probe(script)
        self.assertEqual([c.args[0] for c in call.call_args_list].count("sv_eval"), 1)
        stop.assert_called_once_with(process)

    def test_successful_probe_reports_an_unfinished_shutdown(self):
        script, process, stop, call = self.prepare()
        call.side_effect = [{"pid": 99}, {}, 7]
        stop.return_value = None
        with patch.object(host, "start_host", return_value=(process, {})), self.assertRaisesRegex(RuntimeError, "99"):
            run_probe(script)
        stop.assert_called_once_with(process)

    def test_startup_waits_for_the_document_with_two_process_pids(self):
        script, process, stop, call = self.prepare()
        process.poll.return_value = 0  # The engine can outlive its launcher.
        call.side_effect = [
            {"pid": 99},
            host.ToolError("No project window is available in the host yet."),
            {"pid": 99},
            {},
            7,
        ]
        with patch.object(host, "start_host", return_value=(process, {})), patch("time.sleep"):
            self.assertEqual(run_probe(script), 7)
        args = call.call_args.args[1]["args"]
        self.assertEqual(args["source"], script.read_text(encoding="utf-8"))
        stop.assert_called_once_with(process)
