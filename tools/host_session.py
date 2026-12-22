"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（供调声示例与服务端实机检查使用）。

只操作自己启动的那个进程：保留 Popen 句柄，按该句柄结束，从不按进程名查找或结束进程。
当前宿主是 Synthesizer V Studio Pro 1.11.0b1（synthv-flat.exe 启动，引擎在 synthv-studio.mz）。
进程内原生工具只接受这一版；字节核对失败就拒绝执行。
禁止直接操作键盘或鼠标，也不允许宿主弹出模态窗口。
"""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

DEFAULT_HOST_EXE = r"C:\Program Files\Synthesizer V Studio Flat\synthv-flat.exe"
HOST_EXE = os.environ.get("SVMCP_HOST_EXE") or DEFAULT_HOST_EXE
# 专用宿主崩溃时，DLL 把异常摘要（.txt）和小型转储（.dmp）写到这里；调用方可用 extra_env 改写或置空。
CRASH_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "crash")
HOST_IMAGE = "synthv-flat.exe"
ENGINE_IMAGE = "synthv-studio.mz"
HOST_IMAGES = frozenset({HOST_IMAGE, ENGINE_IMAGE})


def _host_exe() -> str:
    """Return the configured host executable path, honoring SVMCP_HOST_EXE and test patches on HOST_EXE."""
    if HOST_EXE != DEFAULT_HOST_EXE:
        return HOST_EXE
    return os.environ.get("SVMCP_HOST_EXE") or HOST_EXE
MCP_URL = "http://127.0.0.1:28761/mcp"
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


class _HostProcess(subprocess.Popen[bytes]):
    """启动器持有进程句柄，只有核对成功后才会记录引擎 PID。"""

    def __init__(self, executable: str, arguments: tuple[str, ...], env: dict[str, str]):
        super().__init__([executable, *arguments], cwd=os.path.dirname(executable), env=env,
                         creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
        self.mcp_pid = self.pid


class ToolError(RuntimeError):
    """工具返回 isError 时抛出，文本为工具给出的错误信息。"""


def rpc(method, params=None, timeout=60):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    request = urllib.request.Request(MCP_URL, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


# 各工具的客户端默认超时（秒），比服务端自己的最长等待多留余量，免得服务端仍在正常工作时客户端先放弃：
# sv_open_project 先等合成最多 180 秒；sv_render 的 wait 最多 300 秒；sv_eval 运行时间由脚本决定。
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
    """本机所有专用宿主进程（含启动器与引擎）的 pid。只列出，不对它们做任何操作。"""
    allowed = HOST_IMAGES | {Path(_host_exe()).name.lower()}
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True, errors="replace", check=True,
                         creationflags=CREATE_NO_WINDOW).stdout
    return [int(row[1]) for row in csv.reader(out.splitlines())
            if len(row) >= 2 and row[0].lower() in allowed and row[1].isdigit()]


def other_host_running():
    """是否已有专用宿主在运行（包括没加载 MCP 服务的用户宿主），或 MCP 端口有应答。"""
    if host_processes():
        return True
    try:
        rpc("ping", timeout=2)
        return True
    except OSError:
        return False


def owns_mcp(host, info_pid=None):
    """判断 MCP 端点是否属于 start_host 启动的这一对启动器/引擎进程。"""
    if info_pid is None:
        info_pid = call_tool("sv_host_info", timeout=10)["pid"]
    return info_pid in {host.pid, getattr(host, "mcp_pid", host.pid)}


def start_host(extra_env=None, arguments=(), startup_seconds=90):
    """启动专用宿主并等到界面线程可用。返回 (Popen, sv_host_info 结果)。"""
    if other_host_running():
        raise RuntimeError("a Synthesizer V host is already running or an MCP endpoint is answering; "
                           "refusing to start another one next to a host this run did not start")
    env = {**os.environ, "SVMCP_CRASH_DIR": CRASH_DIR, **(extra_env or {})}
    if env["SVMCP_CRASH_DIR"]:
        os.makedirs(env["SVMCP_CRASH_DIR"], exist_ok=True)
    host_exe = _host_exe()
    host = _HostProcess(host_exe, tuple(arguments), env)
    deadline = time.time() + startup_seconds
    while time.time() < deadline:
        if host.poll() is not None:
            raise RuntimeError(f"host exited during startup with code {host.returncode}")
        try:
            info = call_tool("sv_host_info", timeout=40)
        except (OSError, ToolError):
            time.sleep(0.5)
            continue
        # A different Flat installation can win the port race after other_host_running().
        # Validate the engine before registering its PID as a shutdown target.
        if info["pid"] != host.pid and (
            _image_name(info["pid"]).lower() != ENGINE_IMAGE
            or Path(info.get("executable") or "").resolve() != Path(host_exe).resolve().with_name(ENGINE_IMAGE)
        ):
            stop_host(host)
            raise RuntimeError(f"MCP endpoint belongs to pid {info['pid']}, not the started pid {host.pid}")
        host.mcp_pid = info["pid"]
        other_windows = (info.get("window") or {}).get("otherWindows", 0)
        if other_windows > 0:
            stop_host(host)
            raise RuntimeError(f"host spawned {other_windows} unexpected extra window(s) during startup")
        return host, info
    stop_host(host)
    raise RuntimeError("host did not become ready")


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

    先中止可能正在进行的导出并刷新状态（恢复临时格式覆盖），再把工程存到临时目录下固定的
    sv1-host-session-exit.svp 以清除未保存标记，最后向主窗口发送 WM_QUERYENDSESSION
    触发正常退出流程（不使用任何键鼠模拟或弹窗应答）。超时后强制结束。
    """
    if host.poll() is None:
        try:
            if owns_mcp(host):
                try:
                    call_tool("sv_render", {"action": "abort"}, timeout=5)
                    call_tool("sv_render", {"action": "status"}, timeout=5)
                except (OSError, ToolError):
                    pass
                exit_project = os.path.join(os.environ.get("TEMP", os.path.dirname(_host_exe())), "sv1-host-session-exit.svp")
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


def install_dll(local_dll, target_name="dwmapi.dll"):
    """把构建出的 DLL 复制到宿主安装目录（支持子目录如 plugins/menu_fix.dll）并核对哈希。只能在没有宿主运行时调用。"""
    source_path = Path(local_dll).resolve()
    target = Path(_host_exe()).parent / target_name
    source_digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == source_digest:
        return source_digest
    if other_host_running():
        raise RuntimeError("a host is running; the installed DLL is locked and must not be replaced")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, target)
    except PermissionError:
        script = Path(os.environ.get("TEMP", ".")) / "sv1-install-dll.ps1"
        source_escaped = str(source_path).replace("'", "''")
        dest_escaped = str(target).replace("'", "''")
        parent_escaped = str(target.parent).replace("'", "''")
        script.write_text(
            f"New-Item -ItemType Directory -Force -Path '{parent_escaped}' | Out-Null\n"
            f"Copy-Item -LiteralPath '{source_escaped}' -Destination '{dest_escaped}' -Force\n",
            encoding="utf-8")
        try:
            subprocess.run(["gsudo", "powershell", "-NoProfile", "-File", str(script)],
                           check=True, creationflags=CREATE_NO_WINDOW)
        finally:
            script.unlink(missing_ok=True)
    target_digest = hashlib.sha256(target.read_bytes()).hexdigest()
    if source_digest != target_digest:
        raise RuntimeError("installed DLL hash differs from the local build")
    return target_digest
