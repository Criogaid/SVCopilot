-- 规范化 scriptData 的 map 项顺序，保留原 wire 类型、稀疏索引和非有限数。
local function canonicalPitchData(encoded)
  if type(encoded) ~= "table" then return encoded end
  if encoded["$sv"] == "unsupported" then error("unsupported PitchControl scriptData value") end
  if encoded["$sv"] == "map" then
    for _, item in ipairs(encoded.entries) do
      local keyType = type(item[1])
      assert(keyType == "string" or keyType == "number" or keyType == "boolean", "unsupported PitchControl scriptData key")
      canonicalPitchData(item[2])
    end
    table.sort(encoded.entries, function(a, b)
      local left, right = type(a[1]), type(b[1])
      if left ~= right then return left < right end
      if left == "boolean" then return not a[1] and b[1] end
      return a[1] < b[1]
    end)
  elseif encoded["$sv"] == "array" or encoded["$sv"] == "sparse-array" then
    for _, item in ipairs(encoded.entries) do canonicalPitchData(item[2]) end
  end
  return encoded
end

local function readPitchFact(control)
  local row = assert(pitchControlShape(control, PITCH_LIMITS.curvePointsPerControl), "PitchControl curve point limit exceeded")
  if row.points then
    local points = {}
    for i, point in ipairs(row.points) do
      points[i] = { timeFromAnchorBlick = point[1], pitchFromAnchorSemitone = point[2] }
    end
    table.sort(points, function(a, b) return a.timeFromAnchorBlick < b.timeFromAnchorBlick end)
    row.points = points
  end
  local keys = control:getScriptDataKeys()
  table.sort(keys)
  row.scriptData = {}
  for _, key in ipairs(keys) do
    row.scriptData[#row.scriptData + 1] = { key = key, value = canonicalPitchData(encodeValue(control:getScriptData(key))) }
  end
  return row
end

local function pitchFacts(target, limit)
  local count = target:getNumPitchControls()
  if count > limit then return nil end
  local rows, bound = {}, {}
  for i = 1, count do
    bound[i] = target:getPitchControl(i)
    rows[i] = readPitchFact(bound[i])
  end
  return rows, bound
end

local function pitchNotes(target, indices)
  local notes = {}
  for _, index in ipairs(indices) do
    if index >= target:getNumNotes() then return nil end
    notes[#notes + 1] = captureNote(target:getNote(index + 1))
  end
  return notes
end
