-- 复用 wire codec 的零基索引和特殊值信封；嵌套表由调用方先转成纯数据。
local function encodeSequence(value, declaredLength)
  local entries = {}
  for index, item in pairs(value) do
    assert(math.type(index) == "integer" and index >= 1 and index <= declaredLength)
    if type(item) == "number" then
      if item ~= item then
        item = { ["$sv"] = "number", value = "nan" }
      elseif item == math.huge or item == -math.huge then
        item = { ["$sv"] = "number", value = item > 0 and "+inf" or "-inf" }
      end
    elseif type(item) ~= "table" and type(item) ~= "string" and type(item) ~= "boolean" then
      error("Unsupported sequence value type: " .. type(item))
    end
    entries[#entries + 1] = { index - 1, item }
  end
  table.sort(entries, function(left, right) return left[1] < right[1] end)
  return { ["$sv"] = #entries == declaredLength and "array" or "sparse-array",
    length = declaredLength, entries = entries }
end

local function projectWitness(project)
  local mainGroups = {}
  for index = 1, project:getNumTracks() do
    local track = project:getTrack(index)
    if track:getNumGroups() > 0 then
      local reference = track:getGroupReference(1)
      if not reference:isInstrumental() then
        local uuid = reference:getTarget():getUUID()
        if uuid ~= nil and uuid ~= "" then
          mainGroups[#mainGroups + 1] = { trackIndex = index - 1, uuid = uuid }
        end
      end
    end
  end
  return { fileName = project:getFileName(), mainGroups = mainGroups }
end

local function captureProjectWitness(project)
  local witness = projectWitness(project)
  witness.mainGroups = encodeSequence(witness.mainGroups, #witness.mainGroups)
  return witness
end

local NIL = { ["$sv"] = "nil" }

local function encodeValue(value, lengthHint, depth)
  local kind = type(value)
  depth = depth or 0
  if value == nil then return NIL end
  if kind == "number" then
    if value ~= value then return { ["$sv"] = "number", value = "nan" } end
    if math.abs(value) == math.huge then return { ["$sv"] = "number", value = value > 0 and "+inf" or "-inf" } end
    return value
  end
  if kind == "boolean" or kind == "string" then return value end
  if kind ~= "table" or depth >= 12 or getmetatable(value) or rawget(value, "__ptr__") then
    return { ["$sv"] = "unsupported", luaType = kind }
  end
  local numeric, count, maxIndex = true, 0, 0
  for key in pairs(value) do
    count = count + 1
    if math.type(key) == "integer" and key >= 1 then
      maxIndex = math.max(maxIndex, key)
    else
      numeric = false
    end
  end
  if lengthHint or (count > 0 and numeric) then
    local items = {}
    for key, item in pairs(value) do
      if math.type(key) == "integer" and key >= 1 then items[key] = encodeValue(item, nil, depth + 1) end
    end
    return encodeSequence(items, math.max(lengthHint or 0, maxIndex))
  end
  if count == 0 then return { ["$sv"] = "table", shape = "unknown", entries = {} } end
  local entries = {}
  for key, item in pairs(value) do
    entries[#entries + 1] = { encodeValue(key, nil, depth + 1), encodeValue(item, nil, depth + 1) }
  end
  return { ["$sv"] = "map", entries = entries }
end

local function captureSequence(value, length)
  return encodeValue(value, length)
end

local function captureNote(note, trackIndex, groupIndex)
  return { indexInGroup = note:getIndexInParent() - 1, onsetBlick = note:getOnset(),
    durationBlick = note:getDuration(), pitch = note:getPitch(), lyrics = note:getLyrics(),
    phonemesOverride = note:getPhonemes() or NIL, languageOverride = note:getLanguageOverride() or NIL,
    detuneCents = note:getDetune(), trackIndex = trackIndex, groupIndex = groupIndex }
end

local function includeSet(items)
  local include = {}
  for _, key in ipairs(items) do include[key] = true end
  return include
end

local function captureError(code, message)
  return { error = { code = code, message = message } }
end

local function readResult(id, project, data)
  return { version = 1, program = id, kind = "read", project = captureProjectWitness(project), data = data }
end
