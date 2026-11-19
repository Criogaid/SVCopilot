-- 由 sv_lua.c 拼在 `local SOURCE, OUT = "...", "..."` 之后执行。
-- 编译并运行 SOURCE，把结果写进 OUT：第一个字节是 "1"（成功，后面是 JSON）或 "0"（失败，后面是错误文本）。
-- 宿主脚本环境没有可供 DLL 读取返回值的稳定接口，所以结果经由这个文件交回。

local function fail(message) error(message, 0) end

local function encode_string(s)
  if not utf8.len(s) then fail("result contains a string that is not valid UTF-8") end
  return '"' .. s:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
end

local MAX_DEPTH = 32

local function encode(value, depth)
  local kind = type(value)
  if kind == "nil" then return "null" end
  if kind == "boolean" then return tostring(value) end
  if kind == "string" then return encode_string(value) end
  if kind == "number" then
    if math.type(value) == "integer" then return string.format("%d", value) end
    -- JSON 没有 NaN 和无穷大
    if value ~= value or value == math.huge or value == -math.huge then return "null" end
    return string.format("%.17g", value)
  end
  if kind ~= "table" then
    fail("result contains a " .. kind .. ", which cannot be returned; return numbers, strings, booleans and tables")
  end
  if depth > MAX_DEPTH then fail("result is nested deeper than " .. MAX_DEPTH .. " levels or is cyclic") end

  local length, count = #value, 0
  for _ in pairs(value) do count = count + 1 end
  local parts = {}
  if count == length then
    -- 序列（含空表）编码为数组
    for i = 1, length do parts[i] = encode(value[i], depth + 1) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do
    if type(key) ~= "string" then fail("result table has a non-string key outside a plain sequence") end
    parts[#parts + 1] = encode_string(key) .. ":" .. encode(item, depth + 1)
  end
  table.sort(parts)
  return "{" .. table.concat(parts, ",") .. "}"
end

local ok, text
local chunk, compile_error = load(SOURCE, "=source", "t")
if not chunk then
  ok, text = false, compile_error
else
  local outcome = table.pack(pcall(chunk))
  if outcome[1] then
    ok, text = pcall(encode, outcome[2], 0)
  else
    ok, text = false, outcome[2]
  end
end

local file = assert(io.open(OUT, "wb"))
file:write(ok and "1" or "0", tostring(text))
file:close()
