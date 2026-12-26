-- 由 sv_lua.c 拼在 `local SOURCE, OUT, ARGS, INHERITED, FILTER = ...` 之后执行。
-- FILTER 为 true 时只向 SOURCE 暴露调音相关的 SV 方法（见下方“调音 API 过滤”）。
-- ARGS 是 sv_eval 的 "args" 的 JSON 文本（或 nil），解码后放进 SVMCP.args。
-- INHERITED 是 DLL 在脚本开始前读出的每个组引用的 vocalModeInherited，"轨道 组 0/1" 每行一条（或 nil）。
-- 编译并运行 SOURCE，把结果写进 OUT：第一个字节是 "1"（成功，后面是 JSON）或 "0"（失败，后面是错误文本）。
-- 宿主脚本环境没有可供 DLL 读取返回值的稳定接口，所以结果经由这个文件交回。

local function fail(message) error(message, 0) end

-- 宿主的 io.open 按系统 ANSI 代码页解释路径，而脚本里的路径都是 UTF-8，中文和日文目录会打不开。
-- 所以让脚本的 io.open 只在打开文件的那一刻把字符区域切到 UTF-8，随后立即恢复。
-- OUT 是 DLL 给出的 ANSI 路径，由 open_ansi 打开。
local open_ansi, setlocale = io.open, os.setlocale
function io.open(...)
  local previous = setlocale(nil, "ctype")
  local switched = setlocale(".UTF8", "ctype")
  local result = table.pack(pcall(open_ansi, ...))
  if switched then setlocale(previous, "ctype") end
  if not result[1] then error(result[2], 2) end
  return table.unpack(result, 2, result.n)
end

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
-- 路径是 UTF-8，经上面替换过的 io.open 打开。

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

-- ---- 宿主计算音高：按工程零点对齐的网格采样 ----

-- 引用 ref 覆盖范围内、以工程 0 为原点、间隔 step blick 的网格上的宿主计算音高（MIDI，无音高的帧为 0）。
-- 第 i 个值对应工程位置 (frame + i - 1) * step，不同组、不同版本的同一帧号就是同一时刻，可以逐帧配对。
-- params 可选，是曲线名列表（如 {"pitchDelta", "loudness"}）：在同一网格上取各曲线的值（内部减去组偏移）。
function SVMCP.pitchFrames(ref, step, params)
  local fn = "SVMCP.pitchFrames(ref, step, params)"
  local kind = type(ref)
  local valid = (kind == "userdata" or kind == "table")
    and pcall(function() return ref:getTarget():getName(), ref:getOnset(), ref:getEnd(), ref:getTimeOffset() end)
  if not valid then fail(fn .. ": ref must be a NoteGroupReference") end
  check_number(fn, step)
  step = math.floor(step + 0.5)
  if step < 1 then fail(fn .. ": step must be at least 1 blick") end
  if params ~= nil then
    if type(params) ~= "table" then fail(fn .. ": params must be a list of parameter names") end
    local keys = 0
    for _ in pairs(params) do keys = keys + 1 end
    if keys ~= #params then fail(fn .. ": params must be a list of parameter names, such as {\"pitchDelta\"}") end
    for _, name in ipairs(params) do
      if type(name) ~= "string" then fail(fn .. ": params must be a list of parameter names") end
    end
  end
  local first = math.floor(ref:getOnset() / step)
  local count = math.ceil(ref:getEnd() / step) - first
  local out = { frame = first, step = step, count = math.max(count, 0), f0 = {} }
  if count <= 0 then return out end
  local group = ref:getTarget()
  local f0 = SV:getComputedPitchForGroup(ref, first * step, step, count)
  if type(f0) ~= "table" or #f0 ~= count then
    fail(string.format("SVMCP.pitchFrames: the host returned %d of %d frames for group %q; it may not have computed "
      .. "this group yet (for example right after the project was opened); try again", type(f0) == "table" and #f0 or 0,
      count, group:getName()))
  end
  out.f0 = f0
  local offset = ref:getTimeOffset()
  for _, name in ipairs(params or {}) do
    local ok, curve = pcall(function() return group:getParameter(name) end)
    if not ok or not curve then fail("SVMCP.pitchFrames: group " .. string.format("%q", group:getName())
      .. " has no parameter " .. string.format("%q", name)) end
    local values = {}
    for i = 1, count do values[i] = curve:get((first + i - 1) * step - offset) end
    out[name] = values
  end
  return out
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
local inherited_at_start

local function snapshot_inherited()
  if not INHERITED then return nil end
  local flags = {}
  for ti, gi, flag in INHERITED:gmatch("(%d+) (%d+) ([01])") do flags[ti .. " " .. gi] = flag == "1" end
  local by_signature = {}
  local project = SV:getProject()
  for ti = 1, project:getNumTracks() do
    local track = project:getTrack(ti)
    for gi = 1, track:getNumGroups() do
      local flag = flags[ti .. " " .. gi]
      if flag ~= nil then
        local key = signature(track:getGroupReference(gi))
        local seen = by_signature[key]
        if seen == nil then by_signature[key] = flag elseif seen ~= flag then by_signature[key] = "ambiguous" end
      end
    end
  end
  return by_signature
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

