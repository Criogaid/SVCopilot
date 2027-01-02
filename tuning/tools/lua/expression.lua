-- sv_eval(file, args), SV2 2.3.1.0. Read-only unless apply=true and expected is the entire preview.
local a = assert(SVMCP.args, "Missing expression request")
local p = SV:getProject()
local track = SVMCP.track(a.track)
local ref = SVMCP.group(track, a.group)
assert(not ref:isMain() and not ref:isInstrumental(), "Expected a non-main vocal reference")
local g, offset = ref:getTarget(), ref:getTimeOffset()
local row = {path=p:getFileName(), undo=SVMCP.undoState, track=a.track, group=a.group, id=g:getUUID(), offset=offset,
    pitchOffset=ref:getPitchOffset(), first=ref:getOnset(), last=ref:getEnd(), count=g:getNumNotes(),
    field=a.field, inherited=SVMCP.getVocalModeInherited(ref), voice=ref:getVoice()}
local function finite(n) return type(n) == "number" and math.abs(n) < math.huge end
local function same(x, y) return SVMCP.encodeJson(x) == SVMCP.encodeJson(y) end
local function single_target()
    local uses = 0
    for i = 1, p:getNumTracks() do
        for _, r in ipairs(SVMCP.refs(p:getTrack(i))) do
            if not r:isInstrumental() and r:getTarget():getUUID() == row.id then uses = uses + 1 end
        end
    end
    assert(uses == 1, "Shared target. Isolate this occurrence first.")
end
local function apply()
    if not a.apply then return false end
    assert(row.undo, "Cannot verify undo state; refresh the host DLL and preview")
    assert(a.apply == true and row.path ~= "" and same(a.expected, row),
        "Save a working copy and refresh the complete preview")
    assert(SV:getPlayback():getStatus() == "stopped", "Stop playback before writing")
    p:newUndoRecord()
    return true
end

-- The bridge exposes track databases, not a live group database getter. Check a fresh
-- sv_host_info.project and sv_list_singers.installed entry against the saved reference.
local function check_mode(mode)
    assert(type(mode) == "string" and mode ~= "", "Missing mode name")
    local info, singer = a.project, a.singer
    assert(row.path ~= "" and type(info) == "table" and info.fileName == row.path and info.modified == false,
        "Mode edits require a saved, unmodified working copy and fresh sv_host_info.project")
    assert(type(singer) == "table" and type(singer.vocalModes) == "table" and singer.vocalModes ~= SVMCP.null,
        "Supply the effective installed entry from sv_list_singers")
    local supported = {}
    for _, name in ipairs(singer.vocalModes) do supported[name] = true end
    assert(supported[mode], "Mode absent from the supplied singer catalog")
    single_target()
    local snapshot = SVMCP.readJson(row.path)
    local saved, occurrence
    for _, t in ipairs(snapshot.tracks) do
        if t.name == row.track then
            assert(not saved, "Ambiguous saved track")
            saved = t
        end
    end
    assert(saved and saved.mainRef, "Saved track not found")
    for _, r in ipairs(saved.groups) do
        if r.groupID == row.id and r.blickOffset == offset and r.pitchOffset == row.pitchOffset then
            assert(not occurrence, "Ambiguous saved reference")
            occurrence = r
        end
    end
    assert(occurrence and occurrence.voice.vocalModeInherited == row.inherited, "Stale reference or inheritance")
    local db = occurrence.database
    if db.name == "" then db = saved.mainRef.database end
    assert(type(db.name) == "string" and db.name ~= "" and type(db.version) == "string"
        and db.name == singer.name and db.version == singer.version and db.language == singer.language
        and db.backendType == singer.backendType, "Unresolved or mismatched singer. Recheck group and track.")
    row.binding, row.modeName = db, mode
    local function no_preset(r)
        return (r.voicePresetName or "") == "" and (r.voice.vocalModePreset or "") == ""
    end
    assert(no_preset(occurrence) and (not row.inherited or no_preset(saved.mainRef)),
        "Resolve the voice or mode preset before using this script")
    return supported
end

