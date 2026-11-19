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

local function captureProjectWitness(project)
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
  return { fileName = project:getFileName(), mainGroups = encodeSequence(mainGroups, #mainGroups) }
end
