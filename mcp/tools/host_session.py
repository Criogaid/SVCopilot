"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（仅供 mcp/ 下的工具和实机检查使用）。

只操作自己启动的那个进程：保留 Popen 句柄，按该句柄结束，从不按进程名查找或结束进程。
"""
import json
import os
import subprocess
import time
import urllib.request

HOST_EXE = r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe"
MCP_URL = "http://127.0.0.1:28765/mcp"
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


class ToolError(RuntimeError):
    """工具返回 isError 时抛出，文本为工具给出的错误信息。"""


def rpc(method, params=None, timeout=60):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    request = urllib.request.Request(MCP_URL, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def call_tool(name, arguments=None, timeout=60):
    reply = rpc("tools/call", {"name": name, "arguments": arguments or {}}, timeout)
    if "error" in reply:
        raise ToolError(json.dumps(reply["error"]))
    result = reply["result"]
    text = result["content"][0]["text"]
    if result["isError"]:
        raise ToolError(text)
    return json.loads(text)


def other_host_running():
    """是否已有不属于本次运行的宿主在监听 MCP 端口。"""
    try:
        rpc("ping", timeout=2)
        return True
    except OSError:
        return False


def start_host(extra_env=None, arguments=(), startup_seconds=90):
    """启动专用宿主并等到界面线程可用。返回 (Popen, sv_host_info 结果)。"""
    if other_host_running():
        raise RuntimeError("an MCP endpoint is already answering; refusing to touch a host this run did not start")
    env = dict(os.environ, **(extra_env or {}))
    host = subprocess.Popen([HOST_EXE, *arguments], cwd=os.path.dirname(HOST_EXE), env=env,
                            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
    deadline = time.time() + startup_seconds
    while time.time() < deadline:
        if host.poll() is not None:
            raise RuntimeError(f"host exited during startup with code {host.returncode}")
        try:
            info = call_tool("sv_host_info", timeout=40)
        except (OSError, ToolError):
            time.sleep(0.5)
            continue
        if info["pid"] != host.pid:
            raise RuntimeError(f"MCP endpoint belongs to pid {info['pid']}, not the started pid {host.pid}")
        return host, info
    stop_host(host)
    raise RuntimeError("host did not become ready")


def stop_host(host):
    """结束 start_host 启动的那个进程，返回退出码。"""
    if host.poll() is None:
        host.terminate()
    return host.wait(timeout=15)


def install_dll(local_dll):
    """把构建出的 dwmapi.dll 复制到宿主安装目录并核对哈希。只能在没有宿主运行时调用。"""
    import hashlib
    import shutil
    from pathlib import Path
    if other_host_running():
        raise RuntimeError("a host is running; the installed DLL is locked and must not be replaced")
    target = Path(HOST_EXE).with_name("dwmapi.dll")
    shutil.copyfile(local_dll, target)
    digests = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (local_dll, target)]
    if digests[0] != digests[1]:
        raise RuntimeError("installed DLL hash differs from the local build")
    return digests[0]
