-- 字面量编码器保留 nil 和空容器的类型。解包后 nil 用同一哨兵比较。
local function decodeLiteral(value)
  if type(value) ~= "table" then return value end
  local shape = value["$sv"]
  if shape == "nil" then return NIL end
  if shape == "array" then return {} end
  local result = {}
  if shape == "map" then
    for _, entry in ipairs(value.entries) do result[entry[1]] = decodeLiteral(entry[2]) end
  else
    for key, item in pairs(value) do result[key] = decodeLiteral(item) end
  end
  return result
end

-- 仅用于观测比较。写入值本身不解释 wire codec 的观测信封。
local function decodeObservedValue(value)
  if type(value) ~= "table" or value == NIL then return value end
  local shape = value["$sv"]
  if shape == "number" then
    if value.value == "nan" then return 0/0 end
    if value.value == "+inf" then return math.huge end
    if value.value == "-inf" then return -math.huge end
  end
  if shape == "table" and value.shape == "unknown" and #value.entries == 0 then return {} end
  local result = {}
  if shape == "map" or shape == "sparse-array" then
    for _, entry in ipairs(value.entries) do
      local key = shape == "sparse-array" and entry[1] + 1 or decodeObservedValue(entry[1])
      result[key] = decodeObservedValue(entry[2])
    end
  else
    for key, item in pairs(value) do result[key] = decodeObservedValue(item) end
  end
  return result
end

local function sameValue(actual, expected, tolerance)
  if actual == expected then return true end
  if type(actual) == "number" and type(expected) == "number" then
    if actual ~= actual and expected ~= expected then return true end
    if tolerance == 0 or math.abs(expected) == math.huge then return false end
    return math.abs(actual - expected) <= math.max(tolerance, math.abs(expected) * tolerance)
  end
  if type(actual) ~= "table" or type(expected) ~= "table" or actual == NIL or expected == NIL then return false end
  for key, item in pairs(actual) do
    if not sameValue(item, expected[key], tolerance) then return false end
  end
  for key in pairs(expected) do
    if actual[key] == nil then return false end
  end
  return true
end
