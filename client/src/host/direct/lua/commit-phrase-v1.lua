ARGS = decodeLiteral(ARGS)
local project = SV:getProject()
local preview
local report = runTransaction(project, ARGS.atomic, function()
  return preparePhrase(project, function(result) preview = result end)
end)
if report.status ~= "rejected" then report.preview = preview end
return musicalWriteResult("commitPhraseV1", report)
