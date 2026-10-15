#!/usr/bin/env python3
"""Probe the engine-Lua API surface safely: everything pcall-wrapped, results
reported through the os.execute channel. Tests index base of getTrack/getGroup/getNote."""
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

OUT = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\probe.txt"

LUA = r'''
local function rep(v)
  local ok, err = pcall(function() end)
  return tostring(v)
end
local function trycall(f)
  local ok, res = pcall(f)
  if ok then return "OK:" .. tostring(res) end
  return "ERR:" .. tostring(res)
end

local pr = SV:getProject()
local lines = {}
lines[#lines+1] = "tracks=" .. tostring(pr:getNumTracks())

local function T(i) return pr:getTrack(i) end
lines[#lines+1] = "getTrack1=" .. trycall(function() return T(1) ~= nil end)
lines[#lines+1] = "name=" .. trycall(function() return T(1):getName() end)
lines[#lines+1] = "numGroups=" .. trycall(function() return T(1):getNumGroups() end)
lines[#lines+1] = "getGroup0=" .. trycall(function() return T(1):getGroup(0) ~= nil end)
lines[#lines+1] = "getGroup1=" .. trycall(function() return T(1):getGroup(1) ~= nil end)
lines[#lines+1] = "gRef0=" .. trycall(function() return T(1):getGroupReference(0) ~= nil end)
lines[#lines+1] = "gRef1=" .. trycall(function() return T(1):getGroupReference(1) ~= nil end)
lines[#lines+1] = "refTarget=" .. trycall(function()
  local r = T(1):getGroupReference(1)
  return r:getTarget() ~= nil
end)
lines[#lines+1] = "targetNotes=" .. trycall(function()
  local g = T(1):getGroupReference(1):getTarget()
  return g:getNumNotes()
end)
lines[#lines+1] = "note0=" .. trycall(function()
  local g = T(1):getGroupReference(1):getTarget()
  local n = g:getNote(0)
  return n:getPitch() .. "," .. n:getLyrics()
end)
lines[#lines+1] = "note1=" .. trycall(function()
  local g = T(1):getGroupReference(1):getTarget()
  local n = g:getNote(1)
  return n:getPitch() .. "," .. n:getLyrics()
end)

local text = table.concat(lines, "\n")
text = text:gsub('[>&|%^"]', '-')
os.execute('cmd /c echo ' .. text .. '> ' .. OUTPATH)
'''


def main():
    lua = LUA.replace("OUTPATH", OUT.replace("\\", "\\\\"))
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
        print(open(OUT, encoding="gbk", errors="replace").read())
    except OSError:
        print("(no probe.txt)")


if __name__ == "__main__":
    main()
