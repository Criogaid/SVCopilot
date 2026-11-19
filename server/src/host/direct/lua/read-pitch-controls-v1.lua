local function readPitchControlsV1(project)
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return reference end
  local group = captureGroupWitness(reference, target)
  if group.targetGroupUuid ~= ARGS.expectedUuid then
    return captureError("STALE_CONTEXT", "the target note group changed after snapshot capture")
  end
  local controls, notes, occurrences = {}, {}, {}
  if not ARGS.sampleOnly then
    controls = pitchFacts(target, PITCH_LIMITS.controlsPerGroup)
    if not controls then return captureError("SNAPSHOT_PITCH_CONTROL_LIMIT_REACHED", "the group exceeds the pitch-control capture limit") end
    notes = pitchNotes(target, ARGS.indices)
    if not notes then return captureError("STALE_CONTEXT", "an anchored note no longer exists") end
    occurrences = scanOccurrences(project, group.targetGroupUuid)
  end
  local result = { group = group, controls = controls, notes = notes, occurrences = occurrences,
    onsetBlick = reference:getOnset(), endBlick = reference:getEnd() }
  local sampling = ARGS.sampling
  if sampling then
    local values = SV:getComputedPitchForGroup(reference, sampling.startBlick, sampling.intervalBlick, sampling.frames)
    result.sampled = captureSequence(values or {}, sampling.frames)
  end
  return result
end

local project = SV:getProject()
return readResult("readPitchControlsV1", project, readPitchControlsV1(project))
