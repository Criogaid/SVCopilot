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
