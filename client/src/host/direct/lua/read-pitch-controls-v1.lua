local function readPitchControlsV1(project)
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return reference end
  local group = captureGroupWitness(reference, target)
  if group.targetGroupUuid ~= ARGS.expectedUuid then
    return captureError("STALE_CONTEXT", "the target note group changed after snapshot capture")
  end
  local result = readPitchGroup(project, target, reference, group, ARGS.indices, ARGS.sampleOnly)
  if result.error then return result end
  local sampling = ARGS.sampling
  if sampling then
    local values = SV:getComputedPitchForGroup(reference, sampling.startBlick, sampling.intervalBlick, sampling.frames)
    result.sampled = captureSequence(values or {}, sampling.frames)
  end
  return result
end

local project = SV:getProject()
return readResult("readPitchControlsV1", project, readPitchControlsV1(project))
