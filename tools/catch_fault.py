#!/usr/bin/env python3
"""Capture the exact faulting address when the engine-Lua chain crashes:
Process.setExceptionHandler + fresh env + progressive API calls."""
import frida
import json
import time

JS_TMPL = r"""
Process.setExceptionHandler(function(details) {
  send({fault: details.type, addr: details.address ? details.address.toString() : null,
        ctxPc: details.context ? details.context.pc.toString() : null});
  return false;
});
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

STEPS = [
    "local n=SV:getProject():getTrack(2):getGroupReference(1):getTarget():getNumNotes() os.execute('cmd /c echo '..n..'> C:\\Users\\Kripto\\AppData\\Local\\SVCopilot\\runtime\\s.txt')",
    "local g=SV:getProject():getTrack(2):getGroupReference(1):getTarget() local ok,r=pcall(function() return g:getNote(1) end) os.execute('cmd /c echo note1='..tostring(ok and (r~=nil) or r)..'> C:\\Users\\Kripto\\AppData\\Local\\SVCopilot\\runtime\\s.txt')",
    "local g=SV:getProject():getTrack(2):getGroupReference(1):getTarget() local ok,r=pcall(function() return g:getNote(1):getPitch() end) os.execute('cmd /c echo pitch='..tostring(r)..'> C:\\Users\\Kripto\\AppData\\Local\\SVCopilot\\runtime\\s.txt')",
    "local g=SV:getProject():getTrack(2):getGroupReference(1):getTarget() local nt=g:getNote(1) nt:setPitch(nt:getPitch()+12) os.execute('cmd /c echo SETDONE> C:\\Users\\Kripto\\AppData\\Local\\SVCopilot\\runtime\\s.txt')",
]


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
    return r


def main():
    for lua in STEPS:
        print("==", lua)
        for res in run(lua):
            print("  ", res)


if __name__ == "__main__":
    main()
