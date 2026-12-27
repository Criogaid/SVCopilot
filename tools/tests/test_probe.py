"""专用宿主生命周期与端点核对，不对桌面上的宿主发送写请求。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import ANY, Mock, call, patch

from tools import host_session as host
from tools.probe import TICKET_ENV, run_probe


class ProbeTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.script = root / "example.lua"
        self.script.write_text("return 7", encoding="utf-8")
        self.process = Mock(pid=42)
        self.process.poll.return_value = None
        self.enterContext(patch.object(host.subprocess, "Popen", side_effect=AssertionError("unexpected launch")))
        self.start = self.enterContext(patch.object(host, "start_host", return_value=(self.process, {})))
        self.stop = self.enterContext(patch.object(host, "stop_host"))
        self.call = self.enterContext(patch.object(host, "call_tool"))

    def test_probe_starts_and_stops_its_own_host_beside_an_existing_host(self):
        self.call.side_effect = [{"pid": 42}, {}, 7]
        with patch.object(host, "host_processes", return_value=[41]):
            self.assertEqual(run_probe(self.script), 7)
        self.start.assert_called_once()
        self.assertEqual(self.call.call_args_list, [
            call("sv_host_info"), call("sv_project_overview"), call("sv_eval", ANY),
        ])
        self.stop.assert_called_once_with(self.process)

    def test_changed_endpoint_never_gets_the_script(self):
        self.call.return_value = {"pid": 41}
        with self.assertRaises(RuntimeError):
            run_probe(self.script)
        self.call.assert_called_once_with("sv_host_info")
        self.stop.assert_called_once_with(self.process)

    def test_error_does_not_resend_the_script(self):
        self.call.side_effect = [{"pid": 42}, {}, host.ToolError("bad script")]
        with self.assertRaises(host.ToolError):
            run_probe(self.script)
        self.assertEqual([c.args[0] for c in self.call.call_args_list].count("sv_eval"), 1)
        self.stop.assert_called_once_with(self.process)

    def test_startup_waits_for_the_document_and_binds_the_request_to_its_child(self):
        self.call.side_effect = [{"pid": 42}, host.ToolError("No project window is available in the host yet."),
                                 {"pid": 42}, {}, 7]
        with patch("time.sleep"):
            self.assertEqual(run_probe(self.script), 7)
        self.assertEqual(self.call.call_args_list, [
            call("sv_host_info"), call("sv_project_overview"),
            call("sv_host_info"), call("sv_project_overview"), call("sv_eval", ANY),
        ])
        request = self.call.call_args.args[1]
        ticket = self.start.call_args.kwargs["extra_env"][TICKET_ENV]
        self.assertRegex(ticket, r"^[0-9a-f]{48}$")
        self.assertEqual(self.start.call_args.kwargs["extra_env"], {TICKET_ENV: ticket})
        self.assertEqual(request["args"], {"key": TICKET_ENV, "ticket": ticket,
                                           "source": self.script.read_text(encoding="utf-8")})
        # 端点可能在核对 pid 后换人，校验票据和执行脚本必须在同一个 Lua 请求中按序进行。
        wrapper = request["source"]
        self.assertLess(wrapper.index("assert(os.getenv(job.key) == job.ticket"), wrapper.index("load(job.source"))
        self.stop.assert_called_once_with(self.process)
