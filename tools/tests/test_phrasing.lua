local fixture, scripts = ...
local evaluate, same = fixture.evaluate, fixture.same
local build = fixture.read(scripts .. "/build.lua")
local add = fixture.read(scripts .. "/add_group.lua")
local extend = fixture.read(scripts .. "/group_tails.lua")
local project, Q = SV:getProject(), SV.QUARTER

-- This score slows from 120 to 60 BPM at beat 4 (2 s). Both new tails cross that mark.
function project:getFileName() return "" end
function project:getSecondsFromBlick(b)
    if b <= 4 * Q then return b / (2 * Q) end
    return 2 + (b - 4 * Q) / Q
end
function project:getBlickFromSeconds(s)
    if s <= 2 then return s * 2 * Q end
    return 4 * Q + (s - 2) * Q
end

local lead = SV:create("Track")
project:addTrack(lead)
local function reference(group, offset, duration)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    ref:setTimeOffset(offset)
    lead:addGroupReference(ref)
    ref:setTimeRange(offset, duration)
    return ref
end
local main = reference(SV:create("NoteGroup"), 0, Q)
main.main, main.group.uuid = true, "blank"

local report = evaluate(build, [[{
    "blankId":"blank", "bpm":120, "tempo":[{"beat":4,"bpm":60}],
    "tracks":[{"name":"Lead", "singer":"Singer", "language":"english", "groups":[
        {"name":"Verse", "notes":[{"onset":2,"duration":1,"pitch":60,"lyrics":"la"},
                                   {"onset":3,"duration":0.75,"pitch":62,"lyrics":"da"}]}
    ]}]
}]])
assert(report.applied)
local verse = lead.refs[2]
local function range(ref) return {ref:getTimeOffset(), ref:getOnset(), ref:getEnd()} end
same(range(verse), {2 * Q, 2 * Q, 4.125 * Q})  -- 1.875 s to 2.125 s
same(verse.group.notes[2]:getEnd(), 1.75 * Q)

evaluate(add, [[{
    "track":"Harmony", "createTrack":true, "name":"Answer",
    "notes":[{"start":0.5,"end":1.8125,"pitch":64,"lyrics":"ah"}]
}]])
local answer = project.tracks[2].refs[1]
same(range(answer), {Q, Q, 4.0625 * Q})  -- 1.8125 s to 2.0625 s
same(answer.group.notes[1]:getEnd(), 2.625 * Q)
local undo = project.undo
same(evaluate(extend), {})  -- Exactly 250 ms is already enough.
assert(project.undo == undo)

-- The later onset ends earlier. Trim the start independently of the group's time offset.
local short = SV:create("Note")
short:setTimeRange(1.25 * Q, 0.25 * Q)
verse.group:addNote(short)
verse:setTimeRange(2.25 * Q, 1.5 * Q)
local repeated = reference(verse.group, 6 * Q, 1.875 * Q)
answer:setTimeRange(Q, 2.625 * Q)

-- Make the main and instrumental references eligible by timing alone.
local first = SV:create("Note")
first:setTimeRange(0, Q)
main.group:addNote(first)
local audio = reference(verse.group, 9 * Q, 1.75 * Q)
audio.instrumental = true
local empty = reference(SV:create("NoteGroup"), 11 * Q, Q / 8)
local trimmed = reference(verse.group, 12 * Q, 1.75 * Q - 1)
local longer = reference(verse.group, 14 * Q, 2.25 * Q)

same(evaluate(extend, [[{"tracks":["Lead"]}]]), {
    {track="Lead", group="Verse", lastNote=1.875, before=1.875, after=2.125},
    {track="Lead", group="Verse", lastNote=5.75, before=5.875, after=6},
})
assert(project.undo == undo + 1)
same(range(verse), {2 * Q, 2.25 * Q, 4.125 * Q})
same(range(repeated), {6 * Q, 6 * Q, 8 * Q})
same(answer:getEnd(), 3.625 * Q)

same(evaluate(extend), {{track="Harmony", group="Answer", lastNote=1.8125, before=1.8125, after=2.0625}})
same(range(answer), {Q, Q, 4.0625 * Q})
assert(project.undo == undo + 2)
same(evaluate(extend), {})
assert(project.undo == undo + 2)
same({main:getEnd(), audio:getEnd(), empty:getEnd(), trimmed:getEnd(), longer:getEnd()},
     {Q, 10.75 * Q, 11.125 * Q, 13.75 * Q - 1, 16.25 * Q})
