"""Test the stdio proxy with temporary files and mocked HTTP replies."""

# Cases adapted from SV2 commits 9143d790 and 472c995d (master at 69e78730).
import json
import os
import runpy
import subprocess
import sys
import threading
import unittest
import urllib.error
from dataclasses import dataclass
from email.message import Message
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Mapping
from unittest.mock import MagicMock, patch
from urllib.request import Request

from tools import sv_mcp_proxy as proxy

INITIALIZE: proxy.JsonObject = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                "params": {"protocolVersion": "2025-03-26"}}
LIST: proxy.JsonObject = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
CALL: proxy.JsonObject = {"jsonrpc": "2.0", "id": "call-3", "method": "tools/call",
                         "params": {"name": "sv_eval", "arguments": {"source": "return SVMCP.args",
                                                                     "args": {"text": "歌词"}}}}
LISTING: proxy.ToolListing = {"serverInfo": {"name": "test-host", "version": "1"}, "instructions": "本地测试",
                              "tools": [{"name": "sv_eval", "inputSchema": {"type": "object"}}]}
HTTP_POST = proxy.post


def decode_object(text: str | bytes) -> proxy.JsonObject:
    decoded: object = json.loads(text)
    return proxy.json_object(decoded)


def request_object(request: Request) -> proxy.JsonObject:
    assert isinstance(request.data, bytes)
    return decode_object(request.data)


def handled(message: proxy.JsonObject) -> proxy.JsonObject:
    reply = proxy.handle(message)
    assert reply is not None
    return proxy.json_object(reply["result"])


@dataclass
class ProxyFixture:
    snapshot: Path
    cache: Path
    registry: Path
    live: set[int]
    hosts: dict[str, proxy.JsonObject | list[int] | Exception | None]
    post: MagicMock


