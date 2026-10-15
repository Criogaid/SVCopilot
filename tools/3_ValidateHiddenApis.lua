local PROBE_NAME = "ValidateHiddenApis"
local PROBE_VERSION = 1

function getClientInfo()
  return {
    name = "3. Validate Hidden APIs (SVCopilot)",
    category = "SVCopilot Probes",
    author = "SVCopilot Reverse Engineering",
    versionNumber = 1,
    minEditorVersion = 65537
  }
end

-- ===================================================================== --
-- JSON 序列化器
-- ===================================================================== --
local function escapeString(s)
  s = s:gsub("\\", "\\\\"):gsub('"', '\\"'):gsub("\n", "\\n"):gsub("\r", "\\r"):gsub("\t", "\\t")
  return '"' .. s .. '"'
end

local function serializeJson(val, depth)
  depth = depth or 0
  if depth > 5 then return '"[max_depth]"' end
  local t = type(val)
  if t == "nil" then return "null"
  elseif t == "boolean" then return tostring(val)
  elseif t == "number" then
    if val ~= val or val == math.huge or val == -math.huge then return "null" end
    return tostring(val)
  elseif t == "string" then return escapeString(val)
  elseif t == "table" then
    local isArray = true
    local maxI = 0
    local count = 0
    for k, v in pairs(val) do
      count = count + 1
      if type(k) == "number" and k > 0 and math.floor(k) == k then
        if k > maxI then maxI = k end
      else
        isArray = false
      end
    end
    if isArray and maxI == count then
      local parts = {}
      for i = 1, maxI do table.insert(parts, serializeJson(val[i], depth + 1)) end
      return "[" .. table.concat(parts, ",") .. "]"
    else
      local parts = {}
      for k, v in pairs(val) do
        table.insert(parts, escapeString(tostring(k)) .. ":" .. serializeJson(v, depth + 1))
      end
      return "{" .. table.concat(parts, ",") .. "}"
    end
  else
    return escapeString("[" .. t .. ": " .. tostring(val) .. "]")
  end
end

local function inspectMembers(obj)
  local members = {}
  if not obj then return members end
  local mt = getmetatable(obj)
  local target = mt and mt.__index
  if type(target) == "table" then
    for k, v in pairs(target) do
      members[k] = type(v)
    end
  end
  for k, v in pairs(obj) do
    members[k] = type(v)
  end
  return members
end

-- ===================================================================== --
-- 核心验证流程
-- ===================================================================== --
function main()
  local report = {
    probe = PROBE_NAME,
    timestamp = os.time(),
    creatable = {},
    view_apis = {},
    scale_apis = {},
    mixer_apis = {},
    calc_apis = {}
  }

  -- 1. 验证 ObjectFactory 未载入文档的类名创建
  local targets = {
    "VoiceInfo", "Group", "WidgetValue", "TrackMixer",
    "PitchControlCurve", "PitchControlPoint", "NoteGroupReference"
  }
  for _, cls in ipairs(targets) do
    local ok, res = pcall(function() return SV:create(cls) end)
    if ok and res then
      report.creatable[cls] = {
        success = true,
        type = type(res),
        members = inspectMembers(res)
      }
    else
      report.creatable[cls] = { success = false, err = tostring(res) }
    end
  end

  -- 2. 验证 MainEditorView 编排导航能力
  local editor = SV:getMainEditor()
  if editor then
    local ok_cgroup, res_cgroup = pcall(function() return editor.setCurrentGroup ~= nil end)
    local ok_ctrack, res_ctrack = pcall(function() return editor.setCurrentTrack ~= nil end)
    report.view_apis.setCurrentGroup_exists = ok_cgroup and res_cgroup
    report.view_apis.setCurrentTrack_exists = ok_ctrack and res_ctrack

    -- 尝试读取当前选区或焦点
    pcall(function()
      local curTrack = editor:getCurrentTrack()
      report.view_apis.currentTrack_val = curTrack and curTrack:getIndexInParent() or nil
    end)
  end

  -- 3. 验证 NoteGroup getScale / setScale
  local ok_ng, ng = pcall(function() return SV:create("NoteGroup") end)
  if ok_ng and ng then
    local ok_gscale, gscale = pcall(function() return ng:getScale() end)
    report.scale_apis.getScale_call = ok_gscale
    report.scale_apis.getScale_val = gscale
    if ok_gscale then
      local ok_sscale = pcall(function() return ng:setScale({ root = "C", type = "natural_minor" }) end)
      report.scale_apis.setScale_call = ok_sscale
    end
  end

  -- 4. 验证 TrackMixer getFxParams / setFxParams
  local ok_tm, tm = pcall(function() return SV:create("TrackMixer") end)
  if ok_tm and tm then
    local ok_gfx, gfx = pcall(function() return tm:getFxParams() end)
    report.mixer_apis.getFxParams_call = ok_gfx
    report.mixer_apis.getFxParams_val = gfx
  end

  -- 5. 验证 SV.pitch2Freq 大小写
  local ok_p2f, f_val = pcall(function() return SV:pitch2Freq(69) end)
  report.calc_apis.pitch2Freq_call = ok_p2f
  report.calc_apis.a4_freq = f_val

  -- 写出结果
  local localAppData = os.getenv("LOCALAPPDATA") or "C:\\Users\\Kripto\\AppData\\Local"
  local outDir = localAppData .. "\\SVCopilot\\runtime"
  local outFile = outDir .. "\\validate-hidden-apis-result.json"

  local f = io.open(outFile, "w")
  if f then
    f:write(serializeJson(report))
    f:close()
    if SV and SV.showMessageBox then
      SV:showMessageBox("SVCopilot Hidden API Validator",
        "隐藏 API 动态实证运行完成！\n" ..
        "VoiceInfo: " .. tostring(report.creatable.VoiceInfo and report.creatable.VoiceInfo.success) .. "\n" ..
        "Group: " .. tostring(report.creatable.Group and report.creatable.Group.success) .. "\n" ..
        "WidgetValue: " .. tostring(report.creatable.WidgetValue and report.creatable.WidgetValue.success) .. "\n" ..
        "结果已写入:\n" .. outFile)
    end
  end
end
