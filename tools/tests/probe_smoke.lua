-- 在未挂到工程的临时音符和音符组上验证 1.11.0b1 宿主 Lua API 可用。
local note = SV:create("Note")
note:setTimeRange(0, SV.QUARTER)
note:setPitch(60)
note:setLyrics("la")
note:setAttributes({dur = {1.25}, tF0Offset = 0.05})
local attr = note:getAttributes()
assert(type(attr.dur) == "table" and math.abs(attr.dur[1] - 1.25) < 1e-4, "dur attribute readback failed")
assert(type(attr.tF0Offset) == "number" and math.abs(attr.tF0Offset - 0.05) < 1e-4, "tF0Offset readback failed")

local group = SV:create("NoteGroup")
local delta = group:getParameter("pitchDelta")
delta:add(0, 0)
delta:add(SV.QUARTER, 50)
assert(math.abs(delta:get(SV.QUARTER) - 50) < 1e-4, "pitchDelta readback failed")

local project = SV:getProject()
return {
  tracks = project:getNumTracks(),
  blank = project:getFileName() == "",
  dur = attr.dur[1],
  pitchDelta = delta:get(SV.QUARTER),
}