class ProxyTests(unittest.TestCase):
    _fixture: ProxyFixture | None = None

    @property
    def fixture(self) -> ProxyFixture:
        assert self._fixture is not None
        return self._fixture

    def setUp(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory()))
        snapshot = root / "sv_mcp_snapshot.json"
        snapshot.write_text(json.dumps(LISTING, ensure_ascii=False), encoding="utf-8")
        cache = root / "sv1-mcp" / "tools.json"
        registry = root / "sv1-mcp" / "instances"
        registry.mkdir(parents=True)
        self.enterContext(patch.multiple(proxy, FIXED_URL=None, CACHE=cache, SNAPSHOT=snapshot, _selected=None))
        self.enterContext(patch.object(proxy.sv_instances, "INSTANCE_DIR", registry))
        live: set[int] = set()
        self.enterContext(patch.object(proxy.sv_instances, "_host_status", side_effect=live.__contains__))
        post = self.enterContext(patch.object(proxy, "post", side_effect=self.reply))
        self._fixture = ProxyFixture(snapshot, cache, registry, live, {}, post)

    def register(self, pid: int, port: int, owner: str = "user", *, started: int | None = None,
                 sessionId: str | None = None) -> str:
        entry: proxy.JsonObject = {"pid": pid, "port": port, "owner": owner,
                                   "startedAt": pid if started is None else started}
        if sessionId is not None:
            entry["sessionId"] = sessionId
        (self.fixture.registry / f"{pid}.json").write_text(json.dumps(entry), encoding="utf-8")
        self.fixture.live.add(pid)
        url = proxy.sv_instances.url_of(port)
        self.fixture.hosts[url] = {"pid": pid, "productVersion": "1.11.0b1", "window": {"enabled": True},
                                   "project": {"fileName": f"{pid}.svp", "modified": False}}
        return url

    def host(self, url: str) -> proxy.JsonObject:
        info = self.fixture.hosts[url]
        assert isinstance(info, dict)
        return info

    def reply(self, message: Mapping[str, object], _timeout: int, url: str | None, *,
              expected_pid: int | None = None) -> proxy.JsonObject:
        assert url is not None
        info = self.fixture.hosts[url]
        if isinstance(info, Exception):
            raise info
        result: object
        if message["method"] == "initialize":
            result = {"serverInfo": {"name": url}, "instructions": LISTING["instructions"]}
        elif message["method"] == "tools/list":
            result = {"tools": LISTING["tools"]}
        elif proxy.json_object(message["params"])["name"] == "sv_host_info":
            result = proxy.text_result(info)
        else:
            self.assertEqual(expected_pid, None if proxy.FIXED_URL else self.host(url)["pid"])
            result = proxy.text_result(url)
        return {"jsonrpc": "2.0", "id": "host-id", "result": result}

    def call(self, name: str = "sv_eval", arguments: object = None, *, error: bool = False) -> str:
        params = CALL["params"] if name == "sv_eval" else {"name": name, "arguments": {} if arguments is None else arguments}
        reply = proxy.handle({**CALL, "params": params})
        assert reply is not None
        self.assertEqual(reply["id"], CALL["id"])
        result = proxy.json_object(reply["result"])
        self.assertIs(result["isError"], error, result)
        first, = proxy.json_array(result["content"])
        text = proxy.json_object(first)["text"]
        assert isinstance(text, str)
        return text

    def test_no_host_uses_snapshot_and_lists_two_local_tools(self):
        init = handled(INITIALIZE)
        self.assertEqual(init["protocolVersion"], "2025-03-26")
        self.assertEqual(init["serverInfo"], LISTING["serverInfo"])
        self.assertEqual(init["instructions"], LISTING["instructions"] + proxy.INSTANCE_INSTRUCTIONS)
        self.assertEqual(handled(LIST)["tools"], LISTING["tools"] + proxy.PROXY_TOOLS)
        self.assertEqual([tool["name"] for tool in proxy.PROXY_TOOLS], ["sv_instances", "sv_select_instance"])
        self.assertIn("no registered host", self.call(error=True))
        self.assertEqual(decode_object(self.call("sv_instances")), {"instances": [], "selected": None})
        self.fixture.post.assert_not_called()

    def test_missing_snapshot_and_invalid_cache_leave_local_tools_available(self):
        self.fixture.cache.write_text('{"tools": null}', encoding="utf-8")
        self.assertEqual(handled(LIST)["tools"], LISTING["tools"] + proxy.PROXY_TOOLS)
        self.fixture.snapshot.unlink()
        self.assertEqual(handled(LIST)["tools"], proxy.PROXY_TOOLS)

    def test_offline_proxy_connects_to_first_host_when_ready_and_recovers_same_target(self):
        self.assertIn("no registered host", self.call(error=True))
        url = self.register(11, 28761)
        info = self.fixture.hosts[url]
        self.fixture.hosts[url] = OSError("UI starting")
        self.assertEqual(self.call(error=True), proxy.MISMATCH.format(pid=11, port=28761))
        self.fixture.hosts[url] = info
        self.assertEqual(self.call(), url)
        self.fixture.hosts[url] = urllib.error.URLError(ConnectionRefusedError())
        self.assertIn("no answer at " + url, self.call(error=True))
        self.fixture.hosts[url] = info
        with patch.object(proxy.sv_instances, "_host_status", return_value=None):
            self.assertIn(proxy.GONE.format(pid=11), self.call(error=True))
        self.assertEqual(self.call(), url)
        self.assertEqual(self.fixture.post.call_args.args, (CALL, 1800, url))
        self.assertEqual(self.fixture.post.call_args.kwargs, {"expected_pid": 11})

    def test_listing_uses_first_then_selected_host_without_selecting_it(self):
        first = self.register(11, 28761)
        second = self.register(22, 28762, "agent")
        self.assertEqual(proxy.json_object(handled(INITIALIZE)["serverInfo"])["name"], first)
        self.fixture.post.reset_mock()
        self.assertIn("Several Synthesizer V hosts", self.call(error=True))
        self.fixture.post.assert_not_called()
        self.assertEqual(decode_object(self.call("sv_select_instance", {"pid": 22})), self.host(second))
        self.assertEqual(self.call(), second)
        init = handled(INITIALIZE)
        self.assertEqual(proxy.json_object(init["serverInfo"])["name"], second)
        self.assertEqual(decode_object(self.fixture.cache.read_text(encoding="utf-8"))["tools"], LISTING["tools"])
        self.assertEqual(set(self.fixture.cache.parent.iterdir()), {self.fixture.registry, self.fixture.cache})
        self.fixture.live.clear()
        self.assertEqual(handled(INITIALIZE), init)

    def test_selected_host_remains_target_when_another_appears(self):
        chosen = self.register(22, 28762)
        self.assertEqual(self.call(), chosen)
        self.register(11, 28761)
        self.assertEqual(self.call(), chosen)

    def test_target_loss_keeps_requiring_reselection_even_for_one_remaining_host(self):
        self.register(11, 28761)
        remaining = self.register(22, 28762)
        self.call("sv_select_instance", {"pid": 11})
        self.fixture.live.remove(11)
        self.fixture.post.reset_mock()
        for _ in range(2):
            error = self.call(error=True)
            self.assertIn(proxy.GONE.format(pid=11), error)
            self.assertIn("pid 22", error)
        self.fixture.post.assert_not_called()
        self.call("sv_select_instance", {"pid": 22})
        self.assertEqual(self.call(), remaining)

    def test_target_loss_with_no_registered_hosts_does_not_erase_the_choice(self):
        self.register(11, 28761)
        self.call()
        self.fixture.live.clear()
        self.assertEqual(self.call(error=True), proxy.GONE.format(pid=11))
        self.register(22, 28761)
        self.fixture.post.reset_mock()
        self.assertIn(proxy.GONE.format(pid=11), self.call(error=True))
        self.fixture.post.assert_not_called()

    def test_same_pid_with_changed_port_start_time_or_session_is_a_different_target(self):
        changes = ((28762, 30, "a" * 32), (28761, 31, "a" * 32), (28761, 30, "b" * 32))
        for port, started, token in changes:
            with self.subTest(port=port, started=started, token=token), patch.object(proxy, "_selected", None):
                first = self.register(11, 28761, started=30, sessionId="a" * 32)
                self.assertEqual(self.call(), first)
                self.register(11, port, started=started, sessionId=token)
                self.fixture.post.reset_mock()
                self.assertIn(proxy.GONE.format(pid=11), self.call(error=True))
                self.fixture.post.assert_not_called()

    def test_only_host_with_wrong_pid_or_malformed_info_is_never_selected(self):
        url = self.register(11, 28761)
        cases: tuple[proxy.JsonObject | list[int] | None, ...] = ({"pid": 22}, {"pid": 11.0}, None, [11])
        for info in cases:
            with self.subTest(info=info):
                self.fixture.hosts[url] = info
                self.fixture.post.reset_mock()
                self.assertEqual(self.call(error=True), proxy.MISMATCH.format(pid=11, port=28761))
                self.fixture.post.assert_called_once()
                request = proxy.json_object(self.fixture.post.call_args.args[0])
                self.assertEqual(self.fixture.post.call_args.kwargs["expected_pid"], 11)
                self.assertEqual(proxy.json_object(request["params"])["name"], "sv_host_info")

    def test_registration_changed_during_pid_check_prevents_forwarding(self):
        self.register(11, 28761, sessionId="a" * 32)

        def changed(message: proxy.JsonObject, timeout: int, url: str, *, expected_pid: int) -> proxy.JsonObject:
            reply = self.reply(message, timeout, url, expected_pid=expected_pid)
            self.register(11, 28761, sessionId="b" * 32)
            return reply

        self.fixture.post.side_effect = changed
        self.assertEqual(self.call(error=True), proxy.MISMATCH.format(pid=11, port=28761))
        self.fixture.post.assert_called_once()
        request = proxy.json_object(self.fixture.post.call_args.args[0])
        self.assertEqual(proxy.json_object(request["params"])["name"], "sv_host_info")

    def test_instances_reports_selection_and_host_errors_without_leaking_other_project_details(self):
        first = self.register(11, 28761)
        selected = self.register(22, 28762, "agent")
        offline = self.register(33, 28763)
        wrong = self.register(44, 28764)
        self.fixture.hosts[offline] = OSError("UI offline")
        self.host(wrong)["pid"] = 55
        self.call("sv_select_instance", {"pid": 22})
        listing = decode_object(self.call("sv_instances"))
        self.assertEqual(listing["selected"], 22)
        entries = [proxy.json_object(entry) for entry in proxy.json_array(listing["instances"])]
        self.assertEqual(entries[:2], [
            {**self.host(first), "port": 28761, "owner": "user", "selected": False},
            {**self.host(selected), "port": 28762, "owner": "agent", "selected": True},
        ])
        self.assertEqual(entries[2]["error"], "UI offline")
        mismatch = entries[3]["error"]
        assert isinstance(mismatch, str)
        self.assertIn("answers as pid 55", mismatch)
        self.assertNotIn("project", entries[3])

    def test_bad_selection_preserves_previous_target(self):
        first = self.register(11, 28761)
        second = self.register(22, 28762)
        self.call("sv_select_instance", {"pid": 11})
        self.fixture.post.reset_mock()
        for args in ({}, [], {"pid": True}, {"pid": 0}, {"pid": 11.0}, {"pid": "11"}, {"pid": 11, "extra": 1}):
            with self.subTest(args=args):
                self.assertIn("Invalid arguments", self.call("sv_select_instance", args, error=True))
        self.assertIn("No running Synthesizer V host has pid 99", self.call("sv_select_instance", {"pid": 99}, error=True))
        self.fixture.post.assert_not_called()
        self.host(second)["pid"] = 33
        self.assertIn("answers as pid 33", self.call("sv_select_instance", {"pid": 22}, error=True))
        self.assertEqual(self.call(), first)

    def test_fixed_url_bypasses_discovery_and_reports_timeout_without_retry(self):
        url = proxy.sv_instances.url_of(29900)
        self.fixture.hosts[url] = {"pid": 90}
        with patch.object(proxy, "FIXED_URL", url), patch.object(proxy.sv_instances, "live_instances") as registry:
            self.assertEqual(handled(LIST)["tools"], LISTING["tools"])
            self.assertEqual(handled(INITIALIZE)["instructions"], LISTING["instructions"])
            self.assertEqual(self.call("sv_instances"), url)  # This name is forwarded, not handled locally.
            for name, minimum in (("sv_open_project", 420), ("sv_render", 420), ("sv_eval", 1800)):
                with self.subTest(name=name):
                    self.fixture.post.reset_mock()
                    self.fixture.hosts[url] = TimeoutError()
                    self.assertIn("The host may still be working", self.call(name, error=True))
                    self.fixture.post.assert_called_once()
                    self.assertGreaterEqual(self.fixture.post.call_args.args[1], minimum)
                    self.assertEqual(self.fixture.post.call_args.args[2], url)
            registry.assert_not_called()

    def test_write_snapshot_uses_fixed_url_and_writes_summary_to_stderr(self):
        url = proxy.sv_instances.url_of(29900)
        self.fixture.hosts[url] = {"pid": 90}
        with patch.object(proxy, "FIXED_URL", url), patch("sys.stdout", new_callable=StringIO) as stdout, \
                patch("sys.stderr", new_callable=StringIO) as stderr:
            proxy.write_snapshot()
        self.assertEqual(decode_object(self.fixture.snapshot.read_text(encoding="utf-8")),
                         {**LISTING, "serverInfo": {"name": url}})
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("1 tools", stderr.getvalue())
        self.assertEqual([call.args[1:] for call in self.fixture.post.call_args_list], [(10, url), (10, url)])

    def test_fixed_url_uses_stock_snapshot_and_preserves_discovery_cache(self) -> None:
        url = proxy.sv_instances.url_of(29900)
        cached_tools = [{"name": "discovered_sv1_tool"}]
        foreign_tools = [{"name": "other_version_tool"}]
        cached = {**LISTING, "tools": cached_tools}
        self.fixture.cache.write_text(json.dumps(cached), encoding="utf-8")
        self.fixture.hosts[url] = {"pid": 90}
        with patch.object(proxy, "FIXED_URL", url):
            self.fixture.post.side_effect = [{"result": LISTING}, {"result": {"tools": foreign_tools}}]
            self.assertEqual(handled(LIST)["tools"], foreign_tools)
            self.fixture.post.side_effect = OSError("offline")
            self.assertEqual(handled(LIST)["tools"], LISTING["tools"])
        self.assertEqual(decode_object(self.fixture.cache.read_text(encoding="utf-8")), cached)
        self.assertEqual(handled(LIST)["tools"], cached_tools + proxy.PROXY_TOOLS)

    def test_action_keeps_resolved_pid_after_reselection_and_reports_http_conflict(self) -> None:
        original = self.register(11, 28761)
        self.register(22, 28762)
        self.call("sv_select_instance", {"pid": 11})
        resolve = proxy.resolve_target
        forwarded: list[Request] = []

        def reselect() -> proxy.Target | str:
            target = resolve()
            proxy.select_instance({"pid": 22})
            return target

        def urlopen(request: Request, *, timeout: int) -> BytesIO:
            message = request_object(request)
            if proxy.json_object(message["params"])["name"] == "sv_host_info":
                self.assertEqual(request.get_header("X-sv1-pid"), "22")
                self.assertEqual(timeout, 10)
                reply = self.reply(message, timeout, request.full_url)
                return BytesIO(json.dumps(reply).encode("utf-8"))
            forwarded.append(request)
            raise urllib.error.HTTPError(request.full_url, 409, "Conflict", Message(), None)

        with patch.object(proxy, "resolve_target", side_effect=reselect), patch.object(proxy, "post", HTTP_POST), \
                patch("urllib.request.urlopen", side_effect=urlopen):
            error = self.call(error=True)
        action, = forwarded
        self.assertEqual(action.full_url, original)
        self.assertEqual(action.get_header("X-sv1-pid"), "11")
        self.assertEqual(request_object(action), CALL)
        self.assertIn("pid 11", error)
        self.assertIn("sv_select_instance", error)
        current = resolve()
        assert isinstance(current, proxy.Target)
        self.assertEqual(current.pid, 22)


