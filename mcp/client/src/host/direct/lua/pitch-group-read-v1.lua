local function readPitchGroup(project, target, reference, group, indices, sampleOnly)
  local controls, notes, occurrences = {}, {}, {}
  if not sampleOnly then
    controls = pitchFacts(target, PITCH_LIMITS.controlsPerGroup)
    if not controls then return captureError("SNAPSHOT_PITCH_CONTROL_LIMIT_REACHED", "the group exceeds the pitch-control capture limit") end
    notes = pitchNotes(target, indices)
    if not notes then return captureError("STALE_CONTEXT", "an anchored note no longer exists") end
    occurrences = scanOccurrences(project, group.targetGroupUuid)
  end
  return { group = group, controls = controls, notes = notes, occurrences = occurrences,
    onsetBlick = reference:getOnset(), endBlick = reference:getEnd() }
end
