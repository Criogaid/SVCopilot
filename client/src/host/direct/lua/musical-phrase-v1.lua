local function preparePhraseTarget(project)
  local bound, rejection = bindMusicalTarget(project)
  if not bound then return nil, rejection end
  if ARGS.onsetBlick and bound.reference:getOnset() ~= ARGS.onsetBlick then
    return nil, captureError("STALE_CONTEXT", "the phrase onset changed before the operation")
  end
  if ARGS.time and not sameValue(captureAutomationTime(project, ARGS.time), ARGS.time, 0) then
    return nil, captureError("STALE_CONTEXT", "the musical timebase changed before the operation")
  end
  if ARGS.voice then
    local live = bound.reference:getVoice()
    if not sameValue(live or NIL, decodeObservedValue(ARGS.voice.before), 0) then
      return nil, captureError("STALE_CONTEXT", "the occurrence voice changed before the operation")
    end
    bound.voice = live
  end
  local voiceNames
  bound.curves = {}
  for index, plan in ipairs(ARGS.plans) do
    if plan.name:lower():sub(1, 10) == "vocalmode_" then
      voiceNames = voiceNames or automationNames({}, bound.reference:getVoice())
      if voiceNames[plan.name:lower()] ~= plan.name then
        return nil, captureError("STALE_CONTEXT", "the occurrence vocal modes changed before the operation")
      end
    end
    local curve = bound.target:getParameter(plan.name)
    if not curve or not sameValue(automationMetadata(curve), plan.metadata, 0) then
      return nil, captureError("STALE_CONTEXT", "the phrase Automation definition changed before the operation")
    end
    local window = captureAutomationWindow(curve, plan.from, plan.to, ARGS.maxPoints, plan.metadata.method, true)
    if window.nextFromBlick or not sameValue(window.points, plan.journal, 0)
      or not sameValue(window.support, plan.support, 0)
      or not matchingAutomationSamples(plan.baseline, readSamples(curve, plan.baseline), 0) then
      return nil, captureError("CURVE_BASELINE_CHANGED", "phrase Automation points changed before the operation")
    end
    bound.curves[index] = curve
  end
  return bound
end

local function applyPhraseNotes(target, notes)
  for _, write in ipairs(ARGS.writes) do
    local note = notes[write.note]
    note[NOTE_FIELDS[write.field].setter](note, write.value)
    local observed = musicalNoteField(note, write.field)
    local tolerance = (write.field == "attributes" or write.field == "detuneCents") and NOTE_FLOAT_TOLERANCE or 0
    assert(sameValue(observed, decodeObservedValue(write.expected), tolerance), "phrase note field did not read back")
  end
  local results, checks = {}, {}
  for index, operation in ipairs(ARGS.operations) do
    results[index] = applyMusicalStructure(target, notes, operation, nil,
      function(check) checks[#checks + 1] = check end, true)
  end
  for _, check in ipairs(checks) do assert(check(), "phrase structure did not read back") end
  assert(target:getNumNotes() == ARGS.expectedNoteCount, "phrase note count did not read back")
  return encodeSequence(results, #results)
end

local function detachedPhrase(bound)
  local hasNotes = #ARGS.writes > 0 or #ARGS.operations > 0
  local needsClone = hasNotes
  for _, plan in ipairs(ARGS.plans) do needsClone = needsClone or plan.simplify ~= nil end
  local results = { finalNoteCount = bound.target:getNumNotes(), operations = encodeSequence({}, 0) }
  if not needsClone then return results end
  local clone = bound.target:clone()
  results.cloneUuid = clone:getUUID()
  for _, plan in ipairs(ARGS.plans) do
    local curve = clone:getParameter(plan.name)
    applyAutomation(curve, plan)
    local _, passed = verifyAutomation(curve, plan)
    assert(passed, "detached phrase Automation failed read-back")
  end
  if hasNotes then
    results.operations = applyPhraseNotes(clone, bindMusicalNotes(clone, ARGS.notes))
    results.finalNoteCount = clone:getNumNotes()
  end
  return results, hasNotes and musicalNoteStates(clone) or nil
end

local function restorePhraseNotes(target, backup)
  for index = target:getNumNotes(), 1, -1 do target:removeNote(index) end
  for index = 1, backup:getNumNotes() do target:addNote(backup:getNote(index):clone()) end
end

local function preparePhrase(project, setPreview)
  local bound, rejection = preparePhraseTarget(project)
  if not bound then return nil, rejection end
  local ok, preview, expectedNotes = pcall(detachedPhrase, bound)
  if not ok then return nil, captureError("DETACHED_PREPARATION_FAILED", tostring(preview)) end
  setPreview(preview)
  local target, reference = bound.target, bound.reference
  local journal, verify = {}, {}
  local function addChunk(kind, apply, matches, restore, restored)
    journal[#journal + 1] = {
      apply = apply,
      restore = restore,
      readRestored = function()
        local passed = restored() and reference:getTarget():getUUID() == ARGS.group.targetGroupUuid
        return { kind = kind, verified = passed }, passed
      end,
    }
    verify[#verify + 1] = function() return { kind = kind, verified = matches() } end
  end
  for index, plan in ipairs(ARGS.plans) do
    local curve = bound.curves[index]
    addChunk("curve:" .. plan.name,
      function() applyAutomation(curve, plan) end,
      function() local _, passed = verifyAutomation(curve, plan); return passed end,
      function() restoreAutomation(curve, plan, plan.journal) end,
      function() local _, passed = readRestoredAutomation(curve, plan, index, plan.journal); return passed end)
  end
  if expectedNotes then
    local backup = ARGS.atomic and target:clone() or nil
    local backupStates = ARGS.atomic and musicalNoteStates(target) or nil
    addChunk("notes",
      function() applyPhraseNotes(target, bound.notes) end,
      function() return sameValue(musicalNoteStates(target), expectedNotes, NOTE_FLOAT_TOLERANCE) end,
      function() restorePhraseNotes(target, backup) end,
      function() return sameValue(musicalNoteStates(target), backupStates, 0) end)
  end
  if ARGS.voice then
    local voice = decodeObservedValue(ARGS.voice.after)
    addChunk("voice",
      function() reference:setVoice(voice) end,
      function() return sameValue(reference:getVoice(), voice, NOTE_FLOAT_TOLERANCE) end,
      function() reference:setVoice(bound.voice) end,
      function() return sameValue(reference:getVoice(), bound.voice, NOTE_FLOAT_TOLERANCE) end)
  end
  return { journal = journal, verify = function()
    local steps, passed = {}, true
    for index, check in ipairs(verify) do
      steps[index] = check()
      passed = passed and steps[index].verified
    end
    local observedUuid = reference:getTarget():getUUID()
    return { steps = encodeSequence(steps, #steps), observedTargetUuid = observedUuid },
      passed and observedUuid == ARGS.group.targetGroupUuid
  end }
end