class StdioTests(unittest.TestCase):
    def test_cli_snapshot_url_overrides_environment(self):
        script = Path(proxy.__file__).resolve()
        url = "http://127.0.0.1:29999/mcp"
        args = [str(script), "--write-snapshot", "--url", url]
        replies = [LISTING, {"tools": LISTING["tools"]}]

        def urlopen(request: Request, *, timeout: int) -> BytesIO:
            self.assertEqual(request.full_url, url)
            self.assertEqual(request.get_method(), "POST")
            self.assertIsNone(request.get_header("X-sv1-pid"))
            self.assertEqual(timeout, 10)
            return BytesIO(json.dumps({"result": replies.pop(0)}).encode("utf-8"))

        with patch.object(sys, "argv", args), patch.object(sys, "path", sys.path.copy()), \
                patch.dict(os.environ, {"SVMCP_URL": "http://127.0.0.1:29998/mcp"}), \
                patch("urllib.request.urlopen", side_effect=urlopen) as request, \
                patch.object(Path, "write_text", autospec=True) as write, patch("sys.stderr", new_callable=StringIO):
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual([request_object(call.args[0])["method"] for call in request.call_args_list],
                         ["initialize", "tools/list"])
        path, contents = write.call_args.args
        self.assertEqual(path, script.with_name("sv_mcp_snapshot.json"))
        self.assertEqual(decode_object(contents), LISTING)

    def test_cli_finishes_accepted_requests_after_stdin_closes(self):
        root = self.enterContext(TemporaryDirectory())
        env = {**os.environ, "LOCALAPPDATA": root}
        env.pop("SVMCP_URL", None)
        completed = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(Path(proxy.__file__).resolve())],
            input=json.dumps(LIST) + "\n", capture_output=True, text=True,
            encoding="utf-8", env=env, cwd=root, timeout=10, check=True,
        )
        self.assertEqual(completed.stderr, "")
        reply = decode_object(completed.stdout)
        self.assertEqual(reply["id"], LIST["id"])
        tools = proxy.json_array(proxy.json_object(reply["result"])["tools"])
        self.assertIn("sv_instances", [proxy.json_object(tool)["name"] for tool in tools])

    def test_cli_emits_only_json_lines_after_parse_error_and_notification(self):
        root = self.enterContext(TemporaryDirectory())
        env = {**os.environ, "LOCALAPPDATA": root}
        env.pop("SVMCP_URL", None)
        script = Path(proxy.__file__).resolve()
        command = [sys.executable, "-B", "-X", "utf8", str(script)]
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, encoding="utf-8", env=env, cwd=root) as process:
            stdin, stdout, stderr = process.stdin, process.stdout, process.stderr
            assert stdin is not None and stdout is not None and stderr is not None
            deadline = threading.Timer(15, process.kill)
            deadline.start()
            try:
                notification = {"jsonrpc": "2.0", "method": "notifications/initialized"}
                ping = {"jsonrpc": "2.0", "method": "ping", "id": "问候"}
                for line in ("{", json.dumps(notification), json.dumps(ping, ensure_ascii=False)):
                    print(line, file=stdin, flush=True)
                parse_error = decode_object(stdout.readline())
                self.assertEqual(proxy.json_object(parse_error["error"])["code"], -32700)
                self.assertEqual(decode_object(stdout.readline()), {"jsonrpc": "2.0", "id": "问候", "result": {}})
                stdin.close()
                self.assertEqual(process.wait(timeout=5), 0)
                self.assertEqual(stdout.read(), "")
                self.assertEqual(stderr.read(), "")
            finally:
                deadline.cancel()
                if process.poll() is None:
                    process.kill()


if __name__ == "__main__":
    unittest.main()
