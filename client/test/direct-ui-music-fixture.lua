local function json(value)
  local kind = type(value)
  if kind == "string" then
    return '"' .. value:gsub('[%c"\\]', function(ch) return string.format("\\u%04x", ch:byte()) end) .. '"'
  end
  if kind ~= "table" then return value == nil and "null" or tostring(value) end
  local parts, count = {}, 0
  for _ in pairs(value) do count = count + 1 end
  if count == #value then
    for index = 1, count do parts[index] = json(value[index]) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for key, item in pairs(value) do parts[#parts + 1] = json(key) .. ":" .. json(item) end
  return "{" .. table.concat(parts, ",") .. "}"
end

local function newSV()
  local notes = {}
  for index = 1, 3 do
    notes[index] = {
      getIndexInParent = function() return index end,
      getLyrics = function() return "啦" end,
      getPitch = function() return 59 + index end,
      getOnset = function() return 100 * index end,
      getDuration = function() return 99 end,
    }
  end
  local function track(row)
    local group = {
      getUUID = function() return row.uuid end,
      getNumNotes = function() return #notes end,
      getNote = function(_, index) return notes[index] end,
    }
    local reference = {
      getTarget = function() return group end,
      isInstrumental = function() return row.instrumental or false end,
      isMain = function() return true end,
      getVoice = function() return { vocalModeParams = row.emptyVoice and {} or { Soft = 0.3 }, tension = 0.1 } end,
    }
    local mixer = {
      isSolo = function() return row.solo end,
      setSolo = function(_, solo)
        table.insert(state.trace, "solo")
        row.solo = solo
        if state.fault == "solo-error" and solo then error("setter changed then threw") end
      end,
    }
    return {
      getNumGroups = function() return 1 end,
      getName = function() return row.name end,
      setName = function(_, name) row.name = name end,
      getGroupReference = function(_, index) assert(index == 1) return reference end,
      getMixer = function() return mixer end,
      clone = function() return { row = { name = row.name, uuid = row.uuid, solo = row.solo } } end,
      row = row,
    }, reference
  end
  local axis = { getSecondsFromBlick = function(_, blick) return blick / state.blicksPerSecond end }
  local project = {
    getNumTracks = function() return #state.tracks end,
    getFileName = function() return state.fileName end,
    getTrack = function(_, index) return (track(assert(state.tracks[index]))) end,
    getTimeAxis = function() return axis end,
    addTrack = function(_, clone)
      table.insert(state.trace, "addTrack")
      table.insert(state.tracks, clone.row)
      for key, method in pairs(track(clone.row)) do clone[key] = method end
      return #state.tracks
    end,
    newUndoRecord = function() table.insert(state.trace, "undo") end,
  }
  local selection = {
    getSelectedNotes = function()
      local result = {}
      for _, index in ipairs(state.selection) do result[#result + 1] = notes[index] end
      return result
    end,
    clearNotes = function() state.selection = {} end,
    unselectNote = function(_, note)
      for i, index in ipairs(state.selection) do
        if notes[index] == note then table.remove(state.selection, i) break end
      end
      return false
    end,
    selectNote = function(_, note)
      local index = note:getIndexInParent()
      for _, selected in ipairs(state.selection) do if selected == index then return false end end
      table.insert(state.selection, index)
      return true
    end,
  }
  local editor = {
    getCurrentGroup = function() local _, reference = track(state.tracks[state.currentTrack]) return reference end,
    getSelection = function() return selection end,
  }
  local playback = {
    getStatus = function() return state.status end,
    getPlayhead = function() return state.playhead end,
    stop = function()
      table.insert(state.trace, "stop")
      if state.fault ~= "stop-noop" then state.status = "stopped" end
    end,
    seek = function(_, position)
      table.insert(state.trace, "seek")
      state.playhead = position
    end,
    play = function() table.insert(state.trace, "play") state.status = "playing" end,
    loop = function(_, from, to)
      table.insert(state.trace, "loop")
      assert(state.playhead == from)
      state.loopEnd = to
      state.status = "looping"
    end,
  }
  return {
    getProject = function() return project end,
    getPlayback = function() return playback end,
    getMainEditor = function() return editor end,
    getHostInfo = function() return { hostName = "fixture", hostVersion = "2.3.0" } end,
  }
end

return {
  newSV = newSV,
  execute = function(run) io.write(json({ result = run(), state = state })) end,
}
