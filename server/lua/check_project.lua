-- 工具 sv_check_project：只读，检查当前 1.11.0b1 工程结构与常见问题。
-- DLL 用 sungGroups、audioTracks 核对声线模式、继承标志、歌手绑定和音频文件，随后删除这两个内部字段。
local Q = SV.QUARTER
local project = SV:getProject()
local findings, sungGroups, audioTracks = {}, {}, {}
local warnings, infos = 0, 0

local function beats(b) return math.floor(b / Q * 1000 + 0.5) / 1000 end

local function add(severity, code, trackIndex, trackName, groupIndex, groupName, message)
  local f = { severity = severity, code = code, track = trackIndex, trackName = trackName, message = message }
  if groupIndex then f.group = groupIndex; f.groupName = groupName end
  findings[#findings + 1] = f
  if severity == "warning" then warnings = warnings + 1 else infos = infos + 1 end
  return f
end

-- Curve review thresholds from SV2 3dc14a1d and 472c995d, using SV1's standard lanes.
local LOCKSTEP_PARAMS = { "loudness", "tension", "breathiness", "voicing", "gender", "toneShift" }
local SHAPE_PARAMS = { table.unpack(LOCKSTEP_PARAMS) }
SHAPE_PARAMS[#SHAPE_PARAMS + 1] = "vibratoEnv"
SHAPE_PARAMS[#SHAPE_PARAMS + 1] = "pitchDelta"
local NOTEWISE_MIN_NOTES, NOTEWISE_RATIO = 8, 0.8
local SHAPE_MIN_REPEATS, SHAPE_RATIO = 5, 0.6
local LOCKSTEP_MIN_SHARED, LOCKSTEP_RATIO, LOCKSTEP_AGREE = 6, 0.8, 0.85
local LOUDNESS_LOW_DB = -1.5
local soloCandidates, sungSpans = {}, {}

local function points_by_note(group, n, points)
  local byNote, k = {}, 1
  local note = group:getNote(1)
  for i = 1, n do
    local a, b = note:getOnset(), note:getEnd()
    note = i < n and group:getNote(i + 1) or nil
    -- A point at a shared boundary belongs to the note starting there.
    local sharedEnd = note and note:getOnset() == b
    while k <= #points and points[k][1] < a do k = k + 1 end
    local j, inside = k, {}
    while j <= #points and (points[j][1] < b or (points[j][1] == b and not sharedEnd)) do
      inside[#inside + 1] = { (points[j][1] - a) / math.max(b - a, 1), points[j][2] }
      j = j + 1
    end
    if #inside > 0 then
      byNote[#byNote + 1] = inside
    end
  end
  return byNote
end

local function shape_key(inside)
  local parts = {}
  for _, pt in ipairs(inside) do
    parts[#parts + 1] = math.floor(pt[1] * 20 + 0.5) .. ":" .. math.floor(pt[2] * 100 + 0.5)
  end
  return table.concat(parts, ",")
end

local function check_shapes(g, n, lanes, ti, tname, gi, gname)
  if n < NOTEWISE_MIN_NOTES then return end
  for _, param in ipairs(SHAPE_PARAMS) do
    local points = lanes[param]
    if #points >= n then
      local byNote = points_by_note(g, n, points)
      local covered = #byNote
      if covered >= n * NOTEWISE_RATIO then
        add("warning", "notewise_points", ti, tname, gi, gname, string.format(
          "%s has control points within %d of %d notes. Review what the note-level edits contribute to the phrase.",
          param, covered, n))
      end
      local counts, best = {}, 0
      for _, inside in ipairs(byNote) do
        if #inside >= 2 then
          local key = shape_key(inside)
          counts[key] = (counts[key] or 0) + 1
          best = math.max(best, counts[key])
        end
      end
      if best >= SHAPE_MIN_REPEATS and best >= covered * SHAPE_RATIO then
        add("warning", "repeated_shape", ti, tname, gi, gname, string.format(
          "%s has a matching pattern of relative point positions and values on %d notes after rounding. Review how the repeated shape serves the phrase.",
          param, best))
      end
    end
  end
end

local function paired_points(a, b)
  local tolerance = Q / 64
  local shared, j = {}, 1
  for _, p in ipairs(a) do
    while j <= #b and b[j][1] < p[1] - tolerance do j = j + 1 end
    if j <= #b and math.abs(b[j][1] - p[1]) <= tolerance then
      shared[#shared + 1] = { p[2], b[j][2] }
      j = j + 1 -- Each point can contribute to only one pair.
    end
  end
  return shared
end

local function check_lockstep(lanes, ti, tname, gi, gname)
  for x = 1, #LOCKSTEP_PARAMS do
    for y = x + 1, #LOCKSTEP_PARAMS do
      local pa, pb = lanes[LOCKSTEP_PARAMS[x]], lanes[LOCKSTEP_PARAMS[y]]
      local smaller = math.min(#pa, #pb)
      if smaller >= LOCKSTEP_MIN_SHARED then
        local shared = paired_points(pa, pb)
        if #shared >= LOCKSTEP_MIN_SHARED and #shared >= smaller * LOCKSTEP_RATIO then
          local same, opposite = 0, 0
          for i = 2, #shared do
            local da, db = shared[i][1] - shared[i - 1][1], shared[i][2] - shared[i - 1][2]
            if da ~= 0 and db ~= 0 then
              if (da > 0) == (db > 0) then same = same + 1 else opposite = opposite + 1 end
            end
          end
          local moves, consistent = same + opposite, math.max(same, opposite)
          if moves >= LOCKSTEP_MIN_SHARED - 1 and consistent >= moves * LOCKSTEP_AGREE then
            add("warning", "params_in_lockstep", ti, tname, gi, gname, string.format(
              "%s and %s have %d pairs of nearby points. They move in %s directions in %d of %d steps where both change. Review what the coordinated movement contributes to the phrase.",
              LOCKSTEP_PARAMS[x], LOCKSTEP_PARAMS[y], #shared, same >= opposite and "the same" or "opposite",
              consistent, moves))
          end
        end
      end
    end
  end
end

local function record_sung_spans(g, n, ti, offset, rangeStart, rangeEnd)
  for i = 1, n do
    local note = g:getNote(i)
    local a = math.max(rangeStart, note:getOnset() + offset)
    local b = math.min(rangeEnd, note:getEnd() + offset)
    if a < b then sungSpans[#sungSpans + 1] = { ti = ti, a = a, b = b } end
  end
end

local function note_loudness(g, ref, n, curve, ti, tname, gi, gname, firstSpan)
  local voice = ref:getVoice() or {}
  local offset = type(voice.paramLoudness) == "number" and voice.paramLoudness or 0
  local sum = 0
  for i = 1, n do
    local note = g:getNote(i)
    sum = sum + curve:get((note:getOnset() + note:getEnd()) / 2)
  end
  local mean = sum / n
  if offset < 0 or mean <= LOUDNESS_LOW_DB then
    local candidate = { ti = ti, tname = tname, gi = gi, gname = gname, offset = offset, mean = mean }
    soloCandidates[#soloCandidates + 1] = candidate
    for i = firstSpan, #sungSpans do sungSpans[i].candidate = candidate end
  end
end

local function mark_accompanied()
  table.sort(sungSpans, function(x, y) return x.a < y.a end)

  -- Among earlier notes, keep the latest two ends on distinct tracks.
  local latest, other
  for _, span in ipairs(sungSpans) do
    local earlier = latest and (latest.ti ~= span.ti and latest or other)
    if span.candidate and earlier and earlier.b > span.a then
      span.candidate.accompanied = true
    end
    if not latest or span.b > latest.b then
      if latest and latest.ti ~= span.ti then other = latest end
      latest = span
    elseif span.ti ~= latest.ti and (not other or span.b > other.b) then
      other = span
    end
  end

  -- The next note on another track has the earliest possible start.
  local later
  for i = #sungSpans - 1, 1, -1 do
    local span, nextSpan = sungSpans[i], sungSpans[i + 1]
    if nextSpan.ti ~= span.ti then later = nextSpan end
    if span.candidate and later and later.a < span.b then
      span.candidate.accompanied = true
    end
  end
end

for ti = 1, project:getNumTracks() do
  local track = project:getTrack(ti)
  local tname = track:getName()
  if track:getGroupReference(1):isInstrumental() then
    audioTracks[#audioTracks + 1] = { track = ti, trackName = tname }
  end

  local spans, defaultNames, deltaGroups, deltaPoints = {}, 0, 0, 0
  for gi = 1, track:getNumGroups() do
    local ref = track:getGroupReference(gi)
    if not ref:isInstrumental() then
      local g = ref:getTarget()
      local gname = g:getName()
      local n = g:getNumNotes()
      local off = ref:getTimeOffset()
      if n > 0 then sungGroups[#sungGroups + 1] = { track = ti, trackName = tname, group = gi, groupName = gname } end
      if ref:isMain() then
        if n > 0 then
          record_sung_spans(g, n, ti, off, ref:getOnset(), ref:getEnd())
          add("info", "notes_in_main_group", ti, tname, gi, gname, n .. " notes sit in the track's main group; per-line groups cannot be voiced separately")
        end
      elseif n > 0 then
        local first, last = g:getNote(1), g:getNote(n)
        local a, b = ref:getOnset(), ref:getEnd()
        if a <= 0 and first:getOnset() + off >= Q then
          add("warning", "range_starts_at_zero", ti, tname, gi, gname,
            "the group's range starts at beat 0 but its first note is at beat " .. beats(first:getOnset() + off) .. "; blocks overlap in the arrangement")
        end
        spans[#spans + 1] = { a, b, gi, gname }

        local lanes = {}
        local loudness = g:getParameter("loudness")
        for _, param in ipairs(SHAPE_PARAMS) do
          local curve = param == "loudness" and loudness or g:getParameter(param)
          lanes[param] = curve:getAllPoints()
        end
        local firstSpan = #sungSpans + 1
        record_sung_spans(g, n, ti, off, a, b)
        if firstSpan <= #sungSpans then
          note_loudness(g, ref, n, loudness, ti, tname, gi, gname, firstSpan)
        end
        check_shapes(g, n, lanes, ti, tname, gi, gname)
        check_lockstep(lanes, ti, tname, gi, gname)

        local breaks = {}
        for i = 2, n do
          if g:getNote(i):getOnset() - g:getNote(i - 1):getEnd() >= Q then breaks[#breaks + 1] = i - 1 end
        end
        if #breaks > 0 then
          local f = add("info", "multi_phrase_group", ti, tname, gi, gname, string.format(
            "%d phrases (gaps of 1 beat or more) in one group, beats %.3f-%.3f; one lyric line per group keeps edits isolated; "
            .. "this counts gaps mechanically and does not detect lyric lines",
            #breaks + 1, beats(first:getOnset() + off), beats(last:getEnd() + off)))
          f.phrases = #breaks + 1
          f.breakAfterNotes = breaks
        end

        if gname == "" or gname:match("^" .. tname:gsub("%p", "%%%0") .. " %d+$") then defaultNames = defaultNames + 1 end
        local pts = #lanes.pitchDelta
        if pts > 0 then deltaGroups = deltaGroups + 1; deltaPoints = deltaPoints + pts end
      end
    end
  end

  table.sort(spans, function(x, y) return x[1] < y[1] end)
  for i = 2, #spans do
    local prev, cur = spans[i - 1], spans[i]
    if cur[1] < prev[2] then
      add("warning", "overlapping_groups", ti, tname, cur[3], cur[4], string.format(
        "range %.3f-%.3f overlaps group %d (%.3f-%.3f)", beats(cur[1]), beats(cur[2]), prev[3], beats(prev[1]), beats(prev[2])))
    end
  end
  if defaultNames > 0 then
    add("info", "default_group_names", ti, tname, nil, nil, defaultNames .. " groups keep a default name; name each group after its lyric line")
  end
  if deltaGroups > 0 then
    add("info", "pitch_delta", ti, tname, nil, nil, string.format(
      "%d groups carry %d pitchDelta points (fine when the curve is a deliberate retune)", deltaGroups, deltaPoints))
  end
end

if #soloCandidates > 0 then mark_accompanied() end
for _, c in ipairs(soloCandidates) do
  if not c.accompanied then
    add("warning", "loudness_lowered", c.ti, c.tname, c.gi, c.gname, string.format(
      "This group has no notes overlapping a vocal note on another track. Its group loudness offset is %.2f dB and its loudness curve averages %.2f dB at note centres. Review the level in the context of the performance.",
      c.offset, c.mean))
  end
end

return { summary = { warnings = warnings, infos = infos }, findings = findings,
  sungGroups = sungGroups, audioTracks = audioTracks }
