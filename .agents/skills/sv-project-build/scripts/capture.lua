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
assert(type(args.stepSeconds) == "number" and args.stepSeconds > 0, "stepSeconds must be positive")
assert(type(args.output) == "string" and args.output:lower():match("%.json$"), "output must be a .json path")

local project = SV:getProject()
assert(project:getFileName() == args.path, "The open project changed")
local axis = project:getTimeAxis()
local step = SVMCP.fromSeconds(args.stepSeconds)
assert(step >= 1, "stepSeconds must span at least one blick")
local out = {path=project:getFileName(), duration=project:getDuration(), step=step,
  meter=axis:getAllMeasureMarks(), tempo=axis:getAllTempoMarks(), quarter=SV.QUARTER, tracks={}, groups={}}
for i = 1, project:getNumTracks() do
  local track = project:getTrack(i)
  local refs = {}
  for j, ref in ipairs(SVMCP.refs(track)) do
    refs[j] = {first=ref:getOnset(), last=ref:getEnd()}
  end
  out.tracks[i] = {name=track:getName(), refs=refs}
end
local seen = {}
local notes = 0

local function readGroup(track, ref, group, state)
  local id, offset = group:getUUID(), ref:getTimeOffset()
  local key = id .. ":" .. offset
  assert(not seen[key], "duplicate group UUID and offset: " .. key)
  seen[key] = true
  local frame = (state.first + step - 1) // step
  local stop = (state.last + step - 1) // step
  local count = math.max(1, stop - frame)
  local seconds = {}
  local localBlicks = {}
  for i = 1, count do
    local b = (frame + i - 1) * step
    seconds[i] = axis:getSecondsFromBlick(b)
    localBlicks[i] = b - offset
  end
  local curves = {}
  for _, name in ipairs(args.params) do
    local curve = group:getParameter(name)
    local samples = {}
    for i = 1, count do samples[i] = curve:get(localBlicks[i]) end
    curves[name] = {mode=curve:getInterpolationMethod(), points=curve:getAllPoints(), samples=samples}
  end
  -- 音符用工程坐标，自动化原点保留在组内。
  local delta = group:getParameter("pitchDelta")
  local deltaSamples = curves.pitchDelta and curves.pitchDelta.samples or {}
  if not curves.pitchDelta then
    for i = 1, count do deltaSamples[i] = delta:get(localBlicks[i]) end
  end
  local noteCount = group:getNumNotes()
  local ph = SV:getPhonemesForGroup(ref)
  assert(#ph == noteCount, "incomplete note data for " .. key)
  local noteRows = {}
  local noteBounds = {}
  for i = 1, noteCount do
    local n = group:getNote(i)
    local onset = n:getOnset()
    local finish = n:getEnd()
    noteBounds[i] = {onset=onset, finish=finish, pitch=n:getPitch(), lyrics=n:getLyrics()}
    noteRows[i] = {
      onset=onset + offset, duration=n:getDuration(), pitch=n:getPitch() + ref:getPitchOffset(),
      startSeconds=axis:getSecondsFromBlick(onset + offset), endSeconds=axis:getSecondsFromBlick(finish + offset),
      lyrics=n:getLyrics(), attr=n:getAttributes(), override=n:getPhonemes(), phonemes=ph[i],
      auto=n:getPitchAutoMode(), type=n:getMusicalType(), delta0=delta:get(onset)
    }
  end
  local f0 = {}
  local k = 1
  for i = 1, count do
    local lb = localBlicks[i]
    while k <= noteCount and noteBounds[k].finish <= lb do k = k + 1 end
    local nb = noteBounds[k]
    if nb and nb.onset <= lb and lb < nb.finish and nb.lyrics ~= "br" then
      f0[i] = math.max(0, nb.pitch + ref:getPitchOffset() + deltaSamples[i] / 100.0)
    else
      f0[i] = 0
    end
  end
  local row = {
    track=track, name=group:getName(), id=id, offset=offset, pitchOffset=ref:getPitchOffset(),
    first=state.first, last=state.last,
    voice=ref:getVoice(), vocalModeInherited=SVMCP.getVocalModeInherited(ref),
    frame=frame, step=step, count=count, f0=f0, seconds=seconds, curves=curves,
    mode=delta:getInterpolationMethod(), points=delta:getAllPoints(),
    samples=deltaSamples, tension=group:getParameter("tension"):getAllPoints(), notes=noteRows
  }
  notes = notes + noteCount
  out.groups[#out.groups + 1] = row
end

for _, name in ipairs(args.tracks) do
  local track, index = SVMCP.track(name)
  for j, ref in ipairs(SVMCP.refs(track)) do
    if not ref:isMain() and not ref:isInstrumental() then
      local group = ref:getTarget()
      if group:getNumNotes() > 0 then readGroup(name, ref, group, out.tracks[index].refs[j]) end
    end
  end
end
assert(#out.groups > 0, "No sung groups in these tracks")
local existing = io.open(args.output, "rb")
if existing then existing:close(); error("Capture destination already exists") end
return {groups=#out.groups, notes=notes, bytes=SVMCP.writeJson(args.output, out)}
