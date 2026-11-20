local function cloneSharing(project, cloneTrackIndex)
  local cloneOccurrences, counts, inside = {}, {}, {}
  for trackIndex = 1, project:getNumTracks() do
    local track = project:getTrack(trackIndex)
    for groupIndex = 1, track:getNumGroups() do
      local reference = track:getGroupReference(groupIndex)
      if not reference:isInstrumental() then
        local uuid = reference:getTarget():getUUID()
        counts[uuid] = (counts[uuid] or 0) + 1
        if trackIndex - 1 == cloneTrackIndex then
          cloneOccurrences[#cloneOccurrences + 1] = { groupIndex = groupIndex - 1, targetGroupUuid = uuid }
          inside[uuid] = (inside[uuid] or 0) + 1
        end
      end
    end
  end
  for _, entry in ipairs(cloneOccurrences) do
    local uuid = entry.targetGroupUuid
    entry.projectOccurrenceCount = counts[uuid]
    entry.sharedOutsideClone = counts[uuid] > inside[uuid]
  end
  return encodeSequence(cloneOccurrences, #cloneOccurrences)
end

local function commitCloneTrackV1(args)
  local project = SV:getProject()
  local ready, template, rejection = pcall(function()
    local stale = uiCheckProject(project, args.project)
    if stale then return nil, stale end
    local trackCount = project:getNumTracks()
    if args.trackIndex >= trackCount then
      return nil, uiReject("STALE_CONTEXT", "the template track was removed")
    end
    local track = project:getTrack(args.trackIndex + 1)
    if not sameValue(voiceTrackTemplate(track, trackCount), args.template, 0) then
      return nil, uiReject("STALE_CONTEXT", "the template track changed before it could be cloned")
    end
    project:newUndoRecord()
    return track
  end)
  if not ready then return uiReject("HOST_CALL_FAILED", tostring(template)) end
  if not template then return rejection end

  local report = { boundaries = 1 }
  local wrote, clone = pcall(function()
    local newTrack = template:clone()
    local nativeIndex = project:addTrack(newTrack)
    if type(nativeIndex) ~= "number" or nativeIndex % 1 ~= 0 or nativeIndex < 1 or nativeIndex > 9007199254740991 then
      error("Project.addTrack returned an invalid native index")
    end
    report.newTrackIndex = nativeIndex - 1
    if args.name then newTrack:setName(args.name) end
    return newTrack
  end)
  local closed, closeError = pcall(function() project:newUndoRecord() end)
  if closed then report.boundaries = 2 else report.closeError = tostring(closeError) end
  local read, readError
  if wrote then
    read, readError = pcall(function()
      report.trackCountAfter = project:getNumTracks()
      report.observedName = clone:getName()
      report.observedGroupCount = clone:getNumGroups()
    end)
  end
  if not wrote or not read then
    report.status = "partial"
    report.error = { code = "HOST_CALL_FAILED", message = tostring(wrote and readError or clone) }
    return report
  end
  local verified = report.trackCountAfter == args.template.trackCount + 1
    and report.newTrackIndex < report.trackCountAfter
    and (not args.name or report.observedName == args.name)
    and report.observedGroupCount == args.template.groupCount
  report.status = verified and "verified" or "verification_failed"
  if verified then
    local scanned, groups = pcall(cloneSharing, project, report.newTrackIndex)
    if scanned then report.sharedTargetGroups = groups else report.scanError = tostring(groups) end
  end
  return report
end

return uiWriteResult("commitCloneTrackV1", commitCloneTrackV1(decodeLiteral(ARGS)))