local function group_only()
    assert(a.first == nil and a.last == nil and a.points == nil and a.threshold == nil and a.newLinear == nil,
        "Do not combine a whole-reference setting with a local window")
end
if a.field == "vocalModeParams" then
    group_only()
    local supported = check_mode(a.mode)
    assert((row.inherited and a.detach == true) or (not row.inherited and not a.detach),
        "Use detach=true only for an explicit change from track modes to group modes")
    local base = row.voice.vocalModeParams or {}
    if row.inherited then
        local main
        for _, r in ipairs(SVMCP.refs(track)) do if r:isMain() then main = r end end
        row.trackVoice = assert(main, "Missing track main reference"):getVoice()
        base = row.trackVoice.vocalModeParams or {}
    end
    local axes = {pitch=true, timbre=true, pronunciation=true}
    local modes = {}
    for name, prior in pairs(base) do
        assert(supported[name], "Resolve modes that belong to another singer first")
        modes[name] = prior
    end
    local edit = a.value
    if finite(edit) then edit = {pitch=edit, timbre=edit, pronunciation=edit} end
    assert(type(edit) == "table" and next(edit), "Expected one or more mode axes")
    for k, v in pairs(edit) do
        assert(axes[k] and finite(v) and v >= 0 and v <= 150, "Expected pitch/timbre/pronunciation in 0..150")
    end
    local prior, level = base[a.mode] or {}, {}
    local changed = false
    for key in pairs(axes) do
        local old = prior[key] or 0
        level[key] = edit[key] or old
        if math.abs(level[key] - old) > 1e-5 then changed = true end
    end
    assert(changed, "No change to the effective mode")
    -- SV2 replaces the entire map. A zeroed triple disables one mode; {} is not a reset.
    modes[a.mode] = level
    row.afterModes = modes
    if not apply() then return row end
    ref:setVoice({vocalModeParams=modes})
    local saved = ref:getVoice().vocalModeParams
    for name, value in pairs(modes) do
        for axis in pairs(axes) do
            assert(saved[name] and math.abs((saved[name][axis] or 0) - (value[axis] or 0)) < 1e-4,
                "Mode readback failed; undo and inspect")
        end
    end
    for name in pairs(saved) do assert(modes[name], "Unexpected extra mode") end
    if row.inherited then SVMCP.setVocalModeInherited(ref, false) end
    -- Inheritance is committed natively after this script returns. Query it again in a new call.
    return {field=a.field, mode=a.mode, value=saved[a.mode], detachRequested=row.inherited}
end

assert(a.detach == nil, "Only a whole-reference mode edit may change inheritance")
local voice = {paramLoudness="loudness", paramBreathiness="breathiness",
               paramGender="gender", paramTension="tension", paramToneShift="toneShift"}
if voice[a.field] then
    group_only()
    local limits = g:getParameter(voice[a.field]):getDefinition().range
    assert(finite(a.value) and a.value >= limits[1] and a.value <= limits[2], "Voice value outside parameter range")
    row.range, row.value = limits, a.value
    assert(row.voice[a.field] == nil or math.abs(row.voice[a.field] - row.value) > 1e-4, "Voice value is unchanged")
    if not apply() then return row end
    ref:setVoice({[a.field]=row.value})
    local saved = ref:getVoice()[a.field]
    -- paramToneShift is stored as a float; 610.2 can read back as 610.2000122.
    assert(finite(saved) and math.abs(saved - row.value) < 1e-4, "Voice setting readback failed")
    return {field=a.field, value=saved}
end

local lanes = {loudness=true, breathiness=true, tension=true, voicing=true,
               gender=true, pitchDelta=true, vibratoEnv=true, toneShift=true}
local mode = type(a.field) == "string" and a.field:match("^vocalMode_(.+)$")
if mode then
    check_mode(mode)
    assert(not row.inherited, "A local window cannot change vocal mode inheritance for the whole group")
else
    assert(lanes[a.field], "Unknown automation lane")
