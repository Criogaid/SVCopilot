#!/usr/bin/env python3
"""Zero-human-watch host lifecycle helper.

start   - launch Synthesizer V Studio 2 Pro (dwmapi.dll adapter auto-loads)
waitrpc - block until adapter RPC port 28765 answers session.status
Usage: python -X utf8 tools/host_ctl.py start|waitrpc [timeout_s]
"""
import json
import socket
import subprocess
import sys
import time

HOST_EXE = r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe"
RPC_PORT = 28765


def start():
    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    subprocess.Popen([HOST_EXE], cwd=r"C:\Program Files\Synthesizer V Studio 2 Pro",
                     creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                     close_fds=True)
    print("[*] host launched")


def rpc_status(timeout_s=2.0):
    try:
        s = socket.create_connection(("127.0.0.1", RPC_PORT), timeout=timeout_s)
    except OSError:
        return None
    try:
        s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "session.status", "params": {}}).encode())
        buf = b""
        s.settimeout(timeout_s)
        while True:
            b = s.recv(65536)
            if not b:
                break
            buf += b
            if b"}" in buf:
                break
        body = buf.decode(errors="replace").split("\r\n\r\n")[-1]
        return json.loads(body)
    except Exception:
        return None
    finally:
        s.close()


def waitrpc(timeout_s=120):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        r = rpc_status()
        if r and "result" in r:
            print("[*] adapter RPC ready:", r["result"])
            return True
        time.sleep(1)
    print("[!] adapter RPC did not come up")
    return False


def main():
    cmd = sys.argv[1]
    if cmd == "start":
        start()
    elif cmd == "waitrpc":
        ok = waitrpc(int(sys.argv[2]) if len(sys.argv) > 2 else 120)
        sys.exit(0 if ok else 1)
    elif cmd == "status":
        print(rpc_status())
    else:
        print("unknown command", cmd)
        sys.exit(1)


if __name__ == "__main__":
    main()
