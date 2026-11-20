-- 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
local function finiteAutomationNumber(value)
  return type(value) == "number" and math.abs(value) < math.huge
end

local function automationNames(builtins, voice)
  local available = {}
  for _, name in ipairs(builtins) do available[name:lower()] = name end
  if type(voice) == "table" and type(voice.vocalModeParams) == "table" then
    for name in pairs(voice.vocalModeParams) do
      if type(name) == "string" then
        local parameter = "vocalMode_" .. name
        available[parameter:lower()] = parameter
      end
    end
  end
  return available
end

local function automationMetadata(curve)
  return { definition = curve:getDefinition(), typeName = curve:getType(), method = curve:getInterpolationMethod() }
end

local function byBlick(a, b) return a.blick < b.blick end

-- 普通读取只取所需窗口。需要外部支撑点时在 Lua 内裁剪整条曲线，避免跨进程传输。
local function captureAutomationWindow(curve, low, high, limit, method, includeSupport)
  local inside, before, after = {}, {}, {}
  local support = tostring(method):lower() == "cubic" and 2 or 1
  -- getPoints 的右界用 one-past；无安全 one-past 时在 Lua 内过滤。
  local raw
  if includeSupport or high >= 9007199254740991 then
    raw = curve:getAllPoints()
  else
    raw = curve:getPoints(low, high + 1)
  end
  for _, point in ipairs(raw) do
    local at, value = point[1], point[2]
    assert(finiteAutomationNumber(at) and at % 1 == 0 and finiteAutomationNumber(value), "Invalid Automation point")
    local row = { blick = at, value = value }
    if at >= low and at <= high then
      inside[#inside + 1] = row
    elseif includeSupport then
      local side = at < low and before or after
      side[#side + 1] = row
      table.sort(side, byBlick)
      if #side > support then table.remove(side, at < low and 1 or #side) end
    end
  end
  table.sort(inside, byBlick)
  local nextPoint = inside[limit + 1]
  for index = #inside, limit + 1, -1 do inside[index] = nil end
  for _, point in ipairs(after) do before[#before + 1] = point end
  return { points = inside, support = before, nextFromBlick = nextPoint and nextPoint.blick }
end

local function captureAutomationSamples(curve, blicks)
  local values = {}
  for index, blick in ipairs(blicks) do
    local value = curve:get(blick)
    values[index] = finiteAutomationNumber(value) and value or NIL
  end
  return values
end

local function captureAutomationTime(project, requested)
  local axis = project:getTimeAxis()
  return { quarter = SV.QUARTER,
    meters = requested.meters and axis:getAllMeasureMarks() or nil,
    tempos = requested.tempos and axis:getAllTempoMarks() or nil }
end