-- ---- 调音 API 过滤：sv_eval 的脚本只看得到调音相关的 SV 方法 ----
-- FILTER 为 true 时（sv_eval，且宿主未设 SVMCP_FULL_API=1），脚本拿到的每个宿主对象只保留原始字段 __ptr__
-- 与 isMemoryManaged（宿主靠它们识别对象和所有权），允许的方法挪进元表 __index，其余方法（混音台、播放控制、
-- 视图导航、对话框、剪贴板、回调等）既遍历不到也调用不到。宿主对象表里不能放 Lua 函数（宿主转换参数时
-- 会报 "invalid key to 'next'"），所以方法放在元表里。debug、package、require 一并移除，否则能取回原方法。
-- 这是让模型专注调音的护栏，不是安全边界：io 与 os 仍可用。

-- 允许的方法名（跨类型取并集）。宿主对象只能经由这些方法得到，没有列出的方法一律隐藏，
-- 宿主升级新增的方法默认也隐藏。
local ALLOWED = {}
for name in ([[
  getParent getIndexInParent clone isMemoryManaged
  getScriptData setScriptData hasScriptData removeScriptData getScriptDataKeys clearScriptData
  getProject getMainEditor getPlayback getHostInfo create
  getComputedPitchForGroup getComputedAttributesForGroup getPhonemesForGroup
  quarter2Blick blick2Quarter seconds2Blick blick2Seconds blickRoundTo blickRoundDiv pitch2Freq freq2Pitch
  T blackKey scaleNotes scaleTypes parameterTypes
  getFileName getDuration getTimeAxis newUndoRecord getNumTracks getTrack addTrack removeTrack
  getNumNoteGroupsInLibrary getNoteGroup addNoteGroup removeNoteGroup
  getSecondsFromBlick getBlickFromSeconds getMeasureAt getAllTempoMarks getTempoMarkAt addTempoMark removeTempoMark
  getAllMeasureMarks getMeasureMarkAt getMeasureMarkAtBlick addMeasureMark removeMeasureMark
  getName setName getDisplayOrder getNumGroups getGroupReference addGroupReference removeGroupReference getMixer
  isMuted isSolo
  getTarget setTarget isMain isInstrumental getOnset getEnd getTimeOffset setTimeOffset setTimeRange
  getPitchOffset setPitchOffset getVoice setVoice
  getUUID getNumNotes getNote addNote removeNote getNumPitchControls getPitchControl addPitchControl
  removePitchControl getParameter getScale setScale
  getType getDefinition getInterpolationMethod setInterpolationMethod get getLinear getPoints getAllPoints
  add remove removeAll simplify
  setOnset setDuration getPitch setPitch getDetune setDetune getLyrics setLyrics getPhonemes setPhonemes
  getLanguageOverride setLanguageOverride getMusicalType setMusicalType getPitchAutoMode getAttributes
  setAttributes getRapAccent setRapAccent getRetakes
  getNumTakes generateTake setActiveTake deleteTake
  getPosition setPosition setPoints getValueAt isTemporary
  getCurrentTrack getCurrentGroup getSelection
  getSelectedNotes getSelectedGroups getSelectedPitchControls getSelectedPoints hasSelectedContent
  hasSelectedNotes hasSelectedGroups hasSelectedPitchControls hasUnfinishedEdits
  selectNote unselectNote clearNotes selectGroup unselectGroup clearGroups
  selectPitchControls unselectPitchControls clearPitchControls selectPoints unselectPoints clearAll
  getStatus getPlayhead
]]):gmatch("%S+") do ALLOWED[name] = true end
-- Track:getMixer 只为读静音/独奏（判断哪些轨道出声）保留；混音台上的其余方法不在 ALLOWED 里，
-- 声像、效果器、静音/独奏的写入与人声轨的增益都不可见。PlaybackControl 同理只剩 getStatus/getPlayhead。
-- 例外：只装导入音频的轨道（伴奏）可以读写增益，这两个方法由 backing_mixer 单独加上。
local BACKING_GAIN = { "getGainDecibel", "setGainDecibel" }

local CREATABLE = { Note = true, Automation = true, PitchControlPoint = true, PitchControlCurve = true,
  NoteGroup = true, NoteGroupReference = true, Track = true, TimeAxis = true }
local KEEP_RAW = { __ptr__ = true, isMemoryManaged = true }

