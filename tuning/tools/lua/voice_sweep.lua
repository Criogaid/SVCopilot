-- 在空白工程里排好声库扫描：每条轨唱同一句，每组换一项设置。由 tools/voice_sweep.py 分两次调用。
-- 第一次 args = {names={...}}，建好并命名各轨，由调用者给轨道设歌手。
-- 第二次 args 是扫描计划，时间单位为四分音符，返回各组设置的回读值。
local args = assert(SVMCP.args, "voice_sweep.lua requires args")
local project = SV:getProject()
assert(project:getNumNoteGroupsInLibrary() == 0, "The project must be blank")
project:newUndoRecord()
if args.names then
  assert(project:getNumTracks() == 1, "The project must be blank")
  for i, name in ipairs(args.names) do
    local track = project:getTrack(1)
    if i > 1 then
      track = SV:create("Track")
      project:addTrack(track)
    end
    track:setName(name)
  end
  return project:getNumTracks()
end

local axis = project:getTimeAxis()
axis:removeTempoMark(0)
axis:addTempoMark(0, args.bpm)
local out = {}
for t, plan in ipairs(args.tracks) do
  local track = SVMCP.track(plan.name)
  local rows = {}
  for i, setting in ipairs(plan.settings) do
    local group = SV:create("NoteGroup")
    group:setName(setting.id)
    for _, n in ipairs(plan.phrase) do
      local note = SV:create("Note")
      note:setTimeRange(SVMCP.beats(n.onset), SVMCP.beats(n.duration))
      note:setPitch(n.pitch)
      note:setLyrics(n.lyrics)
      group:addNote(note)
    end
    project:addNoteGroup(group)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    ref:setTimeOffset(SVMCP.beats(args.lead + (i - 1) * plan.length))
    track:addGroupReference(ref)
    local voice = setting.voice
    if next(setting.modes) then voice.vocalModeParams = setting.modes end
    if next(voice) then ref:setVoice(voice) end
    if next(setting.modes) then SVMCP.setVocalModeInherited(ref, false) end
    local curves = {}
    for name, value in pairs(setting.curves) do
      local curve = group:getParameter(name)
      curve:add(0, value)
      curves[name] = curve:get(SVMCP.beats(plan.length))
    end
    rows[i] = {voice = ref:getVoice(), curves = curves}
  end
  out[t] = rows
end
return out
