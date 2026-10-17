#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probe raw acoustic slot bits around an RPC sv_set_voice (tension only).

Reads ref+0xF0/+0xF4/+0x170/+0x18C as raw U32 before, after a tension-only
set, and after undo, to verify NaN-default fidelity of the acoustic write path.

Usage: python -X utf8 tools/voice_bits_probe.py --pid 78696
"""
import argparse
import json
import socket
import time

import frida


def rpc(method, params):
    soc = socket.create_connection(("127.0.0.1", 28765), timeout=5)
    soc.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                            "params": params}).encode())
    d = b""
    while True:
        c = soc.recv(65536)
        if not c:
            break
        d += c
    soc.close()
    return json.loads(d.decode().split("\r\n\r\n", 1)[1])


JS = r"""
'use strict';
let ref=null;
Interceptor.attach(ptr('0x140C0F490'),{onEnter(a){ if(!ref) ref=a[0]; }});
function bits(r,off){ try{ return ptr(r).add(off).readU32().toString(16); }catch(e){ return 'ERR'; } }
rpc.exports={
  ref:()=>ref?ref.toString():null,
  snap:(r)=>({loud:bits(r,0xF0),tension:bits(r,0xF4),singers:bits(r,0x170),spacing:bits(r,0x18C)})
};
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    args = ap.parse_args()
    s = frida.attach(args.pid)
    sc = s.create_script(JS)
    sc.load()
    name = rpc("sv_get_voice", {"trackIndex": 0})["result"]["database"]["name"]
    rpc("sv_bind_singer", {"trackIndex": 0, "name": name})
    time.sleep(0.8)
    ref = sc.exports_sync.ref()
    print("ref0 =", ref)
    print("BEFORE :", json.dumps(sc.exports_sync.snap(ref)))
    rpc("sv_set_voice", {"trackIndex": 0, "tension": -0.25})
    time.sleep(0.5)
    print("AFTER SET (tension only):", json.dumps(sc.exports_sync.snap(ref)))
    rpc("sv_undo", {})
    time.sleep(0.5)
    print("AFTER UNDO:", json.dumps(sc.exports_sync.snap(ref)))
    s.detach()


if __name__ == "__main__":
    main()