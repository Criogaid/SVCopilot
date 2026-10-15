local p = SV:getProject()
local parts = {}
parts[#parts+1] = '{"ok":true'
parts[#parts+1] = ',"tracks":' .. tostring(p:getNumTracks())
parts[#parts+1] = ',"quart":' .. tostring(SV.QUARTER)

local t0 = p:getTrack(0)
if t0 then
  parts[#parts+1] = ',"t0name":"' .. tostring(t0:getName()) .. '"'
  parts[#parts+1] = ',"t0groups":' .. tostring(t0:getNumGroups())
  if t0:getNumGroups() > 0 then
    local g = t0:getGroup(1)
    parts[#parts+1] = ',"t0g1notes":' .. tostring(g:getNumNotes())
    if g:getNumNotes() > 0 then
      local n = g:getNote(1)
      parts[#parts+1] = ',"note1":{'
        .. '"pitch":' .. tostring(n:getPitch())
        .. ',"onset":' .. tostring(n:getOnset())
        .. ',"dur":' .. tostring(n:getDuration())
        .. ',"lyrics":"' .. tostring(n:getLyrics()) .. '"}'
    end
  end
end
parts[#parts+1] = '}'

local dir = os.getenv("LOCALAPPDATA") .. "\\SVCopilot\\runtime"
local f = io.open(dir .. "\\eval-out.json", "w")
if f then f:write(table.concat(parts)); f:close() end
