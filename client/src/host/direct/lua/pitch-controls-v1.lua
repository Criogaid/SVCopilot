local function currentPitchIndex(control, target)
  local read, index = pcall(function() return control:getIndexInParent() end)
  if read and type(index) == "number" and index >= 1 and index <= target:getNumPitchControls() then return index end
  return 0
end

local function setPitchPoints(control, points)
  local pairs = {}
  for index, point in ipairs(points) do pairs[index] = { point.timeFromAnchorBlick, point.pitchFromAnchorSemitone } end
  control:setPoints(pairs)
end

local function pitchNumberMatches(a, b)
  return math.abs(a - b) <= math.max(PITCH_POLICY.abs, math.abs(a) * PITCH_POLICY.rel, math.abs(b) * PITCH_POLICY.rel)
end

local function pitchFieldsMatch(expected, actual)
  if not actual or expected.kind ~= actual.kind or expected.positionBlick ~= actual.positionBlick
    or not pitchNumberMatches(expected.pitchSemitone, actual.pitchSemitone) then return false end
  if expected.kind == "curve" then
    if #expected.points ~= #actual.points then return false end
    for i, point in ipairs(expected.points) do
      local observed = actual.points[i]
      if point.timeFromAnchorBlick ~= observed.timeFromAnchorBlick
        or not pitchNumberMatches(point.pitchFromAnchorSemitone, observed.pitchFromAnchorSemitone) then return false end
    end
  end
  return true
end

local function ownership(row)
  local values = {}
  local keys = PITCH_OWNERSHIP
  for _, entry in ipairs(row.scriptData) do
    local key = entry.key
    if type(entry.value) == "string" and (key == keys.ownerKey or key == keys.controlIdKey
      or key == keys.generatorKey or key == keys.schemaVersionKey) then values[key] = entry.value end
  end
  return values
end

local function samePitchIdentity(a, b)
  return a.kind == b.kind and a.positionBlick == b.positionBlick and a.pitchSemitone == b.pitchSemitone
    and sameValue(a.points, b.points, 0) and sameValue(ownership(a), ownership(b), 0)
end

