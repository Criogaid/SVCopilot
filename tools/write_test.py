#!/usr/bin/env python3
"""Write-path verification: shift one note +12 semitones via the engine Lua API
(pcall-safe, fresh env), report old/new pitch through the os channel."""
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

OUT = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\write-test.txt"

LUA_TMPL = r'''
local report = {}
local ok, err = pcall(function()
  local pr = SV:getProject()
  local tr = pr:getTrack(2)                      -- Singing Lead
  local ref = tr:getGroupReference(1)
  local g = ref:getTarget()
  local n = g:getNumNotes()
  report[#report+1] = "notes=" .. tostring(n)
  local note = nil
  for _, idx in ipairs({1, 0}) do
    local okn, res = pcall(function() return g:getNote(idx) end)
    if okn and res then note = res; report[#report+1] = "idx=" .. idx; break end
  end
  if note then
    local old = note:getPitch()
    note:setPitch(old + 12)
    report[#report+1] = "old=" .. old .. " new=" .. note:getPitch()
    pr:newUndoRecord()
  else
    report[#report+1] = "no-note"
  end
end)
if not ok then report[#report+1] = "ERR:" .. tostring(err) end
local text = table.concat(report, " "):gsub('[>&|%^"]', '-')
os.execute('cmd /c echo ' .. text .. '> OUTPATH')
'''


def main():
    lua = LUA_TMPL.replace("OUTPATH", OUT.replace("\\", "\\\\"))
    try:
        os.remove(OUT)
    except OSError:
        pass
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    r = []
    sc = s.create_script(JS_TMPL % json.dumps(lua))
    sc.on("message", lambda m, d: r.append(m.get("payload")) if m.get("type") == "send"
          else print("ERR:", m.get("description")))
    sc.load()
    for _ in range(30):
        if r:
            break
        time.sleep(1)
    s.detach()
    print(r[0] if r else "no result")
    try:
        print("write-test.txt:", open(OUT, encoding="gbk", errors="replace").read().strip())
    except OSError:
        print("(no output file)")


if __name__ == "__main__":
    main()
