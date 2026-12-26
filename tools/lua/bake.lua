-- Create a transfer-only pitchDelta layer in a separate, named copy.
-- Reference: chichiRetro/svp2cevio, BakeAIPitch.js. See ../THIRD_PARTY.md.
local a = assert(SVMCP.args, "Expected a transfer plan")
local p = SV:getProject()
assert(#a.targets > 0, "Select at least one group")
assert(a.apply == nil or type(a.apply) == "boolean", "apply must be boolean")
local uses, selected = {}, {}
for ti = 1, p:getNumTracks() do
    for _, ref in ipairs(SVMCP.refs(p:getTrack(ti))) do
        if not ref:isInstrumental() then
            local id = ref:getTarget():getUUID()
            uses[id] = (uses[id] or 0) + 1
        end
    end
end
local step = SVMCP.beats(1/160)
local preview = {path=p:getFileName(), undo=SVMCP.undoState, step=step, groups={}}
local jobs = {}
for _, target in ipairs(a.targets) do
    local ref = SVMCP.group(target.track, target.group)
    assert(not ref:isInstrumental() and not ref:isMain(), "Select a vocal phrase")
    local g = ref:getTarget()
    local id, offset, shift = g:getUUID(), ref:getTimeOffset(), ref:getPitchOffset()
    assert(uses[id] == 1 and not selected[id], "Shared or duplicate target. Isolate each occurrence first.")
    selected[id] = true
    local notes = {}
    local last = ref:getOnset()
    for i = 1, g:getNumNotes() do
        local n = g:getNote(i)
        local first = offset + n:getOnset()
        assert(first >= last and n:getEnd()+offset <= ref:getEnd(), "Overlapping or clipped notes")
        assert(n:getDetune() == 0, "Resolve fixed note detuning before converting")
        last = offset + n:getEnd()
        notes[i] = {start=first, finish=last, midi=n:getPitch()+shift, lyrics=n:getLyrics(), voiced=0}
    end
    assert(#notes > 0, "Empty group")
    local curve = g:getParameter("pitchDelta")
    local previous, limits = curve:getAllPoints(), curve:getDefinition().range
    assert(#previous == 0 or a.replaceExisting == true, "Existing pitchDelta. Preview replacement explicitly on the copy.")
    local samples = SVMCP.pitchFrames(ref, step)
    local points, i = {}, 1
    for frame, pitch in ipairs(samples.f0) do
        local b = (samples.frame + frame - 1) * step
        while notes[i] and b >= notes[i].finish do i = i + 1 end
        if not notes[i] then break end
        if b >= notes[i].start and pitch > 0 then
            local cents = (pitch - notes[i].midi) * 100
            assert(cents >= limits[1] and cents <= limits[2], "Out-of-range pitch deviation. No curves were replaced.")
            points[#points+1] = {b-offset, cents}
            notes[i].voiced = notes[i].voiced + 1
        end
    end
    for _, n in ipairs(notes) do assert(n.voiced > 0, "Note without voiced pitch. Wait or isolate the phrase.") end
    local row = {track=target.track, group=target.group, id=id, offset=offset, shift=shift, notes=notes,
        first=ref:getOnset(), last=ref:getEnd(), mode=curve:getInterpolationMethod(), previous=previous, points=points}
    preview.groups[#preview.groups+1] = row
    jobs[#jobs+1] = {curve=curve, row=row}
end
if not a.apply then return preview end
assert(preview.undo, "Cannot verify undo state; refresh the host DLL and preview")
assert(type(a.sourcePath) == "string" and a.sourcePath ~= "" and preview.path ~= ""
    and a.copyPath == preview.path and a.sourcePath:gsub("/", "\\"):lower() ~= preview.path:gsub("/", "\\"):lower(),
    "Open the separately saved conversion copy first")
assert(a.confirmTransferOnly == true, "Transfer copy only. Baked pitch would play twice in SynthV.")
assert(SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(preview), "Missing or stale pitch preview")
assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
p:newUndoRecord()
local total = 0
for _, job in ipairs(jobs) do
    if #job.row.previous > 0 then job.curve:removeAll() end
    for _, point in ipairs(job.row.points) do job.curve:add(point[1], point[2]) end
    local readback = job.curve:getAllPoints()
    assert(#readback == #job.row.points, "Pitch point count mismatch")
    for i, v in ipairs(readback) do
        local expected = job.row.points[i]
        assert(v[1] == expected[1] and math.abs(v[2]-expected[2]) < 0.001, "Pitch point readback failed")
    end
    total = total + #readback
end
return {transferOnly=true, groups=#jobs, points=total, path=preview.path}
