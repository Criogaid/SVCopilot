ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
local function previewPhrase()
  local bound, rejection = preparePhraseTarget(project)
  if not bound then return rejection end
  local ok, preview = pcall(detachedPhrase, bound)
  if not ok then return captureError("DETACHED_PREPARATION_FAILED", tostring(preview)) end
  return preview
end
return readResult("previewPhraseV1", project, previewPhrase())
