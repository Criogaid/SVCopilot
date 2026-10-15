#!/usr/bin/env python3
"""Probe whether a getNote-chain fault is a Frida artifact or a real host fault:
run the same Lua through the adapter's own session.eval RPC (host thread, no Frida
trampoline) and read back the marker file."""
import json
import socket
import sys
import time

LUA_TMPL = (
    "local g=SV:getProject():getTrack(1):getGroupReference(1):getTarget(); "
    "local n=g:getNumNotes(); "
    "local fh=io.open([[%s]],'w'); "
    "fh:write('n=',tostring(n)); fh:close()"
)


def rpc(method, params=None):
    soc = socket.create_connection(("127.0.0.1", 28765), timeout=20)
    soc.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode())
    buf = b""
    soc.settimeout(10)
    try:
        while True:
            b = soc.recv(65536)
            if not b:
                break
            buf += b
            if b"}" in buf:
                break
    except Exception:
        pass
    soc.close()
    return buf.decode(errors="replace").split("\r\n\r\n")[-1]


def main():
    marker = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\s2.txt"
    lua = LUA_TMPL % marker
    print("session.eval ->", rpc("session.eval", {"source": lua}))
    time.sleep(2)
    try:
        print("marker:", open(marker).read())
    except OSError:
        print("(no marker file)")


if __name__ == "__main__":
    main()
