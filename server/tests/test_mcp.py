"""离线检查：假宿主加载 server/dwmapi.dll 后，MCP 握手和工具调用可用，工具在界面线程执行；
经宿主 Lua 引擎实现的工具在未核对的宿主里拒绝执行。"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:28761/mcp"


def post(payload, headers=None):
    request = urllib.request.Request(
        URL, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(request, timeout=5) as response:
        body = response.read()
        return response.status, json.loads(body) if body else None


def status_of(call):
    try:
        return call()[0]
    except urllib.error.HTTPError as error:
        return error.code


def list_tools():
    _, reply = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert reply is not None
    return reply["result"]["tools"]


def call(name, arguments=None):
    _, reply = post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": name, "arguments": {} if arguments is None else arguments}})
    assert reply is not None, (name, arguments)
    return reply


class FakeHost:
    def __init__(self):
        self.process = subprocess.Popen([str(ROOT / "build" / "synthv-studio.exe"), str(ROOT / "dwmapi.dll")])

    def __enter__(self):
        for _ in range(50):
            try:
                post({"jsonrpc": "2.0", "id": 0, "method": "ping"})
                return self.process
            except OSError:
                assert self.process.poll() is None, f"fake host exited with {self.process.returncode}"
                time.sleep(0.1)
        raise AssertionError("server did not start")

    def __exit__(self, *_):
        self.process.terminate()
        self.process.wait(timeout=5)


def check_protocol(host):
    status, reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-03-26"}})
    assert status == 200 and reply is not None and reply["id"] == 1
    assert reply["result"]["protocolVersion"] == "2025-03-26"
    assert "tools" in reply["result"]["capabilities"]

    assert post({"jsonrpc": "2.0", "method": "notifications/initialized"}) == (202, None)
    assert post({"jsonrpc": "2.0", "id": "p", "method": "ping"})[1] == {"jsonrpc": "2.0", "id": "p", "result": {}}

    result = call("sv_host_info")["result"]
    assert result["isError"] is False
    info = json.loads(result["content"][0]["text"])
    assert info["pid"] == host.pid
    assert info["uiThreadId"] > 0
    assert info["project"] is None, info
    assert "window" in info
    for name in ("sv_host_info", "sv_project_overview"):
        rejected = call(name, {"extra": 1})["result"]
        assert rejected["isError"] and not rejected["_meta"]["sv-mcp/luaExecuted"], rejected
        assert f"{name} takes no parameters" in rejected["content"][0]["text"], rejected
    assert Path(info["executable"]).name == "synthv-studio.exe"

    assert "error" in call("nope")
    _, reply = post({"jsonrpc": "2.0", "id": 5, "method": "nope"})
    assert reply is not None and reply["error"]["code"] == -32601
    assert status_of(lambda: post({"jsonrpc": "2.0", "id": 6, "method": "ping"},
                                  {"Origin": "http://evil.example"})) == 403
    assert status_of(lambda: urllib.request.urlopen(URL, timeout=5).status) == 405


def check_eval():
    wrong_host = "This host build is not the verified"
    bad_source = 'Invalid arguments: expected "source"'
    bad_args = 'Invalid arguments: "args" must be an object'
    cases = [
        ({"source": 7}, bad_source),
        ({"source": "return 7", "extra": 1}, bad_source),
        ({"source": "return 7", "args": {}, "extra": 1}, bad_source),
        ({"source": "return 7", "args": []}, bad_args),
        ({"source": "return 7", "args": "text"}, bad_args),
        ({"source": "return 7", "args": 1}, bad_args),
        ({"source": "return 7", "args": None}, bad_args),
        ({"source": "return 7"}, wrong_host),
        ({"source": "return type(SVMCP.setVocalModeInherited)"}, wrong_host),
        ({"source": "return SVMCP.args", "args": {"list": [1, None, True]}}, wrong_host),
    ]
    for arguments, reason in cases:
        result = call("sv_eval", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)


def check_vocal_mode_inheritance():
    tool = "sv_vocal_mode_inheritance"
    bad_index = "trackIndex and groupIndex"
    cases = [
        ([], "expected an object"),
        ({}, 'expected "trackIndex"'),
        ({"trackIndex": 1.5}, 'expected "trackIndex"'),
        ({"trackIndex": 1, "extra": 1}, 'expected "trackIndex"'),
        ({"trackIndex": 1, "inherited": False}, '"inherited" requires "groupIndex"'),
        ({"trackIndex": 0}, bad_index),
        ({"trackIndex": 4097}, bad_index),
        ({"trackIndex": 1, "groupIndex": 0}, bad_index),
        ({"trackIndex": 1, "groupIndex": 65537}, bad_index),
        ({"trackIndex": 1, "groupIndex": 1.5}, '"groupIndex" must be a 1-based integer'),
        ({"trackIndex": 1, "groupIndex": 1, "inherited": 1}, '"inherited" must be a boolean'),
        ({"trackIndex": 1}, "This host build is not the verified"),
    ]
    for arguments, reason in cases:
        result = call(tool, arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert reason in result["content"][0]["text"], (arguments, result)


def check_extract_notes():
    bad_args = 'Invalid arguments: expected "trackIndex"'
    bad_index = '"trackIndex" must be a positive 1-based integer'
    bad_language = '"language" must be'
    bad_sensitivity = '"sensitivity" must be a number from 0 to 100'
    bad_flag = '"roundPitch" and "lyrics" must be booleans'
    bad_timeout = '"timeoutSeconds" must be an integer from 1 to 3600'
    wrong_host = "This host build is not the verified"
    cases = [
        ([], 'expected an object with "trackIndex"'),
        ({}, bad_args),
        ({"trackIndex": 1.5}, bad_args),
        ({"trackIndex": 0}, bad_index),
        ({"trackIndex": 4097}, bad_index),
        ({"trackIndex": 1, "extra": 1}, bad_args),
        ({"trackIndex": 1, "language": "french"}, bad_language),
        ({"trackIndex": 1, "language": "auto\0"}, bad_language),
        ({"trackIndex": 1, "sensitivity": -1}, bad_sensitivity),
        ({"trackIndex": 1, "sensitivity": 101}, bad_sensitivity),
        ({"trackIndex": 1, "sensitivity": "80"}, bad_sensitivity),
        ({"trackIndex": 1, "roundPitch": 1}, bad_flag),
        ({"trackIndex": 1, "lyrics": "true"}, bad_flag),
        ({"trackIndex": 1, "timeoutSeconds": 0}, bad_timeout),
        ({"trackIndex": 1, "timeoutSeconds": 3601}, bad_timeout),
        ({"trackIndex": 1, "timeoutSeconds": 1.5}, bad_timeout),
        ({"trackIndex": 1}, wrong_host),
        ({"trackIndex": 1, "language": "auto", "sensitivity": 0, "timeoutSeconds": 1}, wrong_host),
        ({"trackIndex": 4096, "language": "mandarin", "sensitivity": 100, "timeoutSeconds": 3600,
          "roundPitch": True, "lyrics": False}, wrong_host),
        ({"trackIndex": 1, "language": "english", "sensitivity": 80.5}, wrong_host),
        ({"trackIndex": 1, "language": "japanese"}, wrong_host),
    ]
    for arguments, reason in cases:
        result = call("sv_extract_notes", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert reason in result["content"][0]["text"], (arguments, result)


def check_phoneme_timing():
    bad_args = ('Invalid arguments: expected "trackIndex" (1-based integer) and optional '
                '"groupIndex" (1-based integer).')
    bad_index = "Invalid arguments: trackIndex and groupIndex must be positive 1-based integers."
    wrong_host = "This host build is not the verified"
    cases = [
        ([], 'Invalid arguments: expected an object with "trackIndex".'),
        ({}, bad_args),
        ({"groupIndex": 1}, bad_args),
        ({"trackIndex": 1.5}, bad_args),
        ({"trackIndex": 1, "groupIndex": "2"}, bad_args),
        ({"trackIndex": 1, "extra": 1}, bad_args),
        ({"trackIndex": 0}, bad_index),
        ({"trackIndex": 4097}, bad_index),
        ({"trackIndex": 1, "groupIndex": 0}, bad_index),
        ({"trackIndex": 1, "groupIndex": 65537}, bad_index),
        ({"trackIndex": 1}, wrong_host),
        ({"trackIndex": 4096, "groupIndex": 65536}, wrong_host),
    ]
    bad_groups = "Invalid arguments: pass groups alone"
    for groups in (None, {}, "A", [], [{"trackIndex": 1}] * 257):
        cases.append(({"groups": groups}, bad_groups))
    target = {"trackIndex": 2, "groupIndex": 3}
    for bad in ([], {}, {"trackIndex": 1.1}, {"trackIndex": True}, {"trackIndex": 0},
                {**target, "extra": 1}, {**target, "groupIndex": 65537}, {**target, "groupIndex": None}):
        cases.append(({"groups": [target, bad]}, "Invalid arguments: groups entry 2:"))
    cases.extend([
        ({"groups": [target], "trackIndex": 1}, bad_groups),
        ({"groups": [target], "groupIndex": 3}, bad_groups),
        ({"groups": [target], "extra": 0}, bad_groups),
        ({"groups": [target]}, wrong_host),
        ({"groups": [{"trackIndex": i} for i in range(1, 257)]}, wrong_host),
    ])
    for arguments, reason in cases:
        result = call("sv_phoneme_timing", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)


def check_save_project():
    bad_path = '"path" must be a non-empty string without NUL characters'
    cases = [
        ([], "expected an object"),
        ({"extra": 1}, 'accepts only "path" and "overwrite"'),
        ({"path": 7}, bad_path),
        ({"path": ""}, bad_path),
        ({"path": "C:/test\0.svp"}, bad_path),
        ({"path": "C:/子目录/copy.svp"}, "This host build is not the verified"),
        ({"path": "C:/test.svp", "overwrite": 1}, '"overwrite" must be a boolean'),
        ({"overwrite": False}, '"overwrite" requires "path"'),
        ({}, "This host build is not the verified"),
    ]
    for arguments, reason in cases:
        result = call("sv_save_project", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert reason in result["content"][0]["text"], (arguments, result)


def check_add_audio_track():
    bad_object = 'expected an object with only "path"'
    bad_path = '"path" must be a non-empty string without NUL characters'
    cases = [
        ([], bad_object),
        ({}, bad_object),
        ({"path": "C:/test.wav", "extra": 1}, bad_object),
        ({"path": 7}, bad_path),
        ({"path": ""}, bad_path),
        ({"path": "C:/test\0.wav"}, bad_path),
        ({"path": "C:/test.wav"}, "This host build is not the verified"),
    ]
    for arguments, reason in cases:
        result = call("sv_add_audio_track", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert reason in result["content"][0]["text"], (arguments, result)


def check_open_project():
    path = "C:/test.svp"
    bad_object = ('Invalid arguments: expected an object with "path" and optional "discardChanges" '
                  'and "noteCleanup".')
    bad_path = 'Invalid arguments: "path" must be a non-empty string without NUL characters.'
    bad_cleanup = 'Invalid arguments: "noteCleanup" must be "keep", "clean" or "ask".'
    cases = [
        ([], bad_object),
        ({}, bad_object),
        ({"discardChanges": False}, bad_object),
        ({"path": path, "noteCleanup": "keep", "extra": 1}, bad_object),
        ({"path": 7}, bad_path),
        ({"path": ""}, bad_path),
        ({"path": "C:/test\0.svp"}, bad_path),
        ({"path": path, "discardChanges": 1}, 'Invalid arguments: "discardChanges" must be a boolean.'),
        ({"path": path, "noteCleanup": 1}, bad_cleanup),
        ({"path": path, "noteCleanup": "maybe"}, bad_cleanup),
    ]
    for arguments, reason in cases:
        result = call("sv_open_project", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"] == reason, (arguments, result)

    # 假宿主不是 1.11.0b1，合法请求应立刻拒绝，不能去等宿主。
    started = time.monotonic()
    without_cleanup = call("sv_open_project", {"path": path})["result"]
    assert without_cleanup["isError"] is True and without_cleanup["_meta"]["sv-mcp/luaExecuted"] is False
    assert "This host build is not the verified" in without_cleanup["content"][0]["text"], without_cleanup
    for value in ("keep", "clean", "ask"):
        result = call("sv_open_project", {"path": path, "noteCleanup": value})["result"]
        assert result == without_cleanup, (value, result)
    elapsed_seconds = time.monotonic() - started
    assert elapsed_seconds < 1.5, elapsed_seconds


def check_render():
    bad_object = ('Invalid arguments: expected an object with "action" and, for "start", optional '
                  '"overwrite", "destination", "filename", "mixdown", "tracks", "range", '
                  '"channels", "sampleRate" and "bitDepth".')
    bad_action = 'Invalid arguments: "action" must be "start", "status", "wait", "waitSynthesis" or "abort".'
    bad_overwrite = 'Invalid arguments: "overwrite" is a boolean and only goes with action "start".'
    bad_destination = 'Invalid arguments: "destination" is a folder path'
    bad_filename = 'Invalid arguments: "filename" is a file name without folder or extension'
    bad_mixdown = 'Invalid arguments: "mixdown" is a boolean and only goes with action "start".'
    bad_tracks = 'Invalid arguments: "tracks" is a list of at most 256 track names'
    bad_track = 'Invalid arguments: each entry of "tracks" must be a non-empty track name.'
    bad_range = ('Invalid arguments: "range" is [start, end] in seconds (0 <= start < end <= 86400) '
                 'and only goes with action "start".')
    max_tracks = [str(i) for i in range(256)]
    destination = "C:/test"
    filename = "live render 01"
    # 用多字节字符卡住字节上限。
    max_destination = "C:/" + "é" * 510 + "x"
    max_filename = "é" * 100
    cases = [
        ([], bad_object),
        ({}, bad_object),
        ({"overwrite": False}, bad_object),
        ({"action": "start", "extra": 1}, bad_object),
        ({"action": 7}, bad_action),
        ({"action": "stop"}, bad_action),
        ({"action": "start", "overwrite": 1}, bad_overwrite),
        ({"action": "status", "overwrite": False}, bad_overwrite),
        ({"action": "wait", "overwrite": False}, bad_overwrite),
        ({"action": "abort", "overwrite": False}, bad_overwrite),
        ({"action": "start", "destination": 7}, bad_destination),
        ({"action": "start", "destination": ""}, bad_destination),
        ({"action": "start", "destination": "C:/test\0"}, bad_destination),
        ({"action": "start", "destination": max_destination + "x"}, bad_destination),
        ({"action": "start", "filename": 7}, bad_filename),
        ({"action": "start", "filename": ""}, bad_filename),
        ({"action": "start", "filename": "a."}, bad_filename),
        ({"action": "start", "filename": "a "}, bad_filename),
        ({"action": "start", "filename": "a\tb"}, bad_filename),
        ({"action": "start", "filename": "a\0b"}, bad_filename),
        ({"action": "start", "filename": max_filename + "x"}, bad_filename),
        ({"action": "start", "mixdown": 1}, bad_mixdown),
        ({"action": "start", "tracks": "A"}, bad_tracks),
        ({"action": "start", "tracks": ["A", 1]}, bad_track),
        ({"action": "start", "tracks": [""]}, bad_track),
        ({"action": "start", "tracks": ["A\0B"]}, bad_track),
        ({"action": "start", "tracks": ["A", "B", "A"]}, 'Invalid arguments: "tracks" names the same track twice.'),
        ({"action": "start", "tracks": max_tracks + ["extra"]}, bad_tracks),
    ]
    for value in ("1,2", [1], [0, 1, 2], ["1", 2], [1, "2"], [False, 1], [-1, 1], [1, 1], [2, 1], [0, 86401]):
        cases.append(({"action": "start", "range": value}, bad_range))
    for action in ("status", "wait", "abort"):
        cases.extend([
            ({"action": action, "destination": destination}, bad_destination),
            ({"action": action, "filename": filename}, bad_filename),
            ({"action": action, "mixdown": False}, bad_mixdown),
            ({"action": action, "tracks": ["A"]}, bad_tracks),
            ({"action": action, "range": [1, 2]}, bad_range),
        ])
    cases.extend(({"action": "start", "filename": f"a{char}b"}, bad_filename)
                 for char in '<>:"/\\|?*')
    # 共用的 HTTP 超时也验证假宿主上的 wait 会及时返回。
    wrong_host = "This host build is not the verified"
    cases.extend(({"action": action}, wrong_host) for action in ("start", "status", "abort", "wait", "waitSynthesis"))
    for field, valid, invalid in (("channels", (1, 2), 3), ("sampleRate", (44100, 48000, 96000), 88200),
                                   ("bitDepth", (16, 24, 32), 8)):
        reason = f'Invalid arguments: "{field}" must be'
        for value in (None, 0, -1, invalid, True, str(valid[0]), float(valid[0]), 2 ** 32 + valid[0]):
            cases.append(({"action": "start", field: value}, reason))
        for action in ("status", "wait", "abort"):
            cases.append(({"action": action, field: valid[0]}, reason))
        cases.append(({"action": "waitSynthesis", field: valid[0]}, "Invalid arguments: waitSynthesis accepts only"))
        cases.extend(({"action": "start", field: value}, wrong_host) for value in valid)
    for value in (None, 0, -1, 301, True, "3", 1.5):
        cases.append(({"action": "waitSynthesis", "timeoutSeconds": value}, "Invalid arguments: timeoutSeconds must be an integer"))
    for option in ("overwrite", "range", "filename", "extra"):
        cases.append(({"action": "waitSynthesis", option: False}, "Invalid arguments: waitSynthesis accepts only"))
    for action in ("start", "status", "abort", "wait"):
        cases.append(({"action": action, "timeoutSeconds": 15}, bad_object))
    cases.extend(({"action": "waitSynthesis", "timeoutSeconds": n}, wrong_host) for n in (1, 300))
    cases.append(({"action": "start", "overwrite": True}, wrong_host))
    cases.extend([
        ({"action": "start", "destination": destination, "filename": filename}, wrong_host),
        ({"action": "start", "destination": max_destination}, wrong_host),
        ({"action": "start", "filename": max_filename}, wrong_host),
        ({"action": "start", "mixdown": True, "tracks": max_tracks}, wrong_host),
        ({"action": "start", "range": [0, 86400]}, wrong_host),
        ({"action": "start", "range": [0.5, 1.5], "tracks": ["A"]}, wrong_host),
    ])
    for arguments, reason in cases:
        result = call("sv_render", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)


def main():
    subprocess.run([str(ROOT / "build" / "test_synth_wait.exe")], check=True)
    with FakeHost() as host:
        check_protocol(host)
        tools = list_tools()
        assert [tool["name"] for tool in tools] == [
            "sv_host_info", "sv_project_overview", "sv_check_project", "sv_eval",
            "sv_list_singers", "sv_set_singer", "sv_vocal_mode_inheritance",
            "sv_extract_notes", "sv_extract_pitch", "sv_reset_pitch", "sv_phoneme_timing",
            "sv_save_project", "sv_add_audio_track", "sv_open_project", "sv_render",
        ]
        schemas = {tool["name"]: tool["inputSchema"] for tool in tools}
        assert schemas["sv_check_project"] == {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        }
        assert schemas["sv_eval"] == {
            "type": "object",
            "properties": {"source": {"type": "string"}, "args": {"type": "object"}},
            "required": ["source"],
            "additionalProperties": False,
        }
        assert schemas["sv_vocal_mode_inheritance"] == {
            "type": "object",
            "properties": {
                "trackIndex": {"type": "integer", "minimum": 1},
                "groupIndex": {"type": "integer", "minimum": 1},
                "inherited": {"type": "boolean"},
            },
            "required": ["trackIndex"],
            "additionalProperties": False,
        }
        assert schemas["sv_extract_notes"] == {
            "type": "object",
            "properties": {
                "trackIndex": {"type": "integer", "minimum": 1},
                "language": {"type": "string", "enum": ["auto", "japanese", "english", "mandarin"]},
                "sensitivity": {"type": "number", "minimum": 0, "maximum": 100},
                "roundPitch": {"type": "boolean"},
                "lyrics": {"type": "boolean"},
                "timeoutSeconds": {"type": "integer", "minimum": 1, "maximum": 3600},
            },
            "required": ["trackIndex"],
            "additionalProperties": False,
        }
        empty = {"type": "object", "properties": {}, "additionalProperties": False}
        assert schemas["sv_extract_pitch"] == empty
        assert schemas["sv_reset_pitch"] == empty
        timing_fields = {
            "trackIndex": {"type": "integer", "minimum": 1, "maximum": 4096},
            "groupIndex": {"type": "integer", "minimum": 1, "maximum": 65536},
        }
        assert schemas["sv_phoneme_timing"] == {
            "type": "object",
            "properties": {
                **timing_fields,
                "groups": {"type": "array", "minItems": 1, "maxItems": 256, "items": {
                    "type": "object", "properties": timing_fields, "required": ["trackIndex"],
                    "additionalProperties": False,
                }},
            },
            "if": {"required": ["groups"]},
            "then": {"maxProperties": 1},
            "else": {"required": ["trackIndex"]},
            "additionalProperties": False,
        }
        assert schemas["sv_save_project"] == {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1},
                "overwrite": {"type": "boolean"},
            },
            "additionalProperties": False,
        }
        assert schemas["sv_add_audio_track"] == {
            "type": "object",
            "properties": {"path": {"type": "string", "minLength": 1}},
            "required": ["path"],
            "additionalProperties": False,
        }
        assert schemas["sv_open_project"] == {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1},
                "discardChanges": {"type": "boolean"},
                "noteCleanup": {"type": "string", "enum": ["keep", "clean", "ask"]},
            },
            "required": ["path"],
            "additionalProperties": False,
        }
        assert schemas["sv_render"] == {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["start", "status", "wait", "waitSynthesis", "abort"]},
                "timeoutSeconds": {"type": "integer", "minimum": 1, "maximum": 300},
                "channels": {"type": "integer", "enum": [1, 2]},
                "sampleRate": {"type": "integer", "enum": [44100, 48000, 96000]},
                "bitDepth": {"type": "integer", "enum": [16, 24, 32]},
                "overwrite": {"type": "boolean"},
                "destination": {"type": "string"},
                "filename": {"type": "string"},
                "mixdown": {"type": "boolean"},
                "tracks": {"type": "array", "items": {"type": "string"}, "maxItems": 256},
                "range": {"type": "array", "items": {"type": "number", "minimum": 0}, "minItems": 2, "maxItems": 2},
            },
            "required": ["action"],
            "additionalProperties": False,
        }
        # 假宿主不是核对过的版本，宿主工具必须拒绝而不是去调用宿主地址
        refused = call("sv_project_overview")["result"]
        assert refused["isError"] is True and refused["_meta"]["sv-mcp/luaExecuted"] is False
        for arguments, reason in [
            ({"extra": 1}, "sv_check_project takes no parameters."),
            ({}, "This host build is not the verified"),
        ]:
            refused = call("sv_check_project", arguments)["result"]
            assert refused["isError"] is True and refused["_meta"]["sv-mcp/luaExecuted"] is False, refused
            assert reason in refused["content"][0]["text"], refused
        check_eval()
        assert call("sv_list_singers")["result"]["isError"] is True
        assert call("sv_list_singers", {"extra": 1})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 0, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1})["result"]["isError"] is True
        check_vocal_mode_inheritance()
        check_extract_notes()
        for name in ("sv_extract_pitch", "sv_reset_pitch"):
            refused = call(name)["result"]
            assert refused["isError"] is True and refused["_meta"]["sv-mcp/luaExecuted"] is False, refused
            assert "This host build is not the verified" in refused["content"][0]["text"], refused
            extra = call(name, {"extra": 1})["result"]
            assert extra["isError"] is True and f"{name} takes no parameters" in extra["content"][0]["text"], extra
        check_phoneme_timing()
        check_save_project()
        check_add_audio_track()
        check_open_project()
        check_render()
        assert host.poll() is None
    print("mcp offline check: passed")


if __name__ == "__main__":
    sys.exit(main())