end
assert(a.value == nil, "Use points, not value, for a local window")
-- The first mode lookup can create a lane. Even apply must validate on a copy.
local source = mode and assert(g:clone()) or g
local curve = assert(source:getParameter(a.field), "Missing automation")
row.range = curve:getDefinition().range
local first, last = a.first, a.last
assert(math.type(first) == "integer" and math.type(last) == "integer" and first < last
    and first + offset >= row.first and last + offset <= row.last, "Expected a group-local blick window inside the reference")
row.mode, row.before = curve:getInterpolationMethod(), curve:getAllPoints()
row.firstLocal, row.lastLocal = first, last
if a.threshold ~= nil then
    assert(not a.apply and finite(a.threshold) and a.points == nil and a.newLinear == nil,
        "Threshold measurement is read-only")
    assert(#row.before > 0 and row.before[1][1] <= first and row.before[#row.before][1] >= last,
        "Threshold measurement requires explicit point coverage across the window")
    local cuts = {[first]=true, [last]=true}
    local function cut(b) if b > first and b < last then cuts[b] = true end end
    for _, point in ipairs(row.before) do cut(point[1]) end
    local axis = p:getTimeAxis()
    for _, mark in ipairs(axis:getAllTempoMarks()) do cut(mark.position - offset) end
    -- Linear segments are affine between knots. For cubic/cosine lanes sample in
    -- project seconds, not fixed blicks: the tempo can change inside this window.
    local estimated = row.mode ~= "linear"
    if estimated then
        local t0 = axis:getSecondsFromBlick(first + offset)
        local span = axis:getSecondsFromBlick(last + offset) - t0
        local intervals = math.max(256, math.ceil(span / 0.002))
        assert(intervals <= 12000, "Split a nonlinear measurement into windows of at most 24 seconds")
        for i = 1, intervals - 1 do
            cut(axis:getBlickFromSeconds(t0 + span * i / intervals) - offset)
        end
    end
    local values = {}
    for b in pairs(cuts) do values[#values + 1] = b end
    table.sort(values)
    local duration, maxStep = 0, 0
    local t, x = axis:getSecondsFromBlick(first + offset), curve:get(first) - a.threshold
    for i = 2, #values do
        local right = values[i]
        local nextTime = axis:getSecondsFromBlick(right + offset)
        local y, dt = curve:get(right) - a.threshold, nextTime - t
        maxStep = math.max(maxStep, dt)
        if x > 0 and y > 0 then duration = duration + dt
        elseif x > 0 or y > 0 then duration = duration + dt * math.max(x, y) / math.abs(x - y) end
        t, x = nextTime, y
    end
    return {secondsAbove=duration, threshold=a.threshold, field=a.field, mode=row.mode,
        estimated=estimated, intervals=#values - 1, maxStepSeconds=maxStep}
end

if not mode then single_target() end
assert((#row.before > 0 and row.mode == "linear") or (#row.before == 0 and a.newLinear == true),
    "Use a linear lane, or explicitly set newLinear=true on an empty lane")
assert(type(a.points) == "table" and #a.points > 0, "Expected at least one interior point")
local limits = row.range
local previous = first
local points = {{first, curve:get(first)}}
local changed = false
for _, pt in ipairs(a.points) do
    assert(type(pt) == "table" and #pt == 2 and math.type(pt[1]) == "integer" and pt[1] > previous and pt[1] < last,
        "Interior points must be strictly ordered in the window")
    assert(finite(pt[2]) and pt[2] >= limits[1] and pt[2] <= limits[2], "Point outside parameter range")
    if math.abs(curve:get(pt[1]) - pt[2]) > 1e-4 then changed = true end
    points[#points + 1] = pt
    previous = pt[1]
end
points[#points + 1] = {last, curve:get(last)}
assert(changed, "No value changes in this window")
row.insert = points
if not apply() then return row end
if mode then curve = g:getParameter(a.field) end
if row.mode ~= "linear" then curve:setInterpolationMethod("Linear") end
for _, pt in ipairs(points) do curve:add(pt[1], pt[2]) end
assert(curve:getInterpolationMethod() == "linear", "Unexpected interpolation")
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
return {field=a.field, count=#after, mode="linear"}
