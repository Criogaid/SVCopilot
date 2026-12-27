-- Offline from the repository root: lua tools/tests/test_perform.lua
-- Or use the existing .venv: python -c "from lupa.lua54 import LuaRuntime; LuaRuntime().execute('dofile([[tools/tests/test_perform.lua]])')"
local function read(path)
    local file = assert(io.open(path, "rb"))
    local text = file:read("a")
    file:close()
    return text
end

local script = read("tools/lua/perform.lua")
local wrapper = assert(loadfile("server/lua/eval_wrapper.lua"))
local state = {refs={}}
local project, track, axis = {}, {}, {}
local cs = 14112000  -- blicks per centisecond at 120 BPM
SV = {QUARTER=50*cs}
function SV:getComputedPitchForGroup(ref, start, step, count)
    local pitches = {}
    for i = 1, count do pitches[i] = 60.25 end
    return pitches
end
function SV:getProject() return project end
function SV:getPlayback() return {getStatus=function() return "stopped" end} end
function SV:getComputedAttributesForGroup(ref) return ref.computed end
function project:getFileName() return "demo.svp" end
local undoStart
function project:newUndoRecord()
    undoStart = SVMCP.encodeJson(state)
    state.undo = state.undo + 1
end
function project:getTimeAxis() return axis end
function project:getNumTracks() return 1 end
function project:getTrack(i) assert(i == 1); return track end
function track:getName() return "Lead" end
function track:getNumGroups() return #state.refs end
function track:getGroupReference(i) return state.refs[i] end
function axis:getSecondsFromBlick(b) return b / (state.rate * cs) end
function axis:getBlickFromSeconds(s) return math.floor(s * (state.rate * cs)) end

-- Run the real JSON, reference lookup and deferred inheritance code. Only the
-- host's inputs to the wrapper and consumption of its .act file are simulated.
local function evaluate(source, args)
    local flags = {}
    for i, ref in ipairs(state.refs) do flags[i] = "1 " .. i .. (ref.inherited and " 1" or " 0") end
    SOURCE, OUT, ARGS, INHERITED = source, os.tmpname(), args and SVMCP.encodeJson(args), table.concat(flags, "\n")
    UNDO_STATE = string.format('{"position":%d,"mark":"%d"}', state.undo or 0, state.mark or 0)
    if state.unavailable then UNDO_STATE = nil end
    local open = io.open
    wrapper()
    io.open = open  -- The host normally supplies a fresh Lua environment on every call.
    local result = read(OUT)
    assert(os.remove(OUT))
    local actions = io.open(OUT .. ".act", "rb")
    if actions then
        for line in actions:lines() do
            local index, flag = line:match("^1 (%d+) ([01])$")
            state.refs[tonumber(index)].inherited = flag == "1"
        end
        actions:close()
        assert(os.remove(OUT .. ".act"))
    end
    if result:sub(1, 1) == "0" then error(result:sub(2), 0) end
    return SVMCP.decodeJson(result:sub(2))
end
assert(evaluate("return true"))  -- Install the wrapper's JSON helpers before the first request.
local encode = SVMCP.encodeJson
local function copy(value) return SVMCP.decodeJson(encode(value)) end
local function same(actual, expected)
    local got, want = encode(actual), encode(expected)
    assert(got == want, "Expected " .. want .. ", got " .. got)
end

-- Keep the state serializable so every rejection checks the whole project.
-- Getters return detached data, as the host does for attributes and points.
local Note, Ref, Group, Curve = {}, {}, {}, {}
function Note:getOnset() return self.onset end
function Note:getDuration() return 40 * cs end
function Note:getEnd() return self:getOnset() + self:getDuration() end
function Note:getPitch() return self.pitch end
function Note:setPitch(value) self.pitch = value end
function Note:getDetune() return self.detune or 0 end
function Note:getLyrics() return self.lyrics end
function Note:getPhonemes() return self.reading end
function Note:setPhonemes(text) self.reading = text end
function Note:getAttributes() return copy(self.attributes) end
function Note:setAttributes(value) self.attributes.phonemes = copy(value.phonemes) end
function Ref:getTarget() return self.group end
function Ref:isMain() return self.group.id == "main" end
function Ref:isInstrumental() return false end
function Ref:getTimeOffset() return self.offset end
function Ref:getPitchOffset() return self.shift or 0 end
function Ref:getOnset() return self.offset end
function Ref:getDuration() return self.duration end
function Ref:getEnd() return self.offset + self.duration end
function Group:getUUID() return self.id end
function Group:getName() return self.name end
function Group:getNumNotes() return #self.notes end
function Group:getNote(i) return self.notes[i] end
-- The host materializes even a missing mode lane on the first read.
function Group:getParameter(name)
    if name:match("^vocalMode_") and not self.curves[name] then
        self.curves[name] = setmetatable({method="cubic", points={}, range={-150,150}}, {__index=Curve})
    end
    return assert(self.curves[name], name)
