local function optional(object, name)
  local getter = object[name]
  if getter then return encodeValue(getter(object)) end
end

-- 宿主 TimeAxis 返回实际拍号及小节锚点。Node 再用同一组输入核对精确换算。
local function rangeBlick(point, marks, quarter)
  local measure, active, first = point.bar - 1
  for _, mark in ipairs(marks) do
    if not first or mark.position < first.position then first = mark end
    if mark.position <= measure and (not active or mark.position >= active.position) then active = mark end
  end
  active = active or first
  if not active then return nil end
  local whole = quarter * 4.0
  local denominator = point.beatDenominator * 1.0
  local barNumerator = active.numerator * whole
  local beatNumerator = (point.beatNumerator - point.beatDenominator) * whole
  local beatScale = denominator * active.denominator
  if point.beatNumerator >= (active.numerator + 1) * denominator
    or barNumerator % active.denominator ~= 0 or beatNumerator % beatScale ~= 0 then return nil end
  return active.positionBlick + (measure - active.position) * (barNumerator / active.denominator) + beatNumerator / beatScale
end

local function rangeNotes(target, offset, from, to, include, remaining)
  local rows, objects, lyrics, used = {}, {}, {}, 0
  for i = 1, target:getNumNotes() do
    local note = target:getNote(i)
    local onset, duration = note:getOnset(), note:getDuration()
    rows[i], objects[i] = { getOnset = onset, getDuration = duration }, note
    if offset + onset >= to then break end
  end
  local function readLyrics(i)
    if rows[i] and not lyrics[i] then
      rows[i].getLyrics = objects[i]:getLyrics()
      lyrics[i] = true
    end
  end
  for i, row in ipairs(rows) do
    if offset + row.getOnset + row.getDuration > from and offset + row.getOnset < to then
      if used == remaining then return nil end
      used = used + 1
      local note = objects[i]
      readLyrics(i - 1)
      readLyrics(i)
      readLyrics(i + 1)
      row.getPitch, row.getDetune = note:getPitch(), note:getDetune()
      row.getPhonemes, row.getLanguageOverride = encodeValue(note:getPhonemes()), encodeValue(note:getLanguageOverride())
      if include.attributes then row.getAttributes = encodeValue(note:getAttributes()) end
    end
  end
  return encodeSequence(rows, #rows), used
end

local function rangeAutomation(target, voice, offset, from, to, remaining)
  local curves, used = {}, 0
  local available = {}
  for _, name in ipairs(ARGS.builtinParameters) do available[name:lower()] = name end
  if type(voice) == "table" and type(voice.vocalModeParams) == "table" then
    for name in pairs(voice.vocalModeParams) do
      if type(name) == "string" then
        local parameter = "vocalMode_" .. name
        available[parameter:lower()] = parameter
      end
    end
  end
  for _, wanted in ipairs(ARGS.automationParameters) do
    local name = available[wanted:lower()]
    if name and not curves[name] then
      local curve = target:getParameter(name)
      if curve then
        local definition, typeName = curve:getDefinition(), curve:getType()
        local method = curve:getInterpolationMethod()
        local inside, before, after = {}, {}, {}
        local support = tostring(method):lower() == "cubic" and 2 or 1
        local low, high = from - offset, to - offset
        for _, point in ipairs(curve:getAllPoints()) do
          local at, value = point[1], point[2]
          if type(at) == "number" and type(value) == "number" and math.abs(at) < math.huge and math.abs(value) < math.huge then
            if at >= low and at <= high then
              inside[#inside + 1] = point
              if #inside + used > remaining then return nil, name, remaining - used end
            else
              local side = at < low and before or after
              side[#side + 1] = point
              table.sort(side, function(a, b) return a[1] < b[1] end)
              if #side > support then table.remove(side, at < low and 1 or #side) end
            end
          end
        end
        used = used + #inside
        for _, point in ipairs(before) do inside[#inside + 1] = point end
        for _, point in ipairs(after) do inside[#inside + 1] = point end
        curves[name] = { getDefinition = encodeValue(definition), getType = typeName,
          getInterpolationMethod = method, getAllPoints = captureSequence(inside, #inside) }
      end
    end
  end
  return next(curves) and curves or nil, nil, nil, used
end

local function rangeControls(target, remaining, maxPoints, ownedKeys)
  local count = target:getNumPitchControls()
  if count > remaining then
    return nil, captureError("SNAPSHOT_PITCH_CONTROL_LIMIT_REACHED", string.format(
      "the group holds %d pitch controls, exceeding the %d-control capture limit; narrow the range", count, remaining))
  end
  local rows = {}
  for i = 1, count do
    local control = target:getPitchControl(i)
    local keys = control:getScriptDataKeys()
    local shape, pointCount = pitchControlShape(control, maxPoints)
    if not shape then
      return nil, captureError("SNAPSHOT_PITCH_CONTROL_LIMIT_REACHED", string.format(
        "a pitch curve holds %d points, exceeding the %d-point capture limit", pointCount, maxPoints))
    end
    local row = { getPosition = shape.positionBlick, getPitch = shape.pitchSemitone,
      getScriptDataKeys = captureSequence(keys, #keys) }
    if shape.points then
      row.getPoints = captureSequence(shape.points, #shape.points)
    else
      row.isTemporary = optional(control, "isTemporary")
    end
    local data = {}
    for _, key in ipairs(keys) do
      if ownedKeys[key] then data[key] = encodeValue(control:getScriptData(key)) end
    end
    if next(data) then row.scriptData = data end
    rows[i] = row
  end
  return encodeSequence(rows, count), nil, count
end

local function rangeV1(project)
  local axis = project:getTimeAxis()
  local meters, tempos, quarter = axis:getAllMeasureMarks(), axis:getAllTempoMarks(), SV.QUARTER
  local from, to = rangeBlick(ARGS.from, meters, quarter), rangeBlick(ARGS.to, meters, quarter)
  local count, tracks = project:getNumTracks(), {}
  local result = { quarter = quarter, trackCount = count,
    meters = captureSequence(meters, #meters), tempos = captureSequence(tempos, #tempos) }
  local function finish()
    result.tracks = encodeSequence(tracks, #tracks)
    return result
  end
  if not from or not to or to <= from then return finish() end
  local indices = ARGS.trackIndices
  if not indices then
    indices = {}
    for i = 1, count do indices[i] = i - 1 end
  end
  for _, index in ipairs(indices) do
    if index >= count then return finish() end
  end
  result.fromBlick, result.toBlick = from, to
  local include, ownedKeys = includeSet(ARGS.include), includeSet(ARGS.ownedKeys)
  local notesUsed, pointsUsed, controlsUsed, framesUsed = 0, 0, 0, 0
  for _, index in ipairs(indices) do
    local track = project:getTrack(index + 1)
    local row = { index = index, getName = track:getName(), getNumGroups = track:getNumGroups() }
    if include.mixer then
      local mixer = track:getMixer()
      row.mixer = { getGainDecibel = mixer:getGainDecibel(), getPan = mixer:getPan(),
        isMuted = mixer:isMuted(), isSolo = mixer:isSolo(), getFxParams = optional(mixer, "getFxParams") }
    end
    local groups, overlapping = {}, {}
    for i = 1, row.getNumGroups do
      local reference = track:getGroupReference(i)
      local onset, ending = reference:getOnset(), reference:getEnd()
      groups[i] = { getOnset = onset, getEnd = ending }
      if ending > from and onset < to then overlapping[#overlapping + 1] = { i = i, reference = reference, onset = onset } end
    end
    table.sort(overlapping, function(a, b) return a.onset < b.onset or (a.onset == b.onset and a.i < b.i) end)
    for _, item in ipairs(overlapping) do
      local reference, group = item.reference, groups[item.i]
      group.isInstrumental, group.isMain = reference:isInstrumental(), reference:isMain()
      group.getTimeOffset, group.getPitchOffset = reference:getTimeOffset(), reference:getPitchOffset()
      if not group.isInstrumental then
        local target = reference:getTarget()
        local noteCount = target:getNumNotes()
        local data = { getName = target:getName(), getUUID = target:getUUID(), getNumNotes = noteCount }
        group.target = data
        local voice
        if include.voiceParameters or include.automation then
          voice = reference:getVoice()
          group.getVoice = encodeValue(voice)
        end
        if include.notes then data.getScale = optional(target, "getScale") end
        if include.notes or include.attributes then
          local notes, used = rangeNotes(target, group.getTimeOffset, from, to, include, ARGS.limits.notes - notesUsed)
          if not notes then
            return captureError("SNAPSHOT_NOTE_CAPTURE_LIMIT_REACHED", string.format(
              "range contains more than %d notes; narrow the range or track list", ARGS.limits.notes))
          end
          notesUsed, data.notes = notesUsed + used, notes
        end
        if include.processing then group.phonemes = captureSequence(SV:getPhonemesForGroup(reference), noteCount) end
        if include.automation then
          local curves, exceeded, remaining, used = rangeAutomation(target, voice, group.getTimeOffset,
            from, to, ARGS.limits.automationPoints - pointsUsed)
          if exceeded then
            return captureError("SNAPSHOT_AUTOMATION_LIMIT_REACHED", string.format(
              "Automation %s exceeds the %d-point capture safety limit", exceeded, remaining))
          end
          pointsUsed, data.automation = pointsUsed + used, curves
        end
        if include.pitchControls then
          local controls, failure, used = rangeControls(target, ARGS.limits.pitchControls - controlsUsed,
            ARGS.limits.pitchControlCurvePoints, ownedKeys)
          if failure then return failure end
          controlsUsed, data.controls = controlsUsed + used, controls
        end
        if include.computedPitch then
          local sampling = ARGS.sampling
          local frames, start = sampling.frames, sampling.startBlick or from
          local interval = sampling.intervalBlick or math.max(1, math.ceil((math.max(start + 1, to) - start) / frames))
          framesUsed = framesUsed + frames
          if framesUsed > ARGS.limits.computedPitchFrames then
            return captureError("SNAPSHOT_COMPUTED_PITCH_CAPTURE_LIMIT_REACHED", string.format(
              "range requests more than %d computed-pitch frames; narrow the range, track list, or sampling", ARGS.limits.computedPitchFrames))
          end
          group.pitch = captureSequence(SV:getComputedPitchForGroup(reference, start, interval, frames), frames)
        end
      end
    end
    row.groups = encodeSequence(groups, #groups)
    tracks[#tracks + 1] = row
  end
  return finish()
end

local project = SV:getProject()
return readResult("rangeV1", project, rangeV1(project))
