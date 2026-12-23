-- One local automation window, one group voice setting, or one vocalMode lane per preview.
local a = assert(SVMCP.args, "Missing expression request")
local p = SV:getProject()
local ref = SVMCP.group(a.track, a.group)
assert(not ref:isMain() and not ref:isInstrumental(), "Expected a vocal phrase")
local g, offset = ref:getTarget(), ref:getTimeOffset()
local row = {path=p:getFileName(), track=a.track, group=a.group, id=g:getUUID(), offset=offset,
    first=ref:getOnset(), last=ref:getEnd(), count=g:getNumNotes(), field=a.field,
    inherited=SVMCP.getVocalModeInherited(ref), voice=ref:getVoice()}
local function finite(n) return type(n) == "number" and math.abs(n) < math.huge end
local function count_uses()
    local uses = 0
    for i = 1, p:getNumTracks() do
        for _, r in ipairs(SVMCP.refs(p:getTrack(i))) do
            if not r:isInstrumental() and r:getTarget():getUUID() == row.id then uses = uses + 1 end
        end
    end
    return uses
end
local function apply()
    if not a.apply then return false end
    assert(a.apply == true and row.path ~= "" and SVMCP.encodeJson(a.expected) == SVMCP.encodeJson(row),
        "The project or expression preview changed")
    if row.binding then
        assert(count_uses() == 1, "Shared vocal mode lane. Isolate the target occurrence first.")
    end
    assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
    p:newUndoRecord()
    return true
end
local function check_mode(mode)
    -- Lua accepts arbitrary mode names. Compare with the installed entry supplied from sv_list_singers.
    local singer = a.singer
    assert(type(singer) == "table" and type(singer.name) == "string" and type(singer.vocalModes) == "table",
        "Supply the effective singer entry from sv_list_singers")
    local supported = false
    for _, name in ipairs(singer.vocalModes) do
        if name == mode then supported = true end
    end
    assert(supported, "Mode absent from the supplied singer catalog")
    assert(count_uses() == 1, "Shared vocal mode lane. Isolate the target occurrence first.")
    assert(SVMCP.getSingerBinding, "Rebuild the SV1 bridge to verify the live singer before editing vocal modes")
    local live = SVMCP.getSingerBinding(ref)
    assert(live.name ~= "" and type(live.version) == "string" and live.version ~= ""
        and live.name == singer.name and live.version == singer.version
        and live.language == singer.language and live.backendType == singer.backendType,
        "Effective singer changed. Refresh sv_list_singers and preview again.")
    row.binding = live
    row.singer, row.version = live.name, live.version
end
if a.field == "vocalMode" then
    assert(not a.first and not a.last and not a.points, "Use vocalMode_<name> for a local window")
    check_mode(a.mode)
    local lane = "vocalMode_" .. a.mode
    local curve = assert(g:getParameter(lane), "Missing vocalMode lane: " .. lane)
    local limits = curve:getDefinition().range
    assert(finite(a.value) and a.value >= limits[1] and a.value <= limits[2], "Mode strength outside parameter range")
    local before = curve:getAllPoints()
    row.mode, row.lane = a.mode, lane
    row.range, row.before, row.value = limits, before, a.value
    local same = false
    if #before == 0 then
        same = a.value == 0
    else
        same = true
        for _, pt in ipairs(before) do
            if math.abs(pt[2] - a.value) >= 1e-6 then same = false; break end
        end
    end
    assert(row.inherited or not same, "Mode is unchanged")
    if not apply() then return row end
    curve:removeAll()
    if a.value ~= 0 then
        curve:add(0, a.value)
        curve:add(row.last - row.first, a.value)
    end
    SVMCP.setVocalModeInherited(ref, false)
    local saved = curve:get(0)
    assert(not SVMCP.getVocalModeInherited(ref), "Mode is still inherited")
    assert(math.abs(saved - a.value) < 1e-4, "Mode strength readback failed")
    return {field=a.field, mode=a.mode, lane=lane, value=saved, inherited=false}
end
local voice = {paramLoudness="loudness", paramBreathiness="breathiness",
               paramGender="gender", paramTension="tension", paramToneShift="toneShift"}
if voice[a.field] then
    local limits = g:getParameter(voice[a.field]):getDefinition().range
    assert(finite(a.value) and a.value >= limits[1] and a.value <= limits[2], "Voice value outside parameter range")
    row.value = a.value
    assert(row.voice[a.field] ~= row.value, "Voice value is unchanged")
    if not apply() then return row end
    ref:setVoice({[a.field]=row.value})
    local saved = ref:getVoice()[a.field]
    assert(math.abs(saved - row.value) < 0.00001, "Voice setting readback failed")
    return {field=a.field, value=saved}