end
function Group:clone()
    local other = setmetatable(copy(self), {__index=Group})
    for _, curve in pairs(other.curves) do setmetatable(curve, {__index=Curve}) end
    return other
end
function Ref:getVoice() return copy(self.voice) end
function Ref:setVoice(value) for k, v in pairs(value) do self.voice[k] = copy(v) end end
function Curve:getDefinition() return {range=self.range} end
function Curve:getInterpolationMethod() return self.method end
function Curve:setInterpolationMethod(method) self.method = method:lower() end
function Curve:getAllPoints() return copy(self.points) end
function Curve:remove(b)
    for i, point in ipairs(self.points) do if point[1] == b then table.remove(self.points, i); return end end
end
function Curve:add(b, value)
    self:remove(b)
    table.insert(self.points, {b, value})
    table.sort(self.points, function(a, z) return a[1] < z[1] end)
end
function Curve:get(b)
    if #self.points == 0 then return 0 end
    local left = self.points[1]
    if b <= left[1] then return left[2] end
    for i = 2, #self.points do
        local right = self.points[i]
        if b <= right[1] then return left[2] + (right[2]-left[2]) * (b-left[1]) / (right[1]-left[1]) end
        left = right
    end
    return left[2]
end

local function ref(id, offset, duration)
    local group = setmetatable({id=id, name=id, notes={}, curves={}}, {__index=Group})
    return setmetatable({group=group, offset=offset*cs, duration=duration*cs, voice={}, inherited=true}, {__index=Ref})
end

local function reset()
    local function note(onset, lyrics, slots)
        return setmetatable({onset=onset*cs, pitch=60, lyrics=lyrics, reading="", attributes={phonemes=slots}}, {__index=Note})
    end
    local function curve(method, range, points)
        return setmetatable({method=method, range=range, points=points}, {__index=Curve})
    end
    local main, a, b = ref("main", 0, 0), ref("A", 113, 90), ref("B", 300, 200)
    state = {refs={main, a, b}, undo=0, rate=100}
    main.voice.vocalModeParams = {Powerful={pitch=10,timbre=20,pronunciation=30}, Soft={pitch=5,timbre=6,pronunciation=7}}
    a.group.notes = {note(0, "な", {}), note(40, "だ", {{strength=0.4}, {leftOffset=-0.02}})}
    a.computed = {{phonemes={{symbol="n"},{symbol="a"}}}, {phonemes={{symbol="d"},{symbol="a"}}}}
    a.group.curves.pitchDelta = curve("cubic", {-1200,1200}, {{0,2},{40*cs,7},{90*cs,4}})
    a.group.curves.loudness = curve("linear", {-48,24}, {})
    b.group.notes = {note(0, "あ", {})}
    b.computed = {{phonemes={{symbol="a"}}}}
    b.group.curves.loudness = curve("linear", {-48,24}, {{0,-4},{50*cs,0},{100*cs,4},{150*cs,2},{200*cs,0}})
    b.group.curves.pitchDelta = curve("cubic", {-1200,1200}, {})
    return a, b
end

local plan = {modes={"Powerful","Soft"}, groups={
    {track="Lead", group="A", voice={paramLoudness=-3}, vocalModes={Powerful={timbre=45}}, detach=true,
     notes={{index=1, lyrics="な", phones={{slot=2, symbol="a", leftOffset=0.01}}},
            {index=2, lyrics="だ", phones={{slot=2, symbol="a", strength=0.2}}}},
     curves={{param="pitchDelta", points={{1.13,20},{2.03,-20}}}}},
    {track="Lead", group="B", notes={{index=1, lyrics="あ", phonemes="ts a", phones={{slot=2, symbol="a", strength=0.3}}}},
     curves={{param="loudness", window={3.25,3.75}, points={{3.6,3}}},
             {param="loudness", window={4.25,4.75}, points={{4.4,-3}}},
             {param="pitchDelta", window={3,4}, points={{3.5,15}}}}}
}}

