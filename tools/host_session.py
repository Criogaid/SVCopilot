"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（供调声示例与服务端实机检查使用）。

只操作自己启动的那个进程：保留 Popen 句柄，按该句柄结束，从不按进程名查找或结束进程。
当前宿主是 Synthesizer V Studio Pro 1.11.0b1（synthv-flat.exe 启动，引擎在 synthv-studio.mz）。
进程内原生工具只接受这一版；字节核对失败就拒绝执行。
"""
import csv
import json
import os
import subprocess
import time
import urllib.request

HOST_EXE = r"C:\Program Files\Synthesizer V Studio Flat\synthv-flat.exe"
# 专用宿主崩溃时，DLL 把异常摘要（.txt）和小型转储（.dmp）写到这里；调用方可用 extra_env 改写或置空。
CRASH_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "crash")
HOST_IMAGE = "synthv-flat.exe"
MCP_URL = "http://127.0.0.1:28761/mcp"
CREATE_NO_WINDOW = 0x08000000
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


# 各工具的客户端默认超时（秒），比服务端自己的最长等待多留余量，免得服务端仍在正常工作时客户端先放弃：
# sv_open_project 先等合成最多 180 秒、再等打开最多 60 秒；sv_render 的 wait 最多 300 秒；sv_eval 运行时间由脚本决定。
DEFAULT_TIMEOUTS = {"sv_open_project": 280, "sv_render": 330, "sv_eval": 300, "sv_add_audio_track": 120}


def call_tool(name, arguments=None, timeout=None):
    """调用一个 MCP 工具并返回解析后的 JSON；timeout 省略时按 DEFAULT_TIMEOUTS，其余工具 60 秒。"""
    if timeout is None:
        timeout = DEFAULT_TIMEOUTS.get(name, 60)
    reply = rpc("tools/call", {"name": name, "arguments": arguments or {}}, timeout)
    if "error" in reply:
        raise ToolError(json.dumps(reply["error"]))
    result = reply["result"]
    text = result["content"][0]["text"]
    if result["isError"]:
        raise ToolError(text)
    return json.loads(text)


def _image_name(pid: int) -> str:
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH", "/FI", f"PID eq {pid}"],
                         capture_output=True, text=True, errors="replace", check=False,
                         creationflags=CREATE_NO_WINDOW).stdout
    for row in csv.reader(out.splitlines()):
        if len(row) >= 2 and row[1] == str(pid):
            return row[0]
    return ""


def host_processes():
    """本机所有专用宿主进程的 pid。只列出，不对它们做任何操作。"""
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH", "/FI", f"IMAGENAME eq {HOST_IMAGE}"],
                         capture_output=True, text=True, errors="replace", check=True,
                         creationflags=CREATE_NO_WINDOW).stdout
    return [int(row[1]) for row in csv.reader(out.splitlines())
            if len(row) >= 2 and row[0].lower() == HOST_IMAGE and row[1].isdigit()]


def other_host_running():
    """是否已有专用宿主在运行（包括没加载 MCP 服务的用户宿主），或 MCP 端口有应答。"""
    if host_processes():
        return True
    try:
        rpc("ping", timeout=2)
        return True
    except OSError:
        return False


def start_host(extra_env=None, arguments=(), startup_seconds=90):
    """启动专用宿主并等到界面线程可用。返回 (Popen, sv_host_info 结果)。"""
    if other_host_running():
        raise RuntimeError("a Synthesizer V host is already running or an MCP endpoint is answering; "
                           "refusing to start another one next to a host this run did not start")
    env = {**os.environ, "SVMCP_CRASH_DIR": CRASH_DIR, **(extra_env or {})}
    if env["SVMCP_CRASH_DIR"]:
        os.makedirs(env["SVMCP_CRASH_DIR"], exist_ok=True)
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
        if info["pid"] != host.pid and _image_name(info["pid"]).lower() != "synthv-studio.mz":
            stop_host(host)
            raise RuntimeError(f"MCP endpoint belongs to pid {info['pid']}, not the started pid {host.pid}")
        host.mcp_pid = info["pid"]
        answer_host_questions(host, discard_on_exit=False)
        return host, info
    stop_host(host)
    raise RuntimeError("host did not become ready")


def answer_host_questions(host, discard_on_exit=False):
    """关掉宿主自己的模态询问。自动恢复选「取消」（不打开恢复文件）。
    退出询问在 discard_on_exit 时选「放弃更改」，否则选「取消」留在工程里。
    只碰这个宿主进程的窗口。返回点过的窗口标题。
    """
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
    user32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
    pids = {host.pid, getattr(host, "mcp_pid", host.pid)}
    clicked = []

    def click_button(hwnd, from_right, from_bottom):
        # JUCE draws the buttons itself. On these question dialogs the right button
        # is 取消 and the left one is 确定 / 放弃更改.
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return
        user32.SetCursorPos(rect.right - from_right, rect.bottom - from_bottom)
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        user32.mouse_event(0x0004, 0, 0, 0, 0)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value not in pids or not user32.IsWindowVisible(hwnd):
            return True
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, title, 256)
        text = title.value
        if "自动恢复" in text:
            click_button(hwnd, 70, 36)  # 取消
            clicked.append(text)
        elif text == "退出" or "放弃未保存" in text or text.startswith("退出"):
            click_button(hwnd, 180 if discard_on_exit else 70, 36)
            clicked.append(text)
        return True

    user32.EnumWindows(visit, 0)
    if clicked:
        time.sleep(0.4)
    return clicked


def titled_windows(pid: int) -> list[int]:
    """宿主可见的带标题顶层窗口，按面积从大到小排列。"""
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
    return [hwnd for _, hwnd in sorted(found, reverse=True)]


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
            # sv_host_info 报的是引擎进程（host.mcp_pid），1.11 上它不是 start_host 拿到的那个进程。
            if call_tool("sv_host_info", timeout=10)["pid"] == getattr(host, "mcp_pid", host.pid):
                exit_project = os.path.join(os.environ.get("TEMP", os.path.dirname(HOST_EXE)), "sv2-host-session-exit.svp")
                call_tool("sv_save_project", {"path": exit_project, "overwrite": True}, timeout=30)
        except (OSError, ToolError, KeyError):
            pass
        windows = titled_windows(getattr(host, "mcp_pid", host.pid))
        if windows:
            window = windows[0]
            import ctypes
            from ctypes import wintypes
            WM_QUERYENDSESSION, SMTO_ABORTIFHUNG = 0x0011, 0x0002
            send = ctypes.windll.user32.SendMessageTimeoutW
            send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                             wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
            send(window, WM_QUERYENDSESSION, 0, 0, SMTO_ABORTIFHUNG, 5000, ctypes.byref(ctypes.c_size_t()))
            deadline = time.time() + close_seconds
            while time.time() < deadline:
                answer_host_questions(host, discard_on_exit=True)
                try:
                    return host.wait(timeout=0.4)
                except subprocess.TimeoutExpired:
                    continue
    mcp_pid = getattr(host, "mcp_pid", None)
    if mcp_pid and mcp_pid != host.pid:
        subprocess.run(["taskkill", "/PID", str(mcp_pid), "/T", "/F"],
                       capture_output=True, creationflags=CREATE_NO_WINDOW)
    if host.poll() is None:
        host.terminate()
    return host.wait(timeout=15)


def install_dll(local_dll):
    """把构建出的 dwmapi.dll 复制到宿主安装目录并核对哈希。只能在没有宿主运行时调用。"""
    import hashlib
    from pathlib import Path
    if other_host_running():
        raise RuntimeError("a host is running; the installed DLL is locked and must not be replaced")
    target = Path(HOST_EXE).with_name("dwmapi.dll")
    script = Path(os.environ.get("TEMP", ".")) / "sv1-install-dll.ps1"
    source = str(Path(local_dll).resolve()).replace("'", "''")
    destination = str(target).replace("'", "''")
    script.write_text(
        f"Copy-Item -LiteralPath '{source}' -Destination '{destination}' -Force\n",
        encoding="utf-8")
    subprocess.run(["gsudo", "powershell", "-NoProfile", "-File", str(script)], check=True)
    digests = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (local_dll, target)]
    if digests[0] != digests[1]:
        raise RuntimeError("installed DLL hash differs from the local build")
    return digests[0]
