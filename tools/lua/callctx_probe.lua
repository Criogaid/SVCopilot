-- ground-truth probe: engine-native note setPitch / getPitch through real closures
local form = SV:getProject()
if not form then error('no project') end
local track = form:getTrack(1)
if not track then error('no track') end
local ref = track:getGroupReference(1)
if not ref then error('no group ref') end
local group = ref:getTarget()
if not group then error('no group') end
local n = group:getNumNotes()
if n < 1 then error('no notes') end
local note = group:getNote(1)
local p = note:getPitch()
note:setPitch(p)   -- no-op set through the real setter (validation + undo machinery)
return 'ok pitch=' .. tostring(p) .. ' notes=' .. tostring(n)
