"""读取本机 Synthesizer V Studio Flat 的 MCP 实例登记。"""

# Ported from SV2 commits 9143d790 and 472c995d (master at 69e78730).
import ctypes
import json
import math
import os
import re
from ctypes import wintypes
from pathlib import Path, PureWindowsPath
from typing import Mapping, NotRequired, TypedDict

INSTANCE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sv1-mcp" / "instances"
HOST_IMAGES = {"synthv-studio.mz", "synthv-flat.exe"}
_SESSION_ID = re.compile(r"[0-9a-f]{32}")


class Instance(TypedDict):
    pid: int
    port: int
    owner: str
    startedAt: int | float | None
    url: str
    sessionId: NotRequired[str]

def url_of(port: int) -> str:
    return f"http://127.0.0.1:{port}/mcp"


def _host_status(pid: int) -> bool | None:
    """Return True for a live Flat process, False if ruled out, and None if unknown."""
    if os.name != "nt":
        return None
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                    ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    process_query_limited_information, still_active, invalid_parameter = 0x1000, 259, 87
    handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
    if not handle:
        return False if ctypes.get_last_error() == invalid_parameter else None
    try:
        code = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return None
        if code.value != still_active:
            return False
        buffer = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buffer))
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return PureWindowsPath(buffer.value).name.lower() in HOST_IMAGES
    finally:
        kernel32.CloseHandle(handle)


def host_alive(pid: int) -> bool:
    """Return whether pid is a confirmed live Flat launcher or engine."""
    return type(pid) is int and 0 < pid <= 0xFFFFFFFF and _host_status(pid) is True


def live_instances() -> list[Instance]:
    """返回已登记且仍存活的宿主，按启动时间和 PID 排序。"""
    found: list[Instance] = []
    try:
        paths = list(INSTANCE_DIR.glob("*.json"))
    except OSError:
        return found
    for path in paths:
        try:
            before = path.stat()
            decoded: object = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(decoded, dict):
            continue
        entry: Mapping[object, object] = decoded
        pid, port = entry.get("pid"), entry.get("port")
        if type(pid) is not int or not 0 < pid <= 0xFFFFFFFF or path.stem != str(pid):
            continue
        if type(port) is not int or not 0 < port <= 65535:
            continue
        owner = entry.get("owner", "user")
        if not isinstance(owner, str) or owner not in ("user", "agent"):
            continue
        session_id = entry.get("sessionId")
        if "sessionId" in entry and (not isinstance(session_id, str) or not _SESSION_ID.fullmatch(session_id)):
            continue
        status = _host_status(pid)
        if status is False:
            try:
                # The host may have replaced the file while we were checking its PID.
                after = path.stat()
                if (before.st_ino, before.st_mtime_ns, before.st_size) == (after.st_ino, after.st_mtime_ns, after.st_size):
                    path.unlink()
            except OSError:
                pass
        if status is not True:
            continue
        started = entry.get("startedAt")
        started_at = started if type(started) is int or (type(started) is float and math.isfinite(started)) else None
        item: Instance = {"pid": pid, "port": port, "owner": owner, "startedAt": started_at, "url": url_of(port)}
        if isinstance(session_id, str):
            item["sessionId"] = session_id
        found.append(item)
    found.sort(key=lambda item: (item["startedAt"] or 0, item["pid"]))
    return found


def find(pid: int) -> Instance | None:
    return next((item for item in live_instances() if item["pid"] == pid), None)
