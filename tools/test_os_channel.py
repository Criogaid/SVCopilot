#!/usr/bin/env python3
"""One-shot: test os.execute as an output channel from the engine Lua path."""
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


def run_lua(lua: str):
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    r = []

    def on(m, d):
        if m.get("type") == "send":
            r.append(m.get("payload"))
        else:
            r.append({"errmsg": m.get("description")})

    sc = s.create_script(JS_TMPL % json.dumps(lua))
    sc.on("message", on)
    sc.load()
    for _ in range(20):
        if r:
            break
        time.sleep(1)
    s.detach()
    return r[0] if r else {}


def main():
    outfile = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\os-test.txt"
    try:
        os.remove(outfile)
    except OSError:
        pass
    esc = outfile.replace("\\", "\\\\")
    lua = 'os.execute("cmd /c echo 42> %s")' % esc
    print("os.execute:", run_lua(lua))
    try:
        print("file content:", open(outfile).read().strip())
    except OSError:
        print("file not written")


if __name__ == "__main__":
    main()
