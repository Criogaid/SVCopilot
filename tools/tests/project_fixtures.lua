-- Fake project shared by the offline tests that use the real sv_eval wrapper.
local wrapper_path, out = ...
local wrapper = assert(loadfile(wrapper_path))
local project = {tracks={}, groups={}, undo=0, tempo={{position=0, bpm=120}}}
local Track, Group, Ref, Note, Curve = {}, {}, {}, {}, {}
SV = {QUARTER=705600000}
function SV:getProject() return project end
function SV:create(kind)
    local types = {Track=Track, NoteGroup=Group, NoteGroupReference=Ref, Note=Note}
    local fields = {Track={refs={}}, NoteGroup={notes={}, curves={}}, NoteGroupReference={voice={}}, Note={}}
    return setmetatable(fields[kind], {__index=assert(types[kind])})
end
function project:getNumNoteGroupsInLibrary() return #self.groups end
function project:getNumTracks() return #self.tracks end
function project:getTrack(i) return self.tracks[i] end
function project:addTrack(track) table.insert(self.tracks, track) end
function project:addNoteGroup(group)
    table.insert(self.groups, group)
    group.uuid = tostring(#self.groups)
end
function project:newUndoRecord() self.undo = self.undo + 1 end
function project:getTimeAxis() return self end
function project:getAllTempoMarks() return self.tempo end
function project:removeTempoMark(at) assert(at == 0); return table.remove(self.tempo, 1) ~= nil end
function project:addTempoMark(at, bpm) table.insert(self.tempo, {position=at, bpm=bpm}) end
function Track:setName(name) self.name = name end
function Track:getName() return self.name end
function Track:addGroupReference(ref) table.insert(self.refs, ref) end
function Track:getNumGroups() return #self.refs end
function Track:getGroupReference(i) return self.refs[i] end
function Group:getUUID() return self.uuid end
function Group:setName(name) self.name = name end
function Group:getName() return self.name end
function Group:getNumNotes() return #self.notes end
function Group:getNote(i) return self.notes[i] end
function Group:addNote(note) table.insert(self.notes, note) end
function Group:getParameter(name)
    self.curves[name] = self.curves[name] or setmetatable({}, {__index=Curve})
    return self.curves[name]
end
function Note:setTimeRange(at, duration) self.onset, self.duration = at, duration end
function Note:getEnd() return self.onset + self.duration end
function Note:setPitch(pitch) self.pitch = pitch end
function Note:setLyrics(word) self.lyrics = word end
function Ref:setTarget(group) self.group = group end
function Ref:getTarget() return self.group end
function Ref:setTimeOffset(at) self.at = at end
function Ref:getTimeOffset() return self.at end
function Ref:getPitchOffset() return 0 end
function Ref:setTimeRange(at, duration) self.onset, self.duration = at, duration end
function Ref:getOnset() return self.onset or self.at end
function Ref:getDuration() return self.duration or self.group.notes[#self.group.notes]:getEnd() end
function Ref:getEnd() return self:getOnset() + self:getDuration() end
function Ref:isMain() return self.main == true end
function Ref:isInstrumental() return self.instrumental == true end
function Ref:setVoice(voice) self.voice = voice end
function Ref:getVoice() return {observed=self.voice} end
function Curve:add(at, value) assert(at == 0); self.value = value end
function Curve:get(at) self.readAt = at; return self.value end

local function read(path)
    local file = assert(io.open(path, "rb"))
    local value = file:read("a")
    file:close()
    return value
end

local function evaluate(source, json)
    SOURCE, OUT, ARGS = source, out, json
    local open = io.open
    wrapper()
    io.open = open
    local result = read(out)
    if result:sub(1, 1) == "0" then error(result:sub(2), 0) end
    return SVMCP.decodeJson(result:sub(2))
end

local function same(got, expected)
    local encode = SVMCP.encodeJson
    assert(encode(got) == encode(expected), encode(got) .. " ~= " .. encode(expected))
end

return {evaluate=evaluate, same=same, read=read, out=out}
