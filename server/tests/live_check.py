"""实机检查：在本脚本启动的 Synthesizer V 宿主上，通过 MCP 端点核对固定工具和 sv_eval。

需要时安装 server/dwmapi.dll。先在专用宿主上验收，再启动一个保留原始代码的宿主核对导入指令。
可以与用户打开的宿主并存。用法：python -X utf8 server/tests/live_check.py
加 --architecture 在第二个专用宿主上复核版本锚点和批量编辑，需星尘与 AVER AI 2。
"""
import argparse
import ctypes
import json
import math
import os
import struct
import sys
import time
import wave
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from contextvars import copy_context
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4

from mp3_fixture import PULSE_FRAME, SAMPLE_RATE, SAMPLES_PER_FRAME, SILENT_FRAME, lame_info_frame, wav_header

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import host_session  # noqa: E402
from tools.host_session import (  # noqa: E402
    ToolError, call_tool, host_processes, install_dll, other_host_running, rpc, start_host, stop_host,
)
from tools.reverify_host import (  # noqa: E402
    PROCESS_VM_READ, PROJECT_SOURCE, kernel32, parse_source_constants, read_mem,
)

LIBRARY_COUNT_SOURCE = "return SV:getProject():getNumNoteGroupsInLibrary()"
STEM_LANGUAGE = "english"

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
    ref:setTimeRange(onset, SV.QUARTER)
    ref = findGroup(name)
    ref:setVoice{vocalModeParams={[mode]={pitch=100, timbre=100, pronunciation=100}}}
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


def check_import_code(pid: int, base: int, *, keep_host_code: bool):
    constants = parse_source_constants(PROJECT_SOURCE.read_text(encoding="utf-8"))

    def opcode_rva(site: str) -> int:
        # 三段校验字节都以要检查的指令操作码结尾。
        signature = constants["BYTES_" + site]
        assert isinstance(signature, bytes) and signature, site
        return constants["RVA_" + site] + len(signature) - 1

    process = kernel32.OpenProcess(PROCESS_VM_READ, False, pid)
    if not process:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        call_rva = opcode_rva("CLEANUP_SITE")
        call = read_mem(process, base + call_rva, 5)
        assert call and call[0] == 0xE8, ("cleanup call", hex(call_rva), call)
        target = call_rva + len(call) + int.from_bytes(call[1:], "little", signed=True)
        original = constants["RVA_CLEANUP_QUESTION"]
        assert (target == original) is keep_host_code, ("cleanup target", hex(target), hex(original), keep_host_code)

        expected = b"\x74" if keep_host_code else b"\xeb"  # je / jmp rel8
        for site in ("MP3_CHOOSER_SITE", "MP3_OPEN_SITE"):
            rva = opcode_rva(site)
            actual = read_mem(process, base + rva, 1)
            assert actual == expected, (site, hex(rva), actual, expected)
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(process))
    print(f"  import checks passed (cleanup target RVA {target:#x}, both MP3 opcodes {expected.hex()})")


def wait_for_project(host, seconds=90):
    """宿主窗口出现后工程还要一会儿才就绪；等到工程可读为止。"""
    deadline = time.time() + seconds
    while True:
        try:
            return call_tool("sv_project_overview")
        except ToolError as error:
            assert host.poll() is None, f"host exited with {host.returncode} while loading"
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
ref:setTimeRange(4 * Q, 5 * Q)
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

    def wait_for_notes():
        deadline = time.monotonic() + 30
        while True:
            timing = call_tool(tool, group)
            assert timing["trackIndex"] == group["trackIndex"] and timing["groupIndex"] == group["groupIndex"], timing
            notes = timing["notes"]
            assert timing["pending"] == sum(note["phonemes"] is None for note in notes), timing
            if timing["computed"] is True and timing["pending"] == 0 and len(notes) == note_count:
                return notes
            assert time.monotonic() < deadline, timing
            time.sleep(0.1)

    unbound = wait_for_notes()
    assert all(note["phonemes"] == [] for note in unbound), unbound
    # Without a singer, no leading phoneme can reach across either note boundary.
    middle = [unbound[0]["end"], unbound[3]["start"]]
    ranged = call_tool(tool, {**group, "range": middle})
    assert ranged == {
        **group, "computed": True, "noteCount": note_count, "pending": 0,
        "notes": [{**unbound[1], "index": 2}, {**unbound[2], "index": 3}],
    }, (middle, ranged)

    call_tool("sv_set_singer", {**track, "singer": singer})
    # Synthesis can finish between calls. Check pending against the notes in the same response.
    partial = call_tool(tool, {**group, "range": middle})
    assert partial["pending"] == sum(note["phonemes"] is None for note in partial["notes"]), partial
    notes = wait_for_notes()
    assert all(note["phonemes"] for note in notes), notes

    expected = eval_lua("""
local axis = SV:getProject():getTimeAxis()
local ref = SVMCP.group("mcp timing", "mcp phonemes")
local group, offset = ref:getTarget(), ref:getTimeOffset()
local phonemes = SV:getPhonemesForGroup(ref)
local notes = {}
for i = 1, group:getNumNotes() do
    local note = group:getNote(i)
    notes[i] = {onset=note:getOnset(), duration=note:getDuration(), phonemes=phonemes[i],
                start=axis:getSecondsFromBlick(offset + note:getOnset()),
                finish=axis:getSecondsFromBlick(offset + note:getEnd())}
end
return notes
""")
    assert len(notes) == len(expected) == note_count, (notes, expected)
    for note, target in zip(notes, expected):
        for field in ("onset", "duration"):
            assert type(note[field]) is int and note[field] == target[field], (note, target)
        assert abs(note["start"] - target["start"]) < 1e-6, (note, target)
        assert abs(note["end"] - target["finish"]) < 1e-6, (note, target)
        phonemes = note["phonemes"]
        assert [p["symbol"] for p in phonemes] == target["phonemes"].split(), (note, target)
        assert phonemes[0]["start"] <= note["start"], note
        assert all(p["end"] >= p["start"] for p in phonemes), note
        assert all(a["end"] == b["start"] for a, b in zip(phonemes, phonemes[1:])), note
    for note, following in zip(notes, notes[1:]):
        contiguous = note["onset"] + note["duration"] == following["onset"]
        boundary = following["phonemes"][0]["start"] if contiguous else note["end"]
        assert note["phonemes"][-1]["end"] == boundary, (note, following)
    references = eval_lua("""
local project = SV:getProject()
local track, ti = SVMCP.track("mcp timing")
local target = SVMCP.group(track, "mcp phonemes"):getTarget()
project:newUndoRecord()
local ref = SV:create("NoteGroupReference")
ref:setTarget(target)
ref:setTimeOffset(12 * SV.QUARTER)
track:addGroupReference(ref)
ref:setTimeRange(12 * SV.QUARTER, 5 * SV.QUARTER)
local targets = {}
for gi, current in ipairs(SVMCP.refs(track)) do
    if not current:isMain() then
        local key = current:getTimeOffset() == 4 * SV.QUARTER and "original" or "repeated"
        targets[key] = {trackIndex=ti, groupIndex=gi}
    end
end
return targets
""")
    call_tool("sv_render", {"action": "waitSynthesis"})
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
    for full in batch["groups"]:
        assert "noteCount" not in full and all("index" not in note for note in full["notes"]), full

    def filtered(full, bounds):
        start, end = bounds
        selected = []
        for index, note in enumerate(full["notes"], 1):
            spans = [note, *(note["phonemes"] or [])]
            if any(span["start"] < end and span["end"] > start for span in spans):
                selected.append({**note, "index": index})
        return {**full, "notes": selected, "noteCount": len(full["notes"]),
                "pending": sum(note["phonemes"] is None for note in selected)}

    # The rest before "sa" lets us isolate its leading consonant from both note bodies.
    lead = notes[2]["phonemes"][0]
    lead_end = min(lead["end"], notes[2]["start"])
    assert notes[1]["end"] < lead["start"] < lead_end, notes
    for bounds in (
        [lead["start"], (lead["start"] + lead_end) / 2],
        [notes[1]["end"], lead["start"]],  # Empty up to the first phoneme.
        middle,
        [notes[-1]["start"], later["notes"][1]["end"]],  # Hit both references at different indices.
        [notes[-1]["end"], later["notes"][0]["phonemes"][0]["start"]],
        [-1, notes[0]["phonemes"][0]["start"]],
    ):
        single = call_tool(tool, {**group, "range": bounds})
        wanted = filtered(first, bounds)
        assert single == wanted, (bounds, single, wanted)
        for note in single["notes"]:
            index = note["index"]
            assert type(index) is int and 1 <= index <= len(expected), note
            target = expected[index - 1]  # group:getNote(index) above
            assert (note["onset"], note["duration"]) == (target["onset"], target["duration"]), (note, target)
        ranged_batch = call_tool(tool, {"groups": ordered, "range": bounds})
        wanted_batch = {"groups": [filtered(full, bounds) for full in batch["groups"]]}
        assert ranged_batch == wanted_batch, (bounds, ranged_batch, wanted_batch)

    bad = {"groups": [group, {"trackIndex": 4096}]}
    result = rpc("tools/call", {"name": tool, "arguments": bad})["result"]
    assert result["isError"] and "groups entry 2" in result["content"][0]["text"], result
    print("  full and ranged phoneme timing checked for individual and repeated group references")