local function preview(args)
    local before = encode(state)
    local result = evaluate(script, args)
    assert(encode(state) == before, "Preview changed the project or opened an undo record")
    assert(result.path == project:getFileName() and #result.groups == 2 and type(result.state) == "string")
    return result
end

local _, b = reset()
local prior = preview(plan)
local function reject(args, reason, source)
    local before = encode(state)
    local ok, err = pcall(evaluate, source or script, args)
    assert(not ok and err:find(reason, 1, true), "Expected " .. reason .. ", got " .. tostring(err))
    assert(encode(state) == before, "Partial write or undo record on rejection: " .. reason)
end
local function invalid(reason, change)
    local request = copy(plan)
    change(request.groups[1], request.groups[2])
    request.apply, request.expected = true, prior
    reject(request, reason)
end
invalid("lyrics are", function(_, z) z.notes[1].lyrics = "い" end)
invalid("slot 2 is not", function(z) z.notes[1].phones[1].symbol = "n" end)
invalid("existing per-phone edits", function(z) z.notes[2].phonemes = "n a" end)
invalid("unknown key", function(_, z) z.notes[1].phones[1].strenght = 0.4 end)
invalid("without overlapping", function(_, z) z.curves[2].window[1] = 3.7 end)
invalid("strictly inside", function(_, z) z.curves[1].points[1][1] = 3.25 end)
invalid("strictly inside", function(_, z) z.curves[2].points[1][1] = 4.75 end)
invalid("needs a linear curve", function(z) z.curves[1] = {param="pitchDelta", window={1.3,1.9}, points={}} end)
invalid("value outside", function(_, z) z.curves[1].points[1][2] = 25 end)
invalid("paramLoudness must be within", function(z) z.voice.paramLoudness = -49 end)
invalid("axes must be within", function(z) z.vocalModes.Powerful.pitch = 151 end)
invalid("outside the group", function(z) z.curves[1].points[1][1] = 1.12 end)
invalid("outside the group", function(_, z) z.curves[2].window[2] = 5.01 end)
invalid("not in plan.modes", function(z) z.vocalModes.Unknown = {pitch=5} end)
invalid("pass detach=true", function(z) z.detach = nil end)
invalid("no matching vocal group", function(_, z) z.group = "Missing" end)
invalid("listed twice", function(_, z) z.group = "A" end)
local stale = "Missing or stale preview"
reject({groups=plan.groups, modes=plan.modes, apply=true}, stale)
reject({groups=plan.groups, modes=plan.modes, apply=true, expected={path=prior.path, state=prior.state}}, stale)
-- Changing a point value leaves all preview counts intact. The digest must still change.
invalid(stale, function(_, z) z.curves[2].points[1][2] = -2 end)
local approved = {groups=plan.groups, modes=plan.modes, apply=true, expected=prior}
state.unavailable = true
reject(approved, "Cannot verify undo state")
state.unavailable = nil
state.mark = 99
reject(approved, stale)
state.mark = nil
b.computed[1].phonemes[1].language = "another"
reject(approved, stale)
b.computed[1].phonemes[1].language = nil
b.group.notes[1].pitch = 61
reject(approved, stale)

-- Each real script sees a stale last target. Rejection must precede *all*
-- writes; a fresh preview opens exactly one transaction at the original state.
local function batch(name, args, mutate, reason)
    local source = read("tools/lua/" .. name .. ".lua")
    local a, last = reset()
    local original = encode(state)
    local request = copy(args)
    request.expected = evaluate(source, args)
    assert(encode(state) == original)
    request.apply = true
    mutate(last)
    reject(request, reason, source)
    original = encode(state)
    request.expected = evaluate(source, args)
    assert(encode(state) == original)
    evaluate(source, request)
    assert(state.undo == 1 and undoStart == original, name .. ": wrong undo boundary")
    return a, last
end

local timed = {groups={
    {track="Lead", group="A", voice={paramLoudness=-3}},
    {track="Lead", group="B", curves={{param="pitchDelta", points={{4,30}}}}}
}}
local _, shifted = batch("perform", timed, function() state.rate = 110 end, stale)
same(shifted.group.curves.pitchDelta.points, {{140*cs,30}})
local function transpose(last) last.shift = 2 end
batch("perform", timed, transpose, stale)
batch("notes", {field="pitch", targets={
    {track="Lead", group="A", index=1, value=64},
    {track="Lead", group="B", index=1, value=65}
}}, transpose, stale)
batch("expression", {track="Lead", group="B", field="paramLoudness", value=-4},
      transpose, "refresh the complete preview")
batch("bake", {targets={{track="Lead", group="B"}}, sourcePath="source.svp",
      copyPath="demo.svp", confirmTransferOnly=true},
      function(last) last.duration = last.duration - 10*cs end, "stale pitch preview")

-- Two distinct targets with one name, then a second occurrence of B at another offset.
_, b = reset()
local extra = ref("C", 600, 200)
extra.group.name = "B"
state.refs[4] = extra
reject(approved, "ambiguous group name")
extra.group = b.group
invalid("shared group", function(_, z) z.offset = b.offset end)

local function apply(args)
    local first, second = reset()
    for _, edge in ipairs({first:getOnset(), first:getEnd()}) do
        assert(SVMCP.fromSeconds(SVMCP.toSeconds(edge)) == edge-1, "Fixture must exercise truncation")
    end
    local volume, outside = second.group.curves.loudness, {}
    for _, t in ipairs({10,25,75,90,110,125,175,190}) do outside[t] = volume:get(t*cs) end
    local original = encode(state)
    local before = preview(args)
    same(before, prior)
    local request = copy(args)
    request.apply, request.expected = true, before
    local result = evaluate(script, request)
    same(result, {groups=2, notes=3, voices=1, curves=3, points=14})
    assert(state.undo == 1 and undoStart == original, "Expected one undo record across both groups")
    same(first.group.notes[1].attributes.phonemes, {{strength=0},{strength=0,leftOffset=0.01}})
    same(first.group.notes[2].attributes.phonemes, {{strength=0.4},{leftOffset=-0.02,strength=0.2}})
    assert(second.group.notes[1].reading == "ts a")
    same(second.group.notes[1].attributes.phonemes, {{strength=0},{strength=0.3}})
    assert(first.inherited == false and second.inherited == true)
    same(first.voice, {paramLoudness=-3, vocalModeParams={
        Powerful={pitch=10,timbre=45,pronunciation=30}, Soft={pitch=5,timbre=6,pronunciation=7}}})
    same(first.group.curves.pitchDelta.points, {{0,20},{90*cs,-20}})
    for t, old in pairs(outside) do
        assert(math.abs(volume:get(t*cs) - old) < 1e-6, "Window changed the curve at " .. t .. " cs")
    end
    same(volume.points, {{0,-4},{25*cs,-2},{60*cs,3},{75*cs,2},{100*cs,4},
                         {125*cs,3},{140*cs,-3},{175*cs,1},{200*cs,0}})
    assert(volume.method == "linear" and second.group.curves.pitchDelta.method == "linear")
    same(second.group.curves.pitchDelta.points, {{0,0},{50*cs,15},{100*cs,0}})
    return encode(state)
end
local direct = apply(plan)
local path = os.tmpname()
local ok, fromFile = pcall(function()
    reset()
    local bad = copy(plan)
    bad.unknown = true
    SVMCP.writeJson(path, bad)
    reject({plan=path, apply=true, expected=prior}, "unknown key")
    SVMCP.writeJson(path, plan)
    return apply({plan=path})
end)
assert(os.remove(path))
assert(ok, fromFile)
assert(direct == fromFile, "File and inline plans produced different projects")
-- A speculative mode read must not create an empty lane, including on a failed apply.
local mode = "vocalMode_Powerful"
local modes = copy(plan)
modes.groups[1].curves = {{param=mode, window={1.13,2.03}, points={{1.53,35}}}}
reset()
local broken = copy(modes)
broken.groups[2].group = "Missing"
reject(broken, "no matching vocal group")
local changed = batch("perform", modes, transpose, stale)
same(changed.group.curves[mode].points, {{0,0},{40*cs,35},{90*cs,0}})

local write = read("tools/lua/write_curve.lua")
local a = reset()
reject({track="Lead", group="A", param=mode, points={{1.53,999}}}, "Value outside", write)
function Curve:removeAll() self.points = {} end
local start = encode(state)
evaluate(write, {track="Lead", group="A", param=mode, points={{1.53,65}}})
assert(state.undo == 1 and undoStart == start)
same(a.group.curves[mode].points, {{40*cs,65}})

local function check_modes(saved)
    local db = {name="Singer", version="205", language="japanese", backendType="SVR3"}
    local a, b = reset()
    a.inherited = false
    function project:getFileName() return saved end
    SVMCP.writeJson(saved, {tracks={{name="Lead", mainRef={database=db},
        groups={{groupID="A", blickOffset=a.offset, pitchOffset=0, database=db, voice={vocalModeInherited=false}}}}}})
    local expr = read("tools/lua/expression.lua")
    db.vocalModes = {"Powerful"}
    local row = {track="Lead", group="A", field=mode, first=0, last=90*cs, singer=db,
        project={fileName=saved, modified=false}, threshold=5}
    reject(row, "explicit point coverage", expr)
    row.threshold, row.newLinear, row.points = nil, true, {{40*cs,80}}
    local original = encode(state)
    local shown = evaluate(expr, row)
    assert(encode(state) == original)
    row.expected, row.apply = {}, true
    reject(row, "refresh the complete preview", expr)
    row.expected = shown
    evaluate(expr, row)
    assert(state.undo == 1 and undoStart == original)
    same(a.group.curves[mode].points, {{0,0},{40*cs,80},{90*cs,0}})

    -- Read the committed lane in A and an absent one in B, including a partial first frame.
    function project:getDuration() return b:getEnd() end
    function axis:getAllMeasureMarks() return {} end
    function axis:getAllTempoMarks() return {} end
    function track:getMixer() return self end
    function track:isMuted() return false end
    function track:isSolo() return false end
    function Ref:isMuted() return false end
    function Group:getNumPitchControls() return 0 end
    function Note:getPitchAutoMode() return true end
    function Note:getMusicalType() return "sing" end
    function SV:getPhonemesForGroup(r)
        local names = {}
        for i, n in ipairs(r.group.notes) do names[i] = n.lyrics end
        return names
    end
    for _, ref in ipairs({a,b}) do ref.group.curves.tension = ref.group.curves.loudness end
    original = encode(state)
    local out = saved .. ".json"
    local capture = read("tools/lua/capture.lua")
    local request = {path=saved, tracks={"Lead"}, output=out,
        stepSeconds=0.1, params={mode,"pitchDelta","vocalMode_Soft"}}
    local receipt = evaluate(capture, request)
    local snapshot = SVMCP.readJson(out)
    assert(os.remove(out))
    assert(receipt.undo == nil and receipt.groups == 2 and receipt.bytes > 0)
    request.returnUndo = true
    local paired = evaluate(capture, request)
    local paired_snapshot = SVMCP.readJson(out)
    assert(os.remove(out))
    assert(paired.undo.position == state.undo and paired.undo.mark == tostring(state.mark or 0))
    assert(paired.groups == receipt.groups and paired.notes == receipt.notes and paired.bytes == receipt.bytes)
    assert(paired_snapshot.undo == nil)
    state.unavailable = true
    local unknown = evaluate(capture, request)
    assert(os.remove(out))
    assert(unknown.undo == nil)
    state.unavailable = nil
    assert(encode(state) == original, "Capture materialized a missing mode")
    local first, second = table.unpack(snapshot.groups)
    same(first.curves[mode].points, a.group.curves[mode].points)
    assert(first.curves[mode].mode == "linear" and first.f0[1] == 60.25)
    assert(first.frame == 11 and first.count == 10 and first.curves[mode].samples[5] == 74)
    same(first.samples, first.curves.pitchDelta.samples)
    for _, lane in ipairs({first.curves.vocalMode_Soft,second.curves[mode]}) do
        assert(#lane.points == 0 and lane.mode == "cubic" and #lane.samples > 0)
        for _, v in ipairs(lane.samples) do assert(v == 0) end
    end
end
local saved = os.tmpname()
local completed, reason = pcall(check_modes, saved)
assert(os.remove(saved))
assert(completed, reason)
print("perform.lua offline checks passed")
