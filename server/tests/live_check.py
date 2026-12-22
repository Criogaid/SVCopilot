"""实机检查：在本脚本启动的 Synthesizer V 宿主上，通过 MCP 端点核对固定工具和 sv_eval。

会安装 server/dwmapi.dll、启动并结束宿主一次。只操作自己启动的进程；写入只发生在该宿主的空白工程上。
运行前不能有其它宿主在运行。用法：python -X utf8 server/tests/live_check.py
"""
import json
import math
import os
import re
import shutil
import struct
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.tests.test_mcp import check_annotations, check_eval_validation  # noqa: E402
from tools import host_session  # noqa: E402
from tools.host_session import (  # noqa: E402
    ToolError, call_tool, host_processes, install_dll, rpc, start_host, stop_host,
)

LIBRARY_COUNT_SOURCE = "return SV:getProject():getNumNoteGroupsInLibrary()"

VOCAL_MODE_GROUP_HELPERS = """
local function findGroup(name)
    for i = 1, track:getNumGroups() do
        local ref = track:getGroupReference(i)
        if ref:getTarget():getName() == name then return ref, i end
    end
    error("missing test group: " .. name)
end

local function addGroup(name, onset, mode)
    local group = SV:create("NoteGroup")
    group:setName(name)
    local note = SV:create("Note")
    note:setTimeRange(0, SV.QUARTER)
    note:setPitch(60)
    note:setLyrics("la")
    group:addNote(note)
    project:addNoteGroup(group)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    ref:setTimeOffset(onset)
    track:addGroupReference(ref)
    ref = findGroup(name)
    group:getParameter("vocalMode_" .. mode):add(0, 100)
    return ref
end
"""


def eval_lua(source):
    return call_tool("sv_eval", {"source": source})


def expect_tool_error(source):
    try:
        eval_lua(source)
    except ToolError as error:
        return str(error)
    raise AssertionError(f"expected isError for: {source}")


def wait_for_project(host, seconds=90):
    """宿主窗口出现后工程还要一会儿才就绪；等到工程可读为止。"""
    deadline = time.time() + seconds
    while True:
        try:
            return call_tool("sv_project_overview")
        except ToolError as error:
            assert host.mcp_pid in host_processes(), f"host pid {host.mcp_pid} exited while loading"
            if time.time() > deadline:
                raise AssertionError(f"project never became available: {error}")
            time.sleep(1)


def check_singer_catalog(listing):
    catalog = listing["catalog"]
    assert catalog in ("ready", "scanning", "busy", "empty", "unreadable"), listing
    assert type(listing["notReady"]) is int and listing["notReady"] >= 0, listing
    if catalog == "ready":
        assert len(listing["installed"]) >= 1, listing
    elif catalog == "empty":
        assert listing["installed"] == [], listing


def wait_for_singers():
    deadline = time.monotonic() + 30
    while True:
        # 所有轮询共用 30 秒，单次请求也不能超过剩余时间。
        listing = call_tool("sv_list_singers", timeout=deadline - time.monotonic())
        check_singer_catalog(listing)
        if listing["catalog"] == "ready":
            print("  singer catalog:", listing["catalog"], "notReady:", listing["notReady"])
            return listing["installed"]
        time.sleep(0.1)
        assert time.monotonic() < deadline, listing


def assert_no_popups(label=""):
    window = call_tool("sv_host_info")["window"]
    assert window is not None and window["enabled"] is True and window["otherWindows"] == 0, (label, window)


