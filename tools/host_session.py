"""启动、连接和结束一个专用的 Synthesizer V 测试宿主（供调声示例与服务端实机检查使用）。

只操作自己启动的那个进程：保留 Popen 句柄，按该句柄结束，从不按进程名查找或结束进程。
本机可同时运行多个宿主，各自监听 28765 起的空闲端口（见 sv_instances.py）。start_host 启动的宿主
登记为 owner "agent"，并把本模块的 rpc/call_tool 指向它；use_instance 改指向已在运行的某个宿主。
"""
import csv
import json
import os
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from contextvars import ContextVar

try:
    from tools import sv_instances
except ImportError:  # tools/ 本身在 sys.path 上时
    import sv_instances

HOST_EXE = r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe"
# 专用宿主崩溃时，DLL 把异常摘要（.txt）和小型转储（.dmp）写到这里；调用方可用 extra_env 改写或置空。
CRASH_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "crash")
HOST_IMAGE = "synthv-studio.exe"
MCP_URL = sv_instances.url_of(28765)  # 兼容实机检查的诊断值；绝不据此路由请求
_default = ContextVar("sv_default", default=None)
_bound = ContextVar("sv_bound", default=None)
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


class ToolError(RuntimeError):
    """工具返回 isError 时抛出，文本为工具给出的错误信息。"""


@contextmanager
def at_instance(identity):
    """Session、启动探测和退出保存固定目标；嵌套调用退出时恢复外层绑定。"""
    token = _bound.set(identity)
    try:
        yield
    finally:
        _bound.reset(token)


def _select(identity):
    global MCP_URL
    _default.set(identity)
    MCP_URL = identity.url


def rpc(method, params=None, timeout=60):
    target = _bound.get() or _default.get()
    if target is None:
        raise RuntimeError("当前上下文没有绑定宿主，请先用 use_instance(pid) 或 start_host()")
    target.require_current()
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    request = urllib.request.Request(target.url, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


# 各工具的客户端默认超时（秒），比服务端自己的最长等待多留余量，免得服务端仍在正常工作时客户端先放弃：
# sv_open_project 先等合成最多 180 秒、再等打开最多 60 秒；sv_render 的 wait 最多 300 秒；sv_eval 运行时间由脚本决定。
DEFAULT_TIMEOUTS = {"sv_open_project": 280, "sv_synth_changes": 280, "sv_render": 330, "sv_eval": 300, "sv_add_audio_track": 120}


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


def host_processes():
    """本机所有 synthv-studio.exe 进程的 pid。只列出，不对它们做任何操作。"""
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH", "/FI", f"IMAGENAME eq {HOST_IMAGE}"],
                         capture_output=True, text=True, errors="replace", check=True,
                         creationflags=CREATE_NO_WINDOW).stdout
    return [int(row[1]) for row in csv.reader(out.splitlines())
            if len(row) >= 2 and row[0].lower() == HOST_IMAGE and row[1].isdigit()]


def other_host_running():
    """是否有任何 synthv-studio.exe 在运行（包括没加载 MCP 服务的宿主）。替换 DLL 前用。"""
    return bool(host_processes())


def use_instance(pid=None):
    """设置当前执行上下文的默认宿主。pid 省略时要求恰好只有一个宿主。"""
    live = sv_instances.live_instances()
    if pid is not None:
        chosen = next((item for item in live if item["pid"] == pid), None)
    else:
        chosen = live[0] if len(live) == 1 else None
    if not chosen:
        listing = ", ".join(f"pid {item['pid']} (port {item['port']}, owner {item['owner']})" for item in live)
        raise RuntimeError(f"no running host matches pid {pid}" if pid is not None and live else
                           "no registered Synthesizer V host is running" if not live else
                           f"several hosts are running ({listing}); pass the pid")
    _select(sv_instances.Identity.from_entry(chosen))
    return chosen


def start_host(extra_env=None, arguments=(), startup_seconds=90, *, bind=True):
    """启动一个新的专用宿主（可与用户已打开的宿主并存），等到界面线程可用，并把 rpc/call_tool 指向它。
    返回 (Popen, sv_host_info 结果)。"""
    env = {**os.environ, "SVMCP_CRASH_DIR": CRASH_DIR, **(extra_env or {}), "SVMCP_OWNER": "agent"}
    if env["SVMCP_CRASH_DIR"]:
        os.makedirs(env["SVMCP_CRASH_DIR"], exist_ok=True)
    host = subprocess.Popen([HOST_EXE, *arguments], cwd=os.path.dirname(HOST_EXE), env=env,
                            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True)
    host.sv_identity = None  # 登记核实前只拥有进程句柄，绝不可向默认宿主保存
    try:
        deadline = time.monotonic() + startup_seconds
        while time.monotonic() < deadline:
            if host.poll() is not None:
                raise RuntimeError(f"host exited during startup with code {host.returncode}")
            entry = sv_instances.find(host.pid)
            if not entry:
                time.sleep(0.5)
                continue
            target = sv_instances.Identity.from_entry(entry)
            try:
                with at_instance(target):
                    info = call_tool("sv_host_info", timeout=40)
            except (OSError, ToolError):
                time.sleep(0.5)
                continue
            if target.owner != "agent" or not target.answers(info):
                raise RuntimeError(f"MCP endpoint belongs to pid {info.get('pid')}, not the started agent pid {host.pid}")
            host.sv_identity = target
            if bind:
                _select(target)
            return host, info
        raise RuntimeError("host did not become ready")
    except BaseException:
        close_owned(host)
        raise


