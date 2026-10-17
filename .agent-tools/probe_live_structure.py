#!/usr/bin/env python3
"""Probe live project structure via in-process session.eval (host Lua = ground truth)."""
import json
import os
import urllib.request

OUT = r"C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

lua = r"""
local fh = io.open([[C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json]], "w")
local pr = SV:getProject()
fh:write('{"tracks":', pr:getNumTracks())
local t = pr:getTrack(1)
fh:write(',"groups":', t:getNumGroups())
local ok, g0 = pcall(function() return t:getGroupReference(1) end)
if ok and g0 then
  local ok2, tgt = pcall(function() return g0:getTarget() end)
  if ok2 and tgt then
    fh:write(',"ref1notes":', tgt:getNumNotes())
  else fh:write(',"ref1target":"fail"') end
else fh:write(',"ref1":"fail"') end
fh:write('}')
fh:close()
"""

req = urllib.request.Request(
    "http://127.0.0.1:28765",
    data=json.dumps({"method": "session.eval", "params": {"source": lua}}).encode(),
    headers={"Content-Type": "application/json"},
)
resp = json.load(urllib.request.urlopen(req, timeout=20))
print(json.dumps(resp, ensure_ascii=False, indent=1))
