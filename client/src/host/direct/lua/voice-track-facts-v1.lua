local function voiceTrackTemplate(track, trackCount)
  local name, groupCount, groupUuids = track:getName(), track:getNumGroups(), {}
  for index = 1, groupCount do
    local reference = track:getGroupReference(index)
    groupUuids[index] = not reference:isInstrumental() and reference:getTarget():getUUID()
  end
  return { name = name, groupCount = groupCount, trackCount = trackCount, groupUuids = groupUuids }
end
