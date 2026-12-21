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

-- 参数“味道”：机械或补救式的曲线用法。它们不一定错，出现时要能说出演唱上的理由（docs/vocal-performance.md）。
local SHAPE_PARAMS = { "loudness", "tension", "breathiness", "voicing", "gender", "toneShift", "vibratoEnv", "pitchDelta" }
local LOCKSTEP_PARAMS = { "loudness", "tension", "breathiness", "voicing", "gender", "toneShift" }
local NOTEWISE_MIN_NOTES, NOTEWISE_RATIO = 8, 0.8
local SHAPE_MIN_REPEATS, SHAPE_RATIO = 5, 0.6
local LOCKSTEP_MIN_SHARED, LOCKSTEP_RATIO, LOCKSTEP_AGREE = 6, 0.8, 0.85
local LOUDNESS_LOW_DB = -1.5
local soloCandidates, allSpans = {}, {}
local sung_span

-- 每个音符范围内的控制点，返回 {音符序号 -> {{相对位置, 值}, ...}} 和含点的音符数。
local function points_by_note(group, points)
  local byNote, covered, k = {}, 0, 1
  for i = 1, group:getNumNotes() do
    local note = group:getNote(i)
    local a, b = note:getOnset(), note:getEnd()
    while k <= #points and points[k][1] < a do k = k + 1 end
    local j, inside = k, {}
    while j <= #points and points[j][1] <= b do
      inside[#inside + 1] = { (points[j][1] - a) / math.max(b - a, 1), points[j][2] }
      j = j + 1
    end
    if #inside > 0 then byNote[i] = inside; covered = covered + 1 end
  end
  return byNote, covered
end

local function shape_key(inside)
  local parts = {}
  for _, pt in ipairs(inside) do
    parts[#parts + 1] = math.floor(pt[1] * 20 + 0.5) .. ":" .. math.floor(pt[2] * 100 + 0.5)
  end
  return table.concat(parts, ",")
end

local function check_shapes(g, n, ti, tname, gi, gname)
  if n < NOTEWISE_MIN_NOTES then return end
  for _, param in ipairs(SHAPE_PARAMS) do
    local points = g:getParameter(param):getAllPoints()
    if #points >= n then
      local byNote, covered = points_by_note(g, points)
      if covered >= n * NOTEWISE_RATIO then
        add("warning", "notewise_points", ti, tname, gi, gname, string.format(
          "%d of %d notes carry their own %s points; reference projects do not draw a small rise and fall on every "
          .. "note; keep it only if each note has its own singing reason", covered, n, param))
      end
      local counts, best, bestKey = {}, 0, nil
      for _, inside in pairs(byNote) do
        if #inside >= 2 then
          local key = shape_key(inside)
          counts[key] = (counts[key] or 0) + 1
          if counts[key] > best then best, bestKey = counts[key], key end
        end
      end
      if bestKey and best >= SHAPE_MIN_REPEATS and best >= covered * SHAPE_RATIO then
        add("warning", "repeated_shape", ti, tname, gi, gname, string.format(
          "the same %s shape is stamped on %d notes; a pattern applied note by note is not a phrase-level performance",
          param, best))
      end
    end
  end
end

local function check_lockstep(g, ti, tname, gi, gname)
  local tolerance = Q / 64
  local lists = {}
  for _, param in ipairs(LOCKSTEP_PARAMS) do lists[param] = g:getParameter(param):getAllPoints() end
  for x = 1, #LOCKSTEP_PARAMS do
    for y = x + 1, #LOCKSTEP_PARAMS do
      local pa, pb = lists[LOCKSTEP_PARAMS[x]], lists[LOCKSTEP_PARAMS[y]]
      if #pa >= LOCKSTEP_MIN_SHARED and #pb >= LOCKSTEP_MIN_SHARED then
        local shared, j = {}, 1
        for _, p in ipairs(pa) do
          while j <= #pb and pb[j][1] < p[1] - tolerance do j = j + 1 end
          if j <= #pb and math.abs(pb[j][1] - p[1]) <= tolerance then
            shared[#shared + 1] = { p[2], pb[j][2] }
            j = j + 1  -- 每个点只配对一次
          end
        end
        if #shared >= LOCKSTEP_MIN_SHARED and #shared >= math.min(#pa, #pb) * LOCKSTEP_RATIO then
          local same, opposite, moves = 0, 0, 0
          for i = 2, #shared do
            local da, db = shared[i][1] - shared[i - 1][1], shared[i][2] - shared[i - 1][2]
            if da ~= 0 and db ~= 0 then
              moves = moves + 1
              if (da > 0) == (db > 0) then same = same + 1 else opposite = opposite + 1 end
            end
          end
          if moves >= LOCKSTEP_MIN_SHARED - 1 and math.max(same, opposite) >= moves * LOCKSTEP_AGREE then
            add("warning", "params_in_lockstep", ti, tname, gi, gname, string.format(
              "%s and %s share %d point times and move %s together at %d of %d steps; give each control its own "
              .. "entry, peak and release", LOCKSTEP_PARAMS[x], LOCKSTEP_PARAMS[y], #shared,
              same >= opposite and "in the same direction" or "in mirror", math.max(same, opposite), moves))
          end
        end
      end
    end
  end
end

-- 实际唱到的工程时间范围：首音起点到末音终点，裁到组的范围内。组范围默认可能远大于音符。
sung_span = function(g, ref, n)
  local off = ref:getTimeOffset()
  return math.max(g:getNote(1):getOnset() + off, ref:getOnset()), math.min(g:getNote(n):getEnd() + off, ref:getEnd())
end

-- 组级响度偏移与响度曲线在各音符中点的平均值；整句被压低时记下，等全部轨道读完再判断是否有别的轨同时在唱。
local function note_loudness(g, ref, n, ti, tname, gi, gname)
  local voice = ref:getVoice() or {}
  local offset = type(voice.paramLoudness) == "number" and voice.paramLoudness or 0
  local curve, sum = g:getParameter("loudness"), 0
  for i = 1, n do
    local note = g:getNote(i)
    sum = sum + curve:get((note:getOnset() + note:getEnd()) / 2)
  end
  local mean = sum / n
  if offset < 0 or mean <= LOUDNESS_LOW_DB then
    local a, b = sung_span(g, ref, n)
    soloCandidates[#soloCandidates + 1] = { ti = ti, tname = tname, gi = gi, gname = gname, a = a, b = b,
      offset = offset, mean = mean }
  end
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
        local sungA, sungB = sung_span(g, ref, n)
        allSpans[#allSpans + 1] = { ti, sungA, sungB }
        note_loudness(g, ref, n, ti, tname, gi, gname)
        check_shapes(g, n, ti, tname, gi, gname)
        check_lockstep(g, ti, tname, gi, gname)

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

-- 没有别的轨同时在唱的组（独唱句）被压低：响度不是削波的修法，削波在导出或混音时处理。
-- 齐唱与和声按人数分配的负响度（docs/sv-tuning-guide.md）不报。
for _, c in ipairs(soloCandidates) do
  local accompanied = false
  for _, span in ipairs(allSpans) do
    -- 音符全在组范围外时区间为空，不算有人在唱
    if span[1] ~= c.ti and span[2] < span[3] and span[2] < c.b and span[3] > c.a then accompanied = true; break end
  end
  if not accompanied then
    add("warning", "loudness_lowered", c.ti, c.tname, c.gi, c.gname, string.format(
      "a solo line is turned down (group loudness offset %.2f dB, loudness curve %.2f dB on average at note centres); "
      .. "loudness shapes the performance, it is not a fix for clipping or export level, which belong to the mix",
      c.offset, c.mean))
  end
end

return { summary = { warnings = warnings, infos = infos }, findings = findings, modeGroups = modeGroups,
  sungGroups = sungGroups, audioTracks = audioTracks }
