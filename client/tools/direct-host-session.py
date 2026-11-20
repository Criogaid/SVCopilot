"""通过上游 Popen helper 管理一次专用的直连宿主运行。"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time


def host_pids():
    result = subprocess.run([
        "powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
        "$ErrorActionPreference = 'Stop'; "
        "Get-CimInstance Win32_Process -Filter \"Name='synthv-studio.exe'\" | "
        "Select-Object -ExpandProperty ProcessId",
    ], check=True, capture_output=True, text=True, timeout=15)
    return [int(line) for line in result.stdout.splitlines() if line.strip()]


def exit_report(code):
    return None if code is None else {"decimal": code, "hex": f"0x{code & 0xffffffff:08X}"}


def run_owned_host(helper, action):
    pids = host_pids()
    answering = helper.other_host_running()
    if pids or answering:
        print(json.dumps({"skipped": "external_host", "processCount": len(pids),
                          "endpointAnswering": answering}), flush=True)
        return 2
    try:
        with socket.create_connection(("127.0.0.1", 28765), timeout=6):
            pass
    except ConnectionRefusedError:
        print(json.dumps({"processCount": 0, "endpoint": "connection_refused"}), flush=True)
    else:
        print(json.dumps({"skipped": "endpoint_accepts_connections"}), flush=True)
        return 2

    dll_hash = hashlib.sha256(Path(helper.HOST_EXE).with_name("dwmapi.dll").read_bytes()).hexdigest()
    try:
        host, info = helper.start_host()
    except Exception as error:
        print(json.dumps({"startupFailed": type(error).__name__, "visiblePids": host_pids()}), flush=True)
        raise
    try:
        if info["pid"] != host.pid or info["productVersion"] != "2.3.0.0":
            raise RuntimeError("unexpected host identity")
        deadline = time.monotonic() + 90
        while True:
            if host.poll() is not None:
                raise RuntimeError("owned host exited before project read")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("owned host did not answer a project read within 90 seconds")
            try:
                overview = helper.call_tool("sv_project_overview", timeout=min(2, remaining))
            except (OSError, helper.ToolError):
                if host.poll() is not None:
                    raise
                time.sleep(min(0.5, max(0, deadline - time.monotonic())))
                continue
            break
        tracks = overview.get("tracks")
        if (overview.get("fileName") != "" or not isinstance(tracks, list) or len(tracks) != 1
                or tracks[0].get("groups") != 1 or tracks[0].get("notes") != 0 or host_pids() != [host.pid]):
            raise RuntimeError("owned host does not contain the expected blank unsaved project")
        print(json.dumps({"blankProject": True, "productVersion": info["productVersion"],
                          "dllSha256": dll_hash}), flush=True)
        return action(host.pid, dll_hash)
    finally:
        before = host.poll()
        print(json.dumps({"preTeardownExit": exit_report(before)}), flush=True)
        stopped = helper.stop_host(host)
        print(json.dumps({"hostExit": exit_report(stopped), "stoppedByRunner": before is None,
                          "processesAfterTeardown": len(host_pids())}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-session-dir", required=True, type=Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    command = options.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        parser.error("a child command is required")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(options.host_session_dir.resolve(strict=True)))
    helper = importlib.import_module("host_session")

    def action(pid, dll_hash):
        env = dict(os.environ, SVCOPILOT_OWNED_HOST_PID=str(pid), SVCOPILOT_HOST_DLL_SHA256=dll_hash)
        return subprocess.run(command, env=env, check=False).returncode

    return run_owned_host(helper, action)


if __name__ == "__main__":
    raise SystemExit(main())
