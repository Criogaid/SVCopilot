local function readSelectedPitch(project)
  local editor = SV:getMainEditor()
  local reference, track = editor:getCurrentGroup(), editor:getCurrentTrack()
  if not track or not reference or reference:isInstrumental() then
    return captureError("INVALID_TARGET", "请在钢琴卷帘中选中同一人声组的音符。")
  end
  local selected = editor:getSelection():getSelectedNotes()
  if #selected == 0 then return captureError("NO_SELECTED_NOTES", "请先在钢琴卷帘中选中要编辑的音符。") end
  local target = reference:getTarget()
  local group = captureGroupWitness(reference, target)
  local indices = {}
  for i, note in ipairs(selected) do
    if note:getParent():getUUID() ~= group.targetGroupUuid then
      return captureError("INVALID_TARGET", "选区跨越多个音符组，请选择同组音符。")
    end
    indices[i] = note:getIndexInParent() - 1
  end
  table.sort(indices)
  local facts = readPitchGroup(project, target, reference, group, indices)
  if facts.error then return facts end
  return { path = { trackIndex = track:getIndexInParent() - 1, groupIndex = reference:getIndexInParent() - 1 },
    quarterBlick = SV.QUARTER, facts = facts }
end

local project = SV:getProject()
return readResult("readSelectedPitchV1", project, readSelectedPitch(project))
