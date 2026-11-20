local function readNoteEditV1(project)
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return reference end
  local group = captureGroupWitness(reference, target)
  if group.targetGroupUuid ~= ARGS.expectedUuid then
    return captureError("STALE_CONTEXT", "the target note group changed after snapshot capture")
  end
  local notes = {}
  for _, index in ipairs(ARGS.indices) do
    if index >= group.noteCount then return captureError("STALE_CONTEXT", "a captured note no longer exists") end
    local note = target:getNote(index + 1)
    local row = captureNote(note)
    if ARGS.attributes[tostring(index)] then row.attributes = encodeValue(note:getAttributes()) end
    notes[#notes + 1] = row
  end
  return { group = group, notes = notes, occurrences = scanOccurrences(project, group.targetGroupUuid) }
end

local project = SV:getProject()
return readResult("readNoteEditV1", project, readNoteEditV1(project))
