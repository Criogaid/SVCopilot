local function resolveVocalTarget(project, path)
  if path.trackIndex >= project:getNumTracks() then return nil, captureError("STALE_CONTEXT", "the target track is missing") end
  local track = project:getTrack(path.trackIndex + 1)
  if path.groupIndex >= track:getNumGroups() then return nil, captureError("STALE_CONTEXT", "the target group is missing") end
  local reference = track:getGroupReference(path.groupIndex + 1)
  if reference:isInstrumental() then return nil, captureError("INVALID_TARGET", "instrumental occurrences cannot be edited as note groups") end
  return reference:getTarget(), reference
end

local function captureGroupWitness(reference, target)
  return { targetGroupUuid = target:getUUID(), timeOffsetBlick = reference:getTimeOffset(),
    pitchOffsetSemitone = reference:getPitchOffset(), noteCount = target:getNumNotes() }
end

local function scanOccurrences(project, uuid)
  local occurrences = {}
  for i = 1, project:getNumTracks() do
    local track = project:getTrack(i)
    for j = 1, track:getNumGroups() do
      local reference = track:getGroupReference(j)
      if not reference:isInstrumental() and reference:getTarget():getUUID() == uuid then
        occurrences[#occurrences + 1] = { trackIndex = i - 1, groupIndex = j - 1,
          timeOffsetBlick = reference:getTimeOffset(), pitchOffsetSemitone = reference:getPitchOffset() }
      end
    end
  end
  return occurrences
end
