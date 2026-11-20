--[[
  Probe evidence 编码确定性夹具。

  加载真实的 staging/SVApiSurfaceProbe.lua，取出它自己的 json.stringify，
  对**插入顺序不同但语义等价**的 capture 形状数据编码两次，输出到 stdout 供 Node
  比对字节与合法性。

  为什么不整脚本跑一遍 main()：main 会枚举真实 SV API 表面并写盘，这里要验证的是
  编码规则本身（键排序 => 跨 capture 可逐字节比对），把探针主流程连同 mock SV 一起
  拉起来只会让断言依赖一大堆与编码无关的宿主替身。因此用 setfenv 风格的手法：
  在受控环境里 dofile，拿到脚本定义的 json 表。

  运行：lua probe_json_harness.lua <path-to-SVApiSurfaceProbe.lua>
]]

local probePath = assert(arg[1], "pass SVApiSurfaceProbe.lua as arg 1")

-- 探针在顶层调用 getClientInfo 之外不做副作用；但它引用 SV 全局，且末尾没有自动
-- 执行 main()。提供最小 SV 替身以保证 dofile 不炸。
SV = {
  finish = function() end,
  showMessageBox = function() end,
  getHostInfo = function() return { hostVersion = "test", hostVersionNumber = 0x020000 } end,
  getProject = function() return nil end,
  QUARTER = 705600000,
}

-- 拦截写盘：确保这个夹具永远不会落文件。
local realOpen = io.open
io.open = function(...) error("probe harness must not touch the filesystem", 2) end

local chunk = assert(loadfile(probePath))
chunk()

io.open = realOpen

-- 探针的 json 是文件级 local（`local json = {}`，随后 `function json.stringify`），
-- 因此它是 main() 的一个上值。这样取到的就是被测脚本自己的编码器，不是副本。
local encode = nil
local function reachJson(fn)
  if type(fn) ~= "function" then return nil end
  local index = 1
  while true do
    local name, value = debug.getupvalue(fn, index)
    if name == nil then return nil end
    if name == "json" and type(value) == "table" and type(value.stringify) == "function" then
      return value.stringify
    end
    index = index + 1
  end
end
encode = reachJson(main) or reachJson(getClientInfo)
assert(encode, "could not reach the probe's json.stringify")

-- capture 形状：与真实 capture 同构（host / probe / classes / semanticProbes），
-- 但两份的键插入顺序刻意相反。
local function captureA()
  local host = {}
  host.version = "2.2.1"
  host.platform = "win32"
  host.versionNumber = 131585
  local probe = {}
  probe.version = 2
  probe.readOnly = true
  local classes = {}
  classes[1] = { name = "Note", members = { "getPitch", "setPitch" } }
  classes[2] = { name = "Project", members = { "getFileName" } }
  local capture = {}
  capture.host = host
  capture.probe = probe
  capture.classes = classes
  capture.semanticProbes = { { key = "a", status = "confirmed" } }
  return capture
end

local function captureB()
  -- 完全相反的插入顺序，语义等价。
  local capture = {}
  capture.semanticProbes = { { status = "confirmed", key = "a" } }
  local classes = {}
  classes[2] = { members = { "getFileName" }, name = "Project" }
  classes[1] = { members = { "getPitch", "setPitch" }, name = "Note" }
  capture.classes = classes
  local probe = {}
  probe.readOnly = true
  probe.version = 2
  capture.probe = probe
  local host = {}
  host.versionNumber = 131585
  host.platform = "win32"
  host.version = "2.2.1"
  capture.host = host
  return capture
end

-- 第三份：额外插入再删除若干键，扰乱 Lua 内部哈希布局后再编码。
local function captureC()
  local capture = captureA()
  for index = 1, 40 do capture["scratch" .. index] = index end
  for index = 1, 40 do capture["scratch" .. index] = nil end
  capture.host.scratch = 1
  capture.host.scratch = nil
  return capture
end

local outputs = {
  A = encode(captureA()),
  B = encode(captureB()),
  C = encode(captureC()),
}

-- 单值编码，供 Node 校验探针声明的安全值域。
local scalars = {
  identifier = encode("getPitch"),
  dottedName = encode("Note.getPitch"),
  statusCode = encode("confirmed"),
  integer = encode(131585),
  float = encode(0.5),
  boolTrue = encode(true),
  emptyString = encode(""),
  -- 以下三项证明探针的 escapeString **不**转义剩余控制字符：
  -- 它靠"采集到的字符串只含标识符与短状态码"这一输入约束维持合法 JSON。
  -- Node 侧据此设门禁：一旦控制字符进入 capture，输出就不是合法 JSON。
  rawControl = encode("a\1b"),
  rawDel = encode("x\127y"),
  namedEscape = encode("line\nbreak\ttab\\slash\"quote"),
}

-- 本夹具的传输格式：把每段被测输出转成 hex。
--
-- 不能用 Lua 的 %q：它对控制字符写成 \1 这类十进制转义、并把换行写成反斜杠+真实换行，
-- 那些都不是合法 JSON 转义。而被测输出**本身就可能不是合法 JSON**（这正是值域门禁
-- 要证明的事），所以传输层必须与被测内容完全解耦。hex 是最钝但最安全的选择。
local function toHex(text)
  return (text:gsub(".", function(char) return string.format("%02x", string.byte(char)) end))
end

local parts = { "{" }
local first = true
local function emit(section, map)
  local keys = {}
  for key in pairs(map) do keys[#keys + 1] = key end
  table.sort(keys)
  if not first then parts[#parts + 1] = "," end
  first = false
  parts[#parts + 1] = '"' .. section .. '":{'
  for index, key in ipairs(keys) do
    if index > 1 then parts[#parts + 1] = "," end
    parts[#parts + 1] = '"' .. key .. '":"' .. toHex(map[key]) .. '"'
  end
  parts[#parts + 1] = "}"
end
emit("captures", outputs)
emit("scalars", scalars)
parts[#parts + 1] = "}"

io.write(table.concat(parts))
