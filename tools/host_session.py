"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（供调声示例与服务端实机检查使用）。

启动器是 synthv-flat.exe，MCP 也可能运行在同目录的引擎 synthv-studio.mz 中。
每次启动用独立会话 ID 认领注册，退出时只操作已核对的端点和窗口。
实例选择和 DLL 改名参考 SV2 9143d790、472c995d（69e78730 中的版本）。
"""
import csv
import hashlib
import importlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

if __package__:
    from . import sv_instances
else:  # tools/ is on sys.path
    sv_instances = importlib.import_module("sv_instances")


DEFAULT_HOST_EXE = r"C:\Program Files\Synthesizer V Studio Flat\synthv-flat.exe"
HOST_EXE = os.environ.get("SVMCP_HOST_EXE") or DEFAULT_HOST_EXE
# 专用宿主崩溃时，DLL 把异常摘要（.txt）和小型转储（.dmp）写到这里；调用方可用 extra_env 改写或置空。
CRASH_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "crash")
HOST_IMAGE = "synthv-flat.exe"
ENGINE_IMAGE = "synthv-studio.mz"
HOST_IMAGES = frozenset({HOST_IMAGE, ENGINE_IMAGE})
_DEFAULT_URL = "http://127.0.0.1:28761/mcp"
_selected_entry = None
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


def _host_exe() -> str:
    """Return the configured host executable path, honoring SVMCP_HOST_EXE and test patches on HOST_EXE."""
    if HOST_EXE != DEFAULT_HOST_EXE:
        return HOST_EXE
    return os.environ.get("SVMCP_HOST_EXE") or HOST_EXE


class _HostProcess(subprocess.Popen[bytes]):
    """启动器持有进程句柄，只有核对成功后才会记录引擎 PID。"""

    def __init__(self, executable: str, arguments: tuple[str, ...], env: dict[str, str]):
        super().__init__([executable, *arguments], cwd=os.path.dirname(executable), env=env,
                         creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
        self.mcp_pid = self.pid
        self._mcp_entry: dict[str, str | int | float | None] | None = None
        self._mcp_executable: Path | None = None


class ToolError(RuntimeError):
    """工具返回 isError 时抛出，文本为工具给出的错误信息。"""


def current_url() -> str:
    """返回当前所选 MCP 地址，未选择实例时使用兼容端口 28761。"""
    entry = _selected_entry
    return _DEFAULT_URL if entry is None else entry["url"]


def _http_rpc(url, method, params, timeout, *, expected_pid=None):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    headers = {"Content-Type": "application/json"}
    if expected_pid is not None:
        headers["X-SV1-Pid"] = str(expected_pid)
    request = urllib.request.Request(url, data=body, method="POST", headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def rpc(method, params=None, timeout=60, *, url=None, expected_pid=None):
    entry = _selected_entry
    if url is None and entry is not None:
        _check_registration(entry)
        url, expected_pid = entry["url"], entry["pid"]
    return _http_rpc(_DEFAULT_URL if url is None else url, method, params, timeout, expected_pid=expected_pid)


# 客户端为服务端等待合成、打开工程和导出预留时间。
DEFAULT_TIMEOUTS = {"sv_open_project": 420, "sv_render": 420, "sv_eval": 300, "sv_add_audio_track": 120}


def call_tool(name, arguments=None, timeout=None, *, url=None, expected_pid=None):
    """调用 MCP 工具并解析结果。url 和 expected_pid 可固定本次请求的目标。"""
    if timeout is None:
        timeout = DEFAULT_TIMEOUTS.get(name, 60)
    params = {"name": name, "arguments": arguments or {}}
    if url is None and expected_pid is None:
        reply = rpc("tools/call", params, timeout)
    else:
        reply = rpc("tools/call", params, timeout, url=url, expected_pid=expected_pid)
    return _tool_result(reply)


def _tool_result(reply):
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
    except (OSError, ToolError):
        return False


def use_instance(pid=None):
    """选择已登记的宿主。省略 PID 时要求只有一个可选实例。"""
    if pid is not None:
        entry = sv_instances.find(pid)
        if entry is None:
            raise RuntimeError(f"no registered Synthesizer V host matches pid {pid}")
    else:
        live = sv_instances.live_instances()
        if not live:
            raise RuntimeError("no registered Synthesizer V host is running")
        if len(live) != 1:
            choices = ", ".join(f"pid {item['pid']} (port {item['port']}, owner {item['owner']})" for item in live)
            raise RuntimeError(f"several hosts are running ({choices}); pass the pid")
        entry = live[0]
    _verify_endpoint(entry)
    _select(entry)
    return entry


def _select(entry):
    global _selected_entry
    _selected_entry = entry.copy()


def _check_registration(entry):
    if sv_instances.find(entry["pid"]) != entry:
        raise ToolError(f"registration changed for pid {entry['pid']}; select a running instance")


def _matching_endpoint(info, entry):
    return (isinstance(info, dict) and info.get("pid") == entry["pid"]
            and info.get("port") == entry["port"])


def _check_endpoint(info, entry):
    if not _matching_endpoint(info, entry):
        raise ToolError(f"MCP endpoint identity mismatch for registered pid {entry['pid']} on port {entry['port']}")


def _verify_endpoint(entry, timeout=10):
    _check_registration(entry)
    info = call_tool("sv_host_info", timeout=timeout, url=entry["url"], expected_pid=entry["pid"])
    _check_endpoint(info, entry)
    _check_registration(entry)


def _matches_host(info, entry, executable):
    return (_matching_endpoint(info, entry)
            and info.get("owner") == entry["owner"] == "agent"
            and isinstance(info.get("executable"), str)
            and bool(info["executable"])
            and Path(info["executable"]).resolve() == executable)


def owns_mcp(host, info_pid=None):
    """判断当前选择的端点是否属于本次启动，或核对调用方已取得的 PID。"""
    if info_pid is None:
        info = call_tool("sv_host_info", timeout=10)
        entry = getattr(host, "_mcp_entry", None)
        if isinstance(entry, dict):
            return _matches_host(info, entry, host._mcp_executable)
        info_pid = info["pid"]
    return info_pid in {host.pid, getattr(host, "mcp_pid", host.pid)}


def start_host(extra_env=None, arguments=(), startup_seconds=90):
    """启动并选择一个专用宿主。返回 (Popen, sv_host_info 结果)。"""
    session_id = secrets.token_hex(16)
    env = {**os.environ, "SVMCP_CRASH_DIR": CRASH_DIR, **(extra_env or {}),
           "SVMCP_OWNER": "agent", "SVMCP_SESSION_ID": session_id}
    if env["SVMCP_CRASH_DIR"]:
        os.makedirs(env["SVMCP_CRASH_DIR"], exist_ok=True)
    host_exe = _host_exe()
    launcher = Path(host_exe).resolve()
    host = _HostProcess(host_exe, tuple(arguments), env)
    try:
        entry, info = _wait_for_host(host, launcher, session_id, startup_seconds)
    except BaseException:
        _cleanup_failed_start(host)
        raise
    _select(entry)
    return host, info


def _wait_for_host(host, launcher, session_id, startup_seconds):
    deadline = time.monotonic() + startup_seconds
    while (remaining := deadline - time.monotonic()) > 0:
        matches = [item for item in sv_instances.live_instances() if item.get("sessionId") == session_id]
        if len(matches) > 1:
            raise RuntimeError(f"several registrations match the session for launcher pid {host.pid}")
        if matches:
            entry = matches[0]
            pid = entry["pid"]
            executable = launcher if pid == host.pid else launcher.with_name(ENGINE_IMAGE)
            try:
                info = call_tool("sv_host_info", timeout=min(40, remaining), url=entry["url"], expected_pid=pid)
            except (OSError, ToolError):
                pass
            else:
                if (not _matches_host(info, entry, executable)
                        or (pid != host.pid and _image_name(pid).lower() != ENGINE_IMAGE)):
                    raise RuntimeError(f"MCP endpoint identity mismatch for registered pid {pid} "
                                       f"(launcher pid {host.pid})")
                _check_registration(entry)
                host.mcp_pid = pid
                host._mcp_entry = entry.copy()
                host._mcp_executable = executable
                other_windows = (info.get("window") or {}).get("otherWindows", 0)
                if other_windows > 0:
                    raise RuntimeError(f"host spawned {other_windows} unexpected extra window(s) during startup")
                return entry, info
        elif (code := host.poll()) not in (None, 0):
            raise RuntimeError(f"launcher pid {host.pid} exited during startup with code {code}")
        time.sleep(min(0.5, max(0, deadline - time.monotonic())))
    raise RuntimeError(f"host did not become ready (launcher pid {host.pid})")


def _cleanup_failed_start(host):
    try:
        if host._mcp_entry is not None:
            if stop_host(host) is not None:
                return
            reason = f"verified host pid {host.mcp_pid} did not complete normal shutdown"
        elif host.poll() is not None:
            reason = "launcher exited before its engine could be verified"
        else:
            windows = titled_windows(host.pid)
            if len(windows) == 1 and host.poll() is None and _request_close(windows[0], host.pid):
                host.wait(timeout=5)
                reason = "launcher closed normally, but no engine was verified"
            else:
                reason = "no verified engine or single launcher window available for normal shutdown"
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        reason = str(error)
    print(f"host_session: startup cleanup for launcher pid {host.pid}: {reason}", file=sys.stderr)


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


def _request_close(window, pid):
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    owner = wintypes.DWORD()
    hwnd = wintypes.HWND(window)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
    if owner.value != pid or not user32.IsWindowEnabled(hwnd):
        return False
    send = user32.SendMessageTimeoutW
    send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                     wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    send.restype = wintypes.LPARAM
    WM_QUERYENDSESSION, SMTO_ABORTIFHUNG = 0x0011, 0x0002
    return bool(send(hwnd, WM_QUERYENDSESSION, 0, 0, SMTO_ABORTIFHUNG, 5000, ctypes.byref(ctypes.c_size_t())))


def stop_host(host, close_seconds=20):
    """中止导出并把工程存到临时目录，再请已核对的宿主正常退出。"""
    entry = getattr(host, "_mcp_entry", None)
    if not isinstance(entry, dict):
        return host.poll()
    pid = entry["pid"]
    url = entry["url"]

    def is_running():
        return host.poll() is None or (pid != host.pid and sv_instances.host_alive(pid))

    def owned_call(name, arguments=None, *, timeout):
        _check_registration(entry)
        return call_tool(name, arguments, timeout=timeout, url=url, expected_pid=pid)

    def verify_host():
        info = owned_call("sv_host_info", timeout=10)
        if not _matches_host(info, entry, host._mcp_executable):
            raise ToolError(f"MCP endpoint identity mismatch for pid {pid}")

    try:
        if not is_running():
            return host.returncode
        verify_host()
        try:
            owned_call("sv_render", {"action": "abort"}, timeout=5)
        except ToolError:
            pass  # Render may already be idle. Refresh its status before saving.
        owned_call("sv_render", {"action": "status"}, timeout=5)
        verify_host()
        directory = Path(os.environ.get("TEMP") or tempfile.gettempdir())
        exit_project = directory.resolve() / f"sv1-host-session-exit-{entry['sessionId']}.svp"
        owned_call("sv_save_project", {"path": str(exit_project), "overwrite": True}, timeout=30)
        windows = titled_windows(pid)
        if (len(windows) != 1 or sv_instances.find(pid) != entry
                or not _request_close(windows[0], pid)):
            raise ToolError(f"no verified main window to close for pid {pid}")
        deadline = time.monotonic() + close_seconds
        while is_running() and (remaining := deadline - time.monotonic()) > 0:
            time.sleep(min(0.4, remaining))
        if not is_running():
            return host.returncode
        raise ToolError(f"did not exit within {close_seconds} s")
    except (OSError, ToolError, ValueError, KeyError) as error:
        if not is_running():
            return host.returncode
        print(f"host_session: pid {pid} left running: {error}", file=sys.stderr)
        return None


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _remove_dll_copy(path):
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass  # Windows can keep a renamed DLL locked until its host exits.


def _install_dll(source, target, staged, backup, digest):
    if target.is_file() and _digest(target) == digest:
        return
    if target.exists() and not target.is_file():
        raise ValueError(f"DLL target is not a file: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(source, staged)
        if _digest(staged) != digest:
            raise RuntimeError("installed DLL hash differs from the local build")
        backed_up = target.is_file()
        try:
            if backed_up:
                os.replace(target, backup)
            os.rename(staged, target)
        except BaseException:
            # An interrupt can arrive immediately after either move completed.
            if backed_up and backup.is_file() and not target.exists():
                try:
                    os.rename(backup, target)
                except OSError as error:
                    raise RuntimeError(f"DLL rollback failed; original kept at {backup}") from error
            raise
    finally:
        _remove_dll_copy(staged)
    if backed_up:
        _remove_dll_copy(backup)


def _install_dll_elevated(source, target, staged, backup, digest):
    # -File avoids interpreting paths as shell syntax. Escape PowerShell's single-quote characters.
    paths = {name: str(path).translate(str.maketrans({quote: quote * 2 for quote in "'‘’"}))
             for name, path in (("source", source), ("target", target), ("staged", staged), ("backup", backup))}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", prefix="sv1-install-dll-",
                                     suffix=".ps1", delete=False) as file:
        script = Path(file.name)
    try:
        variables = "".join(f"${name} = '{path}'\n" for name, path in paths.items())
        script.write_text(variables + f"$digest = '{digest}'\n" + """\