def check_vocal_mode_inheritance(track_index, fixture, mode):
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
    assert voice_before["vocalModeParams"][mode] == {"pitch": 100, "timbre": 100, "pronunciation": 100}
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
return {{before=before, after=after, inherited=inherited, voice=ref:getVoice().vocalModeParams[{mode_literal}]}}
"""
    result = rpc("tools/call", {"name": "sv_eval", "arguments": {"source": source}})["result"]
    assert result["isError"] is False and result["_meta"]["sv-mcp/luaExecuted"] is True, result
    observed = json.loads(result["content"][0]["text"])
    print("  deferred target group index:", observed["before"], "->", observed["after"])
    assert observed["before"] != observed["after"], result
    assert observed["inherited"] is False, result
    assert observed["voice"] == {"pitch": 100, "timbre": 100, "pronunciation": 100}, result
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
""", ("the script ran and its edits stay in the project", "is no longer on any track"), before),
    ]:
        result = rpc("tools/call", {"name": "sv_eval",
                                    "arguments": {"source": track_source + source}})["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is True, result
        assert all(fragment in result["content"][0]["text"] for fragment in fragments), result
        actual = flags_by_name()
        assert actual == expected_flags, (fragments, actual)
    print("  deferred vocal mode inheritance checked")


def check_add_audio_track(folder):
    track_count_source = "return SV:getProject():getNumTracks()"
    count_before = eval_lua(track_count_source)
    no_extension = folder / "no-extension"
    unsupported = folder / "unsupported.xyz"
    no_extension.touch()
    unsupported.touch()
    mp3_folder = folder / "directory.mp3"
    mp3_folder.mkdir()

    def import_audio(path):
        return rpc("tools/call", {"name": "sv_add_audio_track", "arguments": {"path": str(path)}})["result"]

    for path, reason in (
        ("relative.wav", "must be an absolute path"),
        (folder / "missing.wav", "does not exist"),
        (folder, "is a folder"),
        ("relative.mp3", "must be an absolute path"),
        (folder / "missing.mp3", "does not exist"),
        (mp3_folder, "is a folder"),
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
    assert "convertedFrom" not in imported and "note" not in imported, imported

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
    assert track["name"] == track_name and track["instrumental"] is True, track
    assert Path(track["audioPath"]) == audio_path and track["audioExists"] is True, track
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

    recovery_folder = Path(os.environ["APPDATA"]) / "Dreamtonics" / "Synthesizer V Studio 2" / "recovery"
    recovery_path = recovery_folder / f"mcp-live-check-{uuid4().hex}.svp"
    expect_refusal({}, "never been saved")
    expect_refusal({"path": "relative.svp"}, "must be an absolute path")
    expect_refusal({"path": str(folder / "a.txt")}, "must end in .svp")
    expect_refusal({"path": str(folder / "missing" / "a.svp")}, "target folder does not exist")
    expect_refusal({"path": str(recovery_path)}, "inside its recovery folder")
    assert not recovery_path.exists(), recovery_path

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
    for path in (source, target, upstairs):
        doc = json.loads(path.read_bytes().rstrip(b"\0"))
        audio = doc["tracks"][imported["trackIndex"] - 1]["mainRef"]["audio"]
        assert not Path(audio["filename"]).is_absolute(), audio["filename"]
        assert (path.parent / audio["filename"]).resolve() == backing, (path, audio["filename"])
    build = ROOT / "server" / "build"
    if build.drive.casefold() != folder.drive.casefold():
        # The temp folder and checkout can be on different drives. An absolute path is then required.
        with TemporaryDirectory(dir=build) as other:
            cross = Path(other) / "other-drive.svp"
            save({"path": str(cross)}, cross, saved_as=True)
            doc = json.loads(cross.read_bytes().rstrip(b"\0"))
            raw = doc["tracks"][imported["trackIndex"] - 1]["mainRef"]["audio"]["filename"]
            assert Path(raw).is_absolute() and Path(raw) == backing, raw
            call_tool("sv_open_project", {"path": str(second_file)})
            call_tool("sv_open_project", {"path": str(cross)})
            track = call_tool("sv_project_overview")["tracks"][imported["trackIndex"] - 1]
            assert Path(track["audioPath"]) == backing and track["audioExists"] is True, track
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
    assert Path(tracks[index]["audioPath"]) == backing and tracks[index]["audioExists"] is True, tracks
    moved = backing.rename(backing.with_suffix(".moved"))
    try:
        tracks = call_tool("sv_project_overview")["tracks"]
        missing = [(i, t["name"], Path(t["audioPath"])) for i, t in enumerate(tracks)
                   if t["instrumental"] and t["audioExists"] is False]
        assert missing == [(index, "SaveAs BGM", backing)], missing
        # Save As must preserve where the missing media belongs so reconnecting the file works.
        call_tool("sv_save_project", {"path": str(folder / "without-media.svp")})
        missing_track = call_tool("sv_project_overview")["tracks"][index]
        assert Path(missing_track["audioPath"]) == backing and missing_track["audioExists"] is False, missing_track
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

    track_name = json.dumps(second["trackName"])
    eval_lua(f"""
local project = SV:getProject()
local track = SVMCP.track({track_name})
project:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName("overlap")
local Q = SV.QUARTER
local function addNote(onset, duration, pitch)
    local note = SV:create("Note")
    note:setTimeRange(onset, duration)
    note:setPitch(pitch)
    note:setLyrics("la")
    group:addNote(note)
end
for beat = 0, 7 do
    local duration = (beat % 2 == 0) and (Q - Q / 16) or (Q + Q / 8)
    addNote(beat * Q, duration, 60)
end
addNote(8 * Q, Q / 2, 61)
addNote(8 * Q, Q, 62)
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
track:addGroupReference(ref)
""")
    notes_source = f"""
local group = SVMCP.group({track_name}, "overlap"):getTarget()
local notes = {{}}
for i = 1, group:getNumNotes() do
    local note = group:getNote(i)
    notes[i] = {{note:getOnset() / SV.QUARTER, note:getEnd() / SV.QUARTER, note:getPitch()}}
end
return notes
"""
    overlap_path = folder / "open-overlap.svp"
    saved = call_tool("sv_save_project", {"path": str(overlap_path)})
    assert Path(saved["path"]) == overlap_path, saved
    overlap_state = {**second, "path": saved["path"]}

    original_notes = [[beat, beat + (15 / 16 if beat % 2 == 0 else 9 / 8), 60] for beat in range(8)]
    original_notes += [[8, 8.5, 61], [8, 9, 62]]
    cleaned_notes = [[beat, beat + 1, 60] for beat in range(8)] + [[8, 9, 62]]
    for options, answer, expected_notes in (
        ({}, "keep", original_notes),
        ({"noteCleanup": "clean"}, "clean", cleaned_notes),
        # 丢弃上次清理产生的修改，这次不指定 noteCleanup。
        ({"discardChanges": True}, "keep", original_notes),
        # 再次清理，供下面的未保存修改检查使用。
        ({"noteCleanup": "clean"}, "clean", cleaned_notes),
    ):
        opened = call_tool("sv_open_project", {"path": saved["path"], **options})
        assert Path(opened["path"]) == overlap_path, opened
        assert opened["discardedChanges"] is options.get("discardChanges", False), opened
        cleanup = opened["noteCleanup"]
        assert cleanup["answer"] == answer, cleanup
        assert call_tool("sv_host_info")["project"]["modified"] is (answer == "clean")
        assert type(cleanup["groups"]) is int and cleanup["groups"] >= 1, cleanup
        assert isinstance(cleanup["note"], str) and cleanup["note"], cleanup
        observed_notes = eval_lua(notes_source)
        assert observed_notes == expected_notes, (answer, observed_notes, expected_notes)

    expect_refusal({"path": second["path"]}, unsaved_reason, overlap_state)
    assert open_fixture(second, discardChanges=True) is True
    print("  open project checks passed")


def check_svmcp_json(folder):
    args = {"a": 1, "s": "中文", "list": [1, None, True], "obj": {"x": 2}}
    assert call_tool("sv_eval", {"source": "return SVMCP.args", "args": args}) == args
    assert eval_lua("return SVMCP.args == nil") is True
    cursor = eval_lua("return SVMCP.undoState")
    assert isinstance(cursor["position"], int) and cursor["position"] >= 0 and cursor["mark"].isdigit(), cursor
    assert eval_lua("return SVMCP.undoState") == cursor
    script = folder / "参数.lua"
    script.write_text('return {label = "参数", args = SVMCP.args}', encoding="utf-8-sig")
    result = call_tool("sv_eval", {"file": str(script), "args": args})
    assert result == {"label": "参数", "args": args}, result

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


def check_utf8_paths(folder):
    directory = folder / "调声テスト"
    directory.mkdir()
    path = directory / "歌词かな.json"
    data = {"lyric": "你好、こんにちは"}
    source = """
local path = SVMCP.args.path
local before = assert(os.setlocale(nil, "ctype"))
assert(io.open(path, "rb") == nil, "expected a missing file")
assert(os.setlocale(nil, "ctype") == before, "ctype changed after failed open")

SVMCP.writeJson(path, SVMCP.args.data)
local data = SVMCP.readJson(path)
assert(os.setlocale(nil, "ctype") == before, "ctype changed after JSON I/O")
local file = assert(io.open(path, "rb"))
assert(os.setlocale(nil, "ctype") == before, "ctype changed after successful open")
file:close()
assert(not pcall(io.open, path, "zz"), "invalid mode did not raise")
assert(os.setlocale(nil, "ctype") == before, "ctype changed after invalid mode")
return data
"""
    observed = call_tool("sv_eval", {"source": source, "args": {"path": str(path), "data": data}})
    assert observed == data, observed
    assert json.loads(path.read_text(encoding="utf-8")) == data


MIXER_FILTER_CHECKS = """
local mixer = track:getMixer()
for _, name in ipairs({"getPan", "setPan", "isMuted", "setMuted", "isSolo", "setSolo",
                       "getGainDecibel", "setGainDecibel"}) do
    assert(type(mixer[name]) == "function", name .. " missing")
    assert(rawget(mixer, name) == nil, name .. " not wrapped")
end
assert(mixer.getFxParams == nil and mixer.setFxParams == nil, "effects API exposed")
for name in pairs(mixer) do
    assert(name == "__ptr__" or name == "isMemoryManaged"
           or (name == "type" and mixer.type == "TrackMixer"), name .. " exposed by pairs")
end
assert(track:getGroupReference(1).setMuted == nil, "reference mute exposed")
"""


def check_mixer_filter(track_source: str):
    eval_lua(track_source + MIXER_FILTER_CHECKS)


def check_track_mixer(folder: Path):
    baseline = call_tool("sv_host_info")["project"]["fileName"]
    tracks = call_tool("sv_project_overview")["tracks"]
    vocal = next(t["name"] for t in tracks if not t["instrumental"])
    lead_source = f"local lead = SVMCP.track({json.dumps(vocal, ensure_ascii=False)})\n"
    track_source = 'local track = SVMCP.track("SaveAs BGM")\n'
    gain_db = -6.5
    eval_lua(track_source + MIXER_FILTER_CHECKS + f"""
assert(track:getNumGroups() == 1 and track:getGroupReference(1):isInstrumental(), "expected imported audio")
local before = mixer:getGainDecibel()
assert(type(before) == "number" and before ~= {gain_db}, "unexpected initial gain: " .. tostring(before))
""")
    assert call_tool("sv_host_info")["project"]["modified"] is False
    before = eval_lua("return SVMCP.undoState")
    eval_lua(track_source + lead_source + f"""
local m = lead:getMixer()
SV:getProject():newUndoRecord()
track:getMixer():setGainDecibel({gain_db})
track:getMixer():setPan(0.25)
m:setGainDecibel(-3.5)
m:setPan(-0.25)
m:setMuted(true)
assert(m:isMuted() and not m:isSolo())
m:setMuted(false)
m:setSolo(true)
""")
    after = eval_lua("return SVMCP.undoState")
    assert after["position"] == before["position"] + 1, (before, after)
    assert call_tool("sv_host_info")["project"]["modified"] is True
    check_gain = track_source + lead_source + f"""
local db = track:getMixer():getGainDecibel()
assert(db == {gain_db}, "expected {gain_db} dB, got " .. tostring(db))
assert(track:getMixer():getPan() == 0.25)
local m = lead:getMixer()
assert(m:getGainDecibel() == -3.5 and m:getPan() == -0.25)
assert(m:isSolo() and not m:isMuted(), "solo/mute")
"""
    eval_lua(check_gain)
    path = str(folder / "gain.svp")
    assert call_tool("sv_save_project", {"path": path})["savedAs"] is True, path

    # Leave a different gain in memory so reopening must restore the saved value.
    eval_lua(track_source + lead_source + """
local project = SV:getProject()
local mixer = track:getMixer()
project:newUndoRecord()
mixer:setGainDecibel(-30)
assert(mixer:getGainDecibel() == -24, "lower gain limit")
mixer:setGainDecibel(30)
lead:getMixer():setSolo(false)
lead:getMixer():setMuted(true)
lead:getMixer():setPan(0)
lead:getMixer():setGainDecibel(0)
assert(mixer:getGainDecibel() == 24, "upper gain limit")

local group = SV:create("NoteGroup")
project:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
track:addGroupReference(ref)
""")
    check_mixer_filter(track_source + """
assert(track:getNumGroups() == 2 and track:getGroupReference(1):isInstrumental()
       and not track:getGroupReference(2):isInstrumental(), "expected imported audio and a vocal group")
""")
    eval_lua(track_source + """
SV:getProject():newUndoRecord()
local m = track:getMixer()
m:setGainDecibel(-9)
m:setPan(-0.5)
assert(m:getGainDecibel() == -9 and m:getPan() == -0.5)
""")
    assert call_tool("sv_open_project", {"path": path, "discardChanges": True})["discardedChanges"] is True, path
    eval_lua(check_gain)
    # Exporting a named stem still follows the mixer, including solo on another track.
    def backing_peak(filename):
        export = call_tool("sv_render", {"action": "start", "destination": str(folder), "filename": filename,
                                         "tracks": ["SaveAs BGM"], "mixdown": False, "wait": True,
                                         "sampleRate": 44100, "channels": 2, "bitDepth": 16})
        assert not export["status"]["lastExport"]["aborted"], export
        with wave.open(export["files"][0], "rb") as wav:
            pcm = wav.readframes(44100)
            return max(abs(x) for (x,) in struct.iter_unpack("<h", pcm))

    assert backing_peak("solo-other") <= 2
    eval_lua(track_source + lead_source + """
SV:getProject():newUndoRecord()
lead:getMixer():setSolo(false)
track:getMixer():setMuted(true)
""")
    assert backing_peak("muted-track") <= 2
    eval_lua(track_source + """
SV:getProject():newUndoRecord()
track:getMixer():setMuted(false)
""")
    assert backing_peak("audible-track") > 1000
    call_tool("sv_open_project", {"path": baseline, "discardChanges": True})
    print("  vocal, backing and mixed track mixer filter, undo, reopen and stem checks passed")


def check_eval_filter(group_name):
    check_mixer_filter("local track = SV:getProject():getTrack(1)")
    check_mixer_filter("""
local track = SV:create("Track")
-- Even a detached track has a non-removable main group.
local main = track:getGroupReference(1)
assert(track:getNumGroups() == 1 and main:isMain() and main:getTarget():getNumNotes() == 0, "expected an empty track")
""")
    keys = eval_lua(f"""
local track = SV:getProject():getTrack(1)
local keys = {{}}
for key in pairs(track) do keys[#keys + 1] = key end
assert(track.setDisplayColor == nil, "track.setDisplayColor exposed")
local playback = SV:getPlayback()
assert(SV.getArrangement == nil and playback.play == nil, "arrangement or playback control exposed")
assert(SV.setTimeout == nil and SV.showMessageBoxAsync == nil, "callbacks exposed")
assert(playback:getStatus() == "stopped", "playback status")
assert(debug == nil and require == nil, "debug or require exposed")

local group = SVMCP.group(track, {json.dumps(group_name)}):getTarget()
assert(group:getNumNotes() == 1, "expected one note in the attached group")
local note = group:getNote(1)
local selection = SV:getMainEditor():getSelection()
selection:selectNote(note)
local notes = selection:getSelectedNotes()
selection:unselectNote(note)
assert(#notes == 1 and notes[1]:getPitch() == 60, "selected note")
assert(rawget(notes[1], "getPitch") == nil, "unfiltered note in getSelectedNotes")
return keys
""")
    assert sorted(keys) == ["__ptr__", "isMemoryManaged"], keys
    error = expect_tool_error('return SV:create("TrackMixer")')
    assert error.endswith('SV:create("TrackMixer") is not available in sv_eval'), error
    error = expect_tool_error("return SV:getProject():getTrack(1):getNam()")
    assert "getNam is not available in sv_eval" in error, error
    suggestions = error.partition("methods with similar names: ")[2].removesuffix(")").split(", ")
    assert "getName" in suggestions and len(suggestions) <= 5, error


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
ref:setTimeRange(4 * SV.QUARTER, SV.QUARTER)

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
        check_eval_filter(group_name)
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


def check_pitch_frames():
    source = """
local ref = SVMCP.group("B", "mcp live render")
local step = SV.QUARTER / 100
"""
    observed = eval_lua(source + """
local frames = SVMCP.pitchFrames(ref, step - 0.25, {"pitchDelta"})
local curve = ref:getTarget():getParameter("pitchDelta")
local mid = (frames.frame + math.floor(frames.count / 2)) * step
return {onset=ref:getOnset(), finish=ref:getEnd(), step=step, frames=frames,
        delta=curve:get(mid - ref:getTimeOffset())}
""")
    frames = observed["frames"]
    step = observed["step"]
    assert frames["step"] == step
    assert frames["frame"] == observed["onset"] // step
    assert frames["frame"] + frames["count"] == math.ceil(observed["finish"] / step)
    assert len(frames["f0"]) == frames["count"] == len(frames["pitchDelta"])
    assert any(pitch > 0 for pitch in frames["f0"]), "no computed pitch"
    assert frames["pitchDelta"][frames["count"] // 2] == observed["delta"] != 0, observed["delta"]
    params_error = "params must be a list of parameter names"
    for arguments, reason in (
        ("5, step", "ref must be a NoteGroupReference"),
        ("ref, 0", "step must be at least 1 blick"),
        ("ref, math.huge", "expected a finite number"),
        ("ref, step, {1}", params_error),
        ("ref, step, {pitchDelta = true}", params_error),
        ('ref, step, {"pitchDelta", x = 1}', params_error),
        ('ref, step, {"noSuchParam"}', 'has no parameter "noSuchParam"'),
    ):
        error = expect_tool_error(source + f"return SVMCP.pitchFrames({arguments})")
        assert "SVMCP.pitchFrames" in error and reason in error, error
    print("  pitch frames checked:", frames["count"])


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


def check_range_audio(full_path: Path, excerpt_path: Path, start: float, end: float):
    with wave.open(str(full_path), "rb") as full, wave.open(str(excerpt_path), "rb") as excerpt:
        assert full.getparams()[:3] == excerpt.getparams()[:3], (full.getparams(), excerpt.getparams())
        rate = full.getframerate()
        frames = round((end - start) * rate)
        max_padding_frames = 8192
        assert frames <= excerpt.getnframes() <= frames + max_padding_frames, (excerpt_path, excerpt.getparams())
        full.setpos(round(start * rate))
        expected = full.readframes(frames)
        assert len(expected) == frames * full.getnchannels() * full.getsampwidth() and any(expected), full_path
        assert excerpt.readframes(frames) == expected, (full_path, excerpt_path)
        print(f"  {excerpt_path.name}: {frames} matching frames, {excerpt.getnframes() - frames} extra")


def check_mp3_import(folder: Path):
    media = folder / "mp3"
    media.mkdir()
    source = media / "pulse.Mp3"
    wav = source.with_suffix(".wav")
    # 不等间隔的脉冲能区分相邻 MP3 帧，也能排除整段静音。
    frames = 160
    pulses = {29, 64, 71, 83, 100, 145}
    audio = b"".join(PULSE_FRAME if i in pulses else SILENT_FRAME for i in range(frames))
    source.write_bytes(audio)

    def import_mp3(expected: Path):
        count = len(call_tool("sv_project_overview")["tracks"])
        requested = source.as_posix()
        result = call_tool("sv_add_audio_track", {"path": requested})
        assert result["convertedFrom"] == requested and Path(result["path"]) == expected, result
        tracks = call_tool("sv_project_overview")["tracks"]
        track = tracks[-1]
        assert result["trackIndex"] == len(tracks) == count + 1 and result["trackName"] == track["name"], result
        assert track["instrumental"] and track["audioExists"] and Path(track["audioPath"]) == expected, track
        assert not list(media.glob("*.tmp")), list(media.iterdir())
        return result

    imported = import_mp3(wav)
    assert "encoder" in imported["note"], imported
    original = wav.read_bytes()
    samples = frames * SAMPLES_PER_FRAME
    assert len(original) == 58 + samples * 4 and original[:58] == wav_header(samples), original[:58]

    # 只导出新音轨。1.5 秒对应采样偏移 72000，落在 MP3 帧内。
    options = {"action": "start", "destination": str(folder), "tracks": [imported["trackName"]],
               "mixdown": False, "sampleRate": SAMPLE_RATE, "bitDepth": 16, "wait": True}
    start, end = 1.5, 2.5
    full = call_tool("sv_render", {**options, "filename": "mp3-full"})
    excerpt = call_tool("sv_render", {**options, "filename": "mp3-range", "range": [start, end]})
    assert excerpt["range"] == {"start": start, "end": end}, excerpt
    for export in (full, excerpt):
        assert len(export["files"]) == 1 and not export["status"]["lastExport"]["aborted"], export
    check_range_audio(Path(full["files"][0]), Path(excerpt["files"][0]), start, end)

    first = wav.stat()
    import_mp3(wav)
    reused = wav.stat()
    assert os.path.samestat(first, reused) and first.st_mtime_ns == reused.st_mtime_ns, (first, reused)
    assert list(media.glob("*.wav")) == [wav], list(media.iterdir())

    # 标签让解码器裁掉一帧，末尾补一帧静音。两份 WAV 的长度和头相同，脉冲位置不同。
    source.write_bytes(lame_info_frame(frames + 1) + audio + SILENT_FRAME)
    second = media / "pulse (2).wav"
    tagged = import_mp3(second)
    assert "note" not in tagged, tagged
    changed = second.read_bytes()
    assert len(changed) == len(original) and changed[:58] == original[:58] and changed != original, second
    assert wav.read_bytes() == original, wav
    assert set(media.glob("*.wav")) == {wav, second}, list(media.iterdir())
    print("  MP3 conversion, sample-exact range, reuse and name collision checks passed")


def check_extract_notes(stem: Path):
    tool = "sv_extract_notes"
    before = call_tool("sv_project_overview")
    for index, reason in (
        (1, "This track is not an audio track"),
        (len(before["tracks"]) + 1, "No track has this trackIndex."),
    ):
        result = rpc("tools/call", {"name": tool, "arguments": {"trackIndex": index}})["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, result
        assert result["content"][0]["text"].startswith(reason), result

    offset_seconds = 1.5
    try:
        audio = call_tool("sv_add_audio_track", {"path": str(stem)})
        call_tool("sv_eval", {"args": {"name": audio["trackName"], "offset": offset_seconds}, "source": """
local ref = SVMCP.track(SVMCP.args.name):getGroupReference(1)
SV:getProject():newUndoRecord()
ref:setTimeOffset(SVMCP.fromSeconds(SVMCP.args.offset))
"""})
        result = call_tool(tool, {"trackIndex": audio["trackIndex"], "language": STEM_LANGUAGE,
                                  "roundPitch": True, "lyrics": True})
        assert math.isclose(result["audioOffsetSeconds"], offset_seconds, abs_tol=1e-6), result
        assert len(result["tracks"]) == 1, result
        track = result["tracks"][0]
        assert track["trackIndex"] == audio["trackIndex"] + 1, result
        assert any(group["name"] == stem.stem and group["notes"] > 0 for group in track["groups"]), result
        observed = eval_lua("""
local project = SV:getProject()
local function notes(track)
    local out = {}
    for _, ref in ipairs(SVMCP.refs(track)) do
        local group, offset = ref:getTarget(), ref:getTimeOffset()
        for i = 1, group:getNumNotes() do
            local note = group:getNote(i)
            out[#out + 1] = {SVMCP.toSeconds(offset + note:getOnset()), SVMCP.toSeconds(offset + note:getEnd()),
                             ref:getPitchOffset() + note:getPitch()}
        end
    end
    return out
end
local last = project:getTrack(project:getNumTracks())
return {count=project:getNumTracks(), name=last:getName(), original=notes("A"), extracted=notes(last)}
""")
        assert observed["count"] == track["trackIndex"] == len(before["tracks"]) + 2, (observed, result)
        assert observed["name"] == track["trackName"], (observed, result)
        assert len(observed["extracted"]) == sum(group["notes"] for group in track["groups"]), (observed, result)
    finally:
        call_tool("sv_open_project", {"path": before["fileName"], "discardChanges": True})
        assert call_tool("sv_project_overview") == before

    # 按工程时间的交集从大到小一对一配对。漏掉的原音符也计入分母。
    original: list[list[float]] = observed["original"]
    extracted: list[list[float]] = observed["extracted"]
    count = len(original)
    assert count == before["tracks"][0]["notes"] > 0, observed
    overlaps = [(min(end + offset_seconds, right) - max(start + offset_seconds, left), i, j)
                for i, (start, end, _) in enumerate(original)
                for j, (left, right, _) in enumerate(extracted)]
    errors: dict[int, tuple[float, float]] = {}
    used: set[int] = set()
    for overlap, i, j in sorted(overlaps, reverse=True):
        if overlap <= 0 or i in errors or j in used:
            continue
        used.add(j)
        onset_ms = (extracted[j][0] - original[i][0] - offset_seconds) * 1000
        errors[i] = onset_ms, extracted[j][2] - original[i][2]

    onset_tolerance_ms = 80
    minimum_hit_rate = 0.8
    on_time = sum(abs(ms) <= onset_tolerance_ms for ms, _ in errors.values())
    in_tune = sum(abs(semitones) in (0, 12) for _, semitones in errors.values())
    print(f"  Voice-to-MIDI: offset {result['audioOffsetSeconds']} s, {len(errors)}/{count} matched,",
          f"{on_time}/{count} within ±{onset_tolerance_ms} ms, {in_tune}/{count} same pitch or one octave away")
    print("  note errors (ms, semitones):", {i + 1: (round(ms, 2), pitch) for i, (ms, pitch) in sorted(errors.items())})
    assert on_time / count >= minimum_hit_rate, (on_time, count, observed)
    assert in_tune / count >= minimum_hit_rate, (in_tune, count, observed)


def check_saved_format(path: Path, original):
    config = json.loads(path.read_bytes().rstrip(b"\0"))["renderConfig"]
    for key in ("numChannels", "sampleRate", "bitDepth"):
        assert config[key] == original[key], (path, config, original)


def check_render_timeout(action: str, **options: object):
    before = time.monotonic()
    result = call_tool("sv_render", {"action": action, "timeoutSeconds": 1, **options}, timeout=8)
    elapsed = time.monotonic() - before
    status = result["status"] if action == "start" else result
    assert 0.9 <= elapsed < 8 and status["state"] in ("waiting", "rendering"), (action, elapsed, result)
    print(f"  {action} timeout: {status['state']} after {elapsed:.2f} s")
    return result


def check_wait_and_abort(project: Path):
    # 先让 wait 进入轮询，再让两个会访问工程的工具排队。用同一个 30 秒等待验证查询和中止。
    with ThreadPoolExecutor(max_workers=3) as pool:
        # 每个线程单独继承这次验收的宿主绑定；不能在工作线程里重新选择宿主。
        waiting = pool.submit(copy_context().run, call_tool, "sv_render",
                              {"action": "wait", "timeoutSeconds": 30}, timeout=40)
        try:
            assert not wait([waiting], timeout=0.3).done, waiting.result()
            script = {"source": "return SV:getProject():getFileName()"}
            evaluation = pool.submit(copy_context().run, call_tool, "sv_eval", script, timeout=40)
            overview = pool.submit(copy_context().run, call_tool, "sv_project_overview", timeout=40)
            calls = {waiting: "wait", evaluation: "sv_eval", overview: "sv_project_overview"}
            done, _ = wait(calls, timeout=0.5, return_when=FIRST_COMPLETED)
            assert not done, {calls[f]: f.result() for f in done}

            before = time.monotonic()
            status = call_tool("sv_render", {"action": "status"}, timeout=5)
            info = call_tool("sv_host_info", timeout=5)
            elapsed = time.monotonic() - before
            assert status["state"] in ("waiting", "rendering"), status
            assert info["owner"] == "agent" and Path(info["project"]["fileName"]) == project, info
            assert elapsed < 5, elapsed
            # 中止前必须仍在排队。锁释放后，HTTP 回包可能以不同顺序到达客户端。
            for future, name in calls.items():
                assert not future.done(), (name, future.result())
        finally:
            abort = call_tool("sv_render", {"action": "abort"}, timeout=5)
        assert abort == {"aborted": True}, abort
        aborted = waiting.result(timeout=5)
        assert aborted["state"] == "idle" and aborted["lastExport"]["aborted"] is True, aborted
        assert type(aborted["synthesisJobs"]) is int and aborted["synthesisJobs"] >= 0, aborted
        assert Path(evaluation.result(timeout=5)) == project
        assert Path(overview.result(timeout=5)["fileName"]) == project
        print(f"  status + sv_host_info during wait: {elapsed:.3f} s, abort released queued tools")


def check_synth_changes(move_to):
    """Exercise the two singing tracks of the stem fixture. Leave the last mark for the range export."""
    tool = "sv_synth_changes"

    def mark(count):
        result = call_tool(tool, {"action": "mark"})
        assert result["marked"] is True and result["groupsWithSound"] == count, result
        assert result["soundSeconds"] > 0 and result["notReady"] == [], result

    def compare():
        result = call_tool(tool, {"action": "compare"})
        assert result["notReady"] == [], result
        assert result["changed"] is bool(result["groups"]), result
        assert (result["changedSeconds"] > 0) == result["changed"], result
        return result

    def only_group(result, index, status):
        assert len(result["groups"]) == 1, result
        group = result["groups"][0]
        assert (group["trackIndex"], group["trackName"], group["groupIndex"], group["status"]) == (
            1, "A", index, status), group
        segments = group["segments"]
        assert segments, group
        for segment in segments:
            spectrum = segment["spectrumDeltaDb"]
            assert segment["start"] <= spectrum["at"] < segment["end"], segment
            for start, end in spectrum["over3Db"]:
                assert spectrum["max"] >= 3 and segment["start"] <= start < end <= segment["end"], segment
            levels = segment["levelDb"]
            if levels["before"] is None or levels["after"] is None:
                assert "bandsDeltaDb" not in segment, segment
            else:
                assert set(segment["bandsDeltaDb"]) == {"80-500", "500-2k", "2k-5k", "5k-12k"}, segment
        return segments

    def transpose_note(semitones):
        return call_tool("sv_eval", {"args": {"semitones": semitones}, "source": """
local ref = SVMCP.group("A", "mcp live render")
local note, offset = ref:getTarget():getNote(5), ref:getTimeOffset()
SV:getProject():newUndoRecord()
note:setPitch(note:getPitch() + SVMCP.args.semitones)
return {SVMCP.toSeconds(offset + note:getOnset()), SVMCP.toSeconds(offset + note:getEnd())}
"""})

    mark(2)
    unchanged = compare()
    assert unchanged["changed"] is False and unchanged["groups"] == [] and unchanged["changedSeconds"] == 0, unchanged
    onset, end = transpose_note(2)
    pitched = only_group(compare(), 2, "changed")
    assert any("bandsDeltaDb" in segment and left < end and right > onset
               for segment in pitched for left, right in segment["spectrumDeltaDb"]["over3Db"]), (onset, end, pitched)

    # The same mark must survive both comparisons. Re-synthesis can renew samples across the whole phrase.
    transpose_note(-2)
    restored = compare()
    assert all(segment["spectrumDeltaDb"]["over3Db"] == []
               for group in restored["groups"] for segment in group["segments"]), restored

    mark(2)
    call_tool("sv_eval", {"file": str(ROOT / "tuning/tools/lua/add_group.lua"), "args": {
        "track": "A", "name": "later", "notes": [{"start": 8, "end": 9, "pitch": 64, "lyrics": "la"}],
    }})
    added = only_group(compare(), 3, "added")
    for segment in added:
        assert segment["levelDb"]["before"] is None and segment["levelDb"]["after"] is not None, segment

    mark(3)
    indices = eval_lua("""
local track = SVMCP.track("A")
local _, first = SVMCP.group(track, "mcp live render")
local _, before = SVMCP.group(track, "later")
SV:getProject():newUndoRecord()
track:removeGroupReference(first)
local _, after = SVMCP.group(track, "later")
return {before, after}
""")
    assert indices == [3, 2], indices
    removed = only_group(compare(), 2, "removed")
    for segment in removed:
        assert segment["levelDb"]["before"] is not None and segment["levelDb"]["after"] is None, segment

    mark(2)
    call_tool("sv_eval", {"args": {"start": move_to}, "source": """
local ref = SVMCP.group("A", "later")
local offset, duration = SVMCP.fromSeconds(SVMCP.args.start), ref:getDuration()
SV:getProject():newUndoRecord()
ref:setTimeOffset(offset)
ref:setTimeRange(offset, duration)
"""})
    moved = compare()
    segments = only_group(moved, 2, "changed")
    for middle, silent in ((8.5, "after"), (move_to + 0.5, "before")):
        assert any(s["start"] <= middle < s["end"] and s["levelDb"][silent] is None for s in segments), moved
    print(f"  synthesis: pitch change at {onset}–{end} s, restored, added, removed and moved groups checked")
    return moved


def check_render(folder: Path, singer: str):
    render_folder = folder / "rendered"
    render_folder.mkdir()
    file_name_source = "return SV:getProject():getFileName()"
    idle = {"state": "idle", "progress": None, "synthesisJobs": 0, "lastExport": None}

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

    def start_export(filename, *, wait_one_second=False, **arguments):
        if wait_one_second:
            started = check_render_timeout("start", filename=filename, wait=True, **arguments)
        else:
            started = call_tool("sv_render", {"action": "start", "filename": filename, **arguments})
        assert [Path(path) for path in started["files"]] == [render_folder / f"{filename}_MixDown.wav"], started
        assert started["overwriting"] == [], started
        return started["files"][0]

    def wait_for_export(*paths):
        check_export(render_status("wait"), *paths)

    def check_export(status, *paths):
        assert status == {
            **idle,
            "lastExport": {"files": [{"path": path, "written": True} for path in paths], "aborted": False},
        }, status
        wav_header_bytes = 44
        for path in paths:
            assert Path(path).stat().st_size > wav_header_bytes, status

    assert render_status() == idle
    wait_for_synthesis(timeoutSeconds=2)
    assert render_status() == idle
    assert call_tool("sv_render", {"action": "abort"}) == {"aborted": False}
    expect_refusal("sv_render", {"action": "start"}, "The project has no export folder.")
    bad_destination = '"destination" must be an existing folder given as an absolute path.'
    for destination in (".", str(folder / "missing-render-folder")):
        expect_refusal("sv_render", {"action": "start", "destination": destination}, bad_destination)
        assert render_status() == idle
    assert not list(render_folder.iterdir()), render_folder

    first_output = start_export("live render 01", destination=str(render_folder))
    wait_for_export(first_output)
    short_name = "live render 02"
    short_output = start_export(short_name)
    wait_for_export(short_output)

    short_project = folder / "render-short.svp"
    save_fixture(short_project)
    config = json.loads(short_project.read_bytes().rstrip(b"\0"))["renderConfig"]
    assert config["destination"] == str(render_folder) and config["filename"] == short_name, config

    def add_render_group(pitches: list[int], track_index: int = 1, offset_beats: int = 0):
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
local offset = SVMCP.beats(SVMCP.args.offsetBeats)
ref:setTimeOffset(offset)
ref:setTimeRange(offset, #pitches * SV.QUARTER)
"""
        args = {"track": track_index, "pitches": pitches, "offsetBeats": offset_beats}
        call_tool("sv_eval", {"source": source, "args": args})

    # 默认 120 BPM 下把一个音符放到两小时处。即使没有歌手、无需合成，也有足够长的音频可导出。
    add_render_group([60], offset_beats=2 * 60 * 120)
    long_project = folder / "render-long.svp"
    save_fixture(long_project)
    open_fixture(long_project)

    override = {"channels": 3 - config["numChannels"], "sampleRate": 44100, "bitDepth": 16}
    long_output = start_export("live render long", wait_one_second=True, **override)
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
        "files": [{"path": long_output, "written": False}], "aborted": False,
    }, running
    expect_refusal("sv_render", {"action": "start", "destination": "."}, "The host is already exporting")
    busy_reason = "The host is exporting audio; wait for sv_render to finish or abort it first."
    assert expect_refusal("sv_open_project", {"path": str(short_project)}, busy_reason) == busy_reason
    assert Path(eval_lua(file_name_source)) == long_project
    timed_out = check_render_timeout("wait")
    assert timed_out["lastExport"] == running["lastExport"], timed_out
    check_wait_and_abort(long_project)
    after_abort = folder / "after-abort.svp"
    save_fixture(after_abort)
    check_saved_format(after_abort, config)

    open_fixture(short_project)
    before_refusal = render_status()
    exists_reason = "Output files already exist; pass overwrite=true to replace them:"
    refusal = expect_refusal("sv_render", {"action": "start"}, exists_reason)
    assert short_output in refusal, refusal
    assert render_status() == before_refusal
    replaced = call_tool("sv_render", {"action": "start", "overwrite": True})
    assert replaced == {"files": [short_output], "overwriting": [short_output]}, replaced
    wait_for_export(short_output)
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
    # 编辑后第一次查询可能早于宿主入队。
    deadline = time.monotonic() + 5
    while (pending := render_status())["synthesisJobs"] == 0 and time.monotonic() < deadline:
        time.sleep(0.02)
    assert pending["state"] == "idle" and pending["synthesisJobs"] > 0, pending
    edited_project = folder / "render-edited.svp"
    save_fixture(edited_project)
    elapsed_seconds = open_fixture(edited_project)
    reopened = render_status()
    print(f"  synthesis jobs: {pending['synthesisJobs']} after edit, {reopened['synthesisJobs']} after open "
          f"({elapsed_seconds:.2f} s)")
    assert elapsed_seconds >= 0.5, elapsed_seconds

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
    # A 的独唱分轨也用于 Voice-to-MIDI，旋律要能区分相邻音符。
    add_render_group([60, 64, 67, 62, 65, 69, 64, 62, 67, 60])
    add_render_group([60, 60], track_index=2)
    eval_lua("""
local ref = SVMCP.group("B", "mcp live render")
local offset = SVMCP.beats(1.005)
SV:getProject():newUndoRecord()
ref:setTimeOffset(offset)
ref:setTimeRange(offset, 2 * SV.QUARTER)
local curve = ref:getTarget():getParameter("pitchDelta")
curve:add(0, 0)
curve:add(SV.QUARTER, 50)
curve:add(2 * SV.QUARTER, 0)
""")
    for index in (1, 2):
        bound = call_tool("sv_set_singer", {"trackIndex": index, "singer": singer, "languageOverride": STEM_LANGUAGE})
        assert bound["database"]["name"] == singer, bound
    bindings = call_tool("sv_list_singers")["tracks"]
    assert [(t["trackIndex"], t["trackName"], t["database"]["name"]) for t in bindings] == [
        (1, "A", singer), (2, "B", singer),
    ], bindings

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
    check_pitch_frames()
    assert saved_render_flags("after-stems") == before

    start, end = 0.5, 1.5
    excerpt = call_tool("sv_render", {**stems, "filename": "excerpt", "range": [start, end], "wait": True})
    assert excerpt["range"] == {"start": start, "end": end}, excerpt
    excerpts = [render_folder / f"excerpt_{name}.wav" for name in outputs]
    assert sorted(map(Path, excerpt["files"])) == sorted(excerpts), excerpt
    check_export(excerpt["status"], *excerpt["files"])
    for full_path, excerpt_path in zip(expected, excerpts):
        check_range_audio(full_path, excerpt_path, start, end)

    plain = start_export("plain")
    wait_for_export(plain)
    assert Path(plain).read_bytes() == expected[0].read_bytes(), (plain, expected[0])
    far_end = 86400
    clipped = call_tool("sv_render", {"action": "start", "filename": "clipped", "range": [start, far_end]})
    assert clipped["range"]["start"] == start and end <= clipped["range"]["end"] < far_end, clipped
    wait_for_export(*clipped["files"])
    message = expect_refusal("sv_render", {"action": "start", "filename": "past", **override,
                                           "range": [far_end - 1, far_end]},
                             "The time range starts at or after the end")
    assert "nothing would be exported" in message, message
    after_error = folder / "after-range-error.svp"
    save_fixture(after_error)
    check_saved_format(after_error, config)

    preview = call_tool("sv_render", {**stems, **override, "filename": "preview", "range": [start, end]})
    wait_for_export(*preview["files"])
    assert len(preview["files"]) == len(outputs), preview
    for path in preview["files"]:
        with wave.open(path, "rb") as wav:
            assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (override["channels"], 44100, 2)
            assert 44100 <= wav.getnframes() < 44100 * 1.1, wav.getparams()
    high = start_export("high", channels=1, sampleRate=96000, bitDepth=32)
    wait_for_export(high)
    # JUCE can mark a 32-bit WAV as IEEE float, which wave.open does not support on all Python versions.
    header = Path(high).read_bytes()[:96]
    fmt = header.index(b"fmt ") + 8
    encoding, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", header, fmt)
    assert (channels, rate, bits) == (1, 96000, 32), (encoding, channels, rate, bits)
    restored = start_export("plain-again")
    wait_for_export(restored)
    with wave.open(restored, "rb") as wav:
        assert wav.getnchannels() == config["numChannels"] and wav.getframerate() == config["sampleRate"]
        assert 8 * wav.getsampwidth() == config["bitDepth"], wav.getparams()
    print("  temporary render format checks passed, 32-bit WAV encoding", encoding)

    solo = call_tool("sv_render", {"action": "start", "filename": "solo", "mixdown": False, "tracks": ["B"]})
    assert list(map(Path, solo["files"])) == [render_folder / "solo_B.wav"], solo
    wait_for_export(*solo["files"])
    assert saved_render_flags("after-solo") == before

    # 留出足够长的局部导出，确认比较返回时仍在写文件，比较范围也未被导出范围截断。
    start, end = 0.5, 180
    moved = check_synth_changes(move_to=end)
    partial = start_export("during-compare", range=[start, end], channels=1, sampleRate=44100, bitDepth=16)
    try:
        during = call_tool("sv_synth_changes", {"action": "compare"})
        running = render_status()
    finally:
        wait_for_export(partial)
    assert running["state"] in ("waiting", "rendering") and during == moved, (running, during, moved)
    with wave.open(partial, "rb") as audio:
        frames = round((end - start) * audio.getframerate())
        assert frames <= audio.getnframes() <= frames + 8192, audio.getparams()
        assert any(audio.readframes(audio.getframerate())), "Missing track B at the start of the range"

    call_tool("sv_open_project", {"path": str(folder / "after-solo.svp"), "discardChanges": True})
    no_mark = 'There is no mark to compare with. Call this with action "mark" before editing.'
    assert expect_refusal("sv_synth_changes", {"action": "compare"}, no_mark) == no_mark
    print("  synthesis: compared during range export, mark cleared on open")

    check_extract_notes(expected[1])
    expect_refusal("sv_render", {"action": "start", "tracks": ["missing"]}, 'No track is named "missing"')
    expect_refusal("sv_render", {"action": "start", "mixdown": False, "tracks": []},
                   "The render settings produce no files")
    eval_lua('SV:getProject():newUndoRecord()\nSVMCP.track("B"):setName("A")')
    expect_refusal("sv_render", {"action": "start", "tracks": ["A"]}, 'Several tracks are named "A"')
    print("  render checks passed")


def check(host, folder):
    assert host.pid in host_processes()
    assert other_host_running() is True
    tools = rpc("tools/list")["result"]["tools"]
    for tool in tools:
        assert isinstance(tool["annotations"], dict) and tool["annotations"], tool
    names = [tool["name"] for tool in tools]
    assert names == [
        "sv_host_info", "sv_project_overview", "sv_eval",
        "sv_list_singers", "sv_set_singer", "sv_vocal_mode_inheritance",
        "sv_extract_notes", "sv_phoneme_timing", "sv_synth_changes",
        "sv_save_project", "sv_add_audio_track", "sv_open_project", "sv_render",
    ], names
    overview = wait_for_project(host)
    installed = wait_for_singers()
    print("  overview:", overview)
    assert isinstance(overview["fileName"], str)
    info = call_tool("sv_host_info")
    assert info["owner"] == "agent", info
    assert info["port"] == urlsplit(host_session.MCP_URL).port, info
    assert info["project"] == {"fileName": overview["fileName"], "modified": False}, info
    assert isinstance(info["window"]["enabled"], bool) and isinstance(info["window"]["minimized"], bool), info
    assert info["window"]["otherWindows"] >= 0, info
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
    check_utf8_paths(folder)
    check_svmcp_lookup(overview)
    check_svmcp_time()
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
    chosen = next((singer for singer in installed if singer["vocalModes"]), None)
    assert chosen is not None, "expected at least one singer with vocal modes"
    mode = chosen["vocalModes"][0]
    mode_literal = json.dumps(mode, ensure_ascii=False)

    # 临时轨道承载歌手绑定和测试音符组。
    track_name = f"mcp live check {uuid4().hex}"
    neighbor = track_name + " neighbor"
    target = track_name + " deferred"
    predecessor = track_name + " predecessor"
    library_groups = ", ".join(map(json.dumps, (neighbor, target, predecessor)))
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
        check_vocal_mode_inheritance(track_index, fixture, mode)
        check_deferred_vocal_mode_inheritance(track_source, track_index, neighbor, target, predecessor, mode)
    finally:
        eval_lua(f"""
local project = SV:getProject()
project:newUndoRecord()
for i = project:getNumTracks(), 1, -1 do
    if project:getTrack(i):getName() == {json.dumps(track_name)} then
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
    return chosen["name"]


@contextmanager
def live_host(temp_dir: Path, **extra_env: str):
    host, info = start_host(extra_env={"SVMCP_CRASH_DIR": str(temp_dir), **extra_env})
    assert info["owner"] == "agent", info
    try:
        yield host, int(info["imageBase"], 16)
        assert host.poll() is None, f"host exited with {host.returncode} during the check"
    finally:
        code = stop_host(host)
    assert code == 0, f"host pid {host.pid} did not exit cleanly: {code}"
    print(f"  host pid {host.pid} terminated, exit code {code}")


def check_architecture(host, base, folder):
    from tools import reverify_host
    from tools.tests import live_tools

    wait_for_project(host)
    wait_for_singers()
    texts = reverify_host.sources()
    constants = parse_source_constants(texts[reverify_host.LUA_SOURCE])
    changes = reverify_host.compare(texts, *reverify_host.live_image(host, base, constants))
    assert not changes, changes
    print("all located anchors match the source owners")
    folder.mkdir()
    assert host.sv_identity.pid == host.pid
    live_tools.check_owned(folder, host.sv_identity)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--architecture", action="store_true", help="复核共享锚点和 Lua 批量写入")
    args = parser.parse_args()
    dll = ROOT / "server" / "dwmapi.dll"
    installed = Path(host_session.HOST_EXE).with_name(dll.name)
    if not installed.is_file() or installed.read_bytes() != dll.read_bytes():
        print("installed dll sha256", install_dll(dll))
    _ = os.environ.pop("SVMCP_KEEP_HOST_CODE", None)
    with TemporaryDirectory(prefix="sv2-live-") as folder:
        temp_dir = Path(folder).resolve()
        with live_host(temp_dir) as (host, base):
            # sv_open_project 也会安装清理钩子，必须在第一次打开工程之前检查。
            check_import_code(host.pid, base, keep_host_code=False)
            singer = check(host, temp_dir)
            check_add_audio_track(temp_dir)
            check_save_project(temp_dir)
            check_open_project(temp_dir)
            check_render(temp_dir, singer)
            check_phoneme_timing(singer)
            check_relocated_audio(temp_dir)
            check_track_mixer(temp_dir)
            check_initial_tempo()
            check_mp3_import(temp_dir)
        # The former full-API setting cannot restore FX access.
        with live_host(temp_dir, SVMCP_KEEP_HOST_CODE="1", SVMCP_FULL_API="1") as (host, base):
            check_mixer_filter("local track = SV:getProject():getTrack(1)")
            check_import_code(host.pid, base, keep_host_code=True)
            if args.architecture:
                check_architecture(host, base, temp_dir / "architecture")
    print("mcp live check: passed")


if __name__ == "__main__":
    main()
