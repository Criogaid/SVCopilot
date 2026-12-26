-- 用 test_voice_sweep.py 传入 Python 生成的计划，真实包装器负责参数解码、回读编码和继承请求。
local fixture, source, names, plan_json = ...
local project, same = SV:getProject(), fixture.same
local function evaluate(json) return fixture.evaluate(source, json) end

project:addTrack(SV:create("Track"))
local created = evaluate(names)
assert(project.undo == 1 and #project.groups == 0)
local plan = SVMCP.decodeJson(plan_json)
assert(created == #plan.tracks and #project.tracks == #plan.tracks)
for t, line in ipairs(plan.tracks) do assert(project.tracks[t].name == line.name) end
local back = evaluate(plan_json)
same(project:getAllTempoMarks(), {{position=0, bpm=plan.bpm}})
assert(project.undo == 2)
local count, actions = 0, {}
for t, line in ipairs(plan.tracks) do
    local refs = project.tracks[t].refs
    assert(#refs == #line.settings and #back[t] == #refs)
    for i, setting in ipairs(line.settings) do
        count = count + 1
        local ref, group = refs[i], project.groups[count]
        assert(ref.group == group and group.name == setting.id)
        assert(ref.at == SV.QUARTER * (plan.lead + (i - 1) * line.length))
        assert(#group.notes == #line.phrase)
        for j, note in ipairs(group.notes) do
            local n = line.phrase[j]
            assert(note.lyrics == n.lyrics and note.pitch == n.pitch)
            assert(note.onset == SV.QUARTER * n.onset and note.duration == SV.QUARTER * n.duration)
        end
        if next(setting.modes) then
            setting.voice.vocalModeParams = setting.modes
            table.insert(actions, string.format("%d %d 0\n", t, i))
        end
        same(ref.voice, setting.voice)
        for name, value in pairs(setting.curves) do
            local curve = group.curves[name]
            assert(curve.value == value and curve.readAt == line.length * SV.QUARTER)
        end
        same(back[t][i], {voice={observed=setting.voice}, curves=setting.curves})
    end
end
assert(#project.groups == count)
assert(fixture.read(fixture.out .. ".act") == table.concat(actions))

local function reject(json)
    local ok, message = pcall(evaluate, json)
    assert(not ok and message:find("project must be blank", 1, true), tostring(message))
end
reject(plan_json)  -- 库里已有组。
project.groups = {}
reject(names)      -- 库为空但已有多条轨。
