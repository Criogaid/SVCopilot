-- 整体替换一个分组的一条参数曲线。写入前核对全部输入，写入后逐点读回，一步撤销。
-- args: track, group, param, points=[[工程秒, 值], ...]（空数组表示清空）, interpolation="linear"（默认）| "cosine" | "cubic"
local a = assert(SVMCP.args, "Expected a curve request")
local p = SV:getProject()
local ref = SVMCP.group(a.track, a.group)
assert(not ref:isInstrumental(), "Expected a vocal group")
local g, offset = ref:getTarget(), ref:getTimeOffset()
local uses = 0
for i = 1, p:getNumTracks() do
    for _, r in ipairs(SVMCP.refs(p:getTrack(i))) do
        if not r:isInstrumental() and r:getTarget():getUUID() == g:getUUID() then uses = uses + 1 end
    end
end
assert(uses == 1, "Several references share this group, so the curve would change all of them")

-- A mode lookup can create an empty lane even if validation below rejects the request.
local isMode = type(a.param) == "string" and a.param:lower():match("^vocalmode_")
local source = isMode and assert(g:clone()) or g
local curve = assert(source:getParameter(a.param), "Unknown parameter")
local limits = curve:getDefinition().range
local mode = a.interpolation or "linear"
assert(({linear=true, cosine=true, cubic=true})[mode], "interpolation must be linear, cosine or cubic")
assert(type(a.points) == "table", "points must be an array of [seconds, value]")
local points = {}
for i, pt in ipairs(a.points) do
    assert(type(pt) == "table" and type(pt[1]) == "number" and type(pt[2]) == "number", "Invalid point " .. i)
    local at = math.floor(SVMCP.fromSeconds(pt[1]) + 0.5) - offset
    assert(i == 1 or at > points[i-1][1], "Points must be in ascending time order at point " .. i)
    assert(pt[2] >= limits[1] and pt[2] <= limits[2],
        string.format("Value outside %s range %g..%g at point %d", a.param, limits[1], limits[2], i))
    points[i] = {at, pt[2]}
end

p:newUndoRecord()
if isMode then curve = g:getParameter(a.param) end
local replaced = #curve:getAllPoints()
curve:removeAll()
curve:setInterpolationMethod(mode)
for _, pt in ipairs(points) do curve:add(pt[1], pt[2]) end
local saved = curve:getAllPoints()
assert(#saved == #points, "Point count mismatch after writing")
for i, pt in ipairs(saved) do
    assert(pt[1] == points[i][1] and math.abs(pt[2] - points[i][2]) < 0.001, "Point readback failed at " .. i)
end
return {param=a.param, points=#saved, replaced=replaced, interpolation=curve:getInterpolationMethod()}
