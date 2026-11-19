"""离线检查：假宿主加载 mcp/dwmapi.dll 后，MCP 握手和工具调用可用，工具在界面线程执行。"""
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


def main():
    host = subprocess.Popen([str(ROOT / "build" / "synthv-studio.exe"), str(ROOT / "dwmapi.dll")])
    try:
        for _ in range(50):
            try:
                status, reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                      "params": {"protocolVersion": "2025-03-26"}})
                break
            except OSError:
                assert host.poll() is None, f"fake host exited with {host.returncode}"
                time.sleep(0.1)
        else:
            raise AssertionError("server did not start")
        assert status == 200 and reply["id"] == 1
        assert reply["result"]["protocolVersion"] == "2025-03-26"
        assert "tools" in reply["result"]["capabilities"]

        assert post({"jsonrpc": "2.0", "method": "notifications/initialized"}) == (202, None)
        assert post({"jsonrpc": "2.0", "id": "p", "method": "ping"})[1] == {"jsonrpc": "2.0", "id": "p", "result": {}}

        tools = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})[1]["result"]["tools"]
        assert [tool["name"] for tool in tools] == ["sv_host_info"]
        assert tools[0]["inputSchema"]["type"] == "object"

        call = post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": "sv_host_info", "arguments": {}}})[1]["result"]
        assert call["isError"] is False
        info = json.loads(call["content"][0]["text"])
        assert info["pid"] == host.pid
        assert info["uiThreadId"] > 0
        assert Path(info["executable"]).name == "synthv-studio.exe"

        assert "error" in post({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "nope"}})[1]
        assert post({"jsonrpc": "2.0", "id": 5, "method": "nope"})[1]["error"]["code"] == -32601
        assert status_of(lambda: post({"jsonrpc": "2.0", "id": 6, "method": "ping"},
                                      {"Origin": "http://evil.example"})) == 403
        assert status_of(lambda: urllib.request.urlopen(URL, timeout=5).status) == 405
        print("mcp offline check: passed")
    finally:
        host.terminate()
        host.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
