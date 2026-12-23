-- 由 sv_lua.c 拼在 `local SOURCE, OUT, ARGS, INHERITED = ...` 之后执行。
-- ARGS 是 sv_eval 的 "args" 的 JSON 文本（或 nil），解码后放进 SVMCP.args。
-- INHERITED 是脚本开始前各引用的 [轨道, 组, 继承标记, 可选的实际声库] JSON 数组（或 nil）。
-- 编译并运行 SOURCE，把结果写进 OUT：第一个字节是 "1"（成功，后面是 JSON）或 "0"（失败，后面是错误文本）。
-- 宿主脚本环境没有可供 DLL 读取返回值的稳定接口，所以结果经由这个文件交回。

local function fail(message) error(message, 0) end

-- JSON null 的占位值：数组里的 null 解码成它，数组长度才不会因 nil 出洞；编码时它写回 null。
local NULL = setmetatable({}, { __tostring = function() return "SVMCP.null" end })

local function encode_string(s, what)
  if not utf8.len(s) then fail((what or "result") .. " contains a string that is not valid UTF-8") end
  return '"' .. s:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
end

local MAX_DEPTH = 32

-- what 是报错里对被编码值的称呼：返回值是 "result"，SVMCP.writeJson 等是各自的名字。
local function encode(value, depth, what)
  what = what or "result"
  local kind = type(value)
  if kind == "nil" or rawequal(value, NULL) then return "null" end
  if kind == "boolean" then return tostring(value) end
  if kind == "string" then return encode_string(value, what) end
  if kind == "number" then
    if math.type(value) == "integer" then return string.format("%d", value) end
    -- JSON 没有 NaN 和无穷大
    if value ~= value or value == math.huge or value == -math.huge then return "null" end
    if value == 0 then return "0" end
    return string.format("%.17g", value)
  end
  if kind ~= "table" then
    if what == "result" then
      fail("result contains a " .. kind .. ", which cannot be returned; return numbers, strings, booleans and tables")
    end
    fail(what .. " contains a " .. kind .. ", which JSON cannot hold; use numbers, strings, booleans and tables")
  end
  if depth > MAX_DEPTH then fail(what .. " is nested deeper than " .. MAX_DEPTH .. " levels or is cyclic") end

  local length, count = #value, 0
  for _ in pairs(value) do count = count + 1 end
  local parts = {}
  if count == length then
    -- 序列（含空表）编码为数组
    for i = 1, length do parts[i] = encode(value[i], depth + 1, what) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do
    if type(key) ~= "string" then fail(what .. " table has a non-string key outside a plain sequence") end
    parts[#parts + 1] = encode_string(key, what) .. ":" .. encode(item, depth + 1, what)
  end
  table.sort(parts)
  return "{" .. table.concat(parts, ",") .. "}"
end

local LITERALS = { t = { "true", true }, f = { "false", false }, n = { "null", NULL } }

-- 解析 JSON 文本。null 解码成 NULL（SVMCP.null）；空的 {} 与 [] 都解码成空表。
local function decode(text, what)
  local pos = 1
  local function err(message) fail(what .. ": invalid JSON at byte " .. pos .. ": " .. message) end
  local function skip() pos = text:find("[^ \t\r\n]", pos) or (#text + 1) end
  local escapes = { ['"'] = '"', ["\\"] = "\\", ["/"] = "/", b = "\b", f = "\f", n = "\n", r = "\r", t = "\t" }

  local function read_string()
    local parts = {}
    pos = pos + 1
    while true do
      local at = text:find('["\\%c]', pos)
      if not at then err("unterminated string") end
      parts[#parts + 1] = text:sub(pos, at - 1)
      local c = text:sub(at, at)
      if c == '"' then
        pos = at + 1
        break
      end
      pos = at
      if c ~= "\\" then err("control character inside a string") end
      local esc = text:sub(at + 1, at + 1)
      if esc == "u" then
        local hex = text:match("^%x%x%x%x", at + 2)
        if not hex then err("bad \\u escape") end
        local code, after = tonumber(hex, 16), at + 6
        if code >= 0xD800 and code <= 0xDBFF then
          local low = text:match("^\\u(%x%x%x%x)", after)
          local low_code = low and tonumber(low, 16)
          if not low_code or low_code < 0xDC00 or low_code > 0xDFFF then err("unpaired surrogate") end
          code, after = 0x10000 + (code - 0xD800) * 0x400 + (low_code - 0xDC00), after + 6
        elseif code >= 0xDC00 and code <= 0xDFFF then
          err("unpaired surrogate")
        end
        parts[#parts + 1] = utf8.char(code)
        pos = after
      else
        if not escapes[esc] then err("bad escape") end
        parts[#parts + 1] = escapes[esc]
        pos = at + 2
      end
    end
    local out = table.concat(parts)
    if not utf8.len(out) then err("string is not valid UTF-8") end
    return out
  end

  local read_value
  local function read_container(depth, close)
    local out, count = {}, 0
    pos = pos + 1
    skip()
    if text:sub(pos, pos) == close then
      pos = pos + 1
      return out
    end
    while true do
      skip()
      if close == "}" then
        if text:sub(pos, pos) ~= '"' then err("expected a string key") end
        local key = read_string()
        skip()
        if text:sub(pos, pos) ~= ":" then err("expected ':'") end
        pos = pos + 1
        out[key] = read_value(depth + 1)
      else
        count = count + 1
        out[count] = read_value(depth + 1)
      end
      skip()
      local c = text:sub(pos, pos)
      if c == close then
        pos = pos + 1
        return out
      end
      if c ~= "," then err("expected ',' or '" .. close .. "'") end
      pos = pos + 1
    end
  end

  function read_value(depth)
    if depth > MAX_DEPTH then err("nested deeper than " .. MAX_DEPTH .. " levels") end
    skip()
    local c = text:sub(pos, pos)
    if c == "{" then return read_container(depth, "}") end
    if c == "[" then return read_container(depth, "]") end
    if c == '"' then return read_string() end
    local word = LITERALS[c]
    if word then
      if text:sub(pos, pos + #word[1] - 1) ~= word[1] then err("unexpected character") end
      pos = pos + #word[1]
      return word[2]
    end
    local start = pos
    local int = text:match("^-?%d+", pos)
    if not int then err("unexpected character") end
    pos = pos + #int
    local frac = text:match("^%.%d+", pos)
    if frac then pos = pos + #frac end
    local exp = text:match("^[eE][+-]?%d+", pos)
    if exp then pos = pos + #exp end
    return tonumber(text:sub(start, pos - 1))
  end

  local result = read_value(0)
  skip()
  if pos <= #text then err("unexpected text after the JSON value") end
  return result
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

-- ---- 数据进出：JSON 文件 ----
-- 路径交给宿主 Lua 的 io.open，它按系统 ANSI 代码页解释，所以路径里只用该代码页能表示的字符。

SVMCP.null = NULL

function SVMCP.encodeJson(value)
  return encode(value, 0, "SVMCP.encodeJson value")
end

function SVMCP.decodeJson(text)
  if type(text) ~= "string" then fail("SVMCP.decodeJson(text): text must be a string") end
  return decode(text, "SVMCP.decodeJson")
end

-- 把 value 编码成 JSON 写进 path（覆盖），返回写入的字节数。
function SVMCP.writeJson(path, value)
  if type(path) ~= "string" or path == "" then fail("SVMCP.writeJson(path, value): path must be a non-empty string") end
  local text = encode(value, 0, "SVMCP.writeJson value")
  local f, open_error = io.open(path, "wb")
  if not f then fail("SVMCP.writeJson: cannot open " .. path .. " for writing: " .. tostring(open_error)) end
  f:write(text)
  f:close()
  return #text
end

-- 读取并解析 path 里的 JSON。忽略开头的 UTF-8 BOM 和结尾的 NUL（宿主写的 .svp 以 NUL 结尾）。
function SVMCP.readJson(path)
  if type(path) ~= "string" or path == "" then fail("SVMCP.readJson(path): path must be a non-empty string") end
  local f, open_error = io.open(path, "rb")
  if not f then fail("SVMCP.readJson: cannot open " .. path .. ": " .. tostring(open_error)) end
  local text = f:read("a")
  f:close()
  text = text:gsub("^\239\187\191", ""):gsub("\0+$", "")
  return decode(text, "SVMCP.readJson " .. path)
end

-- ---- 定位：按名字找轨道与组，按引用求当前下标 ----

local function check_name(fn, name)
  if type(name) ~= "string" then fail(fn .. ": name must be a string") end
end

-- 名字唯一的轨道及其 1 起下标；没有或重名都报错（报错里列出现有轨道）。
function SVMCP.track(name)
  check_name("SVMCP.track(name)", name)
  local project = SV:getProject()
  local found, index, names = nil, nil, {}
  for i = 1, project:getNumTracks() do
    local track = project:getTrack(i)
    local track_name = track:getName()
    names[#names + 1] = string.format("%d=%q", i, track_name)
    if track_name == name then
      if found then fail("SVMCP.track: several tracks are named " .. string.format("%q", name) .. "; rename one first") end
      found, index = track, i
    end
  end
  if not found then
    fail("SVMCP.track: no track named " .. string.format("%q", name) .. " (tracks: " .. table.concat(names, ", ") .. ")")
  end
  return found, index
end

local function as_track(fn, track)
  if type(track) == "string" then return (SVMCP.track(track)) end
  local ok = (type(track) == "userdata" or type(track) == "table")
    and pcall(function() return track:getNumGroups(), track:getName() end)
  if not ok then fail(fn .. ": track must be a Track or a track name") end
  return track
end

-- 轨道当前的全部组引用（按宿主当前顺序）。先收集再修改，改动途中下标变化也不影响这份列表。
function SVMCP.refs(track)
  track = as_track("SVMCP.refs(track)", track)
  local list = {}
  for i = 1, track:getNumGroups() do list[i] = track:getGroupReference(i) end
  return list
end

-- 轨道里目标组名为 name 的唯一组引用及其当前下标；没有或多处引用都报错。
function SVMCP.group(track, name)
  track = as_track("SVMCP.group(track, name)", track)
  check_name("SVMCP.group(track, name)", name)
  local found, index = nil, nil
  for i = 1, track:getNumGroups() do
    local ref = track:getGroupReference(i)
    if ref:getTarget():getName() == name then
      if found then
        fail("SVMCP.group: several references on track " .. string.format("%q", track:getName())
          .. " point at a group named " .. string.format("%q", name))
      end
      found, index = ref, i
    end
  end
  if not found then
    fail("SVMCP.group: track " .. string.format("%q", track:getName()) .. " has no group named " .. string.format("%q", name))
  end
  return found, index
end

-- ---- 时间换算 ----

local function check_number(fn, value)
  if type(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then
    fail(fn .. ": expected a finite number")
  end
end

-- 拍（四分音符）→ blick 整数。
function SVMCP.beats(beats)
  check_number("SVMCP.beats(beats)", beats)
  return math.floor(beats * SV.QUARTER + 0.5)
end

-- blick → 拍。
function SVMCP.toBeats(blicks)
  check_number("SVMCP.toBeats(blicks)", blicks)
  return blicks / SV.QUARTER
end

-- 工程 blick → 秒（按工程速度曲线）。
function SVMCP.toSeconds(blicks)
  check_number("SVMCP.toSeconds(blicks)", blicks)
  return SV:getProject():getTimeAxis():getSecondsFromBlick(blicks)
end

-- 秒 → 工程 blick（按工程速度曲线）。
function SVMCP.fromSeconds(seconds)
  check_number("SVMCP.fromSeconds(seconds)", seconds)
  return SV:getProject():getTimeAxis():getBlickFromSeconds(seconds)
end

-- 宿主对象每次取到的都是新的包装，不能用 == 比较；按目标组 UUID 与引用的时间/音高属性找出它现在的位置。
local function signature(ref)
  return table.concat({ ref:getTarget():getUUID(), tostring(ref:getTimeOffset()), tostring(ref:getPitchOffset()),
    tostring(ref:getOnset()), tostring(ref:getDuration()), tostring(ref:isMain()) }, "|")
end

-- 签名 → {轨道下标, 组下标}；多处引用签名相同时记为 false。
local function locate_all()
  local project = SV:getProject()
  local where = {}
  for ti = 1, project:getNumTracks() do
    local track = project:getTrack(ti)
    for gi = 1, track:getNumGroups() do
      local key = signature(track:getGroupReference(gi))
      if where[key] == nil then where[key] = { ti, gi } else where[key] = false end
    end
  end
  return where
end

-- 组引用现在所在的 (轨道下标, 组下标)。用于修改之后再调 removeGroupReference 等按下标的接口。
function SVMCP.indexOf(ref)
  local kind = type(ref)
  local ok_sig, key = false, nil
  if kind == "userdata" or kind == "table" then ok_sig, key = pcall(signature, ref) end
  if not ok_sig then fail("SVMCP.indexOf(ref): ref must be a NoteGroupReference") end
  local at = locate_all()[key]
  if at == nil then fail("SVMCP.indexOf: the group reference is not on any track") end
  if at == false then
    fail("SVMCP.indexOf: several references share this group, offset and range; give them distinct ranges first")
  end
  return at[1], at[2]
end

-- ---- 声线继承：读 ----
-- 脚本开始前的继承标志，按引用签名记录；同一签名的引用标志不同时记为 "ambiguous"。读不到时为 nil。
local inherited_at_start, singers_at_start

local function snapshot_inherited()
  local flags = {}
  for _, row in ipairs(decode(INHERITED, "group references")) do
    flags[row[1] .. " " .. row[2]] = row
  end
  local by_signature, singers = {}, {}
  local project = SV:getProject()
  for ti = 1, project:getNumTracks() do
    local track = project:getTrack(ti)
    for gi = 1, track:getNumGroups() do
      local row = flags[ti .. " " .. gi]
      if row then
        local key = signature(track:getGroupReference(gi))
        local seen = by_signature[key]
        if seen == nil then
          by_signature[key], singers[key] = row[3], row[4]
        else
          singers[key] = nil
          if seen ~= row[3] then by_signature[key] = "ambiguous" end
        end
      end
    end
  end
  return by_signature, singers
end

-- args.singer 传入声库条目时，由宿主另行解析实际生效的数据库，包含组级覆盖。
function SVMCP.getSingerBinding(ref)
  local binding = singers_at_start and singers_at_start[signature(ref)]
  if not binding then
    fail("SVMCP.getSingerBinding: supply args.singer and use a unique, readable reference present at script start")
  end
  local copy = {}
  for k, v in pairs(binding) do copy[k] = v end
  return copy
end

-- 组是否继承轨道的声线模式（vocalModeInherited）。本脚本里已经用 SVMCP.setVocalModeInherited 请求过的引用，
-- 返回请求的值（脚本结束后才写入）；其余返回脚本开始时的值。本脚本新建或移动过的引用开始时不在，读不到。
function SVMCP.getVocalModeInherited(ref)
  local kind = type(ref)
  local ok_sig, key = false, nil
  if kind == "userdata" or kind == "table" then ok_sig, key = pcall(signature, ref) end
  if not ok_sig then fail("SVMCP.getVocalModeInherited(ref): ref must be a NoteGroupReference") end
  for i = #requests, 1, -1 do
    local ok, requested = pcall(signature, requests[i].ref)
    if ok and requested == key then return requests[i].inherited end
  end
  if not inherited_at_start then
    fail("SVMCP.getVocalModeInherited: the host's inheritance flags could not be read for this script")
  end
  local flag = inherited_at_start[key]
  if flag == "ambiguous" then
    fail("SVMCP.getVocalModeInherited: several references share this group, offset and range but differ; "
      .. "give them distinct ranges first")
  end
  if flag == nil then
    fail("SVMCP.getVocalModeInherited: this reference was created or moved in this script, and flags are read "
      .. "when the script starts; read it in a later sv_eval")
  end
  return flag
end

local function resolve_requests()
  if #requests == 0 then return nil end
  local where = locate_all()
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

-- Based on SV2 9143d790. Rank names from the receiver's SV1 methods after a failed lookup.
local function edit_distance(a, b)
  local previous = {}
  for j = 0, #b do previous[j] = j end
  for i = 1, #a do
    local current = { [0] = i }
    for j = 1, #b do
      local cost = a:byte(i) == b:byte(j) and 0 or 1
      current[j] = math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
    end
    previous = current
  end
  return previous[#b]
end

local with_method_hint
-- Block host dialog APIs and NoteGroup:getParameter("rapIntonation") (1.11.0b1 UAF) without hiding other APIs.
do
  local raw_sv = SV
  local blocked = {
    showMessageBox = true, showMessageBoxAsync = true,
    showOkCancelBox = true, showOkCancelBoxAsync = true,
    showYesNoCancelBox = true, showYesNoCancelBoxAsync = true,
    showInputBox = true, showInputBoxAsync = true,
    showCustomDialog = true, showCustomDialogAsync = true,
  }
  local KEEP_RAW = { __ptr__ = true, isMemoryManaged = true }
  local hidden = setmetatable({}, { __mode = "k" })
  local wrappers = setmetatable({}, { __mode = "k" })
  local shade
  local missing_name, missing_methods

  function with_method_hint(message)
    if type(message) ~= "string" or not missing_methods then return message end
    local name = message:match("attempt to call a nil value %(method '([%w_]+)'%)$")
      or message:match("attempt to call a nil value %(field '([%w_]+)'%)$")
    if not name or name ~= missing_name then return message end

    local wanted, limit = name:lower(), math.max(2, #name // 4)
    local scored = {}
    for candidate, value in next, missing_methods do
      if type(candidate) == "string" and candidate:match("^[%a][%w_]*$")
        and not blocked[candidate] and not KEEP_RAW[candidate]
        and (type(value) == "function" or type(value) == "userdata") then
        local lower = candidate:lower()
        local distance = edit_distance(wanted, lower)
        if #wanted >= 4 and #lower >= 4 and (lower:find(wanted, 1, true) or wanted:find(lower, 1, true)) then
          distance = math.min(distance, 1)
        end
        if distance <= limit then scored[#scored + 1] = { candidate, distance } end
      end
    end
    table.sort(scored, function(a, b) return a[2] < b[2] or (a[2] == b[2] and a[1] < b[1]) end)
    local names = {}
    for i = 1, math.min(#scored, 5) do names[i] = scored[i][1] end
    if #names == 0 then return message end
    return message .. " (methods with similar names: " .. table.concat(names, ", ") .. ")"
  end

  local function pass(...)
    local n = select("#", ...)
    local values = table.pack(...)
    for i = 1, n do values[i] = shade(values[i], 0) end
    return table.unpack(values, 1, n)
  end

  local function wrap(f)
    local w = wrappers[f]
    if not w then
      w = function(...) return pass(f(...)) end
      wrappers[f] = w
    end
    return w
  end

  local META = {
    __index = function(object, key)
      local methods = hidden[object]
      local f = methods and methods[key]
      if f ~= nil then
        if type(f) == "function" then return f end
        return wrap(f)
      end
      if type(key) == "string" then missing_name, missing_methods = key, methods end
    end,
    __metatable = false,
  }

  -- Move host userdata methods onto META.__index so C++ lua_next never sees Lua functions in host tables.
  function shade(value, depth)
    if type(value) ~= "table" or depth > 32 or hidden[value] or getmetatable(value) ~= nil then
      return value
    end
    if rawget(value, "__ptr__") == nil then
      for key, item in pairs(value) do
        if type(item) == "table" then rawset(value, key, shade(item, depth + 1)) end
      end
      return value
    end
    local methods, names = {}, {}
    for key, item in pairs(value) do
      if type(item) == "userdata" and not KEEP_RAW[key] then names[#names + 1] = key end
    end
    for _, key in ipairs(names) do
      methods[key] = rawget(value, key)
      rawset(value, key, nil)
    end
    if methods.getParameter ~= nil and methods.getNumNotes ~= nil then
      local raw_get_param = methods.getParameter
      methods.getParameter = function(self, name, ...)
        if type(name) == "string" and name:lower() == "rapintonation" then
          fail('SVMCP: NoteGroup:getParameter("rapIntonation") is disabled on 1.11.0b1 (host use-after-free); '
            .. "use Note attributes rIntonation and rTone")
        end
        return pass(raw_get_param(self, name, ...))
      end
    end
    hidden[value] = methods
    return setmetatable(value, META)
  end

  local cache = {}
  SV = setmetatable({}, {
    __index = function(_, key)
      if blocked[key] then
        return function() fail("SVMCP: host dialogs (SV:" .. tostring(key) .. ") are disabled") end
      end
      local hit = cache[key]
      if hit ~= nil then return hit end
      local val = raw_sv[key]
      if not KEEP_RAW[key] and (type(val) == "userdata" or type(val) == "function") then
        hit = function(_, ...) return pass(val(raw_sv, ...)) end
        cache[key] = hit
        return hit
      end
      if val == nil and type(key) == "string" then
        missing_name, missing_methods = key, type(raw_sv) == "table" and raw_sv or nil
      end
      return val
    end,
    __newindex = function() fail("SVMCP: SV is read-only") end,
  })
end

local ok, text
local args_ok, args = true, nil
if ARGS then args_ok, args = pcall(decode, ARGS, "sv_eval args") end
SVMCP.args = args_ok and args or nil
if INHERITED then
  local snapshot_ok, snapshot, singers = pcall(snapshot_inherited)
  if snapshot_ok then inherited_at_start, singers_at_start = snapshot, singers end
end
local chunk, compile_error = load(SOURCE, "=source", "t")
if not args_ok then
  ok, text = false, args
elseif not chunk then
  ok, text = false, compile_error
else
  local outcome = table.pack(pcall(chunk))
  if outcome[1] then
    ok, text = pcall(encode, outcome[2], 0, "result")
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
    local hinted, message = pcall(with_method_hint, outcome[2])
    ok, text = false, hinted and message or outcome[2]
  end
end

local file = assert(io.open(OUT, "wb"))
file:write(ok and "1" or "0", tostring(text))
file:close()
