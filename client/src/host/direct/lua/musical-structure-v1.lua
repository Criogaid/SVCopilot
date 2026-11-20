local function createMusicalNote(data)
  local note = SV:create("Note")
  note:setTimeRange(data.onsetBlick, data.durationBlick)
  note:setPitch(data.pitch)
  for field, value in pairs(data) do
    if field ~= "onsetBlick" and field ~= "durationBlick" and field ~= "pitch" then
      note[NOTE_FIELDS[field].setter](note, value)
    end
  end
  return note
end

local function bindMusicalNotes(target, observed)
  local notes = {}
  for _, note in ipairs(observed) do
    notes[note.indexInGroup] = target:getNote(note.indexInGroup + 1)
  end
  return notes
end

-- 音符身份绑定于这次 eval。每次删除用宿主当前索引，避免前一步重排索引。
local function applyMusicalStructure(target, notes, operation, inverse, check, phrase)
  inverse = inverse or function() end
  local function add(note)
    local index = target:addNote(note)
    inverse(function() target:removeNote(note:getIndexInParent()) end,
      function()
        for position = 1, target:getNumNotes() do
          if target:getNote(position) == note then return false end
        end
        return true
      end)
    assert(math.type(index) == "integer" and index >= 1, "NoteGroup.addNote returned an invalid index")
    return index
  end

  local function remove(note)
    local backup = note:clone()
    local state = musicalNoteState(note)
    target:removeNote(note:getIndexInParent())
    inverse(function() target:addNote(backup) end, function()
      local current = musicalNoteState(backup)
      state.indexInGroup = current.indexInGroup
      return current.indexInGroup >= 0 and sameValue(current, state, 0)
    end)
    check(function()
      for index = 1, target:getNumNotes() do
        if target:getNote(index) == note then return false end
      end
      return true
    end)
  end

  local function set(note, field, value)
    local setter = note[NOTE_FIELDS[field].setter]
    local before = musicalNoteField(note, field)
    inverse(function() setter(note, before) end,
      function() return sameValue(musicalNoteField(note, field), before, 0) end)
    setter(note, value)
    check(function() return sameValue(musicalNoteField(note, field), value, 0) end)
  end

  if operation.op == "insert" then
    local note = createMusicalNote(operation.note)
    local index = add(note)
    for field, value in pairs(operation.note) do
      check(function()
        local observed = musicalNoteField(note, field)
        if field == "attributes" and type(observed) == "table" then
          for key, item in pairs(value) do
            if not sameValue(observed[key], item, NOTE_FLOAT_TOLERANCE) then return false end
          end
          return true
        end
        return sameValue(observed, value, field == "detuneCents" and NOTE_FLOAT_TOLERANCE or 0)
      end)
    end
    if phrase then return { op = "insert", indexInGroup = index - 1 } end
    return { op = "insert", indexInGroup = index - 1, hostIndex = index }
  end

  local note = notes[operation.noteIndex]
  if operation.op == "delete" then
    local index = note:getIndexInParent()
    remove(note)
    if phrase then return { op = "delete", noteIndex = operation.noteIndex } end
    return { op = "delete", note = operation.noteIndex, removedHostIndex = index }
  end

  if operation.op == "split" then
    local onset, duration = note:getOnset(), note:getDuration()
    local at = operation.atBlick
    assert(at > onset and at < onset + duration, "split atBlick must be strictly inside the note")
    local clone = note:clone()
    local expected = musicalNoteState(note)
    expected.onsetBlick, expected.durationBlick, expected.lyrics = at, onset + duration - at, operation.secondLyrics
    clone:setTimeRange(at, expected.durationBlick)
    clone:setLyrics(expected.lyrics)
    local index
    if phrase then
      set(note, "durationBlick", at - onset)
      index = add(clone)
    else
      index = add(clone)
      set(note, "durationBlick", at - onset)
    end
    check(function()
      local observed = musicalNoteState(clone)
      expected.indexInGroup = observed.indexInGroup
      return observed.indexInGroup >= 0 and sameValue(observed, expected, 0)
    end)
    if phrase then return { op = "split", noteIndex = operation.noteIndex, atBlick = at } end
    return { op = "split", note = operation.noteIndex, secondHostIndex = index }
  end

  local ordered = {}
  for _, index in ipairs(operation.notes) do
    local member = notes[index]
    local liveIndex = member:getIndexInParent()
    assert(math.type(liveIndex) == "integer" and liveIndex >= 1, "merge note left the target group")
    ordered[#ordered + 1] = { note = member, index = liveIndex }
  end
  table.sort(ordered, function(a, b) return a.index < b.index end)
  for index = 2, #ordered do
    assert(ordered[index].index == ordered[index - 1].index + 1, "merge notes must be consecutive")
  end
  local first, last = ordered[1].note, ordered[#ordered].note
  local span = last:getOnset() + last:getDuration() - first:getOnset()
  local lyrics = first:getLyrics()
  if operation.lyricsJoin == "concat" then
    local parts = {}
    for index, item in ipairs(ordered) do parts[index] = item.note:getLyrics() end
    lyrics = table.concat(parts)
  end
  for index = #ordered, 2, -1 do remove(ordered[index].note) end
  set(first, "durationBlick", span)
  if lyrics ~= first:getLyrics() then set(first, "lyrics", lyrics) end
  local indices = encodeSequence(operation.notes, #operation.notes)
  if phrase then return { op = "merge", notes = indices, lyricsJoin = operation.lyricsJoin } end
  return { op = "merge", notes = indices, mergedDurationBlick = span }
end

local function attemptMusicalRestores(restorers)
  local firstError
  for index = #restorers, 1, -1 do
    local ok, reason = pcall(restorers[index])
    if not ok and not firstError then firstError = reason end
  end
  if firstError then error(firstError) end
end
