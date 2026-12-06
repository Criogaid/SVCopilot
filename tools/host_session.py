"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（供调声示例与服务端实机检查使用）。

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


def _main_window(pid):
    """该进程可见的、面积最大的带标题顶层窗口句柄（宿主主窗口）；找不到时返回 None。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            rect = wintypes.RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                found.append(((rect.right - rect.left) * (rect.bottom - rect.top), hwnd))
        return True

    user32.EnumWindows(visit, 0)
    return max(found)[1] if found else None


def stop_host(host, close_seconds=20):
    """结束 start_host 启动的那个进程，返回退出码。

    先请宿主正常退出，让它有机会写回自己的设置与登录状态：确认 MCP 端点属于该进程后，
    把工程存到临时目录下固定的 sv2-host-session-exit.svp（否则退出时宿主会询问是否保存），
    再向该进程的主窗口发送 WM_QUERYENDSESSION（系统注销时发给程序的同一条消息；宿主主窗口忽略
    WM_CLOSE 与 SC_CLOSE，JUCE 对这条消息调用应用自己的退出流程）。宿主在 close_seconds 内没有退出
    （例如另有询问窗口未关）时强制结束。
    """
    if host.poll() is None:
        try:
            if call_tool("sv_host_info", timeout=10)["pid"] == host.pid:
                exit_project = os.path.join(os.environ.get("TEMP", os.path.dirname(HOST_EXE)), "sv2-host-session-exit.svp")
                call_tool("sv_save_project", {"path": exit_project, "overwrite": True}, timeout=30)
        except (OSError, ToolError, KeyError):
            pass
        window = _main_window(host.pid)
        if window:
            import ctypes
            from ctypes import wintypes
            WM_QUERYENDSESSION, SMTO_ABORTIFHUNG = 0x0011, 0x0002
            send = ctypes.windll.user32.SendMessageTimeoutW
            send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                             wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
            send(window, WM_QUERYENDSESSION, 0, 0, SMTO_ABORTIFHUNG, 5000, ctypes.byref(ctypes.c_size_t()))
            try:
                return host.wait(timeout=close_seconds)
            except subprocess.TimeoutExpired:
                pass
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
