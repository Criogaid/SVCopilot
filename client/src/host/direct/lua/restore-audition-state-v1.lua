local function restoreAuditionV1(args)
  local project, playback = SV:getProject(), SV:getPlayback()
  local ready, before, rejection, targets = pcall(function()
    local stale = uiCheckProject(project, args.project)
    if stale then return nil, stale end
    if args.project.fileName == "" and #args.project.mainGroups == 0 then
      return nil, uiReject("STALE_CONTEXT", "the recovery project cannot be identified")
    end
    local mixers = {}
    if args.restoreState then
      for index, change in ipairs(args.mixerChanges) do
        if not auditionCheckMixerIdentity(args.project, change.trackIndex) then
          return nil, uiReject("STALE_CONTEXT", "cannot identify recovery mixer track " .. change.trackIndex .. " uniquely")
        end
        mixers[index] = project:getTrack(change.trackIndex + 1):getMixer()
      end
    end
    return auditionPlayback(playback), nil, mixers
  end)
  if not ready then return uiReject("HOST_CALL_FAILED", tostring(before)) end
  if not before then return rejection end

  local ok, result = pcall(function()
    playback:stop()
    local stoppedStatus = playback:getStatus()
    local report = { status = "verified", observedBeforeStop = before, stoppedStatus = stoppedStatus }
    if not args.restoreState or stoppedStatus ~= "stopped" then return report end
    local restoration = {}
    for index, change in ipairs(args.mixerChanges) do
      local mixer = targets[index]
      local observed = mixer:isSolo()
      local matching = observed == change.setValue
      if matching and change.previousValue ~= change.setValue then mixer:setSolo(change.previousValue) end
      local after = mixer:isSolo()
      restoration[index] = { trackIndex = change.trackIndex, field = "solo", auditionValue = change.setValue,
        previousValue = change.previousValue, observedBeforeRestore = observed, observedAfterRestore = after,
        restored = matching and after == change.previousValue, reason = not matching and "user_modified" or nil }
    end
    playback:seek(args.savedPlayheadSeconds)
    local playhead = playback:getPlayhead()
    local expectedStatus = args.preserveObservedStop and before.playbackStatus == "stopped" and "stopped" or args.savedStatus
    report.restored = { playheadSeconds = playhead, playbackStatus = auditionResume(playback, expectedStatus),
      restoration = encodeSequence(restoration, #restoration) }
    return report
  end)
  if ok then return result end
  return { status = "partial", error = { code = "HOST_CALL_FAILED", message = tostring(result) } }
end

return uiWriteResult("restoreAuditionV1", restoreAuditionV1(decodeLiteral(ARGS)))
