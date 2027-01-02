-- 用秒制音符新建一个分组，放到已有轨道或新轨道上，一步撤销。空白工程从拍位分唱表建谱用 build.lua。
-- args: track, createTrack=false, name, notes=[{start, end, pitch, lyrics, phonemes?, language?}, ...]（工程秒，按时间先后）
local a = assert(SVMCP.args, "Expected a group request")
local p = SV:getProject()
local function text(s) return type(s) == "string" and s:find("%S") and not s:find("%z") end
assert(text(a.track) and text(a.name), "track and name are required")
assert(type(a.notes) == "table" and #a.notes > 0, "notes must be a non-empty array")
local rows = {}
for i, n in ipairs(a.notes) do
    assert(type(n.start) == "number" and type(n["end"]) == "number", "Missing start or end at note " .. i)
    local first = math.floor(SVMCP.fromSeconds(n.start) + 0.5)
    local last = math.floor(SVMCP.fromSeconds(n["end"]) + 0.5)
    assert(first >= 0 and last > first and (i == 1 or first >= rows[i-1].last), "Overlapping or unordered note " .. i)
    assert(math.type(n.pitch) == "integer" and n.pitch >= 0 and n.pitch <= 127 and text(n.lyrics),
        "Expected a MIDI pitch and lyrics at note " .. i)
    assert((n.phonemes == nil or text(n.phonemes)) and (n.language == nil or text(n.language)),
        "Invalid phonemes or language at note " .. i)
    rows[i] = {first=first, last=last, note=n}
end
local track
if a.createTrack then
    for i = 1, p:getNumTracks() do
        assert(p:getTrack(i):getName() ~= a.track, "A track with this name already exists")
    end
else
    track = SVMCP.track(a.track)
    for _, ref in ipairs(SVMCP.refs(track)) do
        assert(ref:isInstrumental() or ref:getTarget():getName() ~= a.name, "The track already has a group with this name")
    end
end

p:newUndoRecord()
if not track then
    track = SV:create("Track")
    track:setName(a.track)
    p:addTrack(track)
end
local base, finish = rows[1].first, rows[#rows].last
local g = SV:create("NoteGroup")
g:setName(a.name)
for _, row in ipairs(rows) do
    local note = SV:create("Note")
    note:setTimeRange(row.first - base, row.last - row.first)
    note:setPitch(row.note.pitch)
    note:setLyrics(row.note.lyrics)
    if row.note.language then note:setLanguageOverride(row.note.language) end
    if row.note.phonemes then note:setPhonemes(row.note.phonemes) end
    g:addNote(note)
end
p:addNoteGroup(g)
local ref = SV:create("NoteGroupReference")
ref:setTarget(g)
ref:setTimeOffset(base)
track:addGroupReference(ref)
-- 宿主只合成到分组结束后不久，多留 0.25 秒给最后一个音收尾
ref:setTimeRange(base, math.floor(SVMCP.fromSeconds(SVMCP.toSeconds(finish) + 0.25) + 0.5) - base)
return {track=a.track, group=a.name, id=g:getUUID(), notes=g:getNumNotes()}
