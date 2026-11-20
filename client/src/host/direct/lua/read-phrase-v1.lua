local function readPhrase(project)
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return reference end
  local group = captureGroupWitness(reference, target)
  if group.targetGroupUuid ~= ARGS.expectedUuid then
    return captureError("STALE_CONTEXT", "the target NoteGroup UUID changed after snapshot")
  end
  local notes = captureMusicalNotes(target, ARGS.indices, ARGS.attributes)
  if not notes then return captureError("STALE_CONTEXT", "a captured note no longer exists") end
  local occurrences = ARGS.scan and scanOccurrences(project, group.targetGroupUuid) or {}
  local facts = { group = group, notes = encodeSequence(notes, #notes),
    occurrences = encodeSequence(occurrences, #occurrences) }
  if ARGS.voice then facts.voice = encodeValue(reference:getVoice()) end
  return facts
end

ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
return readResult("readPhraseV1", project, readPhrase(project))
