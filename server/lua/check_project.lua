-- 工具 sv_check_project：只读，按 docs/sv-tuning-guide.md 的自检清单检查工程。
-- DLL 用 modeGroups、sungGroups、audioTracks 核对声线继承、歌手绑定和音频文件，随后删除这三个内部字段。
local Q = SV.QUARTER
-- Steps seen in the reference projects (docs/sv-tuning-guide.md section 2): the author's 0/20/25/50/80/100/150
-- plus the community projects' 5/15/30/35/60/70.
local MODE_STEPS = { [0] = true, [5] = true, [15] = true, [20] = true, [25] = true, [30] = true, [35] = true,
  [50] = true, [60] = true, [70] = true, [80] = true, [100] = true, [150] = true }
local project = SV:getProject()
local findings, modeGroups, sungGroups, audioTracks = {}, {}, {}, {}
local warnings, infos = 0, 0

local function beats(b) return math.floor(b / Q * 1000 + 0.5) / 1000 end

local function add(severity, code, trackIndex, trackName, groupIndex, groupName, message)
  local f = { severity = severity, code = code, track = trackIndex, trackName = trackName, message = message }
  if groupIndex then f.group = groupIndex; f.groupName = groupName end
  findings[#findings + 1] = f
  if severity == "warning" then warnings = warnings + 1 else infos = infos + 1 end
  return f
end

for ti = 1, project:getNumTracks() do
  local track = project:getTrack(ti)
  local tname = track:getName()
  if track:getGroupReference(1):isInstrumental() then
    audioTracks[#audioTracks + 1] = { track = ti, trackName = tname }
  end
  local ok, pan = pcall(function() return track:getMixer():getPan() end)
  if ok and type(pan) == "number" and math.abs(pan) > 1e-6 then
    add("info", "pan_nonzero", ti, tname, nil, nil, "pan is " .. pan .. "; reference projects keep every vocal track at 0 and pan in the DAW")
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
          add("info", "notes_in_main_group", ti, tname, gi, gname, n .. " notes sit in the track's main group; per-line groups cannot be voiced separately")
        end
      elseif n > 0 then
        local first, last = g:getNote(1), g:getNote(n)
        local a, b = ref:getOnset(), ref:getEnd()
        local outside = 0
        for i = 1, n do
          local note = g:getNote(i)
          if note:getOnset() + off < a or note:getEnd() + off > b then outside = outside + 1 end
        end
        if outside > 0 then
          add("warning", "notes_outside_range", ti, tname, gi, gname, string.format(
            "%d of %d notes fall outside the group's range %.3f-%.3f beats and are not sung; set the range with setTimeRange",
            outside, n, beats(a), beats(b)))
        end
        if a <= 0 and first:getOnset() + off >= Q then
          add("warning", "range_starts_at_zero", ti, tname, gi, gname,
            "the group's range starts at beat 0 but its first note is at beat " .. beats(first:getOnset() + off) .. "; blocks overlap in the arrangement")
        end
        spans[#spans + 1] = { a, b, gi, gname }

        local breaks = {}
        for i = 2, n do
          if g:getNote(i):getOnset() - g:getNote(i - 1):getEnd() >= Q then breaks[#breaks + 1] = i - 1 end
        end
        if #breaks > 0 then
          local f = add("info", "multi_phrase_group", ti, tname, gi, gname, string.format(
            "%d phrases (gaps of 1 beat or more) in one group, beats %.3f-%.3f; the guide uses one lyric line per group; "
            .. "this counts gaps mechanically and does not detect lyric lines",
            #breaks + 1, beats(first:getOnset() + off), beats(last:getEnd() + off)))
          f.phrases = #breaks + 1
          f.breakAfterNotes = breaks
        end

        local modes = ref:getVoice().vocalModeParams or {}
        local active = 0
        for name, v in pairs(modes) do
          local p, t, r = v.pitch or 0, v.timbre or 0, v.pronunciation or 0
          if p ~= 0 or t ~= 0 or r ~= 0 then active = active + 1 end
          if p ~= t or t ~= r then
            add("info", "mode_components_differ", ti, tname, gi, gname, string.format("%s pitch/timbre/pronunciation = %s/%s/%s; the guide uses equal values", name, p, t, r))
          elseif not MODE_STEPS[p] then
            add("info", "mode_off_step", ti, tname, gi, gname, name .. " = " .. p .. "; not a step seen in the reference projects (0/5/15/20/25/30/35/50/60/70/80/100/150)")
          end
        end
        if active > 3 then
          add("info", "many_modes", ti, tname, gi, gname, active .. " vocal modes are active; the guide uses 1, at most 3")
        end
        if active > 0 then modeGroups[#modeGroups + 1] = { track = ti, trackName = tname, group = gi, groupName = gname } end

        if gname == "" or gname:match("^" .. tname:gsub("%p", "%%%0") .. " %d+$") then defaultNames = defaultNames + 1 end
        local pts = #g:getParameter("pitchDelta"):getAllPoints()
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
    add("info", "default_group_names", ti, tname, nil, nil, defaultNames .. " groups keep a default name; the guide names each group after its lyric line")
  end
  if deltaGroups > 0 then
    add("info", "pitch_delta", ti, tname, nil, nil, string.format(
      "%d groups carry %d pitchDelta points; SV2 reference works leave pitch to SVR3 (fine when it is a deliberate retune)", deltaGroups, deltaPoints))
  end
end

return { summary = { warnings = warnings, infos = infos }, findings = findings, modeGroups = modeGroups,
  sungGroups = sungGroups, audioTracks = audioTracks }
