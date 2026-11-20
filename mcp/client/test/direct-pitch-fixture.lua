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
    for i = 1, count do parts[i] = json(value[i]) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do parts[#parts + 1] = json(key) .. ":" .. json(item) end
  return "{" .. table.concat(parts, ",") .. "}"
end

local function object(values)
  local result = {}
  for key, value in pairs(values) do result[key] = function() return value end end
  return result
end

local controls, serial, boundaries, mutations = {}, 0, 0, 0
local function index(control)
  for i, item in ipairs(controls) do if item == control then return i end end
  return 0
end
local function sortControls()
  table.sort(controls, function(a, b)
    if a.spec.position ~= b.spec.position then return a.spec.position < b.spec.position end
    return a.serial < b.serial
  end)
end
local function mutation()
  mutations = mutations + 1
end
local function makeControl(spec)
  serial = serial + 1
  local control = { spec = spec, serial = serial }
  function control:getPosition() return spec.position end
  function control:getPitch() return spec.pitch end
  function control:getIndexInParent() return index(self) end
  function control:isTemporary() return false end
  function control:getScriptDataKeys()
    local keys = {}
    for key in pairs(spec.scriptData) do keys[#keys + 1] = key end
    return keys
  end
  function control:getScriptData(key) return spec.scriptData[key] end
  function control:setScriptData(key, value) spec.scriptData[key] = value end
  function control:setPosition(position)
    if index(self) > 0 then mutation() end
    spec.position = position
    sortControls()
  end
  function control:setPitch(pitch)
    if index(self) > 0 then
      mutation()
      if state.fault == "restore-ignored" and mutations == 2 then return end
      if state.fault == "verify-mismatch" then return end
    end
    spec.pitch = pitch
    if index(self) > 0 and mutations == 1 and (state.fault == "update-threw" or state.fault == "restore-ignored") then
      error("setter changed pitch then threw")
    end
  end
  if spec.kind == "curve" then
    function control:getPoints() return spec.points end
    function control:setPoints(points)
      if index(self) > 0 then mutation() end
      spec.points = points
    end
  end
  function control:clone()
    -- 模拟 clone 丢失 scriptData，验证事务使用独立日志回填。
    return makeControl({ kind = spec.kind, position = spec.position, pitch = spec.pitch,
      points = spec.points, scriptData = {} })
  end
  return control
end

local function newSV()
  for _, spec in ipairs(state.controls) do
    if spec.scriptData["$sv"] == "map" then spec.scriptData = {} end
    controls[#controls + 1] = makeControl(spec)
  end
  local notes = {}
  local group = object({ getUUID = state.uuid, getName = "Group" })
  local groupEnd = state.notes and 0 or 4 * state.quarter
  local specs = state.notes or {{ onset = 0, duration = state.quarter, pitch = state.notePitch, detune = 0 }}
  for i, spec in ipairs(specs) do
    notes[i] = object({ getIndexInParent = i, getParent = group, getOnset = spec.onset,
      getDuration = spec.duration, getPitch = spec.pitch, getLyrics = spec.lyrics or "a",
      getPhonemes = "", getLanguageOverride = "", getDetune = spec.detune })
    groupEnd = math.max(groupEnd, spec.onset + spec.duration)
  end
  function group:getNumNotes() return #notes end
  function group:getNote(i) return assert(notes[i]) end
  function group:getNumPitchControls() return #controls end
  function group:getPitchControl(i) return assert(controls[i]) end
  function group:addPitchControl(control)
    mutation()
    controls[#controls + 1] = control
    sortControls()
    if state.fault == "add-threw" and mutations == 2 then error("add attached then threw") end
    return index(control)
  end
  function group:removePitchControl(i)
    mutation()
    assert(table.remove(controls, i), "invalid control index")
    if state.fault == "remove-threw" and mutations == 1 then error("remove detached then threw") end
  end
  local reference = object({ getTarget = group, isInstrumental = false, isMain = true, getIndexInParent = 1,
    getTimeOffset = state.offset, getPitchOffset = state.pitchOffset or 2,
    getOnset = state.offset, getEnd = state.offset + groupEnd })
  local other = object({ getTarget = group, isInstrumental = false, isMain = false, getIndexInParent = 2,
    getTimeOffset = state.offset + groupEnd, getPitchOffset = 0,
    getOnset = state.offset + groupEnd, getEnd = state.offset + 2 * groupEnd })
  local track = object({ getName = "Vocal", getNumGroups = state.shared and 2 or 1, getIndexInParent = 1 })
  function track:getGroupReference(i) return assert(({ reference, other })[i]) end
  local selected = {}
  for i, noteIndex in ipairs(state.selectedNoteIndices or {}) do selected[i] = group:getNote(noteIndex) end
  local selection = object({ getSelectedNotes = selected })
  local editor = object({ getCurrentTrack = track, getCurrentGroup = reference, getSelection = selection })
  local axis = object({ getAllMeasureMarks = {{ position = 0, positionBlick = 0, numerator = 4, denominator = 4 }},
    getAllTempoMarks = {{ position = 0, positionSeconds = 0, bpm = 120 }} })
  local project = object({ getTrack = track, getNumTracks = 1, getTimeAxis = axis, getFileName = state.fileName })
  function project:newUndoRecord() boundaries = boundaries + 1 end
  return { QUARTER = state.quarter, getProject = function() return project end, getMainEditor = function() return editor end,
    getHostInfo = function() return { hostName = "fixture", hostVersion = "2.3.0" } end,
    create = function(_, kind) return makeControl({
      kind = kind == "PitchControlCurve" and "curve" or "point", pitch = 60, position = 0, points = {}, scriptData = {},
    }) end,
    getComputedPitchForGroup = function(_, _, _, _, frames)
      local values = {}
      if state.pending then return values end
      for i = 1, frames do values[i] = 60 + (i - 1) / 100 + state.sampleShift end
      return values
    end,
  }
end

return { newSV = newSV, execute = function(run)
  local result = run()
  local specs = {}
  for i, control in ipairs(controls) do specs[i] = control.spec end
  io.write(json({ result = result, controls = specs, mutations = mutations, boundaries = boundaries }))
end }
