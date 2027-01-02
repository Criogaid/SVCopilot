-- 所有输入来自 sv_eval 的 args。只读工程，最后一次性写出采集结果。
local args = assert(SVMCP.args, "capture.lua requires args")
local function checkNames(field, names)
  assert(type(names) == "table" and names ~= SVMCP.null, field .. " must be an array")
  local seen = {}
  for i, name in pairs(names) do
    assert(type(i) == "number" and type(name) == "string" and name ~= "" and not seen[name],
      field .. " must be an array of distinct non-empty names")
    seen[name] = true
  end
end
checkNames("tracks", args.tracks)
assert(#args.tracks > 0, "tracks must contain at least one track name")
checkNames("params", args.params)
-- On 2.3.1 the first lookup of a missing vocal mode creates an empty lane.
-- Keep both lookups (sampling and metadata) off the live target.
local regular, modes = {}, {}
for _, name in ipairs(args.params) do
  if name:lower():match("^vocalmode_") then modes[name] = true
  else regular[#regular+1] = name end
end
assert(type(args.stepSeconds) == "number" and args.stepSeconds > 0, "stepSeconds must be positive")
assert(type(args.output) == "string" and args.output:lower():match("%.json$"), "output must be a .json path")
assert(args.returnUndo == nil or type(args.returnUndo) == "boolean", "returnUndo must be boolean")

local project = SV:getProject()
assert(project:getFileName() == args.path, "The open project changed")
local axis = project:getTimeAxis()
local step = SVMCP.fromSeconds(args.stepSeconds)
assert(step >= 1, "stepSeconds must span at least one blick")
assert(args.version == nil or (type(args.version) == "string" and args.version:match("%S")), "invalid capture version")
local out = {path=project:getFileName(), version=args.version, duration=project:getDuration(), step=step,
  meter=axis:getAllMeasureMarks(), tempo=axis:getAllTempoMarks(), quarter=SV.QUARTER, tracks={}, groups={}}
-- 未采样的轨道也可能开着独奏。按宿主顺序保留全部引用，包括 main 和音频轨。
for i = 1, project:getNumTracks() do
  local track = project:getTrack(i)
  local mixer, refs = track:getMixer(), {}
  for j, ref in ipairs(SVMCP.refs(track)) do
    refs[j] = {first=ref:getOnset(), last=ref:getEnd(), muted=ref:isMuted()}
  end
  out.tracks[i] = {name=track:getName(), muted=mixer:isMuted(), solo=mixer:isSolo(), refs=refs}
end
local seen = {}
local notes = 0

local function readGroup(track, ref, group, state)
  local id, offset = group:getUUID(), ref:getTimeOffset()
  local key = id .. ":" .. offset
  assert(not seen[key], "duplicate group UUID and offset: " .. key)
  seen[key] = true
  local frames = SVMCP.pitchFrames(ref, step, regular)
  local copy = next(modes) and assert(group:clone())
  local seconds = {}
  for i = 1, frames.count do seconds[i] = axis:getSecondsFromBlick((frames.frame + i - 1) * step) end
  local curves = {}
  for _, name in ipairs(args.params) do
    local curve = (modes[name] and copy or group):getParameter(name)
    local samples = frames[name]
    if modes[name] then
      samples = {}
      for i = 1, frames.count do
        samples[i] = curve:get((frames.frame + i - 1) * frames.step - offset)
      end
    end
    curves[name] = {mode=curve:getInterpolationMethod(), points=curve:getAllPoints(), samples=samples}
  end
  -- 音符用工程坐标，自动化原点保留在组内。
  local delta = group:getParameter("pitchDelta")
  local row = {
    track=track, name=group:getName(), id=id, offset=offset, pitchOffset=ref:getPitchOffset(),
    first=state.first, last=state.last, muted=state.muted,
    voice=ref:getVoice(), vocalModeInherited=SVMCP.getVocalModeInherited(ref),
    frame=frames.frame, step=frames.step, count=frames.count, f0=frames.f0, seconds=seconds, curves=curves,
    controls=group:getNumPitchControls(), mode=delta:getInterpolationMethod(), points=delta:getAllPoints(),
    samples=frames.pitchDelta, tension=group:getParameter("tension"):getAllPoints(), notes={}
  }
  local ph = SV:getPhonemesForGroup(ref)
  local attrs = SV:getComputedAttributesForGroup(ref)
  local count = group:getNumNotes()
  assert(#ph == count and #attrs == count, "incomplete note data for " .. key)
  for i = 1, count do
    local n = group:getNote(i)
    row.notes[i] = {
      onset=n:getOnset()+offset, duration=n:getDuration(), pitch=n:getPitch()+row.pitchOffset,
      startSeconds=axis:getSecondsFromBlick(n:getOnset()+offset), endSeconds=axis:getSecondsFromBlick(n:getEnd()+offset),
      detune=n:getDetune(), lyrics=n:getLyrics(), attr=n:getAttributes(), override=n:getPhonemes(), phonemes=ph[i], computed=attrs[i],
      auto=n:getPitchAutoMode(), type=n:getMusicalType(), delta0=delta:get(n:getOnset())
    }
  end
  notes = notes + count
  out.groups[#out.groups+1] = row
end

for _, name in ipairs(args.tracks) do
  local track, index = SVMCP.track(name)
  for j, ref in ipairs(SVMCP.refs(track)) do
    if ref:isMain() and not ref:isInstrumental() then
      out.tracks[index].mainVoice = ref:getVoice()
    elseif not ref:isInstrumental() then
      local group = ref:getTarget()
      if group:getNumNotes() > 0 then readGroup(name, ref, group, out.tracks[index].refs[j]) end
    end
  end
end
assert(#out.groups > 0, "No sung groups in these tracks")
local existing = io.open(args.output, "rb")
if existing then existing:close(); error("Capture destination already exists") end
-- 只向马上配对音素的调用方返回这次事务位置。分组文件可跨会话使用，不保存撤销历史。
return {groups=#out.groups, notes=notes, bytes=SVMCP.writeJson(args.output, out),
        undo=args.returnUndo and SVMCP.undoState or nil}
