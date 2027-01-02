-- The caller checks local singer names. Track order in the plan is the desired visual order.
local a = assert(SVMCP.args, "Missing plan")
local p = SV:getProject()
local axis = p:getTimeAxis()
local original = p:getTrack(1)
local main = original:getGroupReference(1)
local saved = a.blankPath ~= nil
if saved then
    assert(type(a.blankPath) == "string" and a.blankPath ~= "" and p:getFileName() == a.blankPath,
        "Expected the named blank working copy")
else
    assert(p:getFileName() == "" and a.expected == nil, "Expected a fresh blank project")
end
assert(p:getNumTracks() == 1 and p:getNumNoteGroupsInLibrary() == 0
    and original:getNumGroups() == 1 and not main:isInstrumental() and main:getTarget():getNumNotes() == 0,
    "Expected a fresh blank project")
local tempo = axis:getAllTempoMarks()
assert(#tempo == 1 and tempo[1].position == 0, "Expected a fresh tempo map")
local function text(s) return type(s) == "string" and s:find("%S") and not s:find("%z") end
local function number(x) return type(x) == "number" and math.abs(x) < math.huge end
local function fields(row, allowed)
    for key in pairs(row) do
        assert(allowed[key], "Unrecognized plan field " .. tostring(key))
    end
end
fields(a, {tracks=true, bpm=true, tempo=true, blankId=true, blankPath=true, expected=true})
assert(number(a.bpm) and a.bpm >= 20 and a.bpm <= 400, "bpm must be in 20..400")
if a.tempo ~= nil then
    assert(type(a.tempo) == "table" and a.tempo ~= SVMCP.null, "tempo must be an array")
    for i in pairs(a.tempo) do assert(math.type(i) == "integer", "tempo must be an array") end
end
local lastMark = 0
for _, mark in ipairs(a.tempo or {}) do
    fields(mark, {beat=true, bpm=true})
    assert(number(mark.beat) and SVMCP.beats(mark.beat) > lastMark and number(mark.bpm)
       and mark.bpm >= 20 and mark.bpm <= 400, "Additional tempo marks must be ordered and after beat 0")
    lastMark = SVMCP.beats(mark.beat)
end
local names, groups, notes = {}, 0, 0
assert(#a.tracks > 0, "At least one vocal track is required")
for _, t in ipairs(a.tracks) do
    fields(t, {name=true, singer=true, language=true, groups=true})
    assert(text(t.name) and not names[t.name] and text(t.singer) and text(t.language), "Missing or duplicate track identity")
    names[t.name] = true
    assert(#t.groups > 0, "Empty vocal track " .. t.name)
    local previous = 0
    for _, g in ipairs(t.groups) do
        fields(g, {name=true, notes=true})
        assert(text(g.name) and #g.notes > 0, "Empty phrase in " .. t.name)
        groups = groups + 1
        for _, n in ipairs(g.notes) do
            fields(n, {onset=true, duration=true, pitch=true, lyrics=true, language=true, phonemes=true})
            assert(number(n.onset) and n.onset >= 0 and number(n.duration) and n.duration > 0,
                "Invalid quarter-note position in " .. g.name)
            local first, last = SVMCP.beats(n.onset), SVMCP.beats(n.onset + n.duration)
            assert(first >= previous and last > first, "Overlapping, unordered or sub-blick notes in " .. g.name)
            assert(math.type(n.pitch) == "integer" and n.pitch >= 0 and n.pitch <= 127 and text(n.lyrics),
                "Expected MIDI pitch and non-empty lyrics in " .. g.name)
            assert((n.phonemes == nil or text(n.phonemes)) and (n.language == nil or text(n.language)),
                "Invalid note override in " .. g.name)
            previous = last
            notes = notes + 1
        end
    end
end
local id = main:getTarget():getUUID()
local report = {blankId=id, tracks=#a.tracks, groups=groups, notes=notes, applied=false}
if saved then
    report.blankPath, report.undo = a.blankPath, SVMCP.undoState
    report.plan = {bpm=a.bpm, tempo=a.tempo, tracks=a.tracks}
end
if a.blankId == nil then return report end
assert(id == a.blankId, "The blank project changed after preflight")
if saved then
    assert(report.undo and SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(report),
        "Missing or stale blank copy preview")
    assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
end

p:newUndoRecord()
assert(axis:removeTempoMark(0), "Cannot remove initial tempo")
axis:addTempoMark(0, a.bpm)
for _, mark in ipairs(a.tempo or {}) do axis:addTempoMark(SVMCP.beats(mark.beat), mark.bpm) end
local marks = axis:getAllTempoMarks()
assert(#marks == 1 + #(a.tempo or {}) and math.abs(marks[1].bpm - a.bpm) < 0.001, "Initial tempo mismatch")
for i, mark in ipairs(a.tempo or {}) do
    assert(marks[i+1].position == SVMCP.beats(mark.beat) and math.abs(marks[i+1].bpm - mark.bpm) < 0.001,
        "Tempo map mismatch")
end
for i = #a.tracks, 1, -1 do
    local t = a.tracks[i]
    local track = i == #a.tracks and original or SV:create("Track")
    track:setName(t.name)
    if i ~= #a.tracks then p:addTrack(track) end
    for _, g in ipairs(t.groups) do
        local group = SV:create("NoteGroup")
        group:setName(g.name)
        local base = SVMCP.beats(g.notes[1].onset)
        local finish
        for _, n in ipairs(g.notes) do
            local note = SV:create("Note")
            local at = SVMCP.beats(n.onset)
            finish = SVMCP.beats(n.onset + n.duration)
            note:setTimeRange(at - base, finish - at)
            note:setPitch(n.pitch)
            note:setLyrics(n.lyrics)
            if n.language then note:setLanguageOverride(n.language) end
            if n.phonemes then note:setPhonemes(n.phonemes) end
            group:addNote(note)
        end
        p:addNoteGroup(group)
        local ref = SV:create("NoteGroupReference")
        ref:setTarget(group)
        ref:setTimeOffset(base)
        track:addGroupReference(ref)
        -- The host stops synthesizing soon after the reference ends, so leave room for the last note to fade.
        local stop = math.floor(SVMCP.fromSeconds(SVMCP.toSeconds(finish) + 0.25) + 0.5)
        ref:setTimeRange(base, stop - base)
    end
end
report.applied = true
return report
