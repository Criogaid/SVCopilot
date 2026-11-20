local function musicalNoteField(note, field)
  local value = note[NOTE_FIELDS[field].getter](note)
  if value == nil then return NIL end
  return value
end

local function musicalNoteState(note)
  local state = captureNote(note)
  state.attributes = musicalNoteField(note, "attributes")
  return state
end

local function musicalNoteStates(group)
  local states = {}
  for index = 1, group:getNumNotes() do
    states[index] = musicalNoteState(group:getNote(index))
  end
  return states
end

local function captureMusicalNotes(target, indices, attributes)
  local notes = {}
  for _, index in ipairs(indices) do
    if index >= target:getNumNotes() then return nil end
    local note = target:getNote(index + 1)
    local row = captureNote(note)
    if attributes[tostring(index)] then row.attributes = encodeValue(note:getAttributes()) end
    notes[#notes + 1] = row
  end
  return notes
end

local function bindMusicalTarget(project)
  local function stale()
    return nil, captureError("STALE_CONTEXT", "the musical target changed before the operation")
  end
  local witness = projectWitness(project)
  if #witness.mainGroups == 0 or not sameValue(witness, ARGS.project, 0) then
    local rejection = captureError("STALE_CONTEXT", "the project changed before the operation")
    rejection.reason = "project_changed"
    return nil, rejection
  end
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return nil, reference end
  local group = captureGroupWitness(reference, target)
  if not sameValue(group, ARGS.group, 0) then return stale() end
  if ARGS.occurrences then
    local occurrences = scanOccurrences(project, group.targetGroupUuid)
    if not sameValue(occurrences, ARGS.occurrences, 0) then return stale() end
    if ARGS.allowShared == false and #occurrences > 1 then
      return nil, captureError("SHARED_TARGET_REQUIRES_CONFIRMATION", "the target NoteGroup has multiple project occurrences")
    end
  end
  local notes = {}
  for _, expected in ipairs(ARGS.notes) do
    local index = expected.indexInGroup
    if index >= group.noteCount then return stale() end
    local note = target:getNote(index + 1)
    local current = captureNote(note)
    if expected.attributes ~= nil then
      current.attributes = musicalNoteField(note, "attributes")
      expected.attributes = decodeObservedValue(expected.attributes)
    end
    if not sameValue(current, expected, 0) then return stale() end
    notes[index] = note
  end
  return { target = target, reference = reference, notes = notes }
end

local function musicalWriteResult(id, report)
  if report.unrestored then report.unrestored = encodeSequence(report.unrestored, #report.unrestored) end
  if report.restored then report.restored = encodeSequence(report.restored, #report.restored) end
  return { version = 1, program = id, kind = "write", data = report }
end