local function install_filter()
  local REAL_SV = SV
  local hidden = setmetatable({}, { __mode = "k" })    -- 过滤后的对象 -> 它允许的原方法
  local wrappers = setmetatable({}, { __mode = "k" })  -- 原方法 -> 包装
  local shade

  local function pass(...)
    local n = select("#", ...)
    local values = table.pack(...)
    for i = 1, n do values[i] = shade(values[i], 0) end
    return table.unpack(values, 1, n)
  end

  -- 原方法只能调用一次：例如 addNote 第二次调用时音符已归宿主所有，会被拒绝。
  local function wrap(f)
    local w = wrappers[f]
    if not w then
      w = function(...) return pass(f(...)) end
      wrappers[f] = w
    end
    return w
  end

  -- 每个引用都是导入音频、没有人声组的轨道。
  local function is_backing(track)
    local methods = hidden[track]
    if not methods or not methods.getNumGroups then return false end
    local count = methods.getNumGroups(track)
    for i = 1, count do
      if not methods.getGroupReference(track, i):isInstrumental() then return false end
    end
    return count > 0
  end

  local function backing_mixer(get_mixer)
    return function(track, ...)
      local backing = is_backing(track)
      local mixer = get_mixer(track, ...)
      local gain = {}
      if backing then
        for _, name in ipairs(BACKING_GAIN) do gain[name] = rawget(mixer, name) end
      end
      mixer = shade(mixer, 0)
      for name, f in pairs(gain) do hidden[mixer][name] = f end
      return mixer
    end
  end

  local META = {
    __index = function(object, key)
      local methods = hidden[object]
      local f = methods and methods[key]
      if f ~= nil and key == "getMixer" then return backing_mixer(f) end
      if f ~= nil then return wrap(f) end
    end,
    __metatable = false,
  }

  function shade(value, depth)
    if type(value) ~= "table" or depth > 32 or hidden[value] then return value end
    if rawget(value, "__ptr__") == nil then
      -- 普通表（数组、属性表）：里面可能装着宿主对象，例如 getSelectedNotes 的结果。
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
      if ALLOWED[key] then methods[key] = rawget(value, key) end
      rawset(value, key, nil)
    end
    hidden[value] = methods
    return setmetatable(value, META)
  end

  local filtered = {}
  for key, item in pairs(REAL_SV) do
    if type(item) ~= "userdata" then
      filtered[key] = item
    elseif key == "create" then
      filtered.create = function(_, name, ...)
        if not CREATABLE[name] then
          error("SV:create(" .. string.format("%q", tostring(name)) .. ") is not available in sv_eval", 2)
        end
        return shade(item(REAL_SV, name, ...), 0)
      end
    elseif ALLOWED[key] then
      filtered[key] = function(_, ...) return pass(item(REAL_SV, ...)) end
    end
  end
  SV = filtered
  debug, require, package, dofile, loadfile = nil, nil, nil, nil, nil
end

-- 过滤开启时，“调用了不存在的方法”这类报错后面附上白名单里名字相近的方法。
-- 只从 ALLOWED 里挑，不会透露被隐藏的方法名；隐藏的方法读出来仍然是 nil。
local function edit_distance(a, b)
  local previous = {}
  for j = 0, #b do previous[j] = j end
  for i = 1, #a do
    local current = { [0] = i }
    for j = 1, #b do
      local cost = a:sub(i, i) == b:sub(j, j) and 0 or 1
      current[j] = math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
    end
    previous = current
  end
  return previous[#b]
end

local function with_method_hint(message)
  local text = tostring(message)
  if not FILTER then return text end
  local name = text:match("attempt to call a nil value %(method '([%w_]+)'%)")
    or text:match("attempt to call a nil value %(field '([%w_]+)'%)")
  if not name then return text end
  for _, gain in ipairs(BACKING_GAIN) do
    if name == gain then
      return text .. " (" .. name .. " is only available on the mixer of a track that holds nothing but imported audio)"
    end
  end
  local wanted, limit = name:lower(), math.max(2, #name // 4)
  local scored = {}
  for candidate in pairs(ALLOWED) do
    local lower = candidate:lower()
    local distance = edit_distance(wanted, lower)
    if #wanted >= 4 and #lower >= 4 and (lower:find(wanted, 1, true) or wanted:find(lower, 1, true)) then
      distance = math.min(distance, 1)
    end
    if distance <= limit then scored[#scored + 1] = { candidate, distance } end
  end
  table.sort(scored, function(x, y) return x[2] < y[2] or (x[2] == y[2] and x[1] < y[1]) end)
  local names = {}
  for i = 1, math.min(#scored, 5) do names[i] = scored[i][1] end
  if #names == 0 then
    return text .. " (" .. name .. " is not available in sv_eval; docs/sv-lua-api.md lists the methods it offers)"
  end
  return text .. " (" .. name .. " is not available in sv_eval; methods with similar names: "
    .. table.concat(names, ", ") .. ")"
end

local ok, text
local args_ok, args = true, nil
if ARGS then args_ok, args = pcall(decode, ARGS, "sv_eval args") end
SVMCP.args = args_ok and args or nil
-- Captured before execution, not a live counter or a command to undo.
SVMCP.undoState = UNDO_STATE and decode(UNDO_STATE, "undo state") or nil
if INHERITED then
  local snapshot_ok, snapshot = pcall(snapshot_inherited)
  inherited_at_start = snapshot_ok and snapshot or nil
end
if FILTER then install_filter() end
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
        local f = assert(open_ansi(OUT .. ".act", "wb"))
        f:write(act)
        f:close()
      end
    end
  else
    ok, text = false, with_method_hint(outcome[2])
  end
end

local file = assert(open_ansi(OUT, "wb"))
file:write(ok and "1" or "0", tostring(text))
file:close()
