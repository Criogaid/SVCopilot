local function readField(note, field)
  local value = note[NOTE_FIELDS[field].getter](note)
  if value == nil then return NIL end
  return value
end

local function evidence(index, field, value)
  return { note = index, field = field, value = value == NIL and NIL or encodeValue(value) }
end

local function tolerance(field)
  local kind = NOTE_FIELDS[field].kind
  return (kind == "attributes" or kind == "finiteNumber") and NOTE_FLOAT_TOLERANCE or 0
end

local function prepare(project)
  local function stale()
    return nil, captureError("STALE_CONTEXT", "the live note edit facts changed before commit")
  end
  local projectIdentity = projectWitness(project)
  if #projectIdentity.mainGroups == 0 or not sameValue(projectIdentity, ARGS.project, 0) then
    local rejection = captureError("STALE_CONTEXT", "the project changed before commit")
    rejection.reason = "project_changed"
    return nil, rejection
  end
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return nil, reference end
  local group = captureGroupWitness(reference, target)
  if not sameValue(group, ARGS.group, 0)
    or not sameValue(scanOccurrences(project, group.targetGroupUuid), ARGS.occurrences, 0) then return stale() end

  local notes, originals = {}, {}
  for _, expected in ipairs(ARGS.notes) do
    local index = expected.indexInGroup
    if index >= group.noteCount then return stale() end
    local note = target:getNote(index + 1)
    local current = captureNote(note)
    if expected.attributes ~= nil then
      current.attributes = readField(note, "attributes")
      expected.attributes = decodeObservedValue(expected.attributes)
    end
    if not sameValue(current, expected, 0) then return stale() end
    notes[index], originals[index] = note, current
  end

  local journal = {}
  for _, write in ipairs(ARGS.writes) do
    local index, field = write.note, write.field
    local note = assert(notes[index])
    local setter = note[NOTE_FIELDS[field].setter]
    local before = originals[index][field]
    local inverse = before
    local after = write.value
    if field == "attributes" then
      inverse = {}
      if before ~= NIL then
        for key in pairs(after) do inverse[key] = before[key] end
      end
    end
    journal[#journal + 1] = {
      apply = function() setter(note, after) end,
      restore = function()
        if inverse == NIL then setter(note, nil) else setter(note, inverse) end
      end,
      readRestored = function()
        local value = readField(note, field)
        return evidence(index, field, value), sameValue(value, before, tolerance(field))
      end,
    }
  end

  return { journal = journal, verify = function()
    local observed, passed = {}, true
    for _, item in ipairs(ARGS.verify) do
      local note = assert(notes[item.note])
      local value = readField(note, item.field)
      local observedField = evidence(item.note, item.field, value)
      local expected = item.field == "attributes" and decodeObservedValue(item.value) or item.value
      observedField.matches = sameValue(value, expected, tolerance(item.field))
      passed = passed and observedField.matches
      observed[#observed + 1] = observedField
    end
    return observed, passed
  end }
end

ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
return { version = 1, program = "commitNotePatchV1", kind = "write",
  data = runTransaction(project, ARGS.atomic, function() return prepare(project) end) }
