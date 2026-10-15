#!/usr/bin/env python3
"""Pinpoint the faulting instruction of the getNote-chain crash in a fresh env,
using an in-process vectored exception handler (works for native faults that
Frida's handler misses inside NativeFunction calls).

Usage: python -X utf8 tools/pin_fault.py <lua-file|->
"""
import json
import sys
import time

import frida

JS = r"""
const faults = [];
// vectored handler: log and continue search (host's own SEH will still fire)
const VEH = new NativeCallback(function (info) {
  try {
    const rec = info;              // PEXCEPTION_POINTERS {PEXCEPTION_RECORD*, PCONTEXT*}
    const er = rec.readPointer();  // EXCEPTION_RECORD
    const code = er.readU32();
    const addr = er.add(0x18).readPointer(); // ExceptionAddress (offset 0x18 on x64? verify)
    const ctx = rec.add(8).readPointer();
    const pc = ctx.add(0xF8).readPointer();  // x64 CONTEXT.Rip at 0xF8
    faults.push({code: code, addr: addr.toString(16), pc: pc.toString(16)});
  } catch (e) {}
  return 0; // EXCEPTION_CONTINUE_SEARCH
}, 'uint', ['pointer']);
const AddVEH = new NativeFunction(Process.getModuleByName('kernel32.dll').getExportByName('AddVectoredExceptionHandler'), 'pointer', ['uint','pointer']);
AddVEH(1, VEH);

const fnNew  = new NativeFunction(ptr('0x1409e5710'), 'pointer', ['uint']);
const fnCtor = new NativeFunction(ptr('0x140b85860'), 'pointer', ['pointer']);
const doc = ptr('0x14191CB80').readPointer().add(8).readPointer().add(0x28).readPointer();
const env = fnNew(0xB8);
fnCtor(env);
env.add(8).writePointer(doc);
const src = Memory.allocAnsiString(%s);
const srcPtr = Memory.alloc(8); srcPtr.writePointer(src);
const out = Memory.alloc(8); out.writeS32(0);
const fnRun = new NativeFunction(env.readPointer().add(72).readPointer(), 'void', ['pointer','pointer','pointer']);
try { fnRun(env, srcPtr, out); send({status: out.readS32()}); } catch(e){ send({ex:''+e}); }
send({faults: faults});
"""


def main():
    source = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    sc = s.create_script(JS % json.dumps(source))
    out = []
    sc.on("message", lambda m, d: out.append(m.get("payload") or m.get("description")))
    sc.load()
    for _ in range(20):
        time.sleep(0.5)
        if any(isinstance(x, dict) and "faults" in x for x in out):
            break
    time.sleep(1)
    s.detach()
    for o in out:
        print(o)


if __name__ == "__main__":
    main()