$ErrorActionPreference = 'Stop'
function Get-DllHash($path) {
    $stream = [IO.File]::OpenRead($path)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try { [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') }
        finally { $sha.Dispose() }
    } finally { $stream.Dispose() }
}
if ([IO.File]::Exists($target) -and (Get-DllHash $target) -eq $digest) { return }
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
try {
    [IO.File]::Copy($source, $staged)
    if ((Get-DllHash $staged) -ne $digest) {
        throw 'Installed DLL hash differs from the local build'
    }
    $backedUp = [IO.File]::Exists($target)
    try {
        if ($backedUp) { [IO.File]::Move($target, $backup) }
        [IO.File]::Move($staged, $target)
    } finally {
        if ($backedUp -and [IO.File]::Exists($backup) -and -not [IO.File]::Exists($target)) {
            try { [IO.File]::Move($backup, $target) }
            catch { throw "DLL rollback failed; original kept at $backup. $_" }
        }
    }
} finally {
    Remove-Item -LiteralPath $staged -ErrorAction SilentlyContinue
}
if ($backedUp) { Remove-Item -LiteralPath $backup -ErrorAction SilentlyContinue }
""", encoding="utf-8-sig")
        subprocess.run(["gsudo", "powershell", "-NoProfile", "-File", str(script)],
                       check=True, creationflags=CREATE_NO_WINDOW)
    finally:
        script.unlink(missing_ok=True)


def install_dll(local_dll, target_name="dwmapi.dll"):
    """核对新 DLL 后安装，可指定 plugins/menu_fix.dll 等相对路径。已运行宿主继续使用旧映像。"""
    source = Path(local_dll).resolve()
    relative = Path(target_name)
    root = Path(_host_exe()).resolve().parent
    target = root / relative
    if (relative.anchor or not relative.parts or ".." in relative.parts
            or any(":" in part for part in relative.parts) or not target.resolve().is_relative_to(root)):
        raise ValueError(f"DLL target must be inside the host installation: {target_name}")
    digest = _digest(source)
    suffix = secrets.token_hex(8)
    staged = target.with_name(f"{target.name}.new-{suffix}")
    backup = target.with_name(f"{target.name}.old-{suffix}")
    try:
        _install_dll(source, target, staged, backup, digest)
    except PermissionError:
        _install_dll_elevated(source, target, staged, backup, digest)
    return digest
