"""离线检查：假宿主加载 server/dwmapi.dll 后，MCP 握手和工具调用可用，工具在界面线程执行；
经宿主 Lua 引擎实现的工具在未核对的宿主里拒绝执行。"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:28765/mcp"


def post(payload, headers=None):
    request = urllib.request.Request(
        URL, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(request, timeout=5) as response:
        body = response.read()
        return response.status, json.loads(body) if body else None


def status_of(call):
    try:
        return call()[0]
    except urllib.error.HTTPError as error:
        return error.code


def tool_names():
    return [tool["name"] for tool in post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})[1]["result"]["tools"]]


def call(name, arguments=None):
    return post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                 "params": {"name": name, "arguments": arguments or {}}})[1]


class FakeHost:
    def __init__(self):
        self.process = subprocess.Popen([str(ROOT / "build" / "synthv-studio.exe"), str(ROOT / "dwmapi.dll")])

    def __enter__(self):
        for _ in range(50):
            try:
                post({"jsonrpc": "2.0", "id": 0, "method": "ping"})
                return self.process
            except OSError:
                assert self.process.poll() is None, f"fake host exited with {self.process.returncode}"
                time.sleep(0.1)
        raise AssertionError("server did not start")

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(timeout=5)


def check_protocol(host):
    status, reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-03-26"}})
    assert status == 200 and reply["id"] == 1
    assert reply["result"]["protocolVersion"] == "2025-03-26"
    assert "tools" in reply["result"]["capabilities"]

    assert post({"jsonrpc": "2.0", "method": "notifications/initialized"}) == (202, None)
    assert post({"jsonrpc": "2.0", "id": "p", "method": "ping"})[1] == {"jsonrpc": "2.0", "id": "p", "result": {}}

    result = call("sv_host_info")["result"]
    assert result["isError"] is False
    info = json.loads(result["content"][0]["text"])
    assert info["pid"] == host.pid
    assert info["uiThreadId"] > 0
    assert Path(info["executable"]).name == "synthv-studio.exe"

    assert "error" in call("nope")
    assert post({"jsonrpc": "2.0", "id": 5, "method": "nope"})[1]["error"]["code"] == -32601
    assert status_of(lambda: post({"jsonrpc": "2.0", "id": 6, "method": "ping"},
                                  {"Origin": "http://evil.example"})) == 403
    assert status_of(lambda: urllib.request.urlopen(URL, timeout=5).status) == 405


def main():
    with FakeHost() as host:
        check_protocol(host)
        assert tool_names() == ["sv_host_info", "sv_project_overview", "sv_eval", "sv_list_singers", "sv_set_singer"]
        # 假宿主不是核对过的版本，宿主工具必须拒绝而不是去调用宿主地址
        refused = call("sv_project_overview")["result"]
        assert refused["isError"] is True and refused["_meta"]["sv-mcp/luaExecuted"] is False
        assert call("sv_eval", {"source": "return 7"})["result"]["isError"] is True
        assert call("sv_eval", {"source": 7})["result"]["isError"] is True
        assert call("sv_eval", {"source": "return 7", "extra": 1})["result"]["isError"] is True
        assert call("sv_list_singers")["result"]["isError"] is True
        assert call("sv_list_singers", {"extra": 1})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 0, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1})["result"]["isError"] is True
        assert host.poll() is None
    print("mcp offline check: passed")


if __name__ == "__main__":
    sys.exit(main())
