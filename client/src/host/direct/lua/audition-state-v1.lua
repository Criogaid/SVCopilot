local function auditionPlayback(playback)
  local status, seconds = playback:getStatus(), playback:getPlayhead()
  assert(status == "stopped" or status == "playing" or status == "looping", "unrecognized playback status")
  assert(type(seconds) == "number" and seconds >= 0 and seconds < math.huge, "invalid playback position")
  return { playbackStatus = status, playheadSeconds = seconds }
end

local function auditionCheckMixerIdentity(identity, trackIndex)
  local uuid
  for _, group in ipairs(identity.mainGroups) do
    if group.trackIndex == trackIndex then uuid = group.uuid end
  end
  if not uuid then return false end
  local count = 0
  for _, group in ipairs(identity.mainGroups) do
    if group.uuid == uuid then count = count + 1 end
  end
  return count == 1
end

local function auditionPrepare(project, identity, playback, args)
  if identity.fileName == "" and #identity.mainGroups == 0 then
    return nil, captureError("STALE_CONTEXT", "the unsaved project has no identifiable main group")
  end
  local facts = auditionPlayback(playback)
  local axis = project:getTimeAxis()
  facts.fromSeconds = axis:getSecondsFromBlick(args.fromBlick)
  facts.toSeconds = axis:getSecondsFromBlick(args.toBlick)
  facts.mixerChanges = {}
  local mixers, trackCount = {}, project:getNumTracks()
  for index, trackIndex in ipairs(args.soloTrackIndices) do
    if trackIndex >= trackCount then
      return nil, captureError("TRACK_INDEX_OUT_OF_RANGE", "trackIndex " .. trackIndex .. " is outside 0-"
        .. math.max(0, trackCount - 1) .. " (native index " .. (trackIndex + 1) .. ")")
    end
    if not auditionCheckMixerIdentity(identity, trackIndex) then
      return nil, captureError("STALE_CONTEXT", "cannot identify audition mixer track " .. trackIndex .. " uniquely")
    end
    local mixer = project:getTrack(trackIndex + 1):getMixer()
    mixers[index] = mixer
    local previous = mixer:isSolo()
    assert(type(previous) == "boolean", "invalid mixer solo state")
    facts.mixerChanges[index] = { trackIndex = trackIndex, field = "solo", previousValue = previous, setValue = true }
  end
  return facts, nil, mixers
end

local function auditionNear(observed, expected)
  return math.abs(observed - expected) <= PLAYHEAD_EPSILON_SECONDS
end

local function auditionResume(playback, expected)
  if expected ~= "stopped" then playback:play() end
  return playback:getStatus()
end
