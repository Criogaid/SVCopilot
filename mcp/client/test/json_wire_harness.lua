--[[
  Bridge JSON wire 一致性夹具。

  运行真实的 staging/StartSynthVCopilotPipe.lua，通过 Windows IO PIPE 与 Node 对话。
  Node 侧负责断言，本文件只提供可观测的宿主替身：

    - echo(value)        原样回传参数，用于 ingress（Node -> Lua）验证。
                         回传前先把 Lua 侧观测到的类型/长度记下来，供 describe 读取。
    - describe()        返回上一次 echo 收到值的 Lua 侧观测结果（type、长度、键数）。
                         这样 ingress 断言看的是 Lua 真正收到什么，而不是重新
                         stringify 后的字符串。
    - emit(name)        返回一个预置的 egress 值（字符串/控制字符/Unicode/空容器/
                         tuple），由 Node 用 JSON.parse 后按语义比较。

  这里刻意不复制任何 JSON 编解码：编码由被测的 bridge 自己完成。
]]

local bridgePath = assert(arg[1], "pass StartSynthVCopilotPipe.lua as arg 1")
local QUARTER = 705600000

local scheduled = nil
local finished = false

local function makeObject(methods)
  methods.__ptr__ = "native"
  return methods
end

-- ingress 观测：记录 Lua 侧真正收到的形状，而不是回显字符串。
local lastObserved = { kind = "none" }

local function observe(value)
  local kind = type(value)
  if kind ~= "table" then
    return {
      kind = kind,
      value = kind == "number" and tostring(value) or value,
      isInteger = kind == "number" and math.type(value) == "integer" or false,
    }
  end
  local arrayLength = #value
  local keyCount = 0
  local keys = {}
  for key in pairs(value) do
    keyCount = keyCount + 1
    keys[#keys + 1] = tostring(key)
  end
  table.sort(keys)
  return {
    kind = "table",
    arrayLength = arrayLength,
    keyCount = keyCount,
    keys = keys,
  }
end

-- egress 素材：每一项都要能被 Node JSON.parse 后按语义比较。
local EGRESS = {
  plain = "hello",
  -- 具名转义 + 裸控制字符：bridge 必须把 <0x20 写成 \u00XX，否则帧不是合法 JSON。
  control = "a\1b\31c\nd\te\\f\"g/h",
  del = "x\127y",
  bmp = "\u{3042}\u{4e2d}\u{00e9}",
  -- BMP 外字符（音符 emoji），UTF-8 四字节。
  astral = "\u{1F3B5}",
  emptyString = "",
  solidus = "a/b",
  -- 数字边界：安全整数上下限与浮点。
  maxSafe = 9007199254740991,
  minSafe = -9007199254740991,
  float = 0.1,
  negZero = -0.0,
  smallFloat = 1.5e-7,
  bigFloat = 1e21,
  zero = 0,
  negative = -42,
  boolTrue = true,
  boolFalse = false,
}

local target = makeObject({
  echo = function(_, value)
    lastObserved = observe(value)
    return value
  end,
  describe = function() return lastObserved end,
  emit = function(_, name) return EGRESS[name] end,
  -- 空容器：Lua 无法自行区分 {} 与 []，靠调用方的 resultShape 显式声明。
  emptyTable = function() return {} end,
  -- tuple：宿主惯用的定长数组返回（如 Automation 的 {blick, value}）。
  tuple = function() return { QUARTER, 0.5 } end,
  tupleList = function() return { { 0, 0.0 }, { QUARTER, 0.5 } } end,
  -- 纯数据表必须内联展开，不能变成 handle。
  nested = function()
    return { outer = { inner = { leaf = "deep" }, list = { 1, 2, 3 } }, flag = true }
  end,
  -- 特殊数字：legacy 路径降级 null，typed-v2 用 $sv:number 无损承载。
  nan = function() return 0 / 0 end,
  posInf = function() return math.huge end,
  negInf = function() return -math.huge end,
  -- 键名本身含需要转义的字符。
  oddKeys = function()
    return { ["a\nb"] = 1, ["quote\"key"] = 2, ["\u{3042}"] = 3 }
  end,
})

local project = makeObject({
  getFileName = function() return "WireProject" end,
  getNumTracks = function() return 0 end,
  getTimeAxis = function() return makeObject({}) end,
  getWire = function() return target end,
})

SV = {
  QUARTER = QUARTER,
  setTimeout = function(_, _delay, callback) scheduled = callback end,
  finish = function() finished = true end,
  showMessageBox = function() end,
  getHostInfo = function() return { hostVersion = "2.0.0", hostVersionNumber = 0x020000 } end,
  getProject = function() return project end,
  getMainEditor = function() return makeObject({}) end,
  getArrangement = function() return makeObject({}) end,
  getPlayback = function() return makeObject({ getStatus = function() return "stopped" end }) end,
  create = function(_, objectType) return makeObject({ getType = function() return objectType end }) end,
}

dofile(bridgePath)
main()

while not finished do
  assert(scheduled, "bridge stopped scheduling ticks")
  local callback = scheduled
  scheduled = nil
  callback()
end
