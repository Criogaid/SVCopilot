-- 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
local function readAutomationV1(project)
  local path = ARGS.path
  local trackCount = project:getNumTracks()
  if path.trackIndex >= trackCount then
    return captureError("TRACK_INDEX_OUT_OF_RANGE", string.format(
      "trackIndex %d is outside 0-%d (native index %d)", path.trackIndex, math.max(0, trackCount - 1), path.trackIndex + 1))
  end
  local track = project:getTrack(path.trackIndex + 1)
  local groupCount = track:getNumGroups()
  if path.groupIndex >= groupCount then
    return captureError("GROUP_INDEX_OUT_OF_RANGE", string.format(
      "groupIndex %d is outside 0-%d (native index %d)", path.groupIndex, math.max(0, groupCount - 1), path.groupIndex + 1))
  end
  local target, reference = resolveVocalTarget(project, path)
  if not target then return reference end
  local group = captureGroupWitness(reference, target)
  if ARGS.expectedUuid and group.targetGroupUuid ~= ARGS.expectedUuid then
    return captureError(ARGS.context and "STALE_CONTEXT" or "TARGET_CONFLICT",
      "the target NoteGroup UUID no longer matches the expected UUID")
  end
  if ARGS.expectedOffset and group.timeOffsetBlick ~= ARGS.expectedOffset then
    return captureError("STALE_CONTEXT", "the group reference moved after snapshot capture")
  end
  local notes = {}
  for _, index in ipairs(ARGS.indices) do
    if index >= group.noteCount then return captureError("STALE_CONTEXT", "an anchored note no longer exists") end
    notes[#notes + 1] = captureNote(target:getNote(index + 1))
  end
  local voice = ARGS.voice and reference:getVoice() or nil
  local available = automationNames(ARGS.builtinParameters, voice)
  local curves = {}
  for index, wanted in ipairs(ARGS.windows) do
    local parameter = available[wanted.parameter:lower()]
    local curve = parameter and target:getParameter(parameter)
    local row = { parameter = parameter }
    if curve then
      local metadata = automationMetadata(curve)
      local offset = wanted.absolute and group.timeOffsetBlick or 0
      local low, high = wanted.from - offset, wanted.to - offset
      assert(math.abs(low) <= 9007199254740991 and math.abs(high) <= 9007199254740991, "Invalid Automation window")
      local window = captureAutomationWindow(curve, low, high, ARGS.maxPoints, metadata.method, ARGS.edit)
      local samples = captureAutomationSamples(curve, wanted.baseline)
      row.metadata = encodeValue(metadata)
      row.window = { points = encodeSequence(window.points, #window.points),
        support = encodeSequence(window.support, #window.support), nextFromBlick = window.nextFromBlick }
      row.samples = encodeSequence(samples, #wanted.baseline)
    end
    curves[index] = row
  end
  local occurrences = ARGS.scan and scanOccurrences(project, group.targetGroupUuid) or {}
  return { group = group, onsetBlick = reference:getOnset(), voice = encodeValue(voice),
    notes = encodeSequence(notes, #notes), occurrences = encodeSequence(occurrences, #occurrences),
    time = ARGS.time and encodeValue(captureAutomationTime(project, ARGS.time)) or nil,
    curves = encodeSequence(curves, #curves) }
end

local project = SV:getProject()
ARGS = decodeLiteral(ARGS)
return readResult("readAutomationV1", project, readAutomationV1(project))