def close_owned(process):
    """异常清理不得覆盖原错误，也不得回退到按名字或 PID 文件查找的其他进程。"""
    try:
        return stop_host(process)
    except Exception as exc:
        print(f"host_session: pid {process.pid} 未确认退出，请检查宿主窗口：{exc}", file=sys.stderr)
        return None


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


def _save_for_exit(target, deadline):
    with at_instance(target):
        info = call_tool("sv_host_info", timeout=10)
        while target.answers(info) and not info.get("project", True) and time.monotonic() < deadline:
            time.sleep(0.5)
            info = call_tool("sv_host_info", timeout=10)
        if not target.answers(info):
            return False
        folder = os.environ.get("TEMP", os.path.dirname(HOST_EXE))
        path = os.path.join(folder, f"sv2-host-session-exit-{target.pid}.svp")
        call_tool("sv_save_project", {"path": path, "overwrite": True}, timeout=30)
        return True


def stop_host(host, close_seconds=60):
    """请 start_host 启动的那个进程正常退出，返回退出码；没有退出时返回 None 并让它继续运行。

    先请宿主正常退出，让它有机会写回自己的设置与登录状态：确认 MCP 端点属于该进程后，
    等它打开工程窗口（start_host 可能在那之前就返回，此时发出的退出请求会丢失），
    把工程存到临时目录下本进程的 sv2-host-session-exit-<pid>.svp（否则退出时宿主会询问是否保存），
    再向该进程的主窗口发送 WM_QUERYENDSESSION（系统注销时发给程序的同一条消息；宿主主窗口忽略
    WM_CLOSE 与 SC_CLOSE，JUCE 对这条消息调用应用自己的退出流程）。

    从不强制结束：强关会让宿主来不及写回在线授权，下次启动要求重新登录 Dreamtonics 账号。宿主在
    close_seconds 内没有退出（例如另有询问窗口未关）时保留进程，在 stderr 说明，由用户在窗口里处理；
    多个宿主可以并存，留下的进程不妨碍下一次 start_host。
    """
    if host.poll() is None:
        target = host.sv_identity
        if target is not None:
            if target.pid != host.pid or target.owner != "agent":
                raise RuntimeError(f"拒绝关闭未绑定的宿主 PID {host.pid}")
            target.require_current()
            try:
                if not _save_for_exit(target, time.monotonic() + close_seconds):
                    print(f"host_session: PID {host.pid} 端点身份不符，拒绝保存和关闭", file=sys.stderr)
                    return None
            except (OSError, ToolError, KeyError, ValueError):
                pass
            target.require_current()
        windows = titled_windows(host.pid) if host.poll() is None else []
        if windows:
            window = windows[0]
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
        print(f"host_session: pid {host.pid} did not exit within {close_seconds} s and was left running "
              "(never force-closed, so its sign-in is kept); close it from its window", file=sys.stderr)
        return None
    return host.returncode


def install_dll(local_dll):
    """把构建出的 dwmapi.dll 装到宿主安装目录并核对哈希。

    有宿主在运行时，它们加载的 DLL 不能覆盖但可以改名：先把旧文件改名为 dwmapi.dll.old-<时间>，再复制新文件。
    正在运行的宿主继续用旧版，之后启动的宿主加载新版，不必关闭任何宿主。没被占用的旧文件顺手删掉。
    """
    import hashlib
    import shutil
    from pathlib import Path
    target = Path(HOST_EXE).with_name("dwmapi.dll")
    aside = None
    if target.exists() and other_host_running():
        aside = target.with_name(f"dwmapi.dll.old-{time.strftime('%Y%m%d-%H%M%S')}")
        os.replace(target, aside)
    try:
        shutil.copyfile(local_dll, target)
    except OSError:
        if aside is not None:
            try:
                target.unlink()
            except OSError:
                pass
            os.replace(aside, target)  # 复制失败时把原来的 DLL 放回原处
        raise
    digests = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (local_dll, target)]
    if digests[0] != digests[1]:
        raise RuntimeError("installed DLL hash differs from the local build")
    for stale in target.parent.glob("dwmapi.dll.old-*"):
        try:
            stale.unlink()
        except OSError:
            pass  # 仍有宿主在用
    return digests[0]
