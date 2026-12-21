-- Preview a homogeneous batch. Apply only against the same project, occurrences, notes and neighbors.
local a = assert(SVMCP.args, "Expected an edit plan")
local p = SV:getProject()
local fields = {pitch=true, lyrics=true, phonemes=true, dur=true, strength=true, alt=true}
assert(fields[a.field] and #a.targets > 0, "Expected a field and a non-empty list of targets")
assert(a.apply == nil or type(a.apply) == "boolean", "apply must be boolean")
local function text(s) return type(s) == "string" and s:find("%S") and not s:find("%z") end
local function has_phone_edits(attr)
    return #(attr.dur or {}) > 0 or #(attr.strength or {}) > 0 or #(attr.alt or {}) > 0
end
local function split_phones(reading)
    local symbols = {}
    for token in (reading or ""):gmatch("%S+") do symbols[#symbols + 1] = token end
    return symbols
end
local uses = {}
for ti = 1, p:getNumTracks() do
    for _, r in ipairs(SVMCP.refs(p:getTrack(ti))) do
        if not r:isInstrumental() then
            local id = r:getTarget():getUUID()
            uses[id] = (uses[id] or 0) + 1
        end
    end
end

local function resolve(t)
    local ref
    for _, r in ipairs(SVMCP.refs(t.track)) do
        if not r:isInstrumental() and not r:isMain() then
            local g = r:getTarget()
            if g:getName() == t.group and (not t.id or t.id == g:getUUID())
                    and (not t.offset or t.offset == r:getTimeOffset()) then
                assert(not ref, "Ambiguous group name. Supply the target id and offset.")
                ref = r
            end
        end
    end
    assert(ref, "No matching vocal group")
    assert(uses[ref:getTarget():getUUID()] == 1, "Shared group. Isolate the intended occurrence before editing.")
    return ref
end

local report = {path=p:getFileName(), field=a.field, edits={}}
local jobs, seen = {}, {}
for _, t in ipairs(a.targets) do
    local ref = resolve(t)
    local g, i = ref:getTarget(), t.index
    assert(math.type(i) == "integer" and i >= 1 and i <= g:getNumNotes(), "Invalid 1-based note index")
    local key = g:getUUID() .. ":" .. i
    assert(not seen[key], "Duplicate note in this batch")
    seen[key] = true
    local n = g:getNote(i)
    assert(n:getOnset()+ref:getTimeOffset() >= ref:getOnset() and n:getEnd()+ref:getTimeOffset() <= ref:getEnd(),
        "This note is wholly or partly outside the reference")
    local function snapshot(index)
        if index < 1 or index > g:getNumNotes() then return nil end
        local note = g:getNote(index)
        return {onset=note:getOnset(), duration=note:getDuration(), pitch=note:getPitch(), lyrics=note:getLyrics(),
            override=note:getPhonemes(), attributes=note:getAttributes()}
    end
    local before = snapshot(i)
    local row = {track=t.track, group=t.group, id=g:getUUID(), offset=ref:getTimeOffset(),
        pitchOffset=ref:getPitchOffset(), first=ref:getOnset(), last=ref:getEnd(), index=i,
        before=before, previous=snapshot(i-1), following=snapshot(i+1)}
    local value, kind = t.value, a.field
    if kind == "lyrics" or kind == "phonemes" then
        assert(not has_phone_edits(before.attributes), "Existing per-phone edits would need re-mapping")
    end
    if kind == "pitch" then
        assert(math.type(value) == "integer" and value >= 0 and value <= 127, "pitch must be group-local MIDI 0..127")
        assert(value ~= before.pitch, "The note already has that pitch")
    elseif kind == "lyrics" then
        assert(text(value) and value ~= before.lyrics, "Expected new non-empty lyrics")
        assert(before.override == "", "An explicit pronunciation would mask the lyric change")
    else
        local group_ph = SV:getPhonemesForGroup(ref)
        assert(#group_ph == g:getNumNotes(), "Computed phonemes are not ready")
        local effective = before.override ~= "" and before.override or group_ph[i]
        local symbols = split_phones(effective)
        assert(#symbols > 0, "No phonemes for this note")
        row.reading = group_ph[i]
        row.phones = symbols
        if kind == "phonemes" then
            assert(text(value) and value ~= before.override, "Expected new explicit phonemes")
        else
            assert(math.type(t.slot) == "integer" and symbols[t.slot] == t.symbol, "The target phoneme changed")
            if kind == "dur" or kind == "strength" then
                assert(type(value) == "number" and math.abs(value) < math.huge and value >= 0.2 and value <= 1.8,
                    "Expected a finite multiplier in 0.2..1.8")
            else
                assert(math.type(value) == "integer" and value >= 0, "Expected a non-negative integer alt value")
            end
            local saved = before.attributes[kind] or {}
            assert(#saved <= #symbols, "The saved phoneme slots no longer match this reading")
            local default_val = kind == "alt" and 0 or 1.0
            local arr = {}
            for j = 1, math.max(#saved, t.slot) do
                arr[j] = saved[j] ~= nil and saved[j] or default_val
            end
            assert(math.abs(arr[t.slot] - value) > 1e-6, "The phoneme already has that value")
            arr[t.slot] = value
            row.slot, row.symbol, row.array = t.slot, t.symbol, arr
        end
    end
    row.value = value
    report.edits[#report.edits+1] = row
    jobs[#jobs+1] = {note=n, row=row}
end

if not a.apply then return report end
assert(report.path ~= "" and SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(report),
    "Missing or stale preview. Read the target batch again.")
assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
p:newUndoRecord()
for _, job in ipairs(jobs) do
    local n, row = job.note, job.row
    if a.field == "pitch" then
        n:setPitch(row.value)
        assert(n:getPitch() == row.value, "Pitch readback failed")
    elseif a.field == "lyrics" then
        n:setLyrics(row.value)
        assert(n:getLyrics() == row.value, "Lyric readback failed")
    elseif row.array then
        n:setAttributes({[a.field]=row.array})
        local saved = n:getAttributes()[a.field] or {}
        assert(#saved == #row.array, "Phoneme array length mismatch")
        for j, v in ipairs(row.array) do
            assert(type(saved[j]) == "number" and math.abs(saved[j] - v) < 1e-5,
                "Phoneme attribute readback failed")
        end
    else
        n:setPhonemes(row.value)
        assert(n:getPhonemes() == row.value, "Pronunciation readback failed")
    end
end
return {changed=#jobs, field=a.field}
