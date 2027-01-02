-- 把分组的结束位置延到最后一个音之后 0.25 秒，免得宿主切断句尾，一步撤销。只改结束位置，不动音符和曲线，已够长的不动。
-- args: tracks=[轨道名, ...]（省略则为所有人声轨）
-- 返回改过的分组：[{track, group, lastNote, before, after}, ...]（工程秒）
local a = SVMCP.args or {}
local p = SV:getProject()
local tracks = {}
if a.tracks then
    assert(type(a.tracks) == "table" and #a.tracks > 0, "tracks must be a non-empty array")
    for i, name in ipairs(a.tracks) do tracks[i] = SVMCP.track(name) end
else
    for i = 1, p:getNumTracks() do tracks[i] = p:getTrack(i) end
end
local plan = {}
for _, track in ipairs(tracks) do
    for _, ref in ipairs(SVMCP.refs(track)) do
        local group = ref:getTarget()
        if not ref:isMain() and not ref:isInstrumental() and group:getNumNotes() > 0 then
            local last = 0
            for i = 1, group:getNumNotes() do last = math.max(last, group:getNote(i):getEnd()) end
            last = last + ref:getTimeOffset()
            local stop = math.floor(SVMCP.fromSeconds(SVMCP.toSeconds(last) + 0.25) + 0.5)
            -- 结束早于最后一个音的分组是有意截短的
            if ref:getEnd() >= last and ref:getEnd() < stop then
                plan[#plan+1] = {ref=ref, stop=stop, row={track=track:getName(), group=group:getName(),
                    lastNote=SVMCP.toSeconds(last), before=SVMCP.toSeconds(ref:getEnd()), after=SVMCP.toSeconds(stop)}}
            end
        end
    end
end
if #plan > 0 then p:newUndoRecord() end
local changed = {}
for i, item in ipairs(plan) do
    local onset, offset = item.ref:getOnset(), item.ref:getTimeOffset()
    item.ref:setTimeRange(onset, item.stop - onset)
    assert(item.ref:getOnset() == onset and item.ref:getTimeOffset() == offset and item.ref:getEnd() == item.stop,
        "The host did not keep the new range of " .. item.row.group)
    changed[i] = item.row
end
return changed
