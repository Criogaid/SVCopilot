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

-- SVMCP：官方 SV.* 做不到、由 DLL 在脚本结束后原生执行的操作。
-- 请求先记下引用对象；脚本成功返回后，再按当时的位置换算成 (轨道, 组) 下标写进 OUT .. ".act"，
-- DLL 在同一次界面线程调用里执行，改动并入脚本当前的撤销记录。
local requests = {}
SVMCP = {}

-- 设置一个组是否继承轨道的声线模式（工程文件里的 vocalModeInherited）。
-- 组级 vocalModeParams 只有在 inherited = false 时才生效。
function SVMCP.setVocalModeInherited(ref, inherited)
  if type(inherited) ~= "boolean" then
    fail("SVMCP.setVocalModeInherited(ref, inherited): inherited must be a boolean")
  end
  local kind = type(ref)
  local valid = (kind == "userdata" or kind == "table")
    and pcall(function() return ref:getTarget():getUUID(), ref:getTimeOffset(), ref:isMain() end)
  if not valid then
    fail("SVMCP.setVocalModeInherited(ref, inherited): ref must be a NoteGroupReference")
  end
  requests[#requests + 1] = { ref = ref, inherited = inherited }
end

-- 宿主对象每次取到的都是新的包装，不能用 == 比较；按目标组 UUID 与引用的时间/音高属性找出它现在的位置。
local function signature(ref)
  return table.concat({ ref:getTarget():getUUID(), tostring(ref:getTimeOffset()), tostring(ref:getPitchOffset()),
    tostring(ref:getOnset()), tostring(ref:getDuration()), tostring(ref:isMain()) }, "|")
end

local function resolve_requests()
  if #requests == 0 then return nil end
  local project = SV:getProject()
  local where = {}
  for ti = 1, project:getNumTracks() do
    local track = project:getTrack(ti)
    for gi = 1, track:getNumGroups() do
      local key = signature(track:getGroupReference(gi))
      if where[key] == nil then where[key] = { ti, gi } else where[key] = false end
    end
  end
  local lines = {}
  for i, r in ipairs(requests) do
    local ok_sig, key = pcall(signature, r.ref)
    local at = ok_sig and where[key]
    if at == nil or not ok_sig then
      fail("SVMCP.setVocalModeInherited request " .. i .. ": the group reference is no longer on any track")
    elseif at == false then
      fail("SVMCP.setVocalModeInherited request " .. i .. ": several references share this group, offset and range; "
        .. "give them distinct ranges first")
    end
    lines[#lines + 1] = string.format("%d %d %d", at[1], at[2], r.inherited and 1 or 0)
  end
  return table.concat(lines, "\n") .. "\n"
end

local ok, text
local chunk, compile_error = load(SOURCE, "=source", "t")
if not chunk then
  ok, text = false, compile_error
else
  local outcome = table.pack(pcall(chunk))
  if outcome[1] then
    ok, text = pcall(encode, outcome[2], 0)
    if ok then
      local resolved, act = pcall(resolve_requests)
      if not resolved then
        ok, text = false, "the script ran and its edits stay in the project, but " .. tostring(act)
      elseif act then
        local f = assert(io.open(OUT .. ".act", "wb"))
        f:write(act)
        f:close()
      end
    end
  else
    ok, text = false, outcome[2]
  end
end

local file = assert(io.open(OUT, "wb"))
file:write(ok and "1" or "0", tostring(text))
file:close()
