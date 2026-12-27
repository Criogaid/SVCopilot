-- 把一份整段唱法计划一次写入：音素读法、字内时间与力度、整组基准、声线模式和参数曲线，可跨多个组。
-- 先核对全部内容，再开一步撤销写入，最后逐项读回。先不传 apply 取预览，再以 apply=true 和完整预览 expected 写入。
-- 改单个字段用 notes.lua 或 expression.lua。旋律、歌词、音高控件不在这里改。
--
-- args 直接放计划，数据大时改为 {plan="E:/.../plan.json"}。计划：
--   modes   写声线模式时必填：该歌手的模式名列表，来自 sv_list_singers 的 vocalModes
--   groups  [{track, group, id?, offset?, notes?, voice?, vocalModes?, detach?, curves?}]
--     notes       [{index, lyrics（核对用）, phonemes?（新的显式读法）, phones?=[{slot, symbol, leftOffset?（秒）, strength?}]}]
--     voice       {paramLoudness=, paramTension=, paramBreathiness=, paramGender=, paramToneShift=}
--     vocalModes  {模式名={pitch=, timbre=, pronunciation=}}，只改给出的轴；组还在继承轨道时须 detach=true
--     curves      [{param, points=[[工程秒, 值], ...], window?=[起秒, 止秒], interpolation?}]
--                 有 window 时只换窗内的点，两端保持原值；没有时整条替换，空数组表示清空
local a = assert(SVMCP.args, "Expected a performance plan")
assert(a.apply == nil or type(a.apply) == "boolean", "apply must be boolean")
local plan = a.plan and SVMCP.readJson(a.plan) or a
local p = SV:getProject()

local function keys(t, allowed, where)
    assert(type(t) == "table", where .. ": expected an object")
    for k, v in pairs(t) do
        assert(allowed[k], where .. ": unknown key " .. tostring(k))
        assert(v ~= false or k == "apply", where .. ": " .. k .. " is false, leave it out instead")
    end
end
local function set(...)
    local s = {}
    for _, k in ipairs({...}) do s[k] = true end
    return s
