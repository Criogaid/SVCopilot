local function commitAuditionV1(args)
  local project, playback = SV:getProject(), SV:getPlayback()
  local ready, facts, rejection, mixers = pcall(function()
    local stale = uiCheckProject(project, args.project)
    if stale then return nil, stale end
    local live, failed, targets = auditionPrepare(project, args.project, playback, args)
    if failed then
      failed.status = "rejected"
      return nil, failed
    end
    local expected = args.expected
    if live.playbackStatus ~= expected.playbackStatus
      or (live.playbackStatus == "stopped" and not auditionNear(live.playheadSeconds, expected.playheadSeconds))
      or live.fromSeconds ~= expected.fromSeconds or live.toSeconds ~= expected.toSeconds
      or not sameValue(live.mixerChanges, expected.mixerChanges, 0) then
      return nil, uiReject("STALE_CONTEXT", "the playback, mixer, or time axis changed before audition start")
    end
    return live, nil, targets
  end)
  if not ready then return uiReject("HOST_CALL_FAILED", tostring(facts)) end
  if not facts then return rejection end

  local recovery = { version = 1, savedPlayheadSeconds = facts.playheadSeconds, savedStatus = facts.playbackStatus,
    project = { fileName = args.project.fileName, mainGroups = encodeSequence(args.project.mainGroups, #args.project.mainGroups) } }
  local changes = {}
  local function verify(condition, message)
    if not condition then error({ code = "POSTCONDITION_FAILED", message = message }, 0) end
  end
  local wrote, result = pcall(function()
    if facts.playbackStatus ~= "stopped" then
      playback:stop()
      verify(playback:getStatus() == "stopped", "playback did not stop before audition seek")
    end
    for index, change in ipairs(facts.mixerChanges) do
      changes[index] = change
      if not change.previousValue then mixers[index]:setSolo(true) end
      verify(mixers[index]:isSolo() == true, "track " .. change.trackIndex .. " did not enter solo state")
    end
    playback:seek(facts.fromSeconds)
    verify(auditionNear(playback:getPlayhead(), facts.fromSeconds), "playhead did not reach the audition start")
    if args.loop then playback:loop(facts.fromSeconds, facts.toSeconds) else playback:play() end
    local status = playback:getStatus()
    verify(status == "looping" or (not args.loop and status == "playing"),
      "audition playback did not start; observed " .. tostring(status))
    return status
  end)
  recovery.mixerChanges = encodeSequence(changes, #changes)
  if wrote then return { status = "verified", playbackStatus = result, recovery = recovery } end

  local restoration, verified = {}, true
  local function attempt(entry, restore, compare)
    local ok, observed = pcall(restore)
    entry.restored = ok and compare(observed, entry.expected)
    if ok then entry.observed = observed else entry.error = tostring(observed) end
    if not entry.restored then verified = false end
    restoration[#restoration + 1] = entry
    return entry.restored
  end
  local function equal(left, right) return left == right end
  for index, change in ipairs(changes) do
    attempt({ field = "solo", trackIndex = change.trackIndex, expected = change.previousValue }, function()
      if not change.previousValue then mixers[index]:setSolo(false) end
      return mixers[index]:isSolo()
    end, equal)
  end
  local stopped = attempt({ field = "playback", expected = "stopped" }, function()
    playback:stop()
    return playback:getStatus()
  end, equal)
  if stopped then
    attempt({ field = "playhead", expected = facts.playheadSeconds }, function()
      playback:seek(facts.playheadSeconds)
      return playback:getPlayhead()
    end, function(observed, expected) return type(observed) == "number" and auditionNear(observed, expected) end)
    attempt({ field = "playbackState", expected = facts.playbackStatus }, function()
      return auditionResume(playback, facts.playbackStatus)
    end, equal)
  end
  local failure = type(result) == "table" and result or { code = "HOST_CALL_FAILED", message = tostring(result) }
  return { status = verified and "reverted" or "restore_failed", error = failure,
    recovery = recovery, restoration = encodeSequence(restoration, #restoration) }
end

return uiWriteResult("commitAuditionV1", commitAuditionV1(decodeLiteral(ARGS)))
