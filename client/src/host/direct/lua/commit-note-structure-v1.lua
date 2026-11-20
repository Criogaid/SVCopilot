local results = {}

local function prepareStructure(project)
  local bound, rejection = bindMusicalTarget(project)
  if not bound then return nil, rejection end
  local journal, verifiers = {}, {}
  local initialCount = bound.target:getNumNotes()
  local function verifyWith(check) verifiers[#verifiers + 1] = check end
  for index, operation in ipairs(ARGS.operations) do
    local restorers, restoredChecks = {}, {}
    journal[index] = {
      apply = function()
        results[index] = applyMusicalStructure(bound.target, bound.notes, operation, function(restore, check)
          restorers[#restorers + 1], restoredChecks[#restoredChecks + 1] = restore, check
        end, verifyWith, false)
      end,
      restore = function() attemptMusicalRestores(restorers) end,
      readRestored = function()
        local passed = bound.target:getNumNotes() == initialCount
        for _, check in ipairs(restoredChecks) do
          if not check() then passed = false end
        end
        return { index = index - 1, verified = passed }, passed
      end,
    }
  end
  return { journal = journal, verify = function()
    local count, mismatches = bound.target:getNumNotes(), {}
    for index, check in ipairs(verifiers) do
      if not check() then mismatches[#mismatches + 1] = { check = index - 1 } end
    end
    return { observedNoteCount = count, fieldChecks = #verifiers,
      fieldMismatches = encodeSequence(mismatches, #mismatches) },
      count == ARGS.expectedNoteCount and #mismatches == 0
  end }
end

ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
local report = runTransaction(project, ARGS.atomic, function() return prepareStructure(project) end)
if report.status ~= "rejected" then report.operations = encodeSequence(results, #results) end
return musicalWriteResult("commitNoteStructureV1", report)
