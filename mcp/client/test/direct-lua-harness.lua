assert(_VERSION == "Lua 5.4", "This harness requires Lua 5.4")
local sourceLength = assert(tonumber(io.read("*l")))
local source = assert(io.read(sourceLength))
local fixture = assert(load(io.read("*a"), "=fixture", "t"))()

local function run()
  -- 每次调用使用独立环境，禁止直接创建 Lua 全局变量。
  local env = setmetatable({ SV = fixture.newSV() }, {
    __index = _G,
    __newindex = function(_, key) error("Unexpected global: " .. key) end,
  })
  return assert(load(source, "=program", "t", env))()
end

if fixture.execute then
  fixture.execute(run)
else
  fixture.check(run())
  fixture.check(run())
  io.write("2\n")
end
