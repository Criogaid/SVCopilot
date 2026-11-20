local function json(value)
  local kind = type(value)
  if kind == "string" then
    return '"' .. value:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
  end
  if kind == "number" and math.type(value) == "float" then return string.format("%.17g", value) end
  if kind ~= "table" then return kind == "nil" and "null" or tostring(value) end
  local parts, count = {}, 0
  for _ in pairs(value) do count = count + 1 end
  if count == #value then
    for index = 1, count do parts[index] = json(value[index]) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do parts[#parts + 1] = json(key) .. ":" .. json(item) end
  return "{" .. table.concat(parts, ",") .. "}"
end

local function copy(value)
  if type(value) ~= "table" then return value end
  local result = {}
  for key, item in pairs(value) do result[key] = copy(item) end
  return result
end

local function object(values)
  local result = {}
  for key, value in pairs(values) do result[key] = function() return value end end
  return result
end

local boundaries, clones, trace, appliedVoice = 0, 0, {}, false
local function record(kind, detached)
  if not detached then trace[#trace + 1] = kind end
end
local function note(row)
  local result = { row = row }
  result.getParent = function() return result.parent end
  result.getIndexInParent = function()
    if result.parent then
      for index, item in ipairs(result.parent.notes) do if item == result then return index end end
    end
    return 0
  end
  result.clone = function() return note(copy(row)) end
  local function set(field, value)
    if result.parent then record("notes", result.parent.detached) end
    row[field] = value
    if field == "onset" and result.parent then result.parent.sort() end
  end
  for suffix, field in pairs({ Onset = "onset", Duration = "duration", Pitch = "pitch", Lyrics = "lyrics",
    Phonemes = "phonemes", LanguageOverride = "language", Detune = "detune", Attributes = "attributes" }) do
    result["get" .. suffix] = function() return copy(row[field]) end
    result["set" .. suffix] = function(_, value)
      if field == "attributes" then
        local merged = copy(row.attributes)
        for key, item in pairs(value) do merged[key] = item end
        set(field, merged)
      else set(field, value) end
    end
  end
  result.setTimeRange = function(_, onset, duration) set("duration", duration); set("onset", onset) end
  return result
end

local function group(uuid, rows, points, detached)
  local result = { notes = {}, detached = detached }
  for index, row in ipairs(rows) do
    result.notes[index] = note(row)
    result.notes[index].parent = result
  end
  result.sort = function()
    local order = {}
    for index, item in ipairs(result.notes) do order[item] = index end
    table.sort(result.notes, function(a, b)
      return a.row.onset < b.row.onset or (a.row.onset == b.row.onset and order[a] < order[b])
    end)
  end
  result.getUUID = function() return uuid end
  result.getName = function() return "fixture" end
  result.getNumNotes = function() return #result.notes end
  result.getNote = function(_, index) return assert(result.notes[index]) end
  result.addNote = function(_, item)
    assert(not item.parent)
    item.parent = result
    result.notes[#result.notes + 1] = item
    result.sort()
    record("notes", detached)
    return item:getIndexInParent()
  end
  result.removeNote = function(_, index)
    local removed = assert(table.remove(result.notes, index))
    removed.parent = nil
    record("notes", detached)
  end
  result.getOnset = function() return #result.notes > 0 and result.notes[1].row.onset or 0 end
  result.getEnd = function()
    if #result.notes == 0 then return 0 end
    local last = result.notes[#result.notes].row
    return last.onset + last.duration
  end
  result.readRows = function()
    local observed = {}
    for index, item in ipairs(result.notes) do observed[index] = item.row end
    return observed
  end
  result.readCurve = function() return points end
  result.clone = function()
    clones = clones + 1
    return group("detached-" .. clones, copy(result.readRows()), copy(points), true)
  end
  local curve = object({ getType = "pitchDelta", getInterpolationMethod = "Linear" })
  curve.getDefinition = function() return { range = {-1200, 1200}, typeName = "pitchDelta", defaultValue = 0 } end
  curve.getAllPoints = function() return copy(points) end
  curve.getPoints = function(_, from, to)
    local inside = {}
    for _, point in ipairs(points) do if point[1] >= from and point[1] < to then inside[#inside + 1] = copy(point) end end
    return inside
  end
  curve.get = function(_, blick)
    local previous
    for _, point in ipairs(points) do
      if point[1] == blick then return point[2] end
      if point[1] > blick then
        if not previous then return point[2] end
        return previous[2] + (point[2] - previous[2]) * (blick - previous[1]) / (point[1] - previous[1])
      end
      previous = point
    end
    return previous and previous[2] or 0
  end
  curve.remove = function(_, from, to)
    record("curves", detached)
    local outside = {}
    for _, point in ipairs(points) do if point[1] < from or point[1] >= to then outside[#outside + 1] = point end end
    points = outside
  end
  curve.add = function(_, blick, value)
    record("curves", detached)
    points[#points + 1] = { blick, value }
    table.sort(points, function(a, b) return a[1] < b[1] end)
  end
  curve.simplify = function(_, from, to)
    for index, point in ipairs(points) do
      if point[1] > from and point[1] < to then table.remove(points, index); return end
    end
  end
  result.getParameter = function(_, name) if name == "pitchDelta" then return curve end end
  return result
end

local target = group(state.uuid, state.notes, state.points, false)
local function reference(index, offset)
  local ref = object({ getTarget = target, isInstrumental = false, isMain = index == 1,
    getTimeOffset = offset, getPitchOffset = 0, getIndexInParent = index })
  ref.getOnset = function() return offset + target:getOnset() end
  ref.getEnd = function() return offset + target:getEnd() end
  local key = index == 1 and "voice" or "otherVoice"
  ref.getVoice = function() return copy(state[key]) end
  ref.setVoice = function(_, voice)
    record("voice", false)
    state[key] = copy(voice)
    if state.fault == "voice-after-write" and not appliedVoice then appliedVoice = true; error("voice failed after write") end
  end
  return ref
end
local quarter = state.quarter
local refs = { reference(1, 0), reference(2, quarter * 4) }
local track = object({ getName = "fixture", getNumGroups = state.shared and 2 or 1, getIndexInParent = 1 })
track.getGroupReference = function(_, index) return assert(refs[index]) end
local axis = object({ getAllMeasureMarks = {{ positionBlick = 0, position = 0, numerator = 4, denominator = 4 }},
  getAllTempoMarks = {{ position = 0, positionSeconds = 0, bpm = 120 }} })
local project = object({ getTrack = track, getNumTracks = 1, getFileName = "fixture.svp", getTimeAxis = axis })
project.newUndoRecord = function() boundaries = boundaries + 1 end
local function newSV()
  return { QUARTER = quarter, getProject = function() return project end,
    getHostInfo = function() return { hostName = "fixture", hostVersion = "2.3.0" } end,
    getPhonemesForGroup = function(_, reference)
      local values, group = {}, reference:getTarget()
      for index = 1, group:getNumNotes() do values[index] = group:getNote(index):getPhonemes() end
      return values
    end,
    create = function(_, kind)
      assert(kind == "Note")
      return note({ onset = 0, duration = 100, pitch = 60, lyrics = "a", phonemes = "", language = "", detune = 0, attributes = {}, hidden = "new" })
    end }
end
return { newSV = newSV, execute = function(run)
  local result = run()
  state.notes, state.points = target.readRows(), target.readCurve()
  io.write(json({ result = result, state = state, boundaries = boundaries, clones = clones, trace = trace }))
end }
