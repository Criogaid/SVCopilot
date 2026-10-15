-- SessionBootProbe (SVCopilot): boots the host scripting subsystem once, then
-- dumps the live project content (tracks/notes/lyrics) to the SVCopilot runtime
-- folder so the in-process RPC service can verify its object chain against the
-- engine's own view. Running this once also populates the script document
-- registry, which the service's session model depends on.

local PROBE_NAME = "SessionBootProbe"

local function escapeString(s)
  s = s:gsub("\\", "\\\\"):gsub('"', '\\"'):gsub("\n", "\\n"):gsub("\r", "\\r"):gsub("\t", "\\t")
  return '"' .. s .. '"'
end

function getClientInfo()
  return {
    name = "Session Boot Probe (SVCopilot)",
    category = "SVCopilot Probes",
    author = "SVCopilot Research",
    versionNumber = 1,
    minEditorVersion = 65537
  }
end

function main()
  local out = { probe = PROBE_NAME, ts = os.time(), ok = true, errors = {} }

  local ok, err = pcall(function()
    local project = SV:getProject()
    out.hasProject = (project ~= nil)
    if not project then return end

    out.quarterBlick = SV.QUARTER
    out.trackCount = project:getNumTracks()
    out.tracks = {}

    for ti = 0, project:getNumTracks() - 1 do
      local track = project:getTrack(ti)
      local trec = { name = track:getName(), groups = track:getNumGroups(), notes = {} }
      if track:getNumGroups() > 0 then
        local group = track:getGroup(0)
        trec.group0Notes = group:getNumNotes()
        for ni = 0, math.min(group:getNumNotes() - 1, 15) do
          local note = group:getNote(ni)
          trec.notes[#trec.notes + 1] = {
            index = ni,
            pitch = note:getPitch(),
            onset = note:getOnset(),
            duration = note:getDuration(),
            lyrics = note:getLyrics()
          }
        end
      end
      out.tracks[#out.tracks + 1] = trec
    end
  end)
  if not ok then
    out.ok = false
    out.errors[#out.errors + 1] = tostring(err)
  end

  local okw, werr = pcall(function()
    local outDir = os.getenv("LOCALAPPDATA") .. "\\SVCopilot\\runtime"
    os.execute('mkdir "' .. outDir .. '" 2> NUL')
    local outFile = outDir .. "\\session-boot-probe-result.json"
    local parts = { "{" }
    local fields = {}
    for k, v in pairs(out) do
      if type(v) == "string" then fields[#fields + 1] = '"' .. k .. '":' .. escapeString(v)
      elseif type(v) == "boolean" or type(v) == "number" then fields[#fields + 1] = '"' .. k .. '":' .. tostring(v)
      elseif type(v) == "table" then
        local raw = ""
        local okj, jerr = pcall(function()
          local function ser(x)
            if type(x) == "number" then return tostring(x) end
            if type(x) == "boolean" then return tostring(x) end
            if type(x) == "string" then return escapeString(x) end
            if type(x) ~= "table" then return "null" end
            local arr = true
            local n = 0
            for kk, _ in pairs(x) do
              if type(kk) ~= "number" then arr = false end
              n = n + 1
            end
            if arr and n > 0 then
              local items = {}
              for i = 1, n do items[i] = ser(x[i]) end
              return "[" .. table.concat(items, ",") .. "]"
            end
            local flds = {}
            for kk, vv in pairs(x) do flds[#flds + 1] = '"' .. tostring(kk) .. '":' .. ser(vv) end
            return "{" .. table.concat(flds, ",") .. "}"
          end
          raw = ser(x)
        end)
        if not okj then raw = '"ser_error:' .. tostring(jerr):gsub('"', '') .. '"' end
        fields[#fields + 1] = '"' .. k .. '":' .. raw
      end
    end
    parts[#parts + 1] = table.concat(fields, ",")
    parts[#parts + 1] = "}"
    local f, e = io.open(outFile, "w")
    if not f then error(tostring(e)) end
    f:write(table.concat(parts))
    f:close()
  end)
  if not okw then
    -- last resort: side log
    local f = io.open(os.getenv("LOCALAPPDATA") .. "\\SVCopilot\\runtime\\session-boot-probe-error.txt", "w")
    if f then f:write(tostring(werr)); f:close() end
  end

  if SV and SV.finish then
    SV:finish()
  end
end
