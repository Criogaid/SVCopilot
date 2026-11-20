local function observeProcessingV1(project)
  local trackIndex, groupIndex = ARGS.trackIndex + 1, ARGS.groupIndex + 1
  if trackIndex > project:getNumTracks() then return captureError("STALE_CONTEXT", "processing track is missing") end
  local track = project:getTrack(trackIndex)
  if groupIndex > track:getNumGroups() then return captureError("STALE_CONTEXT", "processing group is missing") end
  local reference = track:getGroupReference(groupIndex)
  if reference:isInstrumental() then
    return captureError("INVALID_TARGET", "instrumental groups have no computed vocal processing")
  end
  local target = reference:getTarget()
  local uuid, count = target:getUUID(), target:getNumNotes()
  if ARGS.expectedGroupUuid and uuid ~= ARGS.expectedGroupUuid then
    return captureError("STALE_CONTEXT", "the target note group changed after snapshot capture")
  end
  local values, length
  if ARGS.kind == "phonemes" then
    values = SV:getPhonemesForGroup(reference)
    length = ARGS.expectedNotes or count
  elseif ARGS.kind == "computedAttributes" then
    values = SV:getComputedAttributesForGroup(reference)
    length = ARGS.expectedNotes or count
  else
    values = SV:getComputedPitchForGroup(reference, ARGS.startBlick, ARGS.intervalBlick, ARGS.frames)
    length = ARGS.frames
  end
  return { groupUuid = uuid, noteCount = count, values = captureSequence(values, length) }
end

local project = SV:getProject()
return readResult("observeProcessingV1", project, observeProcessingV1(project))
