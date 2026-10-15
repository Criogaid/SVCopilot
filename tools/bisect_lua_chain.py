#!/usr/bin/env python3
"""Bisect the engine-Lua data chain step by step (fresh env per step)."""
import frida
import json
import os
import time

JS_TMPL = r"""
const p=a=>{try{return a.readPointer();}catch(e){return null;}};
const fnNew=new NativeFunction(ptr('0x1409e5710'),'pointer',['uint']);
const fnCtor=new NativeFunction(ptr('0x140b85860'),'pointer',['pointer']);
const doc=p(p(p(ptr('0x14191CB80')).add(8)).add(0x28));
const env=fnNew(0xB8);
fnCtor(env);
const vt=p(env);
env.add(8).writePointer(doc);
const src=Memory.allocAnsiString(%s);
const srcPtr=Memory.alloc(8); srcPtr.writePointer(src);
const out=Memory.alloc(8); out.writeS32(0);
const fnRun=new NativeFunction(vt.add(72).readPointer(),'void',['pointer','pointer','pointer']);
try{ fnRun(env,srcPtr,out); send({ran:true,status:out.readS32()}); }
catch(e){ send({crash:''+e}); }
"""

OUT = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\step.txt"


def run(lua):
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    r = []
    sc = s.create_script(JS_TMPL % json.dumps(lua))
    sc.on("message", lambda m, d: r.append(m.get("payload")) if m.get("type") == "send"
          else print("ERR:", m.get("description")))
    sc.load()
    for _ in range(15):
        if r:
            break
        time.sleep(1)
    s.detach()
    return r[0] if r else {}


def main():
    esc = OUT.replace("\\", "\\\\")
    steps = [
        ("pcall+os", "local ok=pcall(function() end) os.execute('cmd /c echo A> " + esc + "')"),
        ("getNumGroups", "local t=SV:getProject():getTrack(1) local g=t:getNumGroups()"
                         " os.execute('cmd /c echo '..g..'> " + esc + "')"),
        ("getGroup1", "local g=SV:getProject():getTrack(1):getGroup(1)"
                      " os.execute('cmd /c echo G> " + esc + "')"),
        ("getNumNotes", "local n=SV:getProject():getTrack(1):getGroup(1):getNumNotes()"
                        " os.execute('cmd /c echo '..n..'> " + esc + "')"),
        ("getNote1", "local nt=SV:getProject():getTrack(1):getGroup(1):getNote(1)"
                     " os.execute('cmd /c echo '..nt:getPitch()..'> " + esc + "')"),
    ]
    for name, lua in steps:
        try:
            os.remove(OUT)
        except OSError:
            pass
        res = run(lua)
        try:
            val = open(OUT, encoding="gbk", errors="replace").read().strip()
        except OSError:
            val = "(none)"
        print("%-14s %-34s file=%s" % (name, res, val))


if __name__ == "__main__":
    main()