end

local lanes = {loudness=true, breathiness=true, tension=true, voicing=true,
               gender=true, pitchDelta=true, vibratoEnv=true, toneShift=true}
local mode = type(a.field) == "string" and a.field:match("^vocalMode_(.+)$")
if mode then
    check_mode(mode)
    assert(not row.inherited, "A local window cannot change vocal mode inheritance for the whole group")
    assert(a.value == nil, "Use interior points for a local vocal mode")
else
    assert(lanes[a.field], "Unknown automation lane")
end
local curve = g:getParameter(a.field)
local first, last = a.first, a.last
assert(math.type(first) == "integer" and math.type(last) == "integer" and first < last
    and first + offset >= row.first and last + offset <= row.last, "Expected a group-local blick window inside the reference")
row.mode, row.before = curve:getInterpolationMethod(), curve:getAllPoints()
row.firstLocal, row.lastLocal = first, last
if a.threshold ~= nil then
    assert(not a.apply and finite(a.threshold) and not a.points, "Threshold measurement is read-only")
    assert(#row.before > 0 and row.before[1][1] <= first and row.before[#row.before][1] >= last,
        "Threshold measurement requires explicit point coverage across the window")
    local cuts = {[first]=true, [last]=true}
    local function cut(b) if b > first and b < last then cuts[b] = true end end
    for _, point in ipairs(row.before) do cut(point[1]) end
    for _, mark in ipairs(p:getTimeAxis():getAllTempoMarks()) do cut(mark.position - offset) end
    if row.mode ~= "linear" then
        local fine = SVMCP.fromSeconds(0.002)
        if fine < 1 then fine = 1 end
        local step = math.max(1, math.min(fine, (last - first) // 256))
        for b = first + step, last - 1, step do cut(b) end
    end
    local values = {}
    for b in pairs(cuts) do values[#values + 1] = b end
    table.sort(values)
    local duration = 0
    for i = 2, #values do
        local left, right = values[i - 1], values[i]
        local x, y = curve:get(left) - a.threshold, curve:get(right) - a.threshold
        local dt = SVMCP.toSeconds(right + offset) - SVMCP.toSeconds(left + offset)
        if x > 0 and y > 0 then duration = duration + dt
        elseif x > 0 or y > 0 then duration = duration + dt * math.max(x, y) / math.abs(x - y) end
    end
    return {secondsAbove=duration, threshold=a.threshold, field=a.field, mode=row.mode, intervals=#values - 1}
end

if not mode then assert(count_uses() == 1, "Shared automation. Isolate the target occurrence first.") end
assert(type(a.points) == "table" and #a.points > 0, "Expected at least one interior point")
local limits = curve:getDefinition().range
local previous = first
local points = {{first, curve:get(first)}}
local changed = false
for _, pt in ipairs(a.points) do
    assert(#pt == 2 and math.type(pt[1]) == "integer" and pt[1] > previous and pt[1] < last,
        "Interior points must be strictly ordered in the window")
    assert(finite(pt[2]) and pt[2] >= limits[1] and pt[2] <= limits[2], "Point outside parameter range")
    if math.abs(curve:get(pt[1]) - pt[2]) > 1e-4 then changed = true end
    points[#points + 1] = pt
    previous = pt[1]
end
points[#points + 1] = {last, curve:get(last)}
if mode then assert(changed, "Mode is unchanged in this window") end
row.insert = points
if not apply() then return row end
for _, pt in ipairs(points) do curve:add(pt[1], pt[2]) end
local expected = {}
for _, pt in ipairs(row.before) do expected[pt[1]] = pt[2] end
for _, pt in ipairs(points) do expected[pt[1]] = pt[2] end
local after = curve:getAllPoints()
for _, pt in ipairs(after) do
    local value = expected[pt[1]]
    assert(value and math.abs(pt[2] - value) < 0.0001, "Unexpected curve change")
    expected[pt[1]] = nil
end
assert(not next(expected), "Missing curve points")
if mode then
    assert(not SVMCP.getVocalModeInherited(ref), "Vocal mode inheritance changed")
    for _, pt in ipairs(points) do
        assert(math.abs(curve:get(pt[1]) - pt[2]) < 1e-4, "Local vocal mode readback failed")
    end
end
return {field=a.field, count=#after, mode=row.mode}
