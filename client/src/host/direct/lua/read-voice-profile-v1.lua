local function readVoiceV1(project, args)
  local trackCount = project:getNumTracks()
  if args.trackIndex >= trackCount then
    return captureError("TRACK_INDEX_OUT_OF_RANGE", "trackIndex " .. args.trackIndex .. " is outside 0-"
      .. math.max(0, trackCount - 1) .. " (native index " .. (args.trackIndex + 1) .. ")")
  end
  local track = project:getTrack(args.trackIndex + 1)
  if args.mode == "template" then
    local template = voiceTrackTemplate(track, trackCount)
    template.groupUuids = encodeSequence(template.groupUuids, template.groupCount)
    return { kind = "template", template = template }
  end
  local name, groupCount = track:getName(), track:getNumGroups()
  if args.groupIndex and args.groupIndex >= groupCount then
    return captureError("GROUP_INDEX_OUT_OF_RANGE", "groupIndex " .. args.groupIndex .. " is outside 0-"
      .. math.max(0, groupCount - 1) .. " (native index " .. (args.groupIndex + 1) .. ")")
  end
  local groups = {}
  local first = args.groupIndex and args.groupIndex + 1 or 1
  local last = args.groupIndex and args.groupIndex + 1 or groupCount
  for index = first, last do
    local reference = track:getGroupReference(index)
    if reference:isInstrumental() then
      groups[#groups + 1] = { index = index - 1, instrumental = true }
    else
      groups[#groups + 1] = { index = index - 1, instrumental = false,
        isMain = reference:isMain(), voice = encodeValue(reference:getVoice()) }
    end
  end
  return { kind = "profile", name = name, groupCount = groupCount, groups = encodeSequence(groups, #groups) }
end

local project = SV:getProject()
return readResult("readVoiceV1", project, readVoiceV1(project, ARGS))