def check_phoneme_timing(singer):
    tool = "sv_phoneme_timing"
    group = eval_lua("""
local project = SV:getProject()
local Q = SV.QUARTER
project:newUndoRecord()
project:getTimeAxis():addTempoMark(2 * Q, 60)
local track = SV:create("Track")
track:setName("mcp timing")
project:addTrack(track)
local group = SV:create("NoteGroup")
group:setName("mcp phonemes")
local lyrics = {"la", "ka", "sa", "ta"}
for i, beat in ipairs({0, 1, 3, 4}) do
    local note = SV:create("Note")
    note:setTimeRange(beat * Q, Q)
    note:setPitch(60)
    note:setLyrics(lyrics[i])
    group:addNote(note)
end
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
ref:setTimeOffset(4 * Q)
track:addGroupReference(ref)
local trackIndex, groupIndex = SVMCP.indexOf(ref)
return {trackIndex=trackIndex, groupIndex=groupIndex}
""")
    track = {"trackIndex": group["trackIndex"]}
    main = call_tool(tool, track)
    assert main["groupIndex"] == 1 and main["notes"] == [], main
    for field in ("trackIndex", "groupIndex"):
        arguments = {**group, field: group[field] + 1}
        result = rpc("tools/call", {"name": tool, "arguments": arguments})["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, result
        assert f"{field} is out of range" in result["content"][0]["text"], result

    note_count = 4
    call_tool("sv_set_singer", {**track, "singer": singer})
    call_tool("sv_render", {"action": "waitSynthesis"})
    timing = call_tool(tool, group)
    assert timing["computed"] is True and timing["pending"] == 0, timing
    notes = timing["notes"]
    expected = eval_lua("""
local axis = SV:getProject():getTimeAxis()
local ref = SVMCP.group("mcp timing", "mcp phonemes")
local group, offset = ref:getTarget(), ref:getTimeOffset()
local g2p = SV:getPhonemesForGroup(ref)
local notes = {}
for i = 1, group:getNumNotes() do
    local note = group:getNote(i)
    notes[i] = {onset=note:getOnset(), duration=note:getDuration(),
                start=axis:getSecondsFromBlick(offset + note:getOnset()),
                finish=axis:getSecondsFromBlick(offset + note:getEnd()),
                phonemes=g2p[i]}
end
return notes
""")
    assert len(notes) == len(expected) == note_count, (notes, expected)
    for note, target in zip(notes, expected):
        for field in ("onset", "duration"):
            assert type(note[field]) is int and note[field] == target[field], (note, target)
        assert abs(note["start"] - target["start"]) < 1e-4, (note, target)
        assert abs(note["end"] - target["finish"]) < 1e-4, (note, target)
        phonemes = note["phonemes"]
        assert isinstance(phonemes, list) and len(phonemes) > 0, note
        assert [p["symbol"] for p in phonemes] == target["phonemes"].split(), (note, target)
        assert phonemes[0]["start"] >= note["start"] - 1e-4, note
        assert all(p["end"] >= p["start"] for p in phonemes), note
    multi = next((i for i, n in enumerate(notes) if len(n["phonemes"]) >= 2), None)
    if multi is not None:
        before_end = notes[multi]["phonemes"][0]["end"]
        eval_lua(f"""
local g = SVMCP.group("mcp timing", "mcp phonemes"):getTarget()
SV:getProject():newUndoRecord()
g:getNote({multi + 1}):setAttributes({{dur={{1.8}}}})
""")
        after = call_tool(tool, group)["notes"][multi]
        assert after["phonemes"][0]["end"] > before_end, (before_end, after)
        eval_lua(f"""
local g = SVMCP.group("mcp timing", "mcp phonemes"):getTarget()
SV:getProject():newUndoRecord()
g:getNote({multi + 1}):setAttributes({{dur={{}}}})
""")
        notes = call_tool(tool, group)["notes"]
    references = eval_lua("""
local project = SV:getProject()
local track, ti = SVMCP.track("mcp timing")
local target = SVMCP.group(track, "mcp phonemes"):getTarget()
project:newUndoRecord()
local ref = SV:create("NoteGroupReference")
ref:setTarget(target)
ref:setTimeOffset(12 * SV.QUARTER)
track:addGroupReference(ref)
local targets = {}
for gi, current in ipairs(SVMCP.refs(track)) do
    if not current:isMain() then
        local key = current:getTimeOffset() == 4 * SV.QUARTER and "original" or "repeated"
        targets[key] = {trackIndex=ti, groupIndex=gi}
    end
end
return targets
""")
    # Adding another reference can renumber the original, even when it points to the same target.
    group = references["original"]
    ordered = [references["repeated"], track, group]
    batch = call_tool(tool, {"groups": ordered})
    assert batch == {"groups": [call_tool(tool, target) for target in ordered]}, batch
    later, empty, first = batch["groups"]
    assert empty["notes"] == [] and empty["groupIndex"] == 1, empty
    assert first["notes"] == notes and len(later["notes"]) == len(notes), batch
    assert math.isclose(later["notes"][0]["start"] - notes[0]["start"], 8.0), batch
    assert call_tool(tool, {"groups": [group]}) == {"groups": [first]}
    bad = {"groups": [group, {"trackIndex": 4096}]}
    result = rpc("tools/call", {"name": tool, "arguments": bad})["result"]
    assert result["isError"] and "groups entry 2" in result["content"][0]["text"], result
    print("  phoneme timing checked for individual and repeated group references")


def check_vocal_mode_inheritance(track_index, fixture):
    tool = "sv_vocal_mode_inheritance"
    track = {"trackIndex": track_index}
    group_index = fixture["groupIndex"]
    group = {**track, "groupIndex": group_index}
    listed = call_tool(tool, track)
    assert listed["trackIndex"] == track_index and listed["trackName"] == fixture["trackName"]
    groups = listed["groups"]
    main_flags = fixture["groupIsMain"]
    assert [entry["groupIndex"] for entry in groups] == list(range(1, len(main_flags) + 1))
    assert [entry["isMain"] for entry in groups] == main_flags
    assert groups[0]["isMain"] is True and groups[group_index - 1]["isMain"] is False
    assert groups[group_index - 1]["vocalModeInherited"] is True

    ref_source = f"local ref = SV:getProject():getTrack({track_index}):getGroupReference({group_index})\n"
    inherited_source = ref_source + "return SVMCP.getVocalModeInherited(ref)"
    assert eval_lua(inherited_source) is groups[group_index - 1]["vocalModeInherited"]
    voice_source = ref_source + "return ref:getVoice()"
    voice_before = eval_lua(voice_source)
    params = voice_before.get("vocalModeParams") if isinstance(voice_before, dict) else voice_before
    assert not params, voice_before
    before = call_tool(tool, group)
    assert before == {**track, "trackName": fixture["trackName"], **groups[group_index - 1], "changed": False}
    assert before["vocalModeInherited"] is True and before["changed"] is False

    set_group = {**group, "inherited": False}
    flipped = call_tool(tool, set_group)
    assert flipped["vocalModeInherited"] is False and flipped["changed"] is True
    readback = call_tool(tool, group)
    assert readback["vocalModeInherited"] is False and readback["changed"] is False
    assert eval_lua(inherited_source) is readback["vocalModeInherited"]
    repeated = call_tool(tool, set_group)
    assert repeated["vocalModeInherited"] is False and repeated["changed"] is False
    assert eval_lua(voice_source) == voice_before

    main = {**track, "groupIndex": 1}
    main_before = call_tool(tool, main)
    assert main_before["isMain"] is True
    inherited = main_before["vocalModeInherited"]
    assert isinstance(inherited, bool)
    new_inherited = not inherited
    flipped = call_tool(tool, {**main, "inherited": new_inherited})
    assert flipped["vocalModeInherited"] is new_inherited and flipped["changed"] is True
    assert call_tool(tool, main)["vocalModeInherited"] is new_inherited
    restored = call_tool(tool, {**main, "inherited": inherited})
    assert restored["vocalModeInherited"] is inherited and restored["changed"] is True
    assert call_tool(tool, main)["vocalModeInherited"] is inherited

    for field, arguments in [
        ("trackIndex", {"trackIndex": fixture["trackCount"] + 1}),
        ("groupIndex", {**track, "groupIndex": len(groups) + 1}),
    ]:
        result = rpc("tools/call", {"name": tool, "arguments": arguments})["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False
        assert f"{field} is out of range" in result["content"][0]["text"], result
    print("  vocal mode inheritance checked:", listed)


def check_deferred_vocal_mode_inheritance(track_source, track_index, neighbor_name, target_name, predecessor_name, mode):
    neighbor = json.dumps(neighbor_name)
    target = json.dumps(target_name)
    predecessor = json.dumps(predecessor_name)
    mode_literal = json.dumps(mode, ensure_ascii=False)

    def flags_by_name():
        names = eval_lua(track_source + """
local names = {}
for i = 1, track:getNumGroups() do
    names[i] = track:getGroupReference(i):getTarget():getName()
end
return names
""")
        groups = call_tool("sv_vocal_mode_inheritance", {"trackIndex": track_index})["groups"]
        assert len(set(names)) == len(names) == len(groups), (names, groups)
        assert [group["groupIndex"] for group in groups] == list(range(1, len(names) + 1)), groups
        assert all(isinstance(group["vocalModeInherited"], bool) for group in groups), groups
        return {name: group["vocalModeInherited"] for name, group in zip(names, groups)}

    before = flags_by_name()
    error = expect_tool_error(track_source + f"""
project:newUndoRecord()
local ref = addGroup({predecessor}, 2 * SV.QUARTER, {mode_literal})
return SVMCP.getVocalModeInherited(ref)
""")
    assert "created or moved in this script" in error, error
    # 读取失败不撤回建组；下方移除该组，检查待写引用在下标变化后仍能定位。
    source = track_source + f"""
project:newUndoRecord()
local ref = addGroup({target}, 3 * SV.QUARTER, {mode_literal})
local _, before = findGroup({target})
SVMCP.setVocalModeInherited(ref, false)
local inherited = SVMCP.getVocalModeInherited(ref)
local _, predecessorIndex = findGroup({predecessor})
track:removeGroupReference(predecessorIndex)
local _, after = findGroup({target})
return {{before=before, after=after, inherited=inherited, voice=ref:getVoice().vocalModeParams, modeValue=ref:getTarget():getParameter("vocalMode_" .. {mode_literal}):get(0)}}
"""
    result = rpc("tools/call", {"name": "sv_eval", "arguments": {"source": source}})["result"]
    assert result["isError"] is False and result["_meta"]["sv-mcp/luaExecuted"] is True, result
    observed = json.loads(result["content"][0]["text"])
    print("  deferred target group index:", observed["before"], "->", observed["after"])
    assert observed["before"] != observed["after"], result
    assert observed["inherited"] is False, result
    assert not observed.get("voice"), result
    assert observed["modeValue"] == 100, result
    after = flags_by_name()
    assert after == {**before, target_name: False}, after

    enable_source = track_source + f"""
local ref = findGroup({target})
project:newUndoRecord()
SVMCP.setVocalModeInherited(ref, true)
return true
"""
    expected = {**before, target_name: True}
    for attempt in ("enable", "repeat enable"):
        assert eval_lua(enable_source) is True, attempt
        actual = flags_by_name()
        assert actual == expected, (attempt, actual)

    prefix = "SVMCP.setVocalModeInherited(ref, inherited): "
    for source, fragments, expected_flags in [
        (f'local ref = findGroup({target})\nSVMCP.setVocalModeInherited(ref, "no")',
         (prefix + "inherited must be a boolean",), expected),
        ("SVMCP.setVocalModeInherited(5, false)",
         (prefix + "ref must be a NoteGroupReference",), expected),
        (f"""
local ref = findGroup({target})
project:newUndoRecord()
SVMCP.setVocalModeInherited(ref, false)
error("deferred request aborted")
""", ("deferred request aborted",), expected),
        (f"""
local ref, index = findGroup({target})
local neighbor = findGroup({neighbor})
project:newUndoRecord()
SVMCP.setVocalModeInherited(neighbor, true)
SVMCP.setVocalModeInherited(ref, false)
track:removeGroupReference(index)
return true
""", ("尝试获取一个已删除的",), before),
    ]:
        result = rpc("tools/call", {"name": "sv_eval",
                                    "arguments": {"source": track_source + source}})["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is True, result
        assert all(fragment in result["content"][0]["text"] for fragment in fragments), result
        actual = flags_by_name()
        assert actual == expected_flags, (fragments, actual)
    print("  deferred vocal mode inheritance checked")


def check_project(track_source, track_index, group_names):
    zero_range, overlap_lead, clipped, clean = map(json.dumps, group_names)
    indices = eval_lua(track_source + f"""
local Q = SV.QUARTER
local function addCheckGroup(name, noteBeats, offsetBeats)
    local group = SV:create("NoteGroup")
    group:setName(name)
    for _, beat in ipairs(noteBeats) do
        local note = SV:create("Note")
        note:setTimeRange(beat * Q, Q)
        note:setPitch(60)
        note:setLyrics("la")
        group:addNote(note)
    end
    project:addNoteGroup(group)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    if offsetBeats then ref:setTimeOffset(offsetBeats * Q) end
    track:addGroupReference(ref)
end

project:newUndoRecord()
addCheckGroup({zero_range}, {{4}})
addCheckGroup({overlap_lead}, {{0, 1}}, 12)
addCheckGroup({clipped}, {{0, 1, 3, 4, 7, 8}}, 13)
addCheckGroup({clean}, {{0}}, 24)

local indices = {{}}
for _, name in ipairs({{{zero_range}, {overlap_lead}, {clipped}, {clean}}}) do
    local _, index = findGroup(name)
    indices[name] = index
end
return indices
""")

    def track_findings():
        before = call_tool("sv_project_overview")
        library_count = eval_lua(LIBRARY_COUNT_SOURCE)
        report = call_tool("sv_check_project")
        assert call_tool("sv_project_overview") == before
        assert eval_lua(LIBRARY_COUNT_SOURCE) == library_count
        assert set(report) == {"summary", "findings"}, report
        assert report["summary"]["inheritanceChecked"] is True, report
        assert report["summary"]["singersChecked"] is True, report
        findings = report["findings"]
        for severity, count_key in (("warning", "warnings"), ("info", "infos")):
            assert report["summary"][count_key] == sum(entry["severity"] == severity for entry in findings), report
        return [entry for entry in findings if entry["track"] == track_index]

    zero_name, _, clipped_name, clean_name = group_names
    before = track_findings()
    group_findings = {(entry.get("group"), entry.get("groupName"), entry["code"], entry["severity"])
                      for entry in before}
    expected = {
        (indices[zero_name], zero_name, "range_starts_at_zero", "warning"),
        (indices[clipped_name], clipped_name, "overlapping_groups", "warning"),
        (indices[clipped_name], clipped_name, "multi_phrase_group", "info"),
    }
    assert expected <= group_findings, (expected - group_findings, before)
    assert not any(entry.get("group") == indices[clean_name] for entry in before), before
    phrases = [entry for entry in before if entry["code"] == "multi_phrase_group"
               and entry["group"] == indices[clipped_name]]
    assert [(entry["phrases"], entry["breakAfterNotes"]) for entry in phrases] == [(3, [2, 4])], phrases
    print("  project check verified")


def check_curve_warnings(track_name, harmony_name, groups):
    call_tool("sv_eval", {"args": {"lead": track_name, "harmony": harmony_name, "groups": groups}, "source": """
local project, Q = SV:getProject(), SV.QUARTER
local names = SVMCP.args.groups
local function phrase(track, name, beat, count, spacing)
    local group = SV:create("NoteGroup")
    group:setName(name)
    local step = (spacing or 1) * Q
    for i = 0, count - 1 do
        local note = SV:create("Note")
        note:setTimeRange(i * step, Q)
        note:setPitch(64)
        note:setLyrics("la")
        group:addNote(note)
    end
    project:addNoteGroup(group)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    ref:setTimeOffset(beat * Q)
    track:addGroupReference(ref)
    return SVMCP.group(track, name)
end

local lead = SVMCP.track(SVMCP.args.lead)
project:newUndoRecord()
local harmony = SV:create("Track")
harmony:setName(SVMCP.args.harmony)
project:addTrack(harmony)
local solo = phrase(lead, names.solo_low, 32, 4)
solo:setVoice{paramLoudness=-4}
local curveLow = phrase(lead, names.curve_low, 48, 4):getTarget():getParameter("loudness")
curveLow:add(0, -3)
curveLow:add(4 * Q, -3)
local leadWithHarmony = phrase(lead, names.lead_with_harm, 64, 4)
local harm = phrase(harmony, names.harm_low, 64, 4)
leadWithHarmony:setVoice{paramLoudness=-4}
harm:setVoice{paramLoudness=-7}
assert(solo:getVoice().paramLoudness == -4 and leadWithHarmony:getVoice().paramLoudness == -4
       and harm:getVoice().paramLoudness == -7)

local stamped = phrase(lead, names.stamped, 96, 10):getTarget()
local tension = stamped:getParameter("tension")
local loudness = stamped:getParameter("loudness")
local breathiness = stamped:getParameter("breathiness")
for i = 0, stamped:getNumNotes() - 1 do
    tension:add(i * Q + Q / 4, 0.2)
    tension:add(i * Q + 3 * Q / 4, -0.1)
    loudness:add(i * Q + Q / 2, i % 2 == 0 and 2 or -1)
    breathiness:add(i * Q + Q / 2, i % 2 == 0 and 0.3 or -0.2)
end

local clean = phrase(lead, names.clean, 128, 10):getTarget()
local level = clean:getParameter("loudness")
local effort = clean:getParameter("tension")
for i = 1, 6 do
    local t = (i - 0.5) * Q
    level:add(t, i)
    effort:add(t, i / 10)
end
-- 六对占八点的 75%；若重复配对第一个 tension 点，就会误达到 80%。
level:add(Q / 2 + Q / 128, 1.01)
level:add(8.5 * Q, 3)
effort:add(7.5 * Q, 0.2)
effort:add(9.5 * Q, 0.3)

local junctions = phrase(lead, names.junction_points, 144, 8):getTarget():getParameter("tension")
-- 四个连接点各归一个音符。其余四点只落在第一个音符里。
for beat = 1, 7, 2 do
    junctions:add(beat * Q, 0.2)
end
for i = 1, 4 do
    junctions:add(i * (Q / 5), 0.2)
end

-- 同一个和声组的两个音符位于 164–165 和 172–173 拍，独唱位于中间的空隙。
phrase(harmony, names.harmony_gap, 164, 2, 8)
local soloInGap = phrase(lead, names.solo_in_gap, 168, 1)
soloInGap:setVoice{paramLoudness=-4}
assert(soloInGap:getVoice().paramLoudness == -4)
"""})

    expected = [
        ("solo_low", "loudness_lowered", ()),
        ("curve_low", "loudness_lowered", ()),
        ("solo_in_gap", "loudness_lowered", ()),
        ("stamped", "notewise_points", ("loudness",)),
        ("stamped", "notewise_points", ("tension",)),
        ("stamped", "notewise_points", ("breathiness",)),
        ("stamped", "repeated_shape", ("tension",)),
        ("stamped", "params_in_lockstep", ("loudness", "breathiness")),
    ]
    codes = {code for _, code, _ in expected}
    report = call_tool("sv_check_project")
    remaining = [entry for entry in report["findings"]
                 if entry["code"] in codes and entry.get("groupName") in groups.values()]
    for name, code, params in expected:
        matches = [entry for entry in remaining if entry["groupName"] == groups[name] and entry["code"] == code
                   and all(param in entry["message"] for param in params)]
        assert len(matches) == 1 and matches[0]["severity"] == "warning", (name, code, params, remaining)
        assert matches[0]["trackName"] == track_name, matches[0]
        remaining.remove(matches[0])
    assert not remaining, remaining
    print("  project curve warnings verified")


def check_project_vocal_modes(folder, singer):
    installed = call_tool("sv_list_singers")["installed"]
    mode = next(s["vocalModes"][0] for s in installed if s["name"] == singer and s["vocalModes"])
    loc = eval_lua("""
local project = SV:getProject()
local track, ti = SVMCP.track("mcp timing")
project:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName("mcp vocal modes")
local note = SV:create("Note")
note:setTimeRange(0, SV.QUARTER)
note:setPitch(60)
note:setLyrics("la")
group:addNote(note)
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
ref:setTimeOffset(20 * SV.QUARTER)
track:addGroupReference(ref)
local _, gi = SVMCP.indexOf(ref)
return {trackIndex=ti, groupIndex=gi, name=group:getName()}
""")
    mode_svp = folder / "check-vocal-modes.svp"
    call_tool("sv_save_project", {"path": str(mode_svp), "overwrite": True})
    doc = json.loads(mode_svp.read_bytes().rstrip(b"\0"))
    track_doc = doc["tracks"][loc["trackIndex"] - 1]
    lib = {g["uuid"]: g["name"] for g in doc["library"]}
    matched = False
    for ref in track_doc.get("groups", []):
        if lib.get(ref.get("groupID")) == loc["name"]:
            ref["voice"]["vocalModeInherited"] = True
            ref["voice"]["vocalModeParams"] = {mode: 42}
            matched = True
    assert matched, (loc, track_doc.get("groups"))
    mode_svp.write_text(json.dumps(doc), encoding="utf-8")
    call_tool("sv_open_project", {"path": str(mode_svp)})
    report = call_tool("sv_check_project")
    assert report["summary"]["inheritanceChecked"] is True, report
    codes = {f["code"] for f in report["findings"] if f["track"] == loc["trackIndex"] and f.get("groupName") == loc["name"]}
    assert {"inherited_modes_ignored", "mode_off_step"} <= codes, (codes, report)
    call_tool("sv_vocal_mode_inheritance", {"trackIndex": loc["trackIndex"], "groupIndex": loc["groupIndex"], "inherited": False})
    report_after = call_tool("sv_check_project")
    codes_after = {f["code"] for f in report_after["findings"] if f["track"] == loc["trackIndex"] and f.get("groupName") == loc["name"]}
    assert "inherited_modes_ignored" not in codes_after and "mode_off_step" in codes_after, codes_after
    print("  native vocalModeParams check verified")


def check_add_audio_track(folder):
    track_count_source = "return SV:getProject():getNumTracks()"
    count_before = eval_lua(track_count_source)
    no_extension = folder / "no-extension"
    unsupported = folder / "unsupported.xyz"
    no_extension.touch()
    unsupported.touch()

    def import_audio(path):
        return rpc("tools/call", {"name": "sv_add_audio_track", "arguments": {"path": str(path)}})["result"]

    for path, reason in (
        ("relative.wav", "must be an absolute path"),
        (folder / "missing.wav", "does not exist"),
        (folder, "is a folder"),
        (no_extension, "has no extension"),
        (unsupported, "does not support this audio format"),
    ):
        result = import_audio(path)
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (path, result)
        assert reason in result["content"][0]["text"], (path, result)
        count_after = eval_lua(track_count_source)
        assert count_after == count_before, (path, count_before, count_after)

    audio_path = folder / "backing.wav"
    sample_rate_hz = 44100
    duration_seconds = 2
    sample_width_bytes = 2
    with wave.open(str(audio_path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(sample_width_bytes)
        audio.setframerate(sample_rate_hz)
        audio.writeframes(bytes(sample_rate_hz * duration_seconds * sample_width_bytes))

    result = import_audio(audio_path)
    assert result["isError"] is False and result["_meta"]["sv-mcp/luaExecuted"] is True, result
    imported = json.loads(result["content"][0]["text"])
    track_index = imported["trackIndex"]
    track_name = imported["trackName"]
    assert track_index == count_before + 1, imported
    assert isinstance(track_name, str) and track_name, imported
    assert imported["path"].casefold() == os.path.abspath(audio_path).casefold(), imported

    reference_source = f"""
local project = SV:getProject()
local track = project:getTrack({track_index})
local ref = track:getGroupReference(1)
"""
    observed = eval_lua(reference_source + f"""
return {{count=project:getNumTracks(), name=track:getName(), main=ref:isMain(),
         instrumental=ref:isInstrumental(), offset=ref:getTimeOffset(), duration=ref:getDuration(),
         expectedDuration=project:getTimeAxis():getBlickFromSeconds({duration_seconds})}}
""")
    assert observed["count"] == track_index and observed["name"] == track_name, (imported, observed)
    assert observed["main"] is True and observed["instrumental"] is True, observed
    assert observed["offset"] == 0, observed
    assert math.isclose(observed["duration"], observed["expectedDuration"], rel_tol=0.0005), observed

    expected_offset = eval_lua(reference_source + """
local offset = SV.QUARTER * 4
project:newUndoRecord()
ref:setTimeOffset(offset)
return offset
""")
    actual_offset = eval_lua(reference_source + "return ref:getTimeOffset()")
    assert actual_offset == expected_offset, (expected_offset, actual_offset)

    track = call_tool("sv_project_overview")["tracks"][track_index - 1]
    assert track["instrumental"] is True and track["audioExists"] is True, track
    assert Path(track["audioPath"]).resolve() == audio_path.resolve(), track
    report = call_tool("sv_check_project")
    assert report["summary"]["audioChecked"] is True, report
    assert isinstance(report["findings"], list), report
    assert all(entry["track"] != track_index and entry["trackName"] != track_name for entry in report["findings"]), report
    print("  add audio track checks passed")


def save_project_result(arguments):
    result = rpc("tools/call", {"name": "sv_save_project", "arguments": arguments})["result"]
    assert result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
    return result


def check_save_project(folder):
    file_name_source = "return SV:getProject():getFileName()"
    rename_track_source = """
local project = SV:getProject()
project:newUndoRecord()
project:getTrack(1):setName({})
"""

    def expect_refusal(arguments, reason):
        result = save_project_result(arguments)
        assert result["isError"] is True and reason in result["content"][0]["text"], (arguments, result)
        print("  save refused:", result["content"][0]["text"])

    def save(arguments, target, saved_as):
        result = save_project_result(arguments)
        assert result["isError"] is False, (arguments, result)
        saved = json.loads(result["content"][0]["text"])
        assert saved["savedAs"] is saved_as and Path(saved["path"]) == target, (arguments, saved)
        assert eval_lua(file_name_source) == saved["path"], saved
        assert call_tool("sv_host_info")["project"] == {"fileName": saved["path"], "modified": False}
        return saved["path"]

    def saved_track_name(path):
        project = json.loads(path.read_bytes().removesuffix(b"\0"))
        return project["tracks"][0]["name"]

    expect_refusal({}, "never been saved")
    expect_refusal({"path": "relative.svp"}, "must be an absolute path")
    expect_refusal({"path": str(folder / "a.txt")}, "must end in .svp")
    expect_refusal({"path": str(folder / "missing" / "a.svp")}, "target folder does not exist")

    first_file = folder / "a.svp"
    first_marker = f"mcp save check {uuid4().hex}"
    eval_lua(rename_track_source.format(json.dumps(first_marker)))
    first_path = save({"path": str(first_file)}, first_file, saved_as=True)
    assert saved_track_name(first_file) == first_marker, first_file
    first_mtime = first_file.stat().st_mtime_ns

    second_marker = first_marker + " updated"
    eval_lua(rename_track_source.format(json.dumps(second_marker)))
    time.sleep(1.1)
    assert save({}, first_file, saved_as=False) == first_path
    assert saved_track_name(first_file) == second_marker, first_file
    assert first_file.stat().st_mtime_ns != first_mtime, first_file

    second_file = folder / "b.svp"
    placeholder = b"mcp save check placeholder"
    second_file.write_bytes(placeholder)
    expect_refusal({"path": str(second_file)}, "pass overwrite=true")
    assert second_file.read_bytes() == placeholder, second_file
    assert eval_lua(file_name_source) == first_path
    second_path = save({"path": str(second_file), "overwrite": True}, second_file, saved_as=True)
    assert saved_track_name(second_file) == second_marker, second_file

    time.sleep(1.1)
    assert save({"path": str(second_file.with_name("B.SVP"))}, second_file, saved_as=False) == second_path
    # Import into a *named* project. An untitled one stores absolute paths and hides Save As failures.
    media = folder / "media"
    media.mkdir()
    backing = media / "伴奏.wav"
    with wave.open(str(backing), "wb") as wav:
        wav.setparams((2, 2, 44100, 0, "NONE", ""))
        # Only the left input has signal. Two copies of a mono export must fail the stereo check.
        wav.writeframes((b"\x00\x20\x00\x00" * 50 + b"\x00\xe0\x00\x00" * 50) * 441)
    imported = call_tool("sv_add_audio_track", {"path": str(backing)})
    eval_lua('local p=SV:getProject(); p:newUndoRecord(); p:getTrack(p:getNumTracks()):setName("SaveAs BGM")')
    source = folder / "source.svp"
    save({"path": str(source)}, source, saved_as=True)
    target_dir = folder / "sub" / "take"
    target_dir.mkdir(parents=True)
    target = target_dir / "copy.svp"
    save({"path": str(target)}, target, saved_as=True)
    upstairs = folder / "sub" / "upstairs.svp"
    save({"path": str(upstairs)}, upstairs, saved_as=True)
    # Every copy stores the audio relative to its own folder, as the host does when it relocates a project.
    for path in (source, target, upstairs):
        doc = json.loads(path.read_bytes().rstrip(b"\0"))
        audio = doc["tracks"][imported["trackIndex"] - 1]["mainRef"]["audio"]
        assert not Path(audio["filename"]).is_absolute(), audio["filename"]
        assert (path.parent / audio["filename"]).resolve() == backing.resolve(), (path, audio["filename"])
    build = ROOT / "server" / "build"
    if build.drive.casefold() != folder.drive.casefold():
        # The temp folder and checkout can be on different drives. An absolute path is then required.
        with TemporaryDirectory(dir=build) as other:
            cross = Path(other) / "other-drive.svp"
            save({"path": str(cross)}, cross, saved_as=True)
            doc = json.loads(cross.read_bytes().rstrip(b"\0"))
            raw = doc["tracks"][imported["trackIndex"] - 1]["mainRef"]["audio"]["filename"]
            assert Path(raw).is_absolute() and Path(raw).resolve() == backing.resolve(), raw
            call_tool("sv_open_project", {"path": str(second_file)})
            call_tool("sv_open_project", {"path": str(cross)})
            track = call_tool("sv_project_overview")["tracks"][imported["trackIndex"] - 1]
            assert track["name"] == "SaveAs BGM" and track["audioExists"] is True, track
            assert Path(track["audioPath"]).resolve() == backing.resolve(), track
            call_tool("sv_open_project", {"path": str(second_file)})
            print("  cross-drive Save As and reopen passed")
    else:
        call_tool("sv_open_project", {"path": str(second_file)})
    print("  save project checks passed")


def check_relocated_audio(folder):
    # Run after the initial idle-state check. The host retains the last export across opens.
    target = folder / "sub" / "upstairs.svp"
    call_tool("sv_open_project", {"path": str(target), "discardChanges": True})
    export = call_tool("sv_render", {"action": "start", "destination": str(folder), "filename": "rebased",
                                     "tracks": ["SaveAs BGM"], "mixdown": False})
    status = call_tool("sv_render", {"action": "wait"})
    assert status["state"] == "idle" and not status["lastExport"]["aborted"], status
    with wave.open(export["files"][0], "rb") as wav:
        pcm = wav.readframes(wav.getnframes())
        assert any(8 <= v < 128 for v in pcm[wav.getsampwidth() - 1::wav.getsampwidth()]), "Reopened audio is silent"
    original = json.loads(target.read_bytes().rstrip(b"\0"))["renderConfig"]
    stereo = call_tool("sv_render", {"action": "start", "filename": "stereo", "tracks": ["SaveAs BGM"],
                                     "mixdown": True, "channels": 2, "sampleRate": 44100, "bitDepth": 16})
    # No status/wait call. The host must restore the format on its own before permitting a save.
    restored = target.with_name("restored.svp")
    deadline = time.monotonic() + 15
    while True:
        saved = save_project_result({"path": str(restored)})
        if not saved["isError"]:
            break
        assert "temporary channel count" in saved["content"][0]["text"] and time.monotonic() < deadline, saved
        time.sleep(0.1)
    check_saved_format(restored, original)
    assert len(stereo["files"]) == 2, stereo
    for path in stereo["files"]:
        with wave.open(path, "rb") as wav:
            assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (2, 44100, 2), wav.getparams()
            left, right = zip(*struct.iter_unpack("<hh", wav.readframes(44100)))
            assert max(left) > 1000 and max(map(abs, right)) < max(left) // 4, (max(left), max(right))
    print("  stereo mix and stem preserve the left-only input; automatic format restoration passed")
    backing = folder / "media" / "伴奏.wav"
    tracks = call_tool("sv_project_overview")["tracks"]
    index = next(i for i, t in enumerate(tracks) if t["name"] == "SaveAs BGM")
    assert Path(tracks[index]["audioPath"]).resolve() == backing.resolve() and tracks[index]["audioExists"] is True, tracks[index]
    moved = backing.rename(backing.with_suffix(".moved"))
    try:
        assert call_tool("sv_project_overview")["tracks"][index]["audioExists"] is False
        report = call_tool("sv_check_project")
        missing = [f for f in report["findings"] if f["code"] == "missing_audio"]
        assert len(missing) == 1 and missing[0]["track"] == index + 1, report
        assert Path(missing[0]["audioPath"]).resolve() == backing.resolve() and missing[0]["trackName"] == "SaveAs BGM", missing
        assert report["summary"]["warnings"] == sum(f["severity"] == "warning" for f in report["findings"])
        # Save As must preserve where the missing media belongs so reconnecting the file works.
        call_tool("sv_save_project", {"path": str(folder / "without-media.svp")})
        missing_track = call_tool("sv_project_overview")["tracks"][index]
        assert Path(missing_track["audioPath"]).resolve() == backing.resolve() and missing_track["audioExists"] is False, missing_track
    finally:
        moved.rename(backing)
    assert call_tool("sv_project_overview")["tracks"][index]["audioExists"] is True
    assert call_tool("sv_host_info")["project"]["modified"] is False
    print("  relocated audio playback and missing file checks passed")


def check_initial_tempo():
    observed = eval_lua("""
local project = SV:getProject()
local axis = project:getTimeAxis()
project:newUndoRecord()
assert(axis:removeTempoMark(0))
axis:addTempoMark(0, 121)
assert(axis:removeMeasureMark(0))
axis:addMeasureMark(0, 3, 4)
return { bpm = axis:getTempoMarkAt(0).bpm, seconds = axis:getSecondsFromBlick(121 * SV.QUARTER),
         measure = axis:getMeasureAt(3 * SV.QUARTER) }
""")
    assert observed["bpm"] == 121 and math.isclose(observed["seconds"], 60), observed
    assert observed["measure"] == 1, observed
    assert call_tool("sv_host_info")["project"]["modified"] is True
    print("  beat-zero tempo and meter checks passed")


def check_open_project(folder):
    state_source = """
local project = SV:getProject()
return {path=project:getFileName(), trackName=project:getTrack(1):getName()}
"""

    def rename_track(name):
        eval_lua(f"""
local project = SV:getProject()
project:newUndoRecord()
project:getTrack(1):setName({json.dumps(name)})
""")

    def save_fixture(path, track_name):
        rename_track(track_name)
        saved = call_tool("sv_save_project", {"path": str(path)})
        assert Path(saved["path"]) == path, saved
        return {"path": saved["path"], "trackName": track_name}

    def expect_refusal(arguments, reason, expected_state):
        result = rpc("tools/call", {"name": "sv_open_project", "arguments": arguments})["result"]
        assert result["isError"] is True and reason in result["content"][0]["text"], (arguments, result)
        observed = eval_lua(state_source)
        assert observed == expected_state, (arguments, observed, expected_state)

    def open_fixture(expected_state, **options):
        arguments = {"path": expected_state["path"], **options}
        opened = call_tool("sv_open_project", arguments)
        assert set(opened) == {"path", "discardedChanges"}, (arguments, opened)
        assert Path(opened["path"]) == Path(expected_state["path"]), (arguments, opened)
        observed = eval_lua(state_source)
        assert observed == {**expected_state, "path": opened["path"]}, (arguments, opened, observed)
        return opened["discardedChanges"]

    first = save_fixture(folder / "open-a.svp", "mcp open check A")
    second = save_fixture(folder / "open-b.svp", "mcp open check B")

    wrong_extension = folder / "wrong-extension.txt"
    wrong_extension.touch()
    directory = folder / "directory.svp"
    directory.mkdir()
    invalid = folder / "invalid.svp"
    invalid.write_text("{}", encoding="utf-8")
    for path, reason in (
        ("relative.svp", '"path" must be an absolute path'),
        (wrong_extension, '"path" must end in .svp.'),
        (folder / "missing.svp", "The project file does not exist."),
        (directory, "The path is a folder, not a project file."),
        (invalid, 'The file is not a Synthesizer V project (.svp JSON with a "tracks" list).'),
    ):
        expect_refusal({"path": str(path)}, reason, second)

    assert open_fixture(first) is False
    assert open_fixture(second) is False
    assert open_fixture(second) is False

    edited = {**second, "trackName": "mcp open check unsaved"}
    rename_track(edited["trackName"])
    unsaved_reason = ("The open project has unsaved changes. Save it first with sv_save_project, "
                      "or pass discardChanges=true to drop them.")
    expect_refusal({"path": second["path"]}, unsaved_reason, edited)
    expect_refusal({"path": second["path"], "discardChanges": False}, unsaved_reason, edited)
    assert open_fixture(second, discardChanges=True) is True
    assert_no_popups("after open checks")
    print("  open project checks passed")


def check_svmcp_json(folder):
    args = {"a": 1, "s": "中文", "list": [1, None, True], "obj": {"x": 2}}
    assert call_tool("sv_eval", {"source": "return SVMCP.args", "args": args}) == args
    assert eval_lua("return SVMCP.args == nil") is True

    def invoke(arguments):
        return rpc("tools/call", {"name": "sv_eval", "arguments": arguments})["result"]

    check_eval_validation(invoke, folder)
    script = folder / "参数.lua"
    script.write_text('return {label = "参数", args = SVMCP.args}', encoding="utf-8-sig")
    result = call_tool("sv_eval", {"file": str(script), "args": args})
    assert result == {"label": "参数", "args": args}, result
    script.write_text("return SVMCP.args == nil", encoding="utf-8")
    assert call_tool("sv_eval", {"file": str(script)}) is True

    input_path = folder / "svmcp-input.json"
    output_path = folder / "svmcp-output.json"
    lyric = 'café "la" \\ 😀'
    data = {"arr": [lyric, None, "尾音"], "empty": {}, "nested": [[1, 2], [True, False]]}
    input_path.write_bytes(b"\xef\xbb\xbf" + json.dumps(data, ensure_ascii=True).encode("ascii") + b"\0\0")
    output_path.write_text(" " * 4096, encoding="utf-8")

    observed = eval_lua(f"""
local data = SVMCP.readJson([[{input_path.as_posix()}]])
local bytes = SVMCP.writeJson([[{output_path.as_posix()}]], {{
    arr = data.arr, empty = data.empty, nested = data.nested,
    nonfinite = {{0/0, math.huge, -math.huge}}
}})
return {{length = #data.arr, nullSlot = data.arr[2] == SVMCP.null,
         empty = next(data.empty) == nil, bytes = bytes}}
""")
    assert observed["length"] == len(data["arr"]) and observed["nullSlot"], observed
    assert observed["empty"], observed
    assert observed["bytes"] == output_path.stat().st_size, observed
    assert observed["bytes"] < 4096, observed
    with output_path.open(encoding="utf-8") as stream:
        written = json.load(stream)
    assert written == {**data, "empty": [], "nonfinite": [None, None, None]}, written

    canonical = '{"a":[1,null,true,false],"z":[]}'
    encoded = eval_lua('return SVMCP.encodeJson(SVMCP.decodeJson([[ { "z": {}, "a": [1,null,true,false] } ]]))')
    assert encoded == canonical, encoded
    assert eval_lua(f"return SVMCP.encodeJson(SVMCP.decodeJson([[{encoded}]]))") == canonical
    assert eval_lua("return SVMCP.encodeJson(-0.0)") == "0"

    for malformed in ('[1,]', '[1 2]', r'"\ud83d"', 'truX', 'true false', '"unclosed', '"a\x01b"'):
        error = expect_tool_error(f"return SVMCP.decodeJson([=[{malformed}]=])")
        assert error.startswith("SVMCP.decodeJson: invalid JSON at byte "), (malformed, error)

    missing = folder / "missing.json"
    missing_parent = folder / "missing-folder" / "output.json"
    for source, prefix in (
        (f"return SVMCP.readJson([[{missing.as_posix()}]])", "SVMCP.readJson: cannot open"),
        (f"return SVMCP.writeJson([[{missing_parent.as_posix()}]], {{}})", "SVMCP.writeJson: cannot open"),
        ("return SVMCP.encodeJson({f = print})", "SVMCP.encodeJson value"),
        ("return {f = print}", "result contains a function, which cannot be returned;"),
        ("return {[false] = 1}", "result table has a non-string key outside a plain sequence"),
    ):
        error = expect_tool_error(source)
        assert error.startswith(prefix), (source, error)


def check_svmcp_lookup(overview):
    track_name = overview["tracks"][0]["name"]
    track_literal = json.dumps(track_name, ensure_ascii=False)
    found = eval_lua(f"""
local track, index = SVMCP.track({track_literal})
return {{name = track:getName(), index = index}}
""")
    assert found == {"name": track_name, "index": 1}, found

    group_name = f"svmcp lookup {uuid4().hex}"
    absent_name = group_name + " missing"
    error = expect_tool_error(f"return SVMCP.track({json.dumps(absent_name)})")
    assert error.startswith(f'SVMCP.track: no track named "{absent_name}" (tracks: 1='), error
    for index, track in enumerate(overview["tracks"], start=1):
        entry = f'{index}={json.dumps(track["name"], ensure_ascii=False)}'
        assert entry in error, (entry, error)

    error = expect_tool_error(f"return SVMCP.group({track_literal}, {json.dumps(absent_name)})")
    assert f'has no group named "{absent_name}"' in error, error
    error = expect_tool_error("return SVMCP.indexOf({})")
    assert "ref must be a NoteGroupReference" in error, error

    group_literal = json.dumps(group_name)
    library_count = eval_lua(LIBRARY_COUNT_SOURCE)
    try:
        observed = eval_lua(f"""
local project = SV:getProject()
local track = project:getTrack(1)
project:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName({group_literal})
local note = SV:create("Note")
note:setTimeRange(0, SV.QUARTER)
note:setPitch(60)
note:setLyrics("la")
group:addNote(note)
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
ref:setTimeOffset(4 * SV.QUARTER)
track:addGroupReference(ref)

local byTrack, trackGroupIndex = SVMCP.group(track, {group_literal})
local byName, nameGroupIndex = SVMCP.group({track_literal}, {group_literal})
local trackIndex, groupIndex = SVMCP.indexOf(byTrack)
local refs = SVMCP.refs(track)
return {{trackIndex = trackIndex, groupIndex = groupIndex, trackGroupIndex = trackGroupIndex,
         nameGroupIndex = nameGroupIndex, refCount = #refs, groupCount = track:getNumGroups(),
         nameMatches = byName:getTarget():getUUID() == group:getUUID(),
         refInOrder = refs[groupIndex]:getTarget():getUUID() == group:getUUID()}}
""")
        assert observed["trackIndex"] == 1 and observed["groupIndex"] > 1, observed
        assert observed["groupIndex"] == observed["trackGroupIndex"] == observed["nameGroupIndex"], observed
        assert observed["refCount"] == observed["groupCount"], observed
        assert observed["nameMatches"] and observed["refInOrder"], observed
    finally:
        eval_lua(f"""
local project = SV:getProject()
local track = project:getTrack(1)
project:newUndoRecord()
for i = track:getNumGroups(), 2, -1 do
    if track:getGroupReference(i):getTarget():getName() == {group_literal} then
        track:removeGroupReference(i)
    end
end
for i = project:getNumNoteGroupsInLibrary(), 1, -1 do
    if project:getNoteGroup(i):getName() == {group_literal} then
        project:removeNoteGroup(i)
        break
    end
end
""")
    assert eval_lua(LIBRARY_COUNT_SOURCE) == library_count
    assert call_tool("sv_project_overview") == overview


def check_svmcp_time():
    observed = eval_lua("""
local axis = SV:getProject():getTimeAxis()
local blicks = SVMCP.beats(1.5)
local seconds = SVMCP.toSeconds(blicks)
local expectedSeconds = axis:getSecondsFromBlick(1.5 * SV.QUARTER)
return {blicks = blicks, quarter = SV.QUARTER, beats = SVMCP.toBeats(blicks),
        rounded = SVMCP.beats(1.75 / SV.QUARTER), seconds = seconds, expectedSeconds = expectedSeconds,
        converted = SVMCP.fromSeconds(expectedSeconds), expectedBlicks = axis:getBlickFromSeconds(expectedSeconds),
        roundTrip = SVMCP.fromSeconds(seconds)}
""")
    assert observed["blicks"] == 1.5 * observed["quarter"] and observed["rounded"] == 2, observed
    assert observed["beats"] == 1.5, observed
    assert math.isclose(observed["seconds"], observed["expectedSeconds"], rel_tol=0, abs_tol=1e-9), observed
    assert observed["converted"] == observed["expectedBlicks"] == observed["roundTrip"] == observed["blicks"], observed
    error = expect_tool_error('return SVMCP.beats("x")')
    assert "SVMCP.beats" in error and "expected a finite number" in error, error


def check_dialogs_blocked():
    assert eval_lua("return SVMCP.pitchFrames == nil") is True
    for fn, call_expr in (
        ("showMessageBox", 'SV:showMessageBox("t", "m")'),
        ("showMessageBoxAsync", 'SV:showMessageBoxAsync("t", "m")'),
        ("showOkCancelBox", 'SV:showOkCancelBox("t", "m")'),
        ("showOkCancelBoxAsync", 'SV:showOkCancelBoxAsync("t", "m")'),
        ("showYesNoCancelBox", 'SV:showYesNoCancelBox("t", "m")'),
        ("showYesNoCancelBoxAsync", 'SV:showYesNoCancelBoxAsync("t", "m")'),
        ("showInputBox", 'SV:showInputBox("t", "m", "")'),
        ("showInputBoxAsync", 'SV:showInputBoxAsync("t", "m", "")'),
        ("showCustomDialog", 'SV:showCustomDialog({})'),
        ("showCustomDialogAsync", 'SV:showCustomDialogAsync({})'),
    ):
        error = expect_tool_error(f"return {call_expr}")
        assert f"host dialogs (SV:{fn}) are disabled" in error, (fn, error)
        assert_no_popups(f"after blocked {fn}")
    for target_expr in (
        'SV:create("NoteGroup")',
        'SV:getProject():getTrack(1):getGroupReference(1):getTarget()',
    ):
        for name in ("rapIntonation", "RapIntonation"):
            for _ in range(2):
                error = expect_tool_error(f'local g = {target_expr}\nreturn g:getParameter("{name}")')
                assert "rapIntonation" in error and "disabled on 1.11.0b1" in error, (target_expr, name, error)
        range_after = eval_lua(f'local g = {target_expr}\nreturn g:getParameter("pitchDelta"):getDefinition().range')
        assert range_after == [-1200, 1200], (target_expr, range_after)
    assert_no_popups("after blocked rapIntonation")
    print("  Lua dialog APIs and rapIntonation blocked; SVMCP.pitchFrames removed")


def check_lua_method_hints():
    for expression, missing, expected in (
        ("SV:getProjec()", "getProjec", "getProject"),
        ("SV:getProject():getNumTrack()", "getNumTrack", "getNumTracks"),
    ):
        error = expect_tool_error(f"return {expression}")
        message, _, suggestions = error.partition("methods with similar names: ")
        assert missing in message and expected in suggestions.removesuffix(")").split(", "), error


def check_editor_pitch_commands():
    eval_lua("""
local editor = SV:getMainEditor()
local track = SVMCP.track("B")
local ref = SVMCP.group(track, "mcp live render")
editor:setCurrentTrack(track)
editor:setCurrentGroup(ref)
""")
    reset = call_tool("sv_reset_pitch")
    assert reset == {"reset": True}, reset
    assert_no_popups("after sv_reset_pitch")
    result = rpc("tools/call", {"name": "sv_extract_pitch", "arguments": {}})["result"]
    assert_no_popups("after sv_extract_pitch")
    print("  editor pitch commands checked:", result["isError"], result["content"][0]["text"])


def check_stem_residual(mix_path: Path, a_path: Path, b_path: Path):
    def pcm(path: Path):
        with wave.open(str(path), "rb") as audio:
            params = audio.getparams()
            data = audio.readframes(params.nframes)
        width = params.sampwidth
        assert params.nframes > 0 and len(data) == params.nframes * params.nchannels * width, (path, params)
        return params, (int.from_bytes(data[i:i + width], "little", signed=True)
                        for i in range(0, len(data), width))

    params, mix = pcm(mix_path)
    a_params, a = pcm(a_path)
    b_params, b = pcm(b_path)
    assert params == a_params == b_params, (params, a_params, b_params)
    # 逐样本用整数相减，包括全部声道和静音段。
    max_residual_dbfs = -90
    power = sum((m - x - y) ** 2 for m, x, y in zip(mix, a, b))
    full_scale = 1 << (8 * params.sampwidth - 1)
    rms = math.sqrt(power / (params.nframes * params.nchannels)) / full_scale
    dbfs = 20 * math.log10(rms) if rms else -math.inf
    print(f"  MixDown - (A + B): {dbfs:.2f} dBFS RMS, {params}")
    assert dbfs <= max_residual_dbfs, f"Stem residual {dbfs:.2f} dBFS RMS exceeds {max_residual_dbfs} dBFS RMS"


def check_saved_format(path: Path, original):
    config = json.loads(path.read_bytes().rstrip(b"\0"))["renderConfig"]
    for key in ("numChannels", "sampleRate", "bitDepth"):
        assert config[key] == original[key], (path, config, original)


def check_render(folder: Path, singer: str):
    render_folder = folder / "rendered"
    render_folder.mkdir()
    file_name_source = "return SV:getProject():getFileName()"

    def is_idle(status, jobs=None, no_export=False):
        """1.11 keeps unrendered jobs while idle, so synthesisJobs is judged separately from the idle shape."""
        shape = {key: value for key, value in status.items() if key not in ("synthesisJobs", "lastExport")}
        return (shape == {"state": "idle", "progress": None}
                and (jobs is None or status["synthesisJobs"] == jobs)
                and (not no_export or status.get("lastExport") is None))

    def expect_refusal(tool, arguments, reason):
        result = rpc("tools/call", {"name": tool, "arguments": arguments})["result"]
        message = result["content"][0]["text"]
        assert result["isError"] is True and message.startswith(reason), (tool, arguments, result)
        return message

    def save_fixture(path):
        saved = call_tool("sv_save_project", {"path": str(path)})
        assert Path(saved["path"]) == path, saved

    def open_fixture(path):
        started = time.monotonic()
        opened = call_tool("sv_open_project", {"path": str(path)})
        elapsed_seconds = time.monotonic() - started
        assert Path(opened["path"]) == path, opened
        assert Path(eval_lua(file_name_source)) == path, opened
        wait_for_synthesis()
        return elapsed_seconds

    def render_status(action="status"):
        status = call_tool("sv_render", {"action": action})
        jobs = status["synthesisJobs"]
        assert type(jobs) is int and jobs >= 0, status
        return status

    def wait_for_synthesis(**options):
        before = time.monotonic()
        result = call_tool("sv_render", {"action": "waitSynthesis", **options})
        assert result["ready"] is True and result["synthesisJobs"] == 0, result
        assert 500 <= result["waitedMs"] <= (time.monotonic() - before) * 1000 + 30, result
        assert render_status()["synthesisJobs"] == 0, result

    def start_export(filename, **arguments):
        started = call_tool("sv_render", {"action": "start", "filename": filename, **arguments})
        names = [f"{filename}_MixDown.wav"]
        # 1.11 writes _Asp files for aspirationFormat 2 or 4 only; this project's is noAspiration.
        assert [Path(path) for path in started["files"]] == [render_folder / name for name in names], started
        assert started["overwriting"] == [], started
        if arguments.get("wait") is False:
            assert "status" not in started, started
        return started["files"]

    def wait_for_export(*paths):
        # 1.11 renders open synthesis jobs during the export, so one 300 s "wait" can end while it still waits.
        # A backlog that never shrinks means the host cannot render the bound voicebank at all (seen with SVR2AI
        # voicebanks on the 1.11.0b1 engine); stop with that diagnosis instead of hanging for the whole budget.
        budget, stall = 1500, 180
        started = time.monotonic()
        status = render_status()
        while status["state"] == "waiting" and time.monotonic() - started < budget:
            jobs, since = status["synthesisJobs"], time.monotonic()
            while status["state"] == "waiting" and status["synthesisJobs"] == jobs and time.monotonic() - since < stall:
                time.sleep(5)
                status = render_status()
            if status["state"] == "waiting" and status["synthesisJobs"] == jobs:
                raise AssertionError(f"synthesis is not progressing: {jobs} job(s) stayed open for {stall} s while "
                                     f"the export waits; the host cannot render the bound voicebank. status={status}")
        status = render_status("wait")
        while status["state"] != "idle" and time.monotonic() - started < budget:
            status = render_status("wait")
        check_export(status, *paths)

    def check_export(status, *paths):
        assert isinstance(status, dict), status
        assert status["lastExport"] == {
            "files": [{"path": path, "written": True} for path in paths], "aborted": False,
        }, status
        assert is_idle(status, jobs=0), status
        wav_header_bytes = 44
        for path in paths:
            assert Path(path).stat().st_size > wav_header_bytes, status

    assert is_idle(render_status(), no_export=True)
    wait_for_synthesis(timeoutSeconds=2)
    assert is_idle(render_status(), no_export=True)
    assert call_tool("sv_render", {"action": "abort"}) == {"aborted": False}
    bad_wait = 'Invalid arguments: "wait" is a boolean and only goes with action "start".'
    expect_refusal("sv_render", {"action": "start", "wait": "true"}, bad_wait)
    expect_refusal("sv_render", {"action": "status", "wait": False}, bad_wait)
    assert is_idle(render_status(), no_export=True)
    # 1.11 resolves a blank destination to the project directory, so start is not refused.
    bad_destination = '"destination" must be an existing folder given as an absolute path.'
    for destination in (".", str(folder / "missing-render-folder")):
        expect_refusal("sv_render", {"action": "start", "destination": destination}, bad_destination)
        assert is_idle(render_status(), no_export=True)
    assert not list(render_folder.iterdir()), render_folder

    first_output = start_export("live render 01", destination=str(render_folder))
    wait_for_export(*first_output)
    short_name = "live render 02"
    short_output = start_export(short_name)
    wait_for_export(*short_output)

    short_project = folder / "render-short.svp"
    save_fixture(short_project)
    config = json.loads(short_project.read_bytes().rstrip(b"\0"))["renderConfig"]
    assert config["destination"] == str(render_folder) and config["filename"] == short_name, config

    def add_render_group(pitches: list[int], track_index: int = 1):
        source = """
local project = SV:getProject()
local track = project:getTrack(SVMCP.args.track)
local pitches = SVMCP.args.pitches
project:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName("mcp live render")
for i, pitch in ipairs(pitches) do
    local note = SV:create("Note")
    note:setTimeRange((i - 1) * SV.QUARTER, SV.QUARTER)
    note:setPitch(pitch)
    note:setLyrics("la")
    group:addNote(note)
end
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
track:addGroupReference(ref)
"""
        call_tool("sv_eval", {"source": source, "args": {"track": track_index, "pitches": pitches}})

    # 加入长音符组，给忙碌状态的检查留出时间。
    add_render_group([60] * 1200)
    long_project = folder / "render-long.svp"
    save_fixture(long_project)
    open_fixture(long_project)

    override = {"channels": 3 - config["numChannels"], "sampleRate": 44100, "bitDepth": 16}
    long_output = start_export("live render long", wait=False, **override)
    blocked = folder / "during-export.svp"
    expect_refusal("sv_save_project", {"path": str(blocked)}, "The current export uses a temporary channel count")
    assert not blocked.exists()
    running = render_status()
    assert running["state"] in ("waiting", "rendering"), running
    progress = running["progress"]
    if running["state"] == "waiting":
        assert progress is None, running
    else:
        assert type(progress) in (int, float) and 0 <= progress <= 1, running
    assert running["lastExport"] == {
        "files": [{"path": path, "written": False} for path in long_output], "aborted": False,
    }, running
    expect_refusal("sv_render", {"action": "start", "destination": "."}, "The host is already exporting")
    busy_reason = "The host is exporting audio; wait for sv_render to finish or abort it first."
    assert expect_refusal("sv_open_project", {"path": str(short_project)}, busy_reason) == busy_reason
    # The refused open must not replace the project.
    assert Path(eval_lua(file_name_source)) == long_project
    assert call_tool("sv_render", {"action": "abort"}) == {"aborted": True}
    aborted = render_status("wait")
    assert aborted["state"] == "idle" and aborted["lastExport"]["aborted"] is True, aborted
    after_abort = folder / "after-abort.svp"
    save_fixture(after_abort)
    check_saved_format(after_abort, config)

    # A second client must still be able to check and cancel a synchronous export.
    with ThreadPoolExecutor(max_workers=1) as client:
        request = {"action": "start", "filename": "cancellable", "wait": True, **override}
        waiting = client.submit(call_tool, "sv_render", request)
        deadline = time.monotonic() + 15
        while True:
            current = call_tool("sv_render", {"action": "status"}, timeout=10)
            if current["state"] != "idle":
                break
            if waiting.done() or time.monotonic() > deadline:
                raise AssertionError(f"could not observe the synchronous export: {current}, {waiting.result()}")
            time.sleep(0.05)
        assert call_tool("sv_host_info", timeout=10)["owner"] == "agent"
        assert call_tool("sv_render", {"action": "abort"}, timeout=10) == {"aborted": True}
        cancelled = waiting.result(timeout=15)
    assert cancelled["status"]["state"] == "idle", cancelled
    assert cancelled["status"]["lastExport"]["aborted"] is True, cancelled
    assert cancelled["files"] == [str(render_folder / "cancellable_MixDown.wav")], cancelled
    print("  status and abort during wait=true passed")

    open_fixture(short_project)
    before_refusal = render_status()
    exists_reason = "Output files already exist; pass overwrite=true to replace them:"
    refusal = expect_refusal("sv_render", {"action": "start"}, exists_reason)
    assert short_output[0] in refusal, refusal
    after_refusal = render_status()
    assert after_refusal == before_refusal, (before_refusal, after_refusal)
    replaced = call_tool("sv_render", {"action": "start", "overwrite": True})
    assert replaced == {"files": short_output, "overwriting": short_output}, replaced
    wait_for_export(*short_output)
    assert eval_lua("return 7") == 7

    # 空白工程的默认轨可能没有歌手，此时改响度不会触发合成。
    call_tool("sv_set_singer", {"trackIndex": 1, "singer": singer})
    add_render_group([60] * 48)
    wait_for_synthesis()
    eval_lua("""
local project = SV:getProject()
local ref = SVMCP.group(project:getTrack(1), "mcp live render")
project:newUndoRecord()
ref:setVoice{paramLoudness=-3}
""")
    assert render_status()["state"] == "idle"
    edited_project = folder / "render-edited.svp"
    save_fixture(edited_project)
    # Let the note-synthesis timer finish before open replaces the project.
    time.sleep(1)
    open_fixture(edited_project)
    assert render_status()["state"] == "idle"

    # 从短工程移除导入的伴奏，残差只比较这两条人声与同次混音。
    open_fixture(short_project)
    eval_lua("""
local project = SV:getProject()
project:newUndoRecord()
for i = project:getNumTracks(), 2, -1 do project:removeTrack(i) end
project:getTrack(1):setName("A")
local track = SV:create("Track")
track:setName("B")
project:addTrack(track)
""")
    add_render_group([60, 64, 67, 62, 65, 69, 64, 62, 67, 60])
    add_render_group([60, 60], track_index=2)
    eval_lua("""
local refA = SVMCP.group("A", "mcp live render")
local ref = SVMCP.group("B", "mcp live render")
local offset = SVMCP.beats(1.005)
SV:getProject():newUndoRecord()
-- Prevent 0 dBFS hard clipping when summing two full-scale vocal stems in MixDown.
refA:setVoice{paramLoudness=-12}
ref:setVoice{paramLoudness=-12}
ref:setTimeOffset(offset)
local curve = ref:getTarget():getParameter("pitchDelta")
curve:add(0, 0)
curve:add(SV.QUARTER, 50)
curve:add(2 * SV.QUARTER, 0)
""")
    report = call_tool("sv_check_project")
    assert report["summary"]["singersChecked"] is True, report
    missing = [entry for entry in report["findings"] if entry["code"] == "no_singer"]
    assert sorted((entry["track"], entry["trackName"]) for entry in missing) == [(1, "A"), (2, "B")], report
    assert all(entry["severity"] == "warning" and entry["group"] == 2 and entry["groupName"] == "mcp live render"
               and entry["message"] for entry in missing), missing
    assert report["summary"]["warnings"] == sum(f["severity"] == "warning" for f in report["findings"]), report
    # 1.11 renders a voicebank only in its own language; another override is refused, the same language is fine.
    language = next(s["language"] for s in call_tool("sv_list_singers")["installed"] if s["name"] == singer)
    other = "english" if language != "english" else "japanese"
    expect_refusal("sv_set_singer", {"trackIndex": 1, "singer": singer, "languageOverride": other},
                   "Synthesizer V Studio Pro 1.11.0b1 renders a voicebank only in its own language")
    for index in (1, 2):
        bound = call_tool("sv_set_singer", {"trackIndex": index, "singer": singer, "languageOverride": language})
        assert bound["database"]["name"] == singer, bound
    report = call_tool("sv_check_project")
    assert report["summary"]["singersChecked"] is True, report
    assert not any(entry["code"] == "no_singer" for entry in report["findings"]), report

    def saved_render_flags(name):
        path = folder / f"{name}.svp"
        save_fixture(path)
        project = json.loads(path.read_bytes().rstrip(b"\0"))
        return project["renderConfig"]["exportMixDown"], {t["name"]: t["renderEnabled"] for t in project["tracks"]}

    before = saved_render_flags("before-stems")
    assert before == (True, {"A": False, "B": False}), before
    wait_for_synthesis()
    stems = {"action": "start", "mixdown": True, "tracks": ["A", "B"]}
    started = call_tool("sv_render", {**stems, "filename": "stems"})
    outputs = ("MixDown", "A", "B")
    expected = [render_folder / f"stems_{name}.wav" for name in outputs]
    assert sorted(map(Path, started["files"])) == sorted(expected), started
    wait_for_export(*started["files"])
    check_stem_residual(*expected)
    check_dialogs_blocked()
    check_editor_pitch_commands()
    assert saved_render_flags("after-stems") == before

    expect_refusal("sv_render", {**stems, "filename": "excerpt", "range": [0.5, 1.5]},
                   'Invalid arguments: expected an object with "action"')
    waited = call_tool("sv_render", {"action": "start", "filename": "plain", "wait": True})
    plain = waited["files"]
    assert list(map(Path, plain)) == [render_folder / "plain_MixDown.wav"], waited
    assert waited["overwriting"] == [], waited
    check_export(waited["status"], *plain)
    assert Path(plain[0]).read_bytes() == expected[0].read_bytes(), (plain, expected[0])
    after_error = folder / "after-range-error.svp"
    save_fixture(after_error)
    check_saved_format(after_error, config)

    preview = call_tool("sv_render", {**stems, **override, "filename": "preview"})
    wait_for_export(*preview["files"])
    # 1.11 writes _Asp files only for aspirationFormat 2 or 4 (this project's is noAspiration), whatever the channels.
    preview_names = list(outputs)
    assert sorted(Path(path).name for path in preview["files"]) == sorted(
        f"preview_{name}.wav" for name in preview_names), preview
    params = {}
    for path in preview["files"]:
        with wave.open(path, "rb") as wav:
            params[Path(path).name] = wav.getparams()
            assert wav.getnframes() > 44100, wav.getparams()
    assert all((p.nchannels, p.framerate, p.sampwidth) == (override["channels"], 44100, 2) for p in params.values()), \
        (override, config, params)
    high = start_export("high", channels=1, sampleRate=96000, bitDepth=32)
    wait_for_export(*high)
    # JUCE can mark a 32-bit WAV as IEEE float, which wave.open does not support on all Python versions.
    header = Path(high[0]).read_bytes()[:96]
    fmt = header.index(b"fmt ") + 8
    encoding, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", header, fmt)
    assert (channels, rate, bits) == (1, 96000, 32), (encoding, channels, rate, bits)
    restored = start_export("plain-again")
    wait_for_export(*restored)
    with wave.open(restored[0], "rb") as wav:
        assert wav.getnchannels() == config["numChannels"] and wav.getframerate() == config["sampleRate"]
        assert 8 * wav.getsampwidth() == config["bitDepth"], wav.getparams()
    print("  temporary render format checks passed, 32-bit WAV encoding", encoding)

    solo = call_tool("sv_render", {"action": "start", "filename": "solo", "mixdown": False, "tracks": ["B"]})
    assert list(map(Path, solo["files"])) == [render_folder / "solo_B.wav"], solo
    wait_for_export(*solo["files"])
    assert saved_render_flags("after-solo") == before
    expect_refusal("sv_render", {"action": "start", "tracks": ["missing"]}, 'No track is named "missing"')
    expect_refusal("sv_render", {"action": "start", "mixdown": False, "tracks": []},
                   "The render settings produce no files")
    eval_lua('SV:getProject():newUndoRecord()\nSVMCP.track("B"):setName("A")')
    expect_refusal("sv_render", {"action": "start", "tracks": ["A"]}, 'Several tracks are named "A"')
    print("  render checks passed")


def check(host, folder):
    assert host.mcp_pid in host_processes()
    info = call_tool("sv_host_info")
    assert info["pid"] == host.mcp_pid and info["owner"] == "agent", info
    assert type(info["port"]) is int and 0 < info["port"] <= 65535, info
    assert info["port"] == urlsplit(host_session.current_url()).port, info
    assert isinstance(info["plugins"], list), info
    registration = Path(os.environ["LOCALAPPDATA"]) / "sv1-mcp" / "instances" / f"{info['pid']}.json"
    entry = json.loads(registration.read_text(encoding="utf-8"))
    assert all(entry[key] == info[key] for key in ("pid", "port", "owner")), (entry, info)
    assert re.fullmatch(r"[0-9a-f]{32}", entry["sessionId"]), entry
    check_annotations(rpc("tools/list")["result"]["tools"])
    overview = wait_for_project(host)
    installed = wait_for_singers()
    print("  overview:", overview)
    assert isinstance(overview["fileName"], str)
    info = call_tool("sv_host_info")
    assert info["project"] == {"fileName": overview["fileName"], "modified": False}, info
    assert info["window"]["enabled"] is True and isinstance(info["window"]["minimized"], bool), info
    assert info["window"]["otherWindows"] == 0, info
    assert len(overview["tracks"]) >= 1 and isinstance(overview["tracks"][0]["name"], str)

    assert eval_lua("return 7") == 7
    failed = rpc("tools/call", {"name": "sv_eval", "arguments": {"source": "error('boom')"}})["result"]
    assert failed["isError"] is True and failed["_meta"]["sv-mcp/luaExecuted"] is True
    print("  runtime error:", expect_tool_error("error('boom')"))
    assert eval_lua("return 7") == 7
    print("  compile error:", expect_tool_error("return ("))
    print("  host method error:", expect_tool_error("return SV:getProject():getTrack(99):getName()"))
    assert eval_lua("return 7") == 7
    assert eval_lua("return SV:getProject():getNumTracks()") >= 1

    check_svmcp_json(folder)
    check_svmcp_lookup(overview)
    check_svmcp_time()
    check_lua_method_hints()
    print("  SVMCP helpers: passed")

    print("  installed singers:", [singer["name"] for singer in installed])
    for singer in installed:
        name = singer["name"]
        assert "vocalModes" in singer, (name, "missing vocalModes")
        modes = singer["vocalModes"]
        print(f"  {name} vocal modes:", modes)
        if modes is not None:
            assert isinstance(modes, list), (name, modes)
            assert all(isinstance(mode, str) and mode for mode in modes), (name, modes)
            assert len(set(modes)) == len(modes), (name, modes)
    chosen = next(
        (
            singer for singer in installed
            if singer["vocalModes"] and str(singer.get("version", "")).isdigit() and int(singer["version"]) < 200
        ),
        None,
    ) or next((singer for singer in installed if singer["vocalModes"]), None)
    assert chosen is not None, "expected at least one singer with vocal modes"
    mode = chosen["vocalModes"][0]
    mode_literal = json.dumps(mode, ensure_ascii=False)

    # 临时轨道承载歌手绑定和测试音符组。
    track_name = f"mcp live check {uuid4().hex}"
    neighbor = track_name + " neighbor"
    target = track_name + " deferred"
    predecessor = track_name + " predecessor"
    check_groups = tuple(track_name + " " + suffix for suffix in ("zero range", "overlap lead", "clipped", "clean"))
    harmony_name = track_name + " harmony"
    curve_groups = {name: f"{track_name} curve {name}"
                    for name in ("solo_low", "curve_low", "lead_with_harm", "harm_low", "stamped", "clean",
                                 "junction_points", "harmony_gap", "solo_in_gap")}
    library_groups = ", ".join(map(json.dumps, (neighbor, target, predecessor, *check_groups, *curve_groups.values())))
    library_count = eval_lua(LIBRARY_COUNT_SOURCE)
    try:
        track_index = eval_lua(f"""
local project = SV:getProject()
project:newUndoRecord()
local track = SV:create("Track")
track:setName({json.dumps(track_name)})
return project:addTrack(track)
""")
        before = call_tool("sv_project_overview")["tracks"][track_index - 1]
        assert before["name"] == track_name, before
        assert before["instrumental"] is False and before["displayOrder"] == 1, before
        assert "audioPath" not in before and "audioExists" not in before
        assert call_tool("sv_host_info")["project"]["modified"] is True
        track = {"trackIndex": track_index}
        try:
            call_tool("sv_set_singer", {**track, "singer": "__nonexistent_singer__"})
            raise AssertionError("expected ToolError for nonexistent singer")
        except ToolError as error:
            print("  unknown singer rejected:", error)
        bound = call_tool("sv_set_singer", {**track, "singer": chosen["name"]})
        print("  test track db:", bound["database"])
        assert bound["database"]["name"] == chosen["name"]
        listed_after = call_tool("sv_list_singers")
        check_singer_catalog(listed_after)
        assert listed_after["tracks"][track_index - 1]["database"]["name"] == chosen["name"]

        track_source = ("local project = SV:getProject()\n"
                        f"local track = project:getTrack({track_index})\n" + VOCAL_MODE_GROUP_HELPERS)
        fixture = eval_lua(track_source + f"""
project:newUndoRecord()
local ref = addGroup({json.dumps(neighbor)}, SV.QUARTER, {mode_literal})
local _, groupIndex = findGroup({json.dumps(neighbor)})
local groupIsMain = {{}}
for i = 1, track:getNumGroups() do
    groupIsMain[i] = track:getGroupReference(i):isMain()
end
return {{notes=ref:getTarget():getNumNotes(), trackCount=project:getNumTracks(),
         trackName=track:getName(), groupIndex=groupIndex, groupIsMain=groupIsMain}}
""")
        assert fixture["notes"] == 1
        after = call_tool("sv_project_overview")["tracks"][track_index - 1]
        print("  before:", before, "after:", after)
        assert after["groups"] == before["groups"] + 1
        assert after["notes"] == before["notes"] + 1
        check_vocal_mode_inheritance(track_index, fixture)
        check_deferred_vocal_mode_inheritance(track_source, track_index, neighbor, target, predecessor, mode)
        check_project(track_source, track_index, check_groups)
        check_curve_warnings(track_name, harmony_name, curve_groups)
    finally:
        eval_lua(f"""
local project = SV:getProject()
project:newUndoRecord()
for i = project:getNumTracks(), 1, -1 do
    local name = project:getTrack(i):getName()
    if name == {json.dumps(track_name)} or name == {json.dumps(harmony_name)} then
        project:removeTrack(i)
    end
end
local libraryGroups = {{{library_groups}}}
for i = project:getNumNoteGroupsInLibrary(), 1, -1 do
    local name = project:getNoteGroup(i):getName()
    for _, groupName in ipairs(libraryGroups) do
        if name == groupName then
            project:removeNoteGroup(i)
            break
        end
    end
end
""")
        assert eval_lua(LIBRARY_COUNT_SOURCE) == library_count
        assert call_tool("sv_project_overview") == overview
        assert_no_popups("after check()")
    return chosen["name"]


def main():
    if host_processes():
        raise RuntimeError("close other Synthesizer V hosts before running this live check")
    print("installed dll sha256", install_dll(ROOT / "server" / "dwmapi.dll"))
    temp_dir = Path(mkdtemp(prefix="sv1-live-")).resolve()
    try:
        host, info = start_host(extra_env={"SVMCP_PORT": "0"})
        try:
            singer = check(host, temp_dir)
            check_add_audio_track(temp_dir)
            check_save_project(temp_dir)
            check_open_project(temp_dir)
            check_render(temp_dir, singer)
            check_phoneme_timing(singer)
            check_project_vocal_modes(temp_dir, singer)
            check_relocated_audio(temp_dir)
            check_initial_tempo()
            assert_no_popups("at end of live_check")
            assert host.mcp_pid in host_processes(), f"host pid {host.mcp_pid} exited during the check"
        finally:
            code = stop_host(host)
    finally:
        shutil.rmtree(temp_dir)
    assert info["pid"] not in host_processes(), f"host pid {info['pid']} is still running"
    assert code == 0, f"host pid {info['pid']} exit code {code}"
    print(f"  host pid {info['pid']} terminated, exit code {code}")
    print("mcp live check: passed")


if __name__ == "__main__":
    main()
