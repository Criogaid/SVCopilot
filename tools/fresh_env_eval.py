#!/usr/bin/env python3
"""Create a FRESH script env in the live host (operator new + lua env ctor +
document wiring + observer) and run a Lua source in it via vtable slot 9.

Usage: python -X utf8 tools/fresh_env_eval.py <lua-file|->
"""
import json
import socket
import sys
import time

import frida

JS = r"""
const HOST_NEW   = ptr('0x1409e5710');   // operator new(size)
const ENV_CTOR   = ptr('0x140b85860');   // lua env ctor
const ENV_VT     = ptr('0x1415974a0');   // lua env vtable (signature check)
const TREE_ROOT  = ptr('0x14191CB80');   // [hdr+8]->node, [node+0x28]=doc

function p(a){try{return a.readPointer();}catch(e){return null;}}
function h(x){return x&&!x.isNull()&&x.compare(ptr('0x10000'))>0&&x.compare(ptr('0x140000000'))<0;}

const doc = p(p(p(TREE_ROOT).add(8)).add(0x28));
send({doc: doc ? doc.toString() : null});
if(!doc){ throw new Error('no document'); }

// observer omitted for this probe: null observer makes finish() a no-op

const fnNew  = new NativeFunction(HOST_NEW, 'pointer', ['uint']);
const fnCtor = new NativeFunction(ENV_CTOR, 'pointer', ['pointer']);
const env = fnNew(0xB8);
fnCtor(env);
const vt = p(env);
send({env: env.toString(), vt: vt.toString(), vtOk: vt.equals(ENV_VT)});
Memory.writePointer(env.add(8), doc);      // wire document
// observer not installed for this probe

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


def rpc_doc():
    s = socket.create_connection(("127.0.0.1", 28765), timeout=20)
    s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "session.wire", "params": {}}).encode())
    r = json.loads(s.recv(65536).decode(errors="replace").split("\r\n\r\n")[-1])
    s.close()
    return r["result"]["document"]


def main():
    if len(sys.argv) < 2:
        print("usage: fresh_env_eval.py <lua-file|->")
        return 1
    source = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    results = []
    script = session.create_script(JS % json.dumps(source))
    script.on("message", lambda m, d: results.append(m.get("payload")) if m.get("type") == "send" else print("MSG:", m.get("description")))
    script.load()
    for _ in range(30):
        if any("ran" in x or "crash" in x for x in results if isinstance(x, dict)):
            break
        time.sleep(1)
    session.detach()
    for x in results:
        print(x)
    try:
        out = open(r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json", encoding="utf-8").read()
        print("eval-out.json:", out[:1500])
    except OSError:
        print("(no eval-out.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
