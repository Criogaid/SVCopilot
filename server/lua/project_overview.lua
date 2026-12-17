-- 工具 sv_project_overview：只读，返回工程文件名和每条轨道的名称、分组数、音符数。
local project = SV:getProject()
local tracks = {}
for trackIndex = 1, project:getNumTracks() do
  local track = project:getTrack(trackIndex)
  local groups, notes = track:getNumGroups(), 0
  for groupIndex = 1, groups do
    local reference = track:getGroupReference(groupIndex)
    if not reference:isInstrumental() then
      notes = notes + reference:getTarget():getNumNotes()
    end
  end
  tracks[trackIndex] = { name = track:getName(), groups = groups, notes = notes,
    displayOrder = track:getDisplayOrder(), instrumental = track:getGroupReference(1):isInstrumental() }
end
return { fileName = project:getFileName(), tracks = tracks }
