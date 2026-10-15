#!/usr/bin/env python3
"""Run a Lua source string inside the adapter's live env lua_State (engine-native
path) and print the eval-out.json the script writes.

Usage: python -X utf8 tools/run_eval.py <lua-file|->  (stdin with -)
Chain: RPC session.wire -> env address -> Frida NativeFunction call of
env vtable slot 9 (runScriptSource(env, char** src, int* out))."""
import json
import socket
import sys
import time

import frida

SCRIPT_TEMPLATE = r"""
const env = ptr('%s');
const vt = env.readPointer();
const srcText = %s;
const src = Memory.allocAnsiString(srcText);
const srcPtr = Memory.alloc(8); srcPtr.writePointer(src);
const out = Memory.alloc(8); out.writeS32(0);
const fnRun = new NativeFunction(vt.add(9*8).readPointer(), 'void', ['pointer','pointer','pointer']);
try {
  fnRun(env, srcPtr, out);
  send({ran: true, status: out.readS32()});
} catch (e) {
  send({crash: '' + e});
}
"""


def rpc_env() -> str:
    s = socket.create_connection(("127.0.0.1", 28765), timeout=20)
    s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "session.wire", "params": {}}).encode())
    r = json.loads(s.recv(65536).decode(errors="replace").split("\r\n\r\n")[-1])
    s.close()
    env = r["result"]["env"]
    assert int(env, 16) > 0x10000, f"no env: {r}"
    return env


def main():
    if len(sys.argv) < 2:
        print("usage: run_eval.py <lua-file|->")
        return 1
    source = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
    env = rpc_env()
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    results = []
    js = SCRIPT_TEMPLATE % ('0x' + env.lstrip('0') if not env.startswith('0x') else env, json.dumps(source))
    script = session.create_script(js)
    script.on("message", lambda m, d: results.append(m.get("payload")) if m.get("type") == "send" else print("MSG:", m.get("description")))
    script.load()
    for _ in range(30):
        if results:
            break
        time.sleep(1)
    session.detach()
    print(results[0] if results else "no result")
    try:
        out = open(r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json", encoding="utf-8").read()
        print("eval-out.json:", out[:2000])
    except OSError:
        print("eval-out.json not written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
