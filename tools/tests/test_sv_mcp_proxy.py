"""Exercise the stdio proxy against a local HTTP stub and an unreachable endpoint."""
import importlib
import json
import os
import socket
import subprocess
import sys
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import sv_mcp_proxy as proxy

TOOLS = Path(__file__).resolve().parents[1]
INITIALIZE = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}
LIST = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
CALL = {"jsonrpc": "2.0", "id": "call-3", "method": "tools/call",
        "params": {"name": "sv_eval", "arguments": {"source": "return SVMCP.args", "args": {"text": "歌词"}}}}


class ProxyTests(unittest.TestCase):
    def setUp(self):
        self.local = Path(self.enterContext(TemporaryDirectory()))
        self.cache = self.local / "sv2-mcp" / "tools.json"

    def closed_url(self):
        # Reserve the port without listening so no other process can take it.
        sock = self.enterContext(socket.socket())
        sock.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"

    def run_proxy(self, url, *messages):
        env = {**os.environ, "LOCALAPPDATA": str(self.local), "SVMCP_URL": url, "NO_PROXY": "127.0.0.1"}
        with subprocess.Popen([sys.executable, "-X", "utf8", TOOLS / "sv_mcp_proxy.py"], env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8") as proxy:
            # EOF stops the proxy's worker threads. Keep stdin open until all replies arrive.
            deadline = threading.Timer(20, proxy.kill)
            deadline.start()
            try:
                replies = []
                for message in messages:
                    line = message if isinstance(message, str) else json.dumps(message)
                    print(line, file=proxy.stdin, flush=True)
                    if isinstance(message, dict) and "id" not in message:
                        continue
                    raw = proxy.stdout.readline()
                    self.assertTrue(raw, f"missing proxy reply for {message}")
                    reply = json.loads(raw)
                    self.assertEqual(reply["jsonrpc"], "2.0")
                    self.assertEqual(reply["id"], message["id"] if isinstance(message, dict) else None)
                    replies.append(reply)
                proxy.stdin.close()
                self.assertEqual(proxy.stdout.read(), "", "unexpected extra reply")
                self.assertEqual(proxy.wait(), 0)
                return replies
            finally:
                deadline.cancel()

    def test_snapshot_and_call_when_host_is_offline(self):
        snapshot = json.loads((TOOLS / "sv_mcp_snapshot.json").read_text(encoding="utf-8"))
        init, listing, call = self.run_proxy(self.closed_url(), INITIALIZE, LIST, CALL)
        self.assertEqual(init["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(init["result"]["serverInfo"], snapshot["serverInfo"])
        self.assertEqual(init["result"]["instructions"], snapshot["instructions"])
        self.assertEqual(listing["result"]["tools"], snapshot["tools"])
        self.assertIs(call["result"]["isError"], True)
        text = call["result"]["content"][0]["text"]
        self.assertTrue(text.startswith("Synthesizer V Studio 2 Pro with the SV2 MCP DLL is not running"), text)
        self.assertFalse(self.cache.exists())

    def test_notification_is_silent_and_ping_works_after_parse_error(self):
        notification = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        ping = {"jsonrpc": "2.0", "id": "ping", "method": "ping"}
        malformed, pong = self.run_proxy(self.closed_url(), "{", notification, ping)
        self.assertEqual(malformed["error"]["code"], -32700)
        self.assertEqual(pong["result"], {})

    def test_synth_changes_timeout_allows_for_synthesis_and_readback(self):
        message = {**CALL, "params": {"name": "sv_synth_changes", "arguments": {"action": "compare"}}}
        url = self.closed_url()
        with patch.object(proxy, "FIXED_URL", url), patch.object(proxy, "post", side_effect=TimeoutError) as post:
            reply = proxy.handle(message)
        post.assert_called_once_with(message, 300, url)
        assert reply is not None
        result = reply["result"]
        assert isinstance(result, dict), reply
        self.assertIs(result["isError"], True)

    def test_forward_call_and_reuse_cached_listing_offline(self):
        listing = {"serverInfo": {"name": "test-host", "version": "42"}, "instructions": "本地测试",
                   "tools": [{"name": "sv_eval", "inputSchema": {"type": "object"}}]}
        results = {
            "initialize": {"serverInfo": listing["serverInfo"], "instructions": listing["instructions"],
                           "protocolVersion": "2025-06-18", "capabilities": {"tools": {}}},
            "tools/list": {"tools": listing["tools"]},
            "tools/call": {"content": [{"type": "text", "text": "已转发"}], "isError": False},
        }
        calls = []

        class Host(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if request["method"] == "tools/call":
                    calls.append((self.path, request))
                reply = {"jsonrpc": "2.0", "id": request["id"], "result": results[request["method"]]}
                body = json.dumps(reply).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = self.enterContext(HTTPServer(("127.0.0.1", 0), Host))
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        init, tools, call = self.run_proxy(f"http://127.0.0.1:{server.server_port}/mcp", INITIALIZE, LIST, CALL)
        self.assertEqual(init["result"], {**results["initialize"], "protocolVersion": "2025-03-26"})
        self.assertEqual(tools["result"], results["tools/list"])
        self.assertEqual(calls, [("/mcp", CALL)])
        self.assertEqual(call["result"], results["tools/call"])
        self.assertEqual(json.loads(self.cache.read_text(encoding="utf-8")), listing)
        cached = self.run_proxy(self.closed_url(), INITIALIZE, LIST)
        self.assertEqual(cached, [init, tools])


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        # The registry may already have been imported by host_session. Isolate both it and the proxy cache.
        self.addCleanup(importlib.reload, proxy)
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(root)}))
        os.environ.pop("SVMCP_URL", None)
        importlib.reload(proxy)
        self.assertEqual(proxy.CACHE, root / "sv2-mcp" / "tools.json")
        self.registry = root / "sv2-mcp" / "instances"
        self.registry.mkdir(parents=True)
        self.enterContext(patch.object(proxy.sv_instances, "INSTANCE_DIR", self.registry))
        self.live = set()
        self.enterContext(patch.object(proxy.sv_instances, "host_alive", side_effect=self.live.__contains__))
        self.hosts = {}
        self.post = self.enterContext(patch.object(proxy, "post", side_effect=self.reply))

    def register(self, pid, port, owner="user"):
        entry = {"pid": pid, "port": port, "owner": owner}
        (self.registry / f"{pid}.json").write_text(json.dumps({**entry, "startedAt": pid}), encoding="utf-8")
        self.live.add(pid)
        url = f"http://127.0.0.1:{port}/mcp"
        self.hosts[url] = {**entry, "productVersion": "2.3.1.0", "window": {"enabled": True},
                           "project": {"fileName": f"{pid}.svp", "modified": False}}
        return url

    def reply(self, message, timeout, url):
        info = self.hosts[url]
        if message["method"] == "initialize":
            result = {"serverInfo": {"name": url}, "instructions": "Test host"}
        elif message["method"] == "tools/list":
            result = {"tools": [{"name": "sv_eval"}]}
        elif message["params"]["name"] == "sv_host_info":
            if isinstance(info, OSError):
                raise info
            result = {"content": [{"type": "text", "text": json.dumps(info)}], "isError": False}
        else:
            self.assertEqual(message, CALL)
            result = {"content": [{"type": "text", "text": url}], "isError": False}
        return {"jsonrpc": "2.0", "id": message["id"], "result": result}

    def call(self, name, arguments=None, *, error=False):
        params = CALL["params"] if name == "sv_eval" else {"name": name, "arguments": arguments or {}}
        reply = proxy.handle({**CALL, "params": params})
        self.assertEqual(reply["id"], CALL["id"])
        result = reply["result"]
        self.assertIs(result["isError"], error, result)
        return [block["text"] for block in result["content"]]

    def test_no_hosts_uses_snapshot_with_local_tools_and_instructions(self):
        snapshot = json.loads((TOOLS / "sv_mcp_snapshot.json").read_text(encoding="utf-8"))
        instructions = proxy.handle(INITIALIZE)["result"]["instructions"]
        self.assertEqual(instructions, snapshot["instructions"] + proxy.INSTANCE_INSTRUCTIONS)
        self.assertIn("sv_instances", instructions)
        self.assertIn("sv_select_instance", instructions)
        tools = proxy.handle(LIST)["result"]["tools"]
        self.assertEqual(tools[:-2], snapshot["tools"])
        self.assertEqual([tool["name"] for tool in tools[-2:]], ["sv_instances", "sv_select_instance"])
        self.assertEqual([tool["annotations"]["readOnlyHint"] for tool in tools[-2:]], [True, False])
        self.assertEqual(self.call("sv_eval", error=True), [proxy.NOT_RUNNING.format(reason="no registered host")])
        self.assertEqual(json.loads(self.call("sv_instances")[0]), {"instances": [], "selected": None})
        self.post.assert_not_called()

    def test_listing_uses_first_then_selected_host_and_cache_without_implicit_selection(self):
        first = self.register(11, 31011)
        second = self.register(22, 31022, "agent")
        self.assertEqual(proxy.handle(INITIALIZE)["result"]["serverInfo"]["name"], first)
        self.assertEqual([t["name"] for t in proxy.handle(LIST)["result"]["tools"]],
                         ["sv_eval", "sv_instances", "sv_select_instance"])
        self.post.reset_mock()
        listing = "pid 11 (port 31011, owner user); pid 22 (port 31022, owner agent)"
        self.assertEqual(self.call("sv_eval", error=True), [proxy.SEVERAL.format(listing=listing)])
        self.post.assert_not_called()
        self.assertEqual(json.loads(self.call("sv_select_instance", {"pid": 22})[0]), self.hosts[second])
        self.assertEqual(self.call("sv_eval"), [second])
        selected = proxy.handle(INITIALIZE)
        self.assertEqual(selected["result"]["serverInfo"]["name"], second)
        self.live.clear()
        self.assertEqual(proxy.handle(INITIALIZE), selected)

    def test_only_host_stays_selected_when_an_earlier_host_appears(self):
        chosen = self.register(22, 31022)
        self.assertEqual(self.call("sv_eval"), [chosen])
        self.register(11, 31011)
        self.assertEqual(self.call("sv_eval"), [chosen])

    def test_only_host_with_another_pid_is_not_selected_or_forwarded_to(self):
        url = self.register(11, 31011)
        self.hosts[url]["pid"] = 22
        error, = self.call("sv_eval", error=True)
        self.assertTrue(error.startswith("The Synthesizer V host registered as pid 11 on port 31011"), error)
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.args[0]["params"]["name"], "sv_host_info")
        self.assertIsNone(json.loads(self.call("sv_instances")[0])["selected"])

    def test_auto_selection_rejects_failed_host_info_probes(self):
        url = self.register(11, 31011)
        for failure in (OSError("offline"), ValueError("bad JSON"), KeyError("result")):
            with self.subTest(failure=failure), patch.object(proxy, "host_info", side_effect=failure) as info:
                error, = self.call("sv_eval", error=True)
                self.assertIn("Cannot verify host pid 11", error)
                self.assertIn(str(failure), error)
                info.assert_called_once_with(url)
        self.post.assert_not_called()

    def test_transient_probe_failure_blocks_this_call_but_preserves_the_binding(self):
        first = self.register(11, 31011)
        self.call("sv_eval")
        self.register(22, 31022)
        self.post.reset_mock()
        with patch.object(proxy, "host_info", side_effect=TimeoutError("busy")):
            self.assertIn("busy", self.call("sv_eval", error=True)[0])
        self.post.assert_not_called()
        self.assertEqual(self.call("sv_eval"), [first])

    def test_concurrent_first_calls_agreeing_on_one_target_both_succeed(self):
        first = self.register(11, 31011)
        barrier = threading.Barrier(2, timeout=5)

        def probe(url):
            barrier.wait()
            return self.hosts[url]

        with patch.object(proxy, "host_info", side_effect=probe), ThreadPoolExecutor(2) as pool:
            calls = [pool.submit(self.call, "sv_eval") for _ in range(2)]
            self.assertEqual([request.result(timeout=6) for request in calls], [[first], [first]])

    def test_exit_requires_reselection_even_for_a_single_remaining_host(self):
        self.register(11, 31011)
        remaining = self.register(22, 31022)
        self.call("sv_select_instance", {"pid": 11})
        self.live.remove(11)
        self.post.reset_mock()
        for name in ("sv_save_project", "sv_eval"):
            self.assertIn(proxy.GONE.format(pid=11), self.call(name, error=True)[0])
        proxy.handle(LIST)
        self.post.assert_not_called()
        self.assertIsNone(json.loads(self.call("sv_instances")[0])["selected"])
        self.call("sv_select_instance", {"pid": 22})
        self.register(33, 31033)
        self.assertEqual(self.call("sv_eval"), [remaining])

    def test_failed_reselection_does_not_allow_implicit_fallback(self):
        self.register(11, 31011)
        self.call("sv_eval")
        self.live.remove(11)
        remaining = self.register(22, 31022)
        self.hosts[remaining]["pid"] = 33
        self.post.reset_mock()
        gone, = self.call("sv_eval", error=True)
        self.assertTrue(gone.startswith(proxy.GONE.format(pid=11)), gone)
        self.call("sv_select_instance", {"pid": 22}, error=True)
        self.assertEqual(self.call("sv_eval", error=True), [gone])
        self.assertEqual([c.args[0]["params"]["name"] for c in self.post.call_args_list], ["sv_host_info"])

    def test_exit_with_several_remaining_clears_selection_and_refuses_to_forward(self):
        self.register(11, 31011)
        self.call("sv_eval")
        self.live.remove(11)
        self.register(22, 31022)
        self.register(33, 31033, "agent")
        self.post.reset_mock()
        gone, = self.call("sv_eval", error=True)
        self.assertIn(proxy.GONE.format(pid=11), gone)
        self.assertIn("pid 22", gone)
        self.assertIn("pid 33", gone)
        self.assertEqual(self.call("sv_eval", error=True), [gone])
        self.post.assert_not_called()

    def test_exit_without_replacement_stays_lost_even_if_the_entry_returns(self):
        self.register(11, 31011)
        self.call("sv_eval")
        self.live.clear()
        self.assertEqual(self.call("sv_eval", error=True), [proxy.GONE.format(pid=11)])
        self.register(11, 31011)
        self.assertIn(proxy.GONE.format(pid=11), self.call("sv_eval", error=True)[0])

    def test_pid_reuse_or_registration_change_is_not_a_selection(self):
        self.register(11, 31011)
        path = self.registry / "11.json"
        original = json.loads(path.read_text())
        for change in ({"startedAt": 99}, {"port": 31022}, {"owner": "agent"}, {"startedAt": None}):
            with self.subTest(change=change):
                path.write_text(json.dumps(original))
                self.call("sv_select_instance", {"pid": 11})
                path.write_text(json.dumps({**original, **change}))
                self.post.reset_mock()
                self.assertIn(proxy.GONE.format(pid=11), self.call("sv_eval", error=True)[0])
                self.post.assert_not_called()

    def test_listing_observes_loss_and_does_not_restore_the_binding(self):
        self.register(11, 31011)
        self.call("sv_eval")
        self.live.clear()
        self.assertIsNone(json.loads(self.call("sv_instances")[0])["selected"])
        self.register(11, 31011)
        self.call("sv_eval", error=True)

    def test_endpoint_mismatch_during_listing_requires_reselection(self):
        url = self.register(11, 31011)
        self.call("sv_eval")
        self.hosts[url]["pid"] = 22
        listing = json.loads(self.call("sv_instances")[0])
        self.assertIsNone(listing["selected"])
        self.assertFalse(listing["instances"][0]["selected"])
        self.hosts[url]["pid"] = 11
        self.post.reset_mock()
        self.assertIn(proxy.GONE.format(pid=11), self.call("sv_eval", error=True)[0])
        self.post.assert_not_called()

    def test_slow_auto_probe_cannot_replace_an_explicit_selection(self):
        first = self.register(11, 31011)
        entered, release = threading.Event(), threading.Event()

        def probe(url):
            if url == first:
                entered.set()
                self.assertTrue(release.wait(5))
            return self.hosts[url]

        with patch.object(proxy, "host_info", side_effect=probe), ThreadPoolExecutor(1) as worker:
            request = worker.submit(proxy.handle, CALL)
            try:
                self.assertTrue(entered.wait(5))
                second = self.register(22, 31022)
                self.call("sv_select_instance", {"pid": 22})
            finally:
                release.set()
            self.assertTrue(request.result(timeout=5)["result"]["isError"])
            self.post.assert_not_called()
            self.assertEqual(self.call("sv_eval"), [second])

    def test_listing_cannot_mix_two_selections_during_a_slow_probe(self):
        first = self.register(11, 31011)
        self.register(22, 31022)
        self.call("sv_select_instance", {"pid": 11})
        entered, release = threading.Event(), threading.Event()

        def probe(url):
            if url == first:
                entered.set()
                self.assertTrue(release.wait(5))
            return self.hosts[url]

        with patch.object(proxy, "host_info", side_effect=probe), ThreadPoolExecutor(1) as worker:
            request = worker.submit(proxy.list_instances)
            try:
                self.assertTrue(entered.wait(5))
                self.call("sv_select_instance", {"pid": 22})
            finally:
                release.set()
            listing = request.result(timeout=5)
            self.assertEqual(listing["selected"], 11)
            self.assertEqual([i["pid"] for i in listing["instances"] if i["selected"]], [11])
            self.assertEqual(proxy.list_instances()["selected"], 22)

    def test_instances_includes_selection_and_each_hosts_info_or_error(self):
        first = self.register(11, 31011)
        selected = self.register(22, 31022, "agent")
        offline = self.register(33, 31033)
        self.hosts[offline] = OSError("offline")
        self.call("sv_select_instance", {"pid": 22})
        self.assertEqual(json.loads(self.call("sv_instances")[0]), {
            "instances": [
                {**self.hosts[first], "selected": False},
                {**self.hosts[selected], "selected": True},
                {"pid": 33, "port": 31033, "owner": "user", "selected": False, "error": "offline"},
            ],
            "selected": 22,
        })

    def test_instances_omits_project_details_when_the_port_answers_as_another_pid(self):
        url = self.register(11, 31011)
        self.hosts[url]["pid"] = 22
        entry, = json.loads(self.call("sv_instances")[0])["instances"]
        self.assertEqual(entry["pid"], 11)
        self.assertIn("answers as pid 22", entry["error"])
        self.assertFalse({"project", "productVersion", "window"} & entry.keys(), entry)

    def test_select_rejects_invalid_arguments_and_unregistered_pid_locally(self):
        self.register(11, 31011)
        for args in ({}, {"pid": True}, {"pid": 11.0}, {"pid": "11"}, {"pid": 11, "extra": 1}):
            with self.subTest(arguments=args):
                self.assertIn("Invalid arguments", self.call("sv_select_instance", args, error=True)[0])
        error, = self.call("sv_select_instance", {"pid": 99}, error=True)
        self.assertIn("No running Synthesizer V host has pid 99", error)
        self.assertIn("pid 11", error)
        self.post.assert_not_called()

    def test_select_rejects_pid_mismatch_and_preserves_previous_choice(self):
        first = self.register(11, 31011)
        second = self.register(22, 31022)
        self.call("sv_select_instance", {"pid": 11})
        self.hosts[second]["pid"] = 33
        error, = self.call("sv_select_instance", {"pid": 22}, error=True)
        self.assertIn("Port 31022 answers for pid 33, not 22", error)
        self.assertEqual(self.call("sv_eval"), [first])



if __name__ == "__main__":
    unittest.main()
