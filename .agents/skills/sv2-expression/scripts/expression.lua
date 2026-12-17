-- One local automation window or one group voice setting per preview.
local a = assert(SVMCP.args, "Missing expression request")
local p = SV:getProject()
local ref = SVMCP.group(a.track, a.group)
assert(not ref:isMain() and not ref:isInstrumental(), "Expected a vocal phrase")
local g, offset = ref:getTarget(), ref:getTimeOffset()
local row = {path=p:getFileName(), track=a.track, group=a.group, id=g:getUUID(), offset=offset,
    first=ref:getOnset(), last=ref:getEnd(), count=g:getNumNotes(), field=a.field,
    inherited=SVMCP.getVocalModeInherited(ref), voice=ref:getVoice()}
local function finite(n) return type(n) == "number" and math.abs(n) < math.huge end
local function apply()
    if not a.apply then return false end
    assert(a.apply == true and row.path ~= "" and SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(row),
        "The project or expression preview changed")
    assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
    p:newUndoRecord()
    return true
end
if a.field == "vocalModeParams" then
    -- Lua accepts arbitrary mode names. Compare with the installed entry supplied from sv_list_singers.
    local singer = a.singer
    assert(type(singer) == "table" and type(singer.name) == "string" and type(singer.vocalModes) == "table",
        "Supply the effective singer entry from sv_list_singers")
    local supported = false
    for _, name in ipairs(singer.vocalModes) do
        if name == a.mode then supported = true end
    end
    assert(supported, "Mode absent from the supplied singer catalog")
    assert(finite(a.value) and a.value >= 0 and a.value <= 150, "Expected a mode strength in 0..150")
    row.singer, row.mode, row.value = singer.name, a.mode, a.value
    row.version = singer.version
    local old = row.voice.vocalModeParams or {}
    local level = {pitch=a.value, timbre=a.value, pronunciation=a.value}
    assert((old[a.mode] or a.value > 0) and
        (row.inherited or SVMCP.encodeJson(old[a.mode] or {}) ~= SVMCP.encodeJson(level)), "Mode is unchanged")
    if not apply() then return row end
    -- A nonempty mode table replaces every mode, even when other voice parameters are merged.
    local modes = {}
    for name, prior in pairs(old) do modes[name] = prior end
    modes[a.mode] = level
    ref:setVoice({vocalModeParams=modes})
    SVMCP.setVocalModeInherited(ref, false)
    local saved = ref:getVoice().vocalModeParams
    assert(not SVMCP.getVocalModeInherited(ref), "Mode is still inherited")
    for name, prior in pairs(old) do
        assert(name == a.mode or SVMCP.encodeJson(saved[name]) == SVMCP.encodeJson(prior), "Another mode changed")
    end
    for key, value in pairs(level) do
        assert(math.abs(saved[a.mode][key]-value) < 0.0001, "Mode strength readback failed")
    end
    return {field=a.field, mode=a.mode, value=saved[a.mode], inherited=false}
end
local voice = {paramLoudness="loudness", paramBreathiness="breathiness",
               paramGender="gender", paramTension="tension"}
if voice[a.field] then
    local limits = g:getParameter(voice[a.field]):getDefinition().range
    assert(finite(a.value) and a.value >= limits[1] and a.value <= limits[2], "Voice value outside parameter range")
    row.value = a.value
    assert(row.voice[a.field] ~= row.value, "Voice value is unchanged")
    if not apply() then return row end
    ref:setVoice({[a.field]=row.value})
    local saved = ref:getVoice()[a.field]
    assert(math.abs(saved-row.value) < 0.00001, "Voice setting readback failed")
    return {field=a.field, value=saved}
end

local lanes = {loudness=true, breathiness=true, tension=true, voicing=true, gender=true, pitchDelta=true}
assert(lanes[a.field], "Unknown automation lane")
local curve = g:getParameter(a.field)
local first, last = a.first, a.last
assert(math.type(first) == "integer" and math.type(last) == "integer" and first < last
    and first + offset >= row.first and last + offset <= row.last, "Expected a group-local blick window inside the reference")
row.mode, row.before = curve:getInterpolationMethod(), curve:getAllPoints()
row.firstLocal, row.lastLocal = first, last
if a.threshold ~= nil then
    assert(not a.apply and finite(a.threshold) and not a.points, "Threshold measurement is read-only")
    assert(row.mode == "linear" and #row.before > 0 and row.before[1][1] <= first and row.before[#row.before][1] >= last,
        "Exact measurement requires explicit linear coverage. Sample other lanes with Automation:get.")
    -- Both parameter and clock are affine between consecutive curve and tempo knots.
    local cuts = {[first]=true, [last]=true}
    local function cut(b) if b > first and b < last then cuts[b]=true end end
    for _, point in ipairs(row.before) do cut(point[1]) end
    for _, mark in ipairs(p:getTimeAxis():getAllTempoMarks()) do cut(mark.position-offset) end
    local values = {}
    for b in pairs(cuts) do values[#values+1] = b end
    table.sort(values)
    local duration = 0
    for i=2,#values do
        local left, right = values[i-1], values[i]
        local x, y = curve:get(left)-a.threshold, curve:get(right)-a.threshold
        local dt = SVMCP.toSeconds(right+offset) - SVMCP.toSeconds(left+offset)
        if x > 0 and y > 0 then duration = duration + dt
        elseif x > 0 or y > 0 then duration = duration + dt * math.max(x,y)/math.abs(x-y) end
    end
    return {secondsAbove=duration, threshold=a.threshold, field=a.field, intervals=#values-1}
end

local uses = 0
for i = 1, p:getNumTracks() do
    for _, r in ipairs(SVMCP.refs(p:getTrack(i))) do
        if not r:isInstrumental() and r:getTarget():getUUID() == row.id then uses = uses + 1 end
    end
end
assert(uses == 1, "Shared automation. Isolate the target occurrence first.")
assert((#row.before > 0 and row.mode == "linear") or (#row.before == 0 and a.newLinear == true),
    "Window edits require a linear lane, or an empty lane and newLinear=true")
assert(#a.points > 0, "Expected at least one interior point")
local limits = curve:getDefinition().range
local previous = first
local points = {{first, curve:get(first)}}
for _, pt in ipairs(a.points) do
    assert(#pt == 2 and math.type(pt[1]) == "integer" and pt[1] > previous and pt[1] < last,
        "Interior points must be strictly ordered in the window")
    assert(finite(pt[2]) and pt[2] >= limits[1] and pt[2] <= limits[2], "Point outside parameter range")
    points[#points+1] = pt
    previous = pt[1]
end
points[#points+1] = {last, curve:get(last)}
row.insert = points
if not apply() then return row end
if row.mode ~= "linear" then curve:setInterpolationMethod("Linear") end
for _, pt in ipairs(points) do curve:add(pt[1], pt[2]) end
assert(curve:getInterpolationMethod() == "linear", "Interpolation changed")
local expected = {}
for _, pt in ipairs(row.before) do expected[pt[1]] = pt[2] end
for _, pt in ipairs(points) do expected[pt[1]] = pt[2] end
local after = curve:getAllPoints()
for _, pt in ipairs(after) do
    local value = expected[pt[1]]
    assert(value and math.abs(pt[2]-value) < 0.0001, "Unexpected curve change")
    expected[pt[1]] = nil
end
assert(not next(expected), "Missing curve points")
return {field=a.field, count=#after, mode="linear"}
