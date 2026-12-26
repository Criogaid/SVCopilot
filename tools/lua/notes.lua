-- Preview a homogeneous batch. Apply only against the same project, occurrences, notes and neighbors.
local a = assert(SVMCP.args, "Expected an edit plan")
local p = SV:getProject()
local fields = {pitch=true, lyrics=true, phonemes=true, xsampa=true, glide=true, leftOffset=true, strength=true}
assert(fields[a.field] and #a.targets > 0, "Expected a field and a non-empty list of targets")
assert(a.apply == nil or type(a.apply) == "boolean", "apply must be boolean")
local function text(s) return type(s) == "string" and s:find("%S") and not s:find("%z") end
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

-- Split only one explicitly chosen Mandarin medial. Keep the existing initial and final coda.
local function glide(symbols, slot)
    local split = {ia="j a", ua="w a", uo="w O", ie="j e", iE="j e", uA="w A", iA="j A"}
    local result = {}
    for i, phone in ipairs(symbols) do
        assert(phone.language == "mandarin", "Glides require Mandarin on the complete note")
        local symbol = phone.symbol:gsub("^xsampa:", "")
        local pair = i == slot and split[symbol]
        if i == slot then
            assert(pair, "Unverified glide. Inspect the actual phones and use an explicit pronunciation instead.")
            local onset, vowel = pair:match("^(%S+) (%S+)$")
            if result[#result] ~= onset then result[#result+1] = onset end
            result[#result+1] = vowel
        else
            result[#result+1] = symbol
        end
    end
    return table.concat(result, " ")
end

local report = {path=p:getFileName(), undo=SVMCP.undoState, field=a.field, edits={}}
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
            detune=note:getDetune(), override=note:getPhonemes(), attributes=note:getAttributes()}
    end
    local before = snapshot(i)
    local row = {track=t.track, group=t.group, id=g:getUUID(), offset=ref:getTimeOffset(),
        pitchOffset=ref:getPitchOffset(), first=ref:getOnset(), last=ref:getEnd(), index=i,
        before=before, previous=snapshot(i-1), following=snapshot(i+1)}
    local value, kind = t.value, a.field
    if kind == "lyrics" or kind == "xsampa" or kind == "glide" or kind == "phonemes" then
        assert(#before.attributes.phonemes == 0, "Existing per-phone edits would need re-mapping")
    end
    if kind == "pitch" then
        assert(math.type(value) == "integer" and value >= 0 and value <= 127, "pitch must be group-local MIDI 0..127")
        assert(value ~= before.pitch, "The note already has that pitch")
    elseif kind == "lyrics" then
        assert(text(value) and value ~= before.lyrics, "Expected new non-empty lyrics")
        assert(before.override == "", "An explicit pronunciation would mask the lyric change")
    else
        local all = SV:getComputedAttributesForGroup(ref)
        assert(#all == g:getNumNotes(), "Computed phonemes are not ready")
        local symbols = all[i].phonemes
        assert(#symbols > 0, "No computed phonemes for this note")
        row.phones = {}
        row.reading = SV:getPhonemesForGroup(ref)[i]
        assert(text(row.reading), "Empty pronunciation")
        for j, phone in ipairs(symbols) do row.phones[j] = {symbol=phone.symbol, language=phone.language} end
        if kind == "xsampa" or kind == "glide" or kind == "phonemes" then
            if kind ~= "phonemes" then
                assert(before.override == "", "Preserve the existing pronunciation override")
                for _, s in ipairs(symbols) do assert(s.language == "mandarin", "Expected a Mandarin note") end
            end
            if kind == "xsampa" then
                assert(before.attributes.phoneset ~= "xsampa", "Already using X-SAMPA")
                value = "xsampa"
            elseif kind == "glide" then
                assert(before.attributes.phoneset == "xsampa", "Set X-SAMPA, wait for synthesis and read again")
                assert(symbols[t.slot] and symbols[t.slot].symbol == t.symbol, "The target glide changed")
                value = glide(symbols, t.slot)
            else
                assert(text(value) and value ~= before.override, "Expected new explicit phonemes")
            end
        else
            assert(symbols[t.slot] and symbols[t.slot].symbol == t.symbol, "The target phoneme changed")
            assert(type(value) == "number" and math.abs(value) < math.huge, "Expected a finite phoneme value")
            local slots = n:getAttributes().phonemes
            assert(#slots <= #symbols, "The saved phoneme slots no longer match this reading")
            -- Empty tables collapse in the Lua binding, shifting later edits onto earlier phones.
            for j = 1, t.slot do
                if not slots[j] or not next(slots[j]) then slots[j] = {strength=0} end
            end
            assert(slots[t.slot][kind] ~= value, "The phoneme already has that value")
            slots[t.slot][kind] = value
            row.slot, row.symbol, row.slots = t.slot, t.symbol, slots
        end
    end
    row.value = value
    report.edits[#report.edits+1] = row
    jobs[#jobs+1] = {note=n, row=row}
end

if not a.apply then return report end
assert(report.undo, "Cannot verify undo state; refresh the host DLL and preview")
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
    elseif a.field == "xsampa" then
        n:setAttributes({phoneset=row.value})
        assert(n:getAttributes().phoneset == row.value, "Phoneset readback failed")
    elseif row.slots then
        n:setAttributes({phonemes=row.slots})
        local saved = n:getAttributes().phonemes
        assert(#saved == #row.slots, "Phoneme slots shifted")
        for j, slot in ipairs(row.slots) do
            for k, v in pairs(slot) do
                local got = saved[j][k]
                assert(got == v or (type(got)=="number" and type(v)=="number" and math.abs(got-v)<0.00001),
                    "Phoneme attribute readback failed")
            end
        end
    else
        n:setPhonemes(row.value)
        assert(n:getPhonemes() == row.value, "Pronunciation readback failed")
    end
end
return {changed=#jobs, field=a.field}
