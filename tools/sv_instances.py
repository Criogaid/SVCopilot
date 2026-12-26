"""列出本机正在运行、装了 SV2 MCP DLL 的 Synthesizer V 宿主（类似 `adb devices`）。

每个宿主的 DLL 监听 28765 起第一个空闲端口，并在 %LOCALAPPDATA%\\sv2-mcp\\instances\\<pid>.json 登记
{pid, port, owner, startedAt}；owner 为 "agent" 表示由工具（tools/host_session.py）启动，"user" 表示用户自己打开。
宿主正常退出时删除登记；被强行结束留下的登记在这里按进程是否存活清理。仅使用 Python 标准库。
"""

import json
import math
import os
from pathlib import Path
from typing import NamedTuple

INSTANCE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sv2-mcp" / "instances"
HOST_IMAGE = "synthv-studio.exe"


def url_of(port):
    return f"http://127.0.0.1:{port}/mcp"


class Identity(NamedTuple):
    """一次启动的登记。端口和 PID 都可能被下一次启动复用。"""

    pid: int
    port: int
    owner: str
    startedAt: int | float

    @classmethod
    def from_entry(cls, entry):
        pid, port = entry.get("pid"), entry.get("port")
        owner, started = entry.get("owner"), entry.get("startedAt")
        if (type(pid) is not int or pid <= 0 or type(port) is not int or not 0 < port <= 65535
                or owner not in ("user", "agent") or type(started) not in (int, float)
                or not 0 < started < math.inf):
            raise ValueError(f"Incomplete host identity for pid {pid}; check the instance registration.")
        return cls(pid, port, owner, started)

    @property
    def url(self):
        return url_of(self.port)

    def matches(self, entry):
        return entry is not None and all(entry.get(k) == v for k, v in self._asdict().items())

    def require_current(self):
        if not self.matches(find(self.pid)):
            raise ConnectionError(f"宿主 PID {self.pid} 的启动登记已消失或改变，拒绝继续调用")

    def answers(self, info):
        return (info.get("pid") == self.pid and info.get("port", self.port) == self.port
                and info.get("owner", self.owner) == self.owner)


def host_alive(pid):
    """pid 是否仍是一个正在运行的 synthv-studio.exe。"""
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    PROCESS_QUERY_LIMITED_INFORMATION, STILL_ACTIVE = 0x1000, 259
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != STILL_ACTIVE:
            return False
        buffer = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buffer))
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return False
        return buffer.value.lower().endswith("\\" + HOST_IMAGE)
    finally:
        kernel32.CloseHandle(handle)


def live_instances():
    """登记过且仍在运行的宿主，按启动时间排序：[{pid, port, owner, startedAt, url}]。顺手删掉失效的登记。"""
    found = []
    try:
        paths = list(INSTANCE_DIR.glob("*.json"))
    except OSError:
        return found
    for path in paths:
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            pid, port = int(entry["pid"]), int(entry["port"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not host_alive(pid):
            try:
                path.unlink()
            except OSError:
                pass
            continue
        started = entry.get("startedAt")
        started = started if isinstance(started, (int, float)) and not isinstance(started, bool) else None
        found.append({"pid": pid, "port": port, "owner": entry.get("owner", "user"),
                      "startedAt": started, "url": url_of(port)})
    found.sort(key=lambda item: (item["startedAt"] or 0, item["pid"]))
    return found


def find(pid):
    return next((item for item in live_instances() if item["pid"] == pid), None)
