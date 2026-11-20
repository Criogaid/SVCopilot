local function uiReject(code, message)
  return { status = "rejected", error = { code = code, message = message } }
end

local function uiCheckProject(project, expected)
  if not sameValue(projectWitness(project), expected, 0) then
    local report = uiReject("STALE_CONTEXT", "the project changed before the host operation")
    report.reason = "project_changed"
    return report
  end
end

local function uiWriteResult(id, data)
  return { version = 1, program = id, kind = "write", data = data }
end
