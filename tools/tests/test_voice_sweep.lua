-- 用 test_voice_sweep.py 传入 Python 生成的计划，真实包装器负责参数解码、回读编码和继承请求。
local wrapper_path, source, names, plan_json, out = ...
local wrapper = assert(loadfile(wrapper_path))
local project = {tracks={}, groups={}, undo=0}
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
function project:removeTempoMark(at) assert(at == 0); self.bpm = nil end
function project:addTempoMark(at, bpm) assert(at == 0); self.bpm = bpm end
function Track:setName(name) self.name = name end
function Track:getName() return self.name end
function Track:addGroupReference(ref) table.insert(self.refs, ref) end
function Track:getNumGroups() return #self.refs end
function Track:getGroupReference(i) return self.refs[i] end
function Group:getUUID() return self.uuid end
function Group:setName(name) self.name = name end
function Group:addNote(note) table.insert(self.notes, note) end
function Group:getParameter(name)
    self.curves[name] = self.curves[name] or setmetatable({}, {__index=Curve})
    return self.curves[name]
end
function Note:setTimeRange(at, duration) self.onset, self.duration = at, duration end
function Note:setPitch(pitch) self.pitch = pitch end
function Note:setLyrics(word) self.lyrics = word end
function Ref:setTarget(group) self.group = group end
function Ref:getTarget() return self.group end
function Ref:setTimeOffset(at) self.at = at end
function Ref:getTimeOffset() return self.at end
function Ref:getPitchOffset() return 0 end
function Ref:getOnset() return self.at end
function Ref:getDuration()
    local last = self.group.notes[#self.group.notes]
    return last.onset + last.duration
end
function Ref:isMain() return false end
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

local function evaluate(json)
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

project:addTrack(SV:create("Track"))
local created = evaluate(names)
assert(project.undo == 1 and #project.groups == 0)
local plan = SVMCP.decodeJson(plan_json)
assert(created == #plan.tracks and #project.tracks == #plan.tracks)
for t, line in ipairs(plan.tracks) do assert(project.tracks[t].name == line.name) end
local back = evaluate(plan_json)
assert(project.bpm == plan.bpm and project.undo == 2)
local count, actions = 0, {}
for t, line in ipairs(plan.tracks) do
    local refs = project.tracks[t].refs
    assert(#refs == #line.settings and #back[t] == #refs)
    for i, setting in ipairs(line.settings) do
        count = count + 1
        local ref, group = refs[i], project.groups[count]
        assert(ref.group == group and group.name == setting.id)
        assert(ref.at == SV.QUARTER * (plan.lead + (i - 1) * line.length))
        assert(#group.notes == #line.phrase)
        for j, note in ipairs(group.notes) do
            local n = line.phrase[j]
            assert(note.lyrics == n.lyrics and note.pitch == n.pitch)
            assert(note.onset == SV.QUARTER * n.onset and note.duration == SV.QUARTER * n.duration)
        end
        if next(setting.modes) then
            setting.voice.vocalModeParams = setting.modes
            table.insert(actions, string.format("%d %d 0\n", t, i))
        end
        same(ref.voice, setting.voice)
        for name, value in pairs(setting.curves) do
            local curve = group.curves[name]
            assert(curve.value == value and curve.readAt == line.length * SV.QUARTER)
        end
        same(back[t][i], {voice={observed=setting.voice}, curves=setting.curves})
    end
end
assert(#project.groups == count)
assert(read(out .. ".act") == table.concat(actions))

local function reject(json)
    local ok, message = pcall(evaluate, json)
    assert(not ok and message:find("project must be blank", 1, true), tostring(message))
end
reject(plan_json)  -- 库里已有组。
project.groups = {}
reject(names)      -- 库为空但已有多条轨。