end
local function sorted(t)
    local names = {}
    for k in pairs(t) do names[#names+1] = k end
    table.sort(names)
    return names
end
local function finite(n) return type(n) == "number" and math.abs(n) < math.huge end
local function near(x, y, tolerance) return finite(x) and finite(y) and math.abs(x - y) < tolerance end
-- 宿主按秒换算时向下截断，往返可能少 1 blick，这里取最近的一个。
local function nearest(seconds)
    local b = SVMCP.fromSeconds(seconds)
    if math.abs(SVMCP.toSeconds(b + 1) - seconds) < math.abs(SVMCP.toSeconds(b) - seconds) then b = b + 1 end
    return b
end

if a.plan then
    keys(a, set("plan", "apply", "expected"), "args")
    keys(plan, set("modes", "groups"), "plan")
else
    keys(plan, set("modes", "groups", "apply", "expected"), "args")
end
assert(type(plan.groups) == "table" and #plan.groups > 0, "Expected a non-empty list of groups")
local supported = {}
for _, name in ipairs(plan.modes or {}) do supported[name] = true end

local uses = {}
for i = 1, p:getNumTracks() do
    for _, r in ipairs(SVMCP.refs(p:getTrack(i))) do
        if not r:isInstrumental() then
            local id = r:getTarget():getUUID()
            uses[id] = (uses[id] or 0) + 1
        end
    end
end

local function resolve(z, where)
    local ref, main
    for _, r in ipairs(SVMCP.refs(z.track)) do
        if r:isMain() then
            main = r
        elseif not r:isInstrumental() then
            local g = r:getTarget()
            if g:getName() == z.group and (not z.id or z.id == g:getUUID())
                    and (not z.offset or z.offset == r:getTimeOffset()) then
                assert(not ref, where .. ": ambiguous group name, supply id or offset")
                ref = r
            end
        end
    end
    assert(ref, where .. ": no matching vocal group")
    assert(uses[ref:getTarget():getUUID()] == 1, where .. ": shared group, isolate this occurrence first")
    return ref, main
end

local LANES = set("pitchDelta", "loudness", "tension", "breathiness", "voicing", "gender", "vibratoEnv", "toneShift")
local BASE = {paramLoudness="loudness", paramTension="tension", paramBreathiness="breathiness",
              paramGender="gender", paramToneShift="toneShift"}
local AXES = {"pitch", "timbre", "pronunciation"}
local METHODS = set("linear", "cosine", "cubic")

local jobs, rows, state, seen = {}, {}, {}, {}
for gi, z in ipairs(plan.groups) do
    local where = string.format("%s / %s", tostring(z.track), tostring(z.group))
    keys(z, set("track", "group", "id", "offset", "notes", "voice", "vocalModes", "detach", "curves"), where)
    local ref, main = resolve(z, where)
    local g, offset = ref:getTarget(), ref:getTimeOffset()
    local id = g:getUUID()
    assert(not seen[id], where .. ": listed twice")
    seen[id] = true
    local inherited = SVMCP.getVocalModeInherited(ref)
    local before = {id=id, offset=offset, first=ref:getOnset(), last=ref:getEnd(), voice=ref:getVoice(),
        pitchOffset=ref:getPitchOffset(), inherited=inherited, trackVoice=main and main:getVoice(),
        notes={}, readings={}, curves={}}
    for i = 1, g:getNumNotes() do
        local n = g:getNote(i)
        before.notes[i] = {n:getOnset(), n:getDuration(), n:getPitch(), n:getLyrics(), n:getPhonemes(),
                           n:getAttributes(), n:getDetune()}
    end
    local job = {where=where, ref=ref, g=g, notes={}, curves={}}
    local row = {track=z.track, group=z.group, id=id, offset=offset}

    -- 音素
    local computed
    local touched = {}
    for _, e in ipairs(z.notes or {}) do
        local at = string.format("%s note %s", where, tostring(e.index))
        keys(e, set("index", "lyrics", "phonemes", "phones"), at)
        assert(math.type(e.index) == "integer" and e.index >= 1 and e.index <= #before.notes, at .. ": invalid 1-based index")
        assert(not touched[e.index], at .. ": listed twice")
        assert(e.phonemes ~= nil or (type(e.phones) == "table" and #e.phones > 0), at .. ": nothing to change")
        touched[e.index] = true
        local n = g:getNote(e.index)
        assert(e.lyrics == n:getLyrics(), at .. ": lyrics are " .. n:getLyrics())
        assert(n:getOnset() + offset >= before.first and n:getEnd() + offset <= before.last, at .. ": outside the reference")
        local slots = n:getAttributes().phonemes or {}
        computed = computed or SV:getComputedAttributesForGroup(ref)
        assert(#computed == #before.notes, where .. ": computed phonemes are not ready")
        local reading, symbols = {}, {}
        for i, phone in ipairs(computed[e.index].phonemes) do
            reading[i] = {symbol=phone.symbol, language=phone.language}
            if e.phonemes == nil then symbols[i] = phone.symbol end
        end
        before.readings[tostring(e.index)] = reading
        if e.phonemes ~= nil then
            assert(type(e.phonemes) == "string" and e.phonemes:find("%S") and not e.phonemes:find("%z"), at .. ": empty phonemes")
            assert(#slots == 0, at .. ": existing per-phone edits would need re-mapping")
            for s in e.phonemes:gmatch("%S+") do symbols[#symbols+1] = s end
        end
        assert(#slots <= #symbols, at .. ": saved phoneme slots no longer match this reading")
        local used = {}
        for _, q in ipairs(e.phones or {}) do
            keys(q, set("slot", "symbol", "leftOffset", "strength"), at)
            assert(math.type(q.slot) == "integer" and symbols[q.slot] and symbols[q.slot] == q.symbol,
                string.format("%s: slot %s is not %s, the reading is %s", at, tostring(q.slot), tostring(q.symbol), table.concat(symbols, " ")))
            assert(not used[q.slot], at .. ": slot listed twice")
            assert(q.leftOffset ~= nil or q.strength ~= nil, at .. ": slot without a value")
            used[q.slot] = true
            -- 空槽在 Lua 绑定里会被丢掉，后面的值会移到前面的音素上。
            for j = 1, q.slot do
                if not slots[j] or not next(slots[j]) then slots[j] = {strength=0} end
            end
            for _, k in ipairs({"leftOffset", "strength"}) do
                if q[k] ~= nil then
                    assert(finite(q[k]), at .. ": " .. k .. " must be a finite number")
                    slots[q.slot][k] = q[k]
                end
            end
        end
        job.notes[#job.notes+1] = {n=n, at=at, phonemes=e.phonemes, slots=e.phones and slots}
        row.notes = row.notes or {}
        row.notes[#row.notes+1] = {index=e.index, lyrics=e.lyrics, reading=table.concat(symbols, " "),
            phonemesBefore=before.notes[e.index][5], phonesBefore=before.notes[e.index][6].phonemes, phones=e.phones and slots}
    end

    -- 整组基准与声线模式
    if z.voice then
        assert(next(z.voice), where .. ": empty voice")
        for _, k in ipairs(sorted(z.voice)) do
            assert(BASE[k], where .. ": unknown voice setting " .. k)
            local limits, v = g:getParameter(BASE[k]):getDefinition().range, z.voice[k]
            assert(finite(v) and v >= limits[1] and v <= limits[2],
                string.format("%s: %s must be within %g..%g", where, k, limits[1], limits[2]))
        end
        job.voice = {}
        for k, v in pairs(z.voice) do job.voice[k] = v end
        row.voice = {before=before.voice, after=z.voice}
    end
    assert(z.detach == nil or (z.detach == true and z.vocalModes and inherited), where .. ": detach needs vocalModes on a group that still inherits")
    if z.vocalModes then
        assert(next(z.vocalModes), where .. ": empty vocalModes")
        assert(not inherited or z.detach, where .. ": still inherits the track's vocal modes, pass detach=true to give it its own")
        local source = inherited and assert(before.trackVoice, where .. ": missing track main reference") or before.voice
        local modes = {}
        for name, prior in pairs(source.vocalModeParams or {}) do modes[name] = prior end
        for _, name in ipairs(sorted(z.vocalModes)) do
            local edit, prior, level = z.vocalModes[name], modes[name] or {}, {}
            assert(supported[name], where .. ": mode " .. name .. " is not in plan.modes")
            keys(edit, set(table.unpack(AXES)), where .. " " .. name)
            for _, axis in ipairs(AXES) do
                level[axis] = edit[axis] or prior[axis] or 0
                assert(finite(level[axis]) and level[axis] >= 0 and level[axis] <= 150, where .. ": " .. name .. " axes must be within 0..150")
            end
            modes[name] = level
        end
        job.voice = job.voice or {}
        job.voice.vocalModeParams = modes  -- 宿主整张替换，所以带上其余模式
        job.detach = inherited
        row.vocalModes = {before=source.vocalModeParams, after=modes, detach=inherited}
    end

    -- 曲线
    local lanes = {}
    for ci, c in ipairs(z.curves or {}) do
        local at = string.format("%s %s", where, tostring(c.param))
        keys(c, set("param", "points", "window", "interpolation"), at)
        local mode = type(c.param) == "string" and c.param:match("^vocalMode_(.+)$")
        assert(LANES[c.param] or mode, at .. ": unknown curve")
        if mode then
            assert(supported[mode], at .. ": mode is not in plan.modes")
            assert(not inherited or z.detach, at .. ": the group still inherits the track's vocal modes")
        end
        local lane = lanes[c.param]
        if not lane then
            -- Looking up a missing vocal mode creates it. Keep previews off the live group.
            if mode and not job.modeCopy then job.modeCopy = assert(g:clone()) end
            local curve = (mode and job.modeCopy or g):getParameter(c.param)
            lane = {param=c.param, curve=curve, old=curve:getAllPoints(), method=curve:getInterpolationMethod()}
            lane.points = lane.old
            lanes[c.param] = lane
            job.curves[#job.curves+1] = lane
        else
            assert(c.window and lane.last, at .. ": listed twice, only separate windows can share a curve")
        end
        local limits = lane.curve:getDefinition().range
        local function blick(seconds, what)
            assert(finite(seconds), at .. ": " .. what .. " must be project seconds")
            local b = nearest(seconds)
            assert(b >= before.first and b <= before.last, string.format("%s: %s %g s is outside the group, %.3f..%.3f s",
                at, what, seconds, SVMCP.toSeconds(before.first), SVMCP.toSeconds(before.last)))
            return b - offset
        end
        assert(type(c.points) == "table", at .. ": points must be [[seconds, value], ...]")
        local points = {}
        for i, pt in ipairs(c.points) do
            assert(type(pt) == "table" and #pt == 2, at .. ": invalid point " .. i)
            local b = blick(pt[1], "point " .. i)
            assert(i == 1 or b > points[i-1][1], at .. ": points must ascend in time at point " .. i)
            assert(finite(pt[2]) and pt[2] >= limits[1] and pt[2] <= limits[2],
                string.format("%s: value outside %g..%g at point %d", at, limits[1], limits[2], i))
            points[i] = {b, pt[2]}
        end
        if c.window then
            assert(type(c.window) == "table" and #c.window == 2, at .. ": window must be [start, end]")
            local first, last = blick(c.window[1], "window start"), blick(c.window[2], "window end")
            assert(first < last, at .. ": empty window")
            assert(not lane.last or first >= lane.last, at .. ": windows must ascend without overlapping")
            assert(#lane.old == 0 or lane.method == "linear", at .. ": a window needs a linear curve, this one is " .. lane.method)
            assert(c.interpolation == nil, at .. ": a window keeps the curve linear")
            assert(#points == 0 or (points[1][1] > first and points[#points][1] < last), at .. ": points must lie strictly inside the window")
            local merged = {}
            for _, pt in ipairs(lane.points) do if pt[1] < first then merged[#merged+1] = pt end end
            merged[#merged+1] = {first, lane.curve:get(first)}
            for _, pt in ipairs(points) do merged[#merged+1] = pt end
            merged[#merged+1] = {last, lane.curve:get(last)}
            for _, pt in ipairs(lane.points) do if pt[1] > last then merged[#merged+1] = pt end end
            lane.points, lane.last, lane.target = merged, last, "linear"
        else
            lane.target = c.interpolation or "linear"
            assert(METHODS[lane.target], at .. ": interpolation must be linear, cosine or cubic")
            lane.points = points
        end
        row.curves = row.curves or {}
        row.curves[ci] = {param=c.param, window=c.window, points=#points, before=#lane.old, after=#lane.points, interpolation=lane.target}
    end
    -- 相同的工程秒在变速后可能落到不同的组内位置。绑定最终实际写入的点（含窗口两端）。
    for _, lane in ipairs(job.curves) do
        before.curves[lane.param] = {lane.method, lane.old, lane.target, lane.points}
    end
    assert(#job.notes > 0 or job.voice or #job.curves > 0, where .. ": nothing to change")
    jobs[gi], rows[gi], state[gi] = job, row, before
end

-- 预览只列要改的内容，其余原值折成一个校验值，写入前原值或计划变了就拒绝。
local function digest(text)
    local h = 0xcbf29ce484222325
    for i = 1, #text do h = (h ~ text:byte(i)) * 0x100000001b3 end
    return string.format("%016x", h)
end
local preview = {path=p:getFileName(), undo=SVMCP.undoState, groups=rows,
    state=digest(SVMCP.encodeJson({state, plan.groups, plan.modes or {}}))}
if not a.apply then return preview end
assert(preview.undo, "Cannot verify undo state; refresh the host DLL and preview")
assert(preview.path ~= "" and SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(preview),
    "Missing or stale preview. Read the plan's targets again.")
assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")

p:newUndoRecord()
local count = {groups=#jobs, notes=0, voices=0, curves=0, points=0}
for _, job in ipairs(jobs) do
    for _, e in ipairs(job.notes) do
        if e.phonemes then e.n:setPhonemes(e.phonemes) end
        if e.slots then e.n:setAttributes({phonemes=e.slots}) end
        count.notes = count.notes + 1
    end
    if job.voice then
        job.ref:setVoice(job.voice)
        if job.detach then SVMCP.setVocalModeInherited(job.ref, false) end
        count.voices = count.voices + 1
    end
    for _, lane in ipairs(job.curves) do
        if lane.param:match("^vocalMode_") then lane.curve = job.g:getParameter(lane.param) end
        local want = {}
        for _, pt in ipairs(lane.points) do want[pt[1]] = pt[2] end
        for _, pt in ipairs(lane.old) do if want[pt[1]] == nil then lane.curve:remove(pt[1]) end end
        if lane.method ~= lane.target then lane.curve:setInterpolationMethod(lane.target) end
        for _, pt in ipairs(lane.points) do lane.curve:add(pt[1], pt[2]) end
        count.curves, count.points = count.curves + 1, count.points + #lane.points
    end
end

local bad = {}
local function check(ok, what) if not ok then bad[#bad+1] = what end end
for _, job in ipairs(jobs) do
    for _, e in ipairs(job.notes) do
        check(not e.phonemes or e.n:getPhonemes() == e.phonemes, e.at .. " phonemes")
        local saved = e.n:getAttributes().phonemes or {}
        for j, slot in ipairs(e.slots or {}) do
            for k, v in pairs(slot) do
                local got = saved[j] and saved[j][k]
                check(got == v or near(got, v, 1e-5), string.format("%s slot %d %s", e.at, j, k))
            end
        end
        check(not e.slots or #saved == #e.slots, e.at .. " slot count")
    end
    local voice = job.voice and job.ref:getVoice()
    for k, v in pairs(job.voice or {}) do
        if k == "vocalModeParams" then
            for name, level in pairs(v) do
                for _, axis in ipairs(AXES) do
                    local got = (voice.vocalModeParams or {})[name]
                    check(got and near(got[axis] or 0, level[axis] or 0, 1e-4), string.format("%s %s %s", job.where, name, axis))
                end
            end
        else
            check(near(voice[k], v, 1e-4), job.where .. " " .. k)
        end
    end
    for _, lane in ipairs(job.curves) do
        local saved = lane.curve:getAllPoints()
        local ok = #saved == #lane.points and (#saved == 0 or lane.curve:getInterpolationMethod() == lane.target)
        for i, pt in ipairs(lane.points) do
            ok = ok and saved[i][1] == pt[1] and near(saved[i][2], pt[2], 0.001)
        end
        check(ok, job.where .. " " .. lane.param)
    end
end
assert(#bad == 0, "Readback failed, undo once and inspect: " .. table.concat(bad, "; "))
return count
