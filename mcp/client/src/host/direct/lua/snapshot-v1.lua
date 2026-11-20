local function trackSummary(track, index)
  return { index = index, name = track:getName(), groupCount = track:getNumGroups() }
end

local function groupSummary(reference, index, include, selection)
  local instrumental = reference:isInstrumental()
  local group = { index = index, instrumental = instrumental, isMain = reference:isMain(),
    onsetBlick = reference:getOnset(), timeOffsetBlick = reference:getTimeOffset(),
    pitchOffsetSemitone = reference:getPitchOffset(), noteCount = 0 }
  local target
  if not instrumental then
    target = reference:getTarget()
    group.name, group.uuid, group.noteCount = target:getName(), target:getUUID(), target:getNumNotes()
  end
  if include.voiceParameters then group.voiceRaw = encodeValue(reference:getVoice()) end
  if include.processing and not selection and not instrumental then
    group.phonemesRaw = captureSequence(SV:getPhonemesForGroup(reference), group.noteCount)
  end
  return group, target
end

local function projectPage(project, trackCount, include)
  local pos = ARGS.position or { trackIndex = 0, groupIndex = 0, noteIndex = 0 }
  local tracks, notes, emitted = {}, {}, 0
  while pos.trackIndex < trackCount and emitted < ARGS.limit do
    local track = project:getTrack(pos.trackIndex + 1)
    local summary = ARGS.trackSummary
    if not summary or summary.index ~= pos.trackIndex then summary = trackSummary(track, pos.trackIndex) end
    local groups = {}
    tracks[#tracks + 1] = { index = summary.index, name = summary.name, groupCount = summary.groupCount, groups = groups }
    if summary.groupCount == 0 then emitted = emitted + 1 end
    while pos.groupIndex < summary.groupCount and emitted < ARGS.limit do
      local reference = track:getGroupReference(pos.groupIndex + 1)
      local group, target = groupSummary(reference, pos.groupIndex, include)
      groups[#groups + 1] = group
      if not include.notes or group.noteCount == 0 or group.instrumental then
        emitted = emitted + 1
      else
        while pos.noteIndex < group.noteCount and emitted < ARGS.limit do
          notes[#notes + 1] = captureNote(target:getNote(pos.noteIndex + 1), pos.trackIndex, pos.groupIndex)
          pos.noteIndex, emitted = pos.noteIndex + 1, emitted + 1
        end
        if pos.noteIndex < group.noteCount then break end
      end
      pos.groupIndex, pos.noteIndex = pos.groupIndex + 1, 0
    end
    tracks[#tracks].groups = encodeSequence(groups, #groups)
    if pos.groupIndex < summary.groupCount then break end
    pos.trackIndex, pos.groupIndex, pos.noteIndex = pos.trackIndex + 1, 0, 0
  end
  return { kind = "project", trackCount = trackCount, tracks = encodeSequence(tracks, #tracks),
    notes = encodeSequence(notes, #notes), position = pos, emitted = emitted }
end

local function snapshotV1(project)
  local kind = ARGS.scope.kind
  local include = includeSet(ARGS.include)
  local trackCount = ARGS.trackCount or project:getNumTracks()
  if kind == "project" then return projectPage(project, trackCount, include) end
  local track, reference, trackIndex, groupIndex, selected
  if kind == "selection" then
    local editor = SV:getMainEditor()
    track, reference = editor:getCurrentTrack(), editor:getCurrentGroup()
    trackIndex, groupIndex = track:getIndexInParent() - 1, reference:getIndexInParent() - 1
    selected = editor:getSelection():getSelectedNotes()
  else
    trackIndex, groupIndex = ARGS.scope.trackIndex, ARGS.scope.groupIndex
    if trackIndex >= trackCount then
      return captureError("TRACK_INDEX_OUT_OF_RANGE", string.format("trackIndex %d is outside 0-%d (native index %d)",
        trackIndex, math.max(0, trackCount - 1), trackIndex + 1))
    end
    track = project:getTrack(trackIndex + 1)
    local count = track:getNumGroups()
    if groupIndex >= count then
      return captureError("GROUP_INDEX_OUT_OF_RANGE", string.format(
        "groupIndex %d is outside 0-%d for trackIndex %d (native index %d)",
        groupIndex, math.max(0, count - 1), trackIndex, groupIndex + 1))
    end
    reference = track:getGroupReference(groupIndex + 1)
  end
  local group, target = groupSummary(reference, groupIndex, include, kind == "selection")
  local notes = {}
  if selected then
    for _, note in ipairs(selected) do notes[#notes + 1] = captureNote(note) end
    if include.processing and #notes > 0 then
      group.phonemesRaw = captureSequence(SV:getPhonemesForGroup(reference), group.noteCount)
    end
  elseif include.notes and target then
    for i = 1, math.min(group.noteCount, ARGS.limit) do
      notes[i] = captureNote(target:getNote(i), trackIndex, groupIndex)
    end
  end
  return { kind = kind, trackCount = trackCount, track = trackSummary(track, trackIndex),
    group = group, notes = encodeSequence(notes, #notes) }
end

local project = SV:getProject()
return readResult("snapshotV1", project, snapshotV1(project))
