-- 探针能核对其他同步方法，但不会得到效果器、异步回调或分组静音写入。
assert(SV.getArrangement ~= nil, "probe lost access to synchronous methods")
assert(SV.setTimeout == nil and SV.showMessageBoxAsync == nil, "callback exposed")
local track = SV:getProject():getTrack(1)
local mixer = track:getMixer()
assert(track:getGroupReference(1).setMuted == nil)
assert(mixer.getFxParams == nil and mixer.setFxParams == nil)
for _, name in ipairs({"getPan", "setPan", "isSolo", "setSolo", "isMuted", "setMuted",
                       "getGainDecibel", "setGainDecibel"}) do
  assert(type(mixer[name]) == "function", name)
end

-- 在未挂到工程的临时音符上生成一次音色重录，确认宿主接口可用。
local note = SV:create("Note")
local takes = note:getRetakes()
local before = takes:getNumTakes()
local id = takes:generateTake(false, false, true)
assert(takes:getNumTakes() == before + 1, "Retake was not created")
takes:setActiveTake(0)
takes:deleteTake(id)
assert(takes:getNumTakes() == before, "Retake was not removed")
return {retake = true, blank = SV:getProject():getFileName() == ""}
