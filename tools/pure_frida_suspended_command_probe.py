#!/usr/bin/env python3
"""以 CREATE_SUSPENDED 方式做一次纯 Frida 早期边界捕获。

该工具只观察当前 2.3.0 映像；它不执行宿主命令、不加载旧 adapter，失败时
保留失败证据，不把早期钩子安装成功当作业务能力。
"""
from __future__ import annotations

import argparse
import ctypes
import json
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

import frida

from pure_frida_command_dispatch_probe import (
    ADAPTER,
    DISABLED_ADAPTER,
    FRIDA_SOURCE,
    HOST,
    move_adapter,
    restore_adapter,
)

CREATE_SUSPENDED = 0x00000004
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


class StartupInfo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.POINTER(wintypes.BYTE)),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class ProcessInfo(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
CreateProcessW = kernel32.CreateProcessW
CreateProcessW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.LPWSTR,
    wintypes.LPVOID,
    wintypes.LPVOID,
    wintypes.BOOL,
    wintypes.DWORD,
    wintypes.LPVOID,
    wintypes.LPCWSTR,
    ctypes.POINTER(StartupInfo),
    ctypes.POINTER(ProcessInfo),
]
CreateProcessW.restype = wintypes.BOOL
ResumeThread = kernel32.ResumeThread
ResumeThread.argtypes = [wintypes.HANDLE]
ResumeThread.restype = wintypes.DWORD
TerminateProcess = kernel32.TerminateProcess
TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
TerminateProcess.restype = wintypes.BOOL
GetExitCodeProcess = kernel32.GetExitCodeProcess
GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
GetExitCodeProcess.restype = wintypes.BOOL
CloseHandle = kernel32.CloseHandle
CloseHandle.argtypes = [wintypes.HANDLE]
CloseHandle.restype = wintypes.BOOL


def create_suspended() -> ProcessInfo:
    startup = StartupInfo()
    startup.cb = ctypes.sizeof(StartupInfo)
    process = ProcessInfo()
    command_line = ctypes.create_unicode_buffer(f'"{HOST}"')
    flags = CREATE_SUSPENDED | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    ok = CreateProcessW(
        str(HOST),
        command_line,
        None,
        None,
        False,
        flags,
        None,
        str(HOST.parent),
        ctypes.byref(startup),
        ctypes.byref(process),
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return process


def run(args: argparse.Namespace) -> int:
    if not HOST.is_file():
        raise FileNotFoundError(str(HOST))
    moved = move_adapter()
    process: ProcessInfo | None = None
    session = None
    result: dict[str, Any] = {"mode": "create_suspended", "adapterMoved": moved}
    messages: list[dict[str, Any]] = []
    try:
        process = create_suspended()
        result["pid"] = int(process.dwProcessId)
        result["threadId"] = int(process.dwThreadId)
        resume_result = ResumeThread(process.hThread)
        result["resumePreviousCount"] = int(resume_result)
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            try:
                session = frida.attach(int(process.dwProcessId))
                break
            except (frida.ProcessNotFoundError, frida.ProcessNotRespondingError):
                time.sleep(0.005)
        if session is None:
            result["attachError"] = "unable to attach after immediate resume"
            raise RuntimeError(result["attachError"])
        source = FRIDA_SOURCE
        if args.trigger_manager_load:
            source = source.replace('const ENABLE_COMMAND_TRIGGER = false;', 'const ENABLE_COMMAND_TRIGGER = true;')
        messages: list[dict[str, Any]] = []
        def on_message(message: dict[str, Any], _data: bytes | None) -> None:
            if message.get('type') == 'send':
                payload = message.get('payload')
                if isinstance(payload, dict):
                    messages.append(payload)
        
        script = session.create_script(source)
        script.on('message', on_message)
        script.load()
        result["scriptLoadedBeforeResume"] = False
        time.sleep(max(0.1, args.seconds))
        try:
            result["capture"] = script.exports_sync.status()
        except Exception as error:
            result["captureError"] = str(error)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        capture = result.get("capture", {})
        print(json.dumps({
            "status": "captured",
            "pid": result.get("pid"),
            "scriptLoadedBeforeResume": result.get("scriptLoadedBeforeResume", False),
            "events": len(capture.get("events", [])) if isinstance(capture, dict) else None,
            "errors": capture.get("errors", []) if isinstance(capture, dict) else [result.get("captureError")],
        }, ensure_ascii=False))
        return 0
    finally:
        if process is not None:
            exit_code = wintypes.DWORD()
            if GetExitCodeProcess(process.hProcess, ctypes.byref(exit_code)):
                result['exitCodeBeforeCleanup'] = int(exit_code.value)
                result['aliveBeforeCleanup'] = int(exit_code.value) == 259
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass
        if process is not None:
            try:
                TerminateProcess(process.hProcess, 0)
            except Exception:
                pass
            CloseHandle(process.hThread)
            CloseHandle(process.hProcess)
        restore_adapter(moved)
        result['fridaMessages'] = messages
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=12.0)
    parser.add_argument('--trigger-manager-load', action='store_true', help='仅研究验证：在当前主线程回调中调用已定位的官方脚本重扫函数')
    parser.add_argument("--out", type=Path, required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
