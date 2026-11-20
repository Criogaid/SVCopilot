local project, playback = SV:getProject(), SV:getPlayback()
local facts, failure
if ARGS.mode == "playback" then
  facts = auditionPlayback(playback)
  facts.kind = "playback"
else
  facts, failure = auditionPrepare(project, projectWitness(project), playback, ARGS)
  if facts then
    facts.kind = "start"
    facts.mixerChanges = encodeSequence(facts.mixerChanges, #facts.mixerChanges)
  end
end
return readResult("readAuditionV1", project, facts or failure)
