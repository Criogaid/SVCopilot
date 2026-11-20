-- prepare 返回绑定好的 journal（apply/restore/readBack），验证器读取所有显式承诺。
local function runTransaction(project, atomic, prepare)
  local ready, prepared, rejection = pcall(prepare)
  if not ready then return { status = "rejected", error = { code = "HOST_CALL_FAILED", message = tostring(prepared) } } end
  if not prepared then return { status = "rejected", error = rejection.error, reason = rejection.reason } end
  local opened, openError = pcall(function() project:newUndoRecord() end)
  if not opened then return { status = "rejected", error = { code = "HOST_CALL_FAILED", message = tostring(openError) } } end

  local report = { status = "verified", boundaries = 1, attempted = 0, applied = 0 }
  local applied, applyError = pcall(function()
    for index, entry in ipairs(prepared.journal) do
      report.attempted = index
      entry.apply()
      report.applied = index
    end
  end)
  if applied then
    local read, evidence, passed = pcall(prepared.verify)
    if read then
      report.verification = evidence
      if not passed then
        report.error = { code = "POSTCONDITION_FAILED", message = "One or more values did not match after write-back verification." }
      end
    else
      report.error = { code = "HOST_CALL_FAILED", message = tostring(evidence) }
    end
  else
    report.error = { code = "HOST_CALL_FAILED", message = tostring(applyError) }
  end

  if report.error then
    report.status = "partial"
    if atomic then
      local restored, unrestored = {}, {}
      for index = report.attempted, 1, -1 do
        local success, reason = pcall(prepared.journal[index].restore)
        if not success then
          unrestored[index] = true
          report.restoreError = { code = "HOST_CALL_FAILED", message = tostring(reason) }
        end
      end
      for index = 1, report.attempted do
        local read, evidence, passed = pcall(prepared.journal[index].readRestored)
        if read then restored[#restored + 1] = evidence end
        if not read or not passed then unrestored[index] = true end
        if not read then report.restoreError = { code = "ROLLBACK_VERIFY_FAILED", message = tostring(evidence) } end
      end
      report.restored, report.unrestored = restored, {}
      for index = 1, report.attempted do
        if unrestored[index] then report.unrestored[#report.unrestored + 1] = index - 1 end
      end
      report.status = #report.unrestored == 0 and "reverted" or "restore_failed"
    end
  end

  local closed, closeError = pcall(function() project:newUndoRecord() end)
  if closed then report.boundaries = 2 else report.closeError = tostring(closeError) end
  return report
end
