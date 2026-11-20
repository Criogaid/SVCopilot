local function selectedPositions(selection)
  local positions = {}
  for _, note in pairs(selection:getSelectedNotes() or {}) do
    positions[#positions + 1] = note:getIndexInParent() - 1
  end
  table.sort(positions)
  return positions
end

local function applySelectionV1(args)
  local project = SV:getProject()
  local rejection = uiCheckProject(project, args.project)
  if rejection then return rejection end
  local editor = SV:getMainEditor()
  local selection = editor:getSelection()
  local reference = editor:getCurrentGroup()
  local target = reference and not reference:isInstrumental() and reference:getTarget()
  if args.operation ~= "clear" and not target then
    return uiReject("INVALID_TARGET", "the current editor group is not a note group")
  end
  if args.expectedGroupUuid then
    local uuid = target:getUUID()
    if uuid ~= args.expectedGroupUuid then
      local report = uiReject("CURRENT_GROUP_MISMATCH",
        "the note context targets group " .. args.expectedGroupUuid .. ", but the current editor group is "
          .. uuid .. "; open the captured group and retry")
      report.expectedGroupUuid, report.observedGroupUuid = args.expectedGroupUuid, uuid
      return report
    end
  end

  local positions, boundNotes = args.positions, {}
  if args.operation ~= "clear" then
    local count = target:getNumNotes()
    for index, position in ipairs(positions) do
      if position >= count then
        return uiReject("NOTE_INDEX_OUT_OF_RANGE", "note index " .. position .. " is outside the current group's "
          .. count .. " note(s); the group changed after the snapshot — re-snapshot and retry")
      end
      boundNotes[index] = assert(target:getNote(position + 1), "missing note")
    end
  end

  local before = selectedPositions(selection)
  local results = {}
  if args.operation == "clear" or args.operation == "select" then
    local result = selection:clearNotes()
    results[#results + 1] = { action = "clearNotes", hostReturn = encodeValue(result) }
  end
  for index, note in ipairs(boundNotes) do
    local action, result
    if args.operation == "remove" then
      action, result = "unselectNote", selection:unselectNote(note)
    else
      action, result = "selectNote", selection:selectNote(note)
    end
    results[#results + 1] = { action = action, indexInGroup = positions[index], hostReturn = encodeValue(result) }
  end

  local after = selectedPositions(selection)
  local notes = {}
  for index, position in ipairs(after) do
    local note = target:getNote(position + 1)
    notes[index] = { indexInGroup = position, lyrics = note:getLyrics(), pitch = note:getPitch(),
      onsetBlick = note:getOnset(), durationBlick = note:getDuration() }
  end
  return { status = "verified", before = encodeSequence(before, #before), after = encodeSequence(after, #after),
    hostResults = encodeSequence(results, #results), notes = encodeSequence(notes, #notes) }
end

return uiWriteResult("applySelectionV1", applySelectionV1(decodeLiteral(ARGS)))