local function preparePitchControls(project)
  local args = decodeLiteral(ARGS)
  local function stale()
    return nil, captureError("STALE_CONTEXT", "the live pitch-control edit facts changed before commit")
  end
  local identity = projectWitness(project)
  if #identity.mainGroups == 0 or not sameValue(identity, args.project, 0) then
    local rejected = captureError("STALE_CONTEXT", "the project changed before commit")
    rejected.reason = "project_changed"
    return nil, rejected
  end

  local target, reference = resolveVocalTarget(project, args.path)
  if not target then return nil, reference end
  local group = captureGroupWitness(reference, target)
  local occurrences = scanOccurrences(project, group.targetGroupUuid)
  if not sameValue(group, args.group, 0) or not sameValue(occurrences, args.occurrences, 0)
    or reference:getOnset() ~= args.onsetBlick or reference:getEnd() ~= args.endBlick then return stale() end
  if #occurrences > 1 and not args.allowShared then
    return nil, captureError("SHARED_TARGET_REQUIRES_CONFIRMATION", "multiple project occurrences share this target")
  end
  local indices = {}
  for i, note in ipairs(args.notes) do indices[i] = note.indexInGroup end
  if not sameValue(pitchNotes(target, indices), args.notes, 0) then return stale() end
  local before, bound = pitchFacts(target, PITCH_LIMITS.controlsPerGroup)
  if not before or not sameValue(before, args.controls, 0) then return stale() end

  local sample = args.sampleWitness
  if sample then
    local values = SV:getComputedPitchForGroup(reference, sample.startBlick, sample.intervalBlick, sample.frames) or {}
    for i = 1, sample.frames do
      local value = values[i]
      if type(value) ~= "number" or value ~= value or math.abs(value) == math.huge then value = NIL end
      if not sameValue(value, sample.values[i], 0) then return stale() end
    end
  end

  local expectedCount, journal, objects, addedIndices = #before, {}, {}, {}
  local readLimit = PITCH_LIMITS.controlsPerGroup + PITCH_LIMITS.operationsPerRequest
  for i, write in ipairs(args.writes) do
    local definition = write.definition
    local index = write.index and write.index + 1
    local original = index and before[index]
    local control = index and bound[index]
    local apply, restore
    addedIndices[i] = -1
    if write.op == "add" then
      expectedCount = expectedCount + 1
      control = SV:create(definition.kind == "curve" and "PitchControlCurve" or "PitchControlPoint")
      control:setPosition(definition.positionBlick)
      control:setPitch(definition.pitchSemitone)
      if definition.kind == "curve" then setPitchPoints(control, definition.points) end
      for _, entry in ipairs(write.scriptData) do control:setScriptData(entry.key, entry.value) end
      local preAddCount
      apply = function()
        preAddCount = target:getNumPitchControls()
        local added = target:addPitchControl(control)
        if type(added) == "number" and added % 1 == 0
          and added >= 0 and added <= preAddCount + 1 then addedIndices[i] = added end
      end
      restore = function()
        if preAddCount and target:getNumPitchControls() ~= preAddCount then
          local liveIndex = currentPitchIndex(control, target)
          assert(liveIndex > 0, "added PitchControl cannot be safely located for removal")
          target:removePitchControl(liveIndex)
        end
      end
    elseif write.op == "delete" then
      expectedCount = expectedCount - 1
      local backup = control:clone()
      for _, entry in ipairs(original.scriptData) do
        backup:setScriptData(entry.key, control:getScriptData(entry.key))
      end
      assert(sameValue(readPitchFact(backup), original, 0), "detached PitchControl clone does not preserve the journal")
      local preRemoveCount
      apply = function()
        local liveIndex = currentPitchIndex(control, target)
        assert(liveIndex > 0, "delete target is no longer attached")
        preRemoveCount = target:getNumPitchControls()
        target:removePitchControl(liveIndex)
      end
      restore = function()
        if preRemoveCount and target:getNumPitchControls() < preRemoveCount then target:addPitchControl(backup) end
      end
    else
      apply = function()
        if write.setPosition then control:setPosition(definition.positionBlick) end
        if write.setPitch then control:setPitch(definition.pitchSemitone) end
        if write.setPoints then setPitchPoints(control, definition.points) end
      end
      restore = function()
        if write.setPosition then control:setPosition(original.positionBlick) end
        if write.setPitch then control:setPitch(original.pitchSemitone) end
        if write.setPoints then setPitchPoints(control, original.points) end
      end
    end
    objects[i] = control
    journal[i] = {
      apply = apply, restore = restore,
      readRestored = function()
        if i ~= 1 then return { index = i - 1 }, true end
        local rows = assert(pitchFacts(target, readLimit), "restored PitchControl count exceeds the read limit")
        return { index = i - 1, controls = rows }, sameValue(rows, before, 0)
      end,
    }
  end

  return { journal = journal, verify = function()
    local observed = assert(pitchFacts(target, readLimit), "committed PitchControl count exceeds the read limit")
    local passed, indexes, seen = #observed == expectedCount, {}, {}
    for i, write in ipairs(args.writes) do
      if write.op == "delete" then
        indexes[i] = 0
        for _, row in ipairs(observed) do
          if samePitchIdentity(row, before[write.index + 1]) then passed = false end
        end
      else
        indexes[i] = currentPitchIndex(objects[i], target)
        if seen[indexes[i]] then passed = false end
        seen[indexes[i]] = true
        local row = observed[indexes[i]]
        local expectedData = write.op == "add" and write.scriptData or before[write.index + 1].scriptData
        if not pitchFieldsMatch(write.definition, row) or not sameValue(row.scriptData, expectedData, 0) then passed = false end
      end
    end
    return { controls = observed, indices = indexes, addedIndices = addedIndices }, passed
  end }
end

local project = SV:getProject()
local report = runTransaction(project, true, function() return preparePitchControls(project) end)
return { version = 1, program = "commitPitchControlsV1", kind = "write", data = report }
