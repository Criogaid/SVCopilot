-- 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
local function prepareAutomation(project)
  local function stale()
    return nil, captureError("STALE_CONTEXT", "the live Automation target changed before commit")
  end
  local identity = projectWitness(project)
  if #identity.mainGroups == 0 or not sameValue(identity, ARGS.project, 0) then
    local rejection = captureError("STALE_CONTEXT", "the project changed before commit")
    rejection.reason = "project_changed"
    return nil, rejection
  end
  local target, reference = resolveVocalTarget(project, ARGS.path)
  if not target then return nil, reference end
  local group = captureGroupWitness(reference, target)
  local occurrences = scanOccurrences(project, group.targetGroupUuid)
  if not sameValue(group, ARGS.group, 0) or reference:getOnset() ~= ARGS.onsetBlick
    or not sameValue(occurrences, ARGS.occurrences, 0) then return stale() end
  if #occurrences > 1 and not ARGS.allowShared then
    return nil, captureError("SHARED_TARGET_REQUIRES_CONFIRMATION", "the target NoteGroup has multiple project occurrences")
  end
  if ARGS.time and not sameValue(captureAutomationTime(project, ARGS.time), ARGS.time, 0) then return stale() end
  for _, note in ipairs(ARGS.notes) do
    if note.indexInGroup >= group.noteCount
      or not sameValue(captureNote(target:getNote(note.indexInGroup + 1)), note, 0) then return stale() end
  end

  local voiceNames = ARGS.voice and automationNames({}, reference:getVoice()) or {}
  local journal, bound = {}, {}
  for index, plan in ipairs(ARGS.plans) do
    if plan.name:lower():sub(1, 10) == "vocalmode_" and voiceNames[plan.name:lower()] ~= plan.name then return stale() end
    local curve = target:getParameter(plan.name)
    if not curve then return stale() end
    local metadata = automationMetadata(curve)
    if metadata.method ~= plan.metadata.method then
      return nil, captureError("INTERPOLATION_CHANGED", "Automation interpolation method changed before commit")
    end
    if not sameValue(metadata, plan.metadata, 0) then return stale() end
    local window = captureAutomationWindow(curve, plan.from, plan.to, ARGS.maxPoints, metadata.method, true)
    if window.nextFromBlick or not sameValue(window.points, plan.journal, 0)
      or not sameValue(window.support, plan.support, 0)
      or not matchingAutomationSamples(plan.baseline, readSamples(curve, plan.baseline), 0) then
      return nil, captureError("CURVE_BASELINE_CHANGED", "Automation points or baseline samples changed before commit")
    end
    bound[index] = curve
    journal[index] = {
      apply = function() applyAutomation(curve, plan) end,
      restore = function() restoreAutomation(curve, plan, window.points) end,
      readRestored = function() return readRestoredAutomation(curve, plan, index, window.points) end,
    }
  end

  return { journal = journal, verify = function()
    local observed, passed = {}, true
    for index, plan in ipairs(ARGS.plans) do
      local row, matches = verifyAutomation(bound[index], plan)
      observed[index], passed = row, passed and matches
    end
    return observed, passed
  end }
end

ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
return { version = 1, program = "commitAutomationV1", kind = "write",
  data = runTransaction(project, ARGS.atomic, function() return prepareAutomation(project) end) }
