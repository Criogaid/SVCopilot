"""离线检查：假宿主加载 server/dwmapi.dll 后，MCP 握手和工具调用可用，工具在界面线程执行；
经宿主 Lua 引擎实现的工具在未核对的宿主里拒绝执行。"""
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
_url = ""  # 假宿主在独立目录登记后才允许发送请求。
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(payload, headers=None):
    request = urllib.request.Request(
        _url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", **(headers or {})})
    with OPENER.open(request, timeout=5) as response:
        body = response.read()
        return response.status, json.loads(body) if body else None


def status_of(call):
    try:
        return call()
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


def request_fake_exit(pid):
    # 只结束本测试启动的消息循环，使 DLL 正常卸载时能删除登记。
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowExW.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    window = None
    while window := user32.FindWindowExW(None, window, "SvMcpFakeHost", "fake host"):
        owner = wintypes.DWORD()
        thread = user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            if not user32.PostThreadMessageW(thread, 0x0012, 0, 0):  # WM_QUIT
                raise ctypes.WinError(ctypes.get_last_error())
            return
    raise AssertionError(f"no fake host window for pid {pid}")


@contextmanager
def fake_host(*options, owner="user", session_id=None, port: int | None = 0, dll=ROOT / "dwmapi.dll"):
    global _url
    previous = _url
    with TemporaryDirectory() as local:
        env = {**os.environ, "LOCALAPPDATA": local}
        if port is None:
            env.pop("SVMCP_PORT", None)
        else:
            env["SVMCP_PORT"] = str(port)
        env.pop("SVMCP_OWNER", None)
        env.pop("SVMCP_SESSION_ID", None)
        if owner == "agent":
            env["SVMCP_OWNER"] = owner
        if session_id is not None:
            env["SVMCP_SESSION_ID"] = session_id
        process = subprocess.Popen([ROOT / "build" / "synthv-flat.exe", dll, *options], env=env)
        registration = Path(local) / "sv1-mcp" / "instances" / f"{process.pid}.json"
        try:
            for _ in range(50):
                if registration.exists():
                    break
                assert process.poll() is None, f"fake host exited with {process.returncode}"
                time.sleep(0.1)
            else:
                raise AssertionError(f"fake host did not register at {registration}")
            entry = json.loads(registration.read_text(encoding="utf-8"))
            assert entry["pid"] == process.pid and entry["owner"] == owner, entry
            assert type(entry["port"]) is int and 0 < entry["port"] <= 65535, entry
            assert not port or entry["port"] == port, entry
            assert type(entry["startedAt"]) is int and entry["startedAt"] > 0, entry
            assert entry.get("sessionId") == session_id, entry
            assert ("sessionId" in entry) == (session_id is not None), entry
            _url = f"http://127.0.0.1:{entry['port']}/mcp"
            yield process
            request_fake_exit(process.pid)
            code = process.wait(timeout=5)
            assert code == 0, f"fake host exited with {code}"
            assert not registration.exists(), registration
        finally:
            _url = previous
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


def check_protocol(host, owner):
    status, reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-03-26"}})
    assert status == 200 and reply is not None and reply["id"] == 1
    initialized = reply["result"]
    assert initialized["protocolVersion"] == "2025-03-26"
    assert "tools" in initialized["capabilities"]
    instructions = initialized["instructions"]
    assert isinstance(instructions, str) and instructions.strip() and len(instructions) < 4096, instructions
    for topic in ("1.11.0b1", "sv_eval", "sv_render", "waitSynthesis"):
        assert topic in instructions, instructions

    assert post({"jsonrpc": "2.0", "method": "notifications/initialized"}) == (202, None)
    assert post({"jsonrpc": "2.0", "id": "p", "method": "ping"})[1] == {"jsonrpc": "2.0", "id": "p", "result": {}}
    ping = {"jsonrpc": "2.0", "id": 7, "method": "ping"}
    assert post(ping, {"X-SV1-Pid": str(host.pid)})[0] == 200
    assert status_of(lambda: post(ping, {"X-SV1-Pid": str(host.pid + 1)})[0]) == 409
    assert status_of(lambda: post(ping, {"X-SV1-Pid": f"{host.pid}0"})[0]) == 409

    result = call("sv_host_info")["result"]
    assert result["isError"] is False
    info = json.loads(result["content"][0]["text"])
    assert info["pid"] == host.pid
    assert info["port"] == urlsplit(_url).port and info["owner"] == owner, info
    assert isinstance(info["plugins"], list), info
    assert info["uiThreadId"] > 0
    assert info["project"] is None, info
    assert "window" in info
    for name in ("sv_host_info", "sv_project_overview"):
        rejected = call(name, {"extra": 1})["result"]
        assert rejected["isError"] and not rejected["_meta"]["sv-mcp/luaExecuted"], rejected
        assert f"{name} takes no parameters" in rejected["content"][0]["text"], rejected
    assert Path(info["executable"]).name == "synthv-flat.exe"

    assert "error" in call("nope")
    _, reply = post({"jsonrpc": "2.0", "id": 5, "method": "nope"})
    assert reply is not None and reply["error"]["code"] == -32601
    assert status_of(lambda: post({"jsonrpc": "2.0", "id": 6, "method": "ping"},
                                  {"Origin": "http://evil.example"})[0]) == 403
    assert status_of(lambda: OPENER.open(_url, timeout=5).status) == 405
    return initialized


def check_snapshot(initialized, tools):
    path = ROOT.parent / "tools" / "sv_mcp_snapshot.json"
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    assert snapshot == {
        "serverInfo": initialized["serverInfo"],
        "instructions": initialized["instructions"],
        "tools": tools,
    }, path


def check_annotations(tools):
    read_only = (True, False, True)
    edit = (False, True, False)
    assign = (False, True, True)
    expected = {
        "sv_host_info": read_only,
        "sv_project_overview": read_only,
        "sv_check_project": read_only,
        "sv_eval": edit,
        "sv_list_singers": read_only,
        "sv_set_singer": assign,
        "sv_vocal_mode_inheritance": assign,
        "sv_extract_pitch": edit,
        "sv_reset_pitch": edit,
        "sv_phoneme_timing": read_only,
        "sv_save_project": edit,
        "sv_add_audio_track": (False, False, False),
        "sv_open_project": edit,
        "sv_render": edit,
    }
    assert [tool["name"] for tool in tools] == list(expected)
    hints = ("readOnlyHint", "destructiveHint", "idempotentHint")
    for tool in tools:
        annotations = tool["annotations"]
        assert set(annotations) == {"title", "openWorldHint", *hints}, tool
        title = annotations["title"]
        assert isinstance(title, str) and any(char.isalpha() for char in title) and title != tool["name"], tool
        assert annotations["openWorldHint"] is False, tool
        for hint, value in zip(hints, expected[tool["name"]]):
            assert annotations[hint] is value, (tool, hint)


def expect_eval_error(invoke, arguments, reason):
    result = invoke(arguments)
    assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
    assert result["content"][0]["text"].startswith(reason), (arguments, result)


EVAL_FILE_LIMIT = 16 * 1024 * 1024


def check_eval_validation(invoke, folder):
    bad_input = 'Invalid arguments: expected either "source" (Lua text) or "file"'
    bad_source = 'Invalid arguments: "source" must be a string without NUL characters.'
    bad_file = 'Invalid arguments: "file" must be a non-empty path without NUL characters.'
    relative = 'Invalid arguments: "file" must be an absolute path'
    bad_args = 'Invalid arguments: "args" must be an object'
    path = folder / "调声.lua"
    script = {"file": str(path)}
    cases = [
        ([], bad_input),
        ({}, bad_input),
        ({"source": "return 7", **script}, bad_input),
        ({"source": "return 7", "extra": 1}, bad_input),
        ({"source": "return 7", "args": {}, "extra": 1}, bad_input),
        ({**script, "args": {}, "extra": 1}, bad_input),
        ({"source": 7}, bad_source),
        ({"source": "return 7\0"}, bad_source),
        ({"file": 7}, bad_file),
        ({"file": ""}, bad_file),
        ({"file": "C:/test\0.lua"}, bad_file),
        ({"file": "test.lua"}, relative),
        ({"file": "C:test.lua"}, relative),
        ({**script, "args": []}, bad_args),
        ({"source": "return 7", "args": []}, bad_args),
        ({"source": "return 7", "args": "text"}, bad_args),
        ({"source": "return 7", "args": 1}, bad_args),
        ({"source": "return 7", "args": None}, bad_args),
        (script, '"file" could not be opened;'),
    ]
    for arguments, reason in cases:
        expect_eval_error(invoke, arguments, reason)
    for data, reason in (
        (b"return 7\0", '"file" contains NUL bytes;'),
        (b'\xef\xbb\xbfreturn "\xff"', '"file" is not valid UTF-8;'),
    ):
        path.write_bytes(data)
        expect_eval_error(invoke, script, reason)
    with path.open("wb") as stream:
        stream.truncate(EVAL_FILE_LIMIT + 1)
    expect_eval_error(invoke, script, '"file" is larger than 16 MiB.')


def check_eval():
    wrong_host = "This host build is not the verified"

    def invoke(arguments):
        return call("sv_eval", arguments)["result"]

    for arguments in (
        {"source": "return 7"},
        {"source": "return type(SVMCP.setVocalModeInherited)"},
        {"source": "return SVMCP.args", "args": {"list": [1, None, True]}},
    ):
        expect_eval_error(invoke, arguments, wrong_host)

    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        check_eval_validation(invoke, folder)
        path = folder / "参数.lua"
        path.write_text("return SVMCP.args", encoding="utf-8-sig")
        expect_eval_error(invoke, {"file": str(path), "args": {"n": 7}}, wrong_host)
        expect_eval_error(invoke, {"file": path.as_posix()}, wrong_host)
        expect_eval_error(invoke, {"file": rf"\\?\{path}"}, wrong_host)
        extended = Path(rf"\\?\{folder}").joinpath(*(["long" * 30] * 5), "参数.lua")
        extended.parent.mkdir(parents=True)
        extended.write_text("return 7", encoding="utf-8")
        expect_eval_error(invoke, {"file": str(extended)}, wrong_host)
        path.write_bytes(b" " * EVAL_FILE_LIMIT)
        expect_eval_error(invoke, {"file": str(path)}, wrong_host)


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
    bad_object = 'Invalid arguments: expected an object with "path" and optional "discardChanges".'
    bad_path = 'Invalid arguments: "path" must be a non-empty string without NUL characters.'
    cases = [
        ([], bad_object),
        ({}, bad_object),
        ({"discardChanges": False}, bad_object),
        ({"path": path, "noteCleanup": "keep"}, bad_object),
        ({"path": path, "extra": 1}, bad_object),
        ({"path": 7}, bad_path),
        ({"path": ""}, bad_path),
        ({"path": "C:/test\0.svp"}, bad_path),
        ({"path": path, "discardChanges": 1}, 'Invalid arguments: "discardChanges" must be a boolean.'),
    ]
    for arguments, reason in cases:
        result = call("sv_open_project", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"] == reason, (arguments, result)

    # 假宿主不是 1.11.0b1，合法请求应立刻拒绝，不能去等宿主。
    started = time.monotonic()
    refused = call("sv_open_project", {"path": path})["result"]
    assert refused["isError"] is True and refused["_meta"]["sv-mcp/luaExecuted"] is False
    assert "This host build is not the verified" in refused["content"][0]["text"], refused
    elapsed_seconds = time.monotonic() - started
    assert elapsed_seconds < 1.5, elapsed_seconds


def check_render():
    bad_object = 'Invalid arguments: expected an object with "action" and, for "start", optional '
    bad_action = 'Invalid arguments: "action" must be "start", "status", "wait", "waitSynthesis" or "abort".'
    bad_wait = 'Invalid arguments: "wait" is a boolean and only goes with action "start".'
    bad_overwrite = 'Invalid arguments: "overwrite" is a boolean and only goes with action "start".'
    bad_destination = 'Invalid arguments: "destination" is a folder path'
    bad_filename = 'Invalid arguments: "filename" is a file name without folder or extension'
    bad_mixdown = 'Invalid arguments: "mixdown" is a boolean and only goes with action "start".'
    bad_tracks = 'Invalid arguments: "tracks" is a list of at most 256 track names'
    bad_track = 'Invalid arguments: each entry of "tracks" must be a non-empty track name.'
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
        ({"action": "start", "range": [0, 1]}, bad_object),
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
    for value in (None, 1, "true"):
        cases.append(({"action": "start", "wait": value}, bad_wait))
    for action in ("status", "wait", "abort"):
        cases.extend([
            ({"action": action, "wait": True}, bad_wait),
            ({"action": action, "wait": False}, bad_wait),
            ({"action": action, "destination": destination}, bad_destination),
            ({"action": action, "filename": filename}, bad_filename),
            ({"action": action, "mixdown": False}, bad_mixdown),
            ({"action": action, "tracks": ["A"]}, bad_tracks),
            ({"action": action, "range": [1, 2]}, bad_object),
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
    for option in ("wait", "overwrite", "range", "filename", "extra"):
        cases.append(({"action": "waitSynthesis", option: False}, "Invalid arguments: waitSynthesis accepts only"))
    for action in ("start", "status", "abort", "wait"):
        cases.append(({"action": action, "timeoutSeconds": 15}, bad_object))
    cases.extend(({"action": "waitSynthesis", "timeoutSeconds": n}, wrong_host) for n in (1, 300))
    cases.append(({"action": "start", "overwrite": True}, wrong_host))
    cases.extend(({"action": "start", "wait": value}, wrong_host) for value in (True, False))
    cases.extend([
        ({"action": "start", "destination": destination, "filename": filename}, wrong_host),
        ({"action": "start", "destination": max_destination}, wrong_host),
        ({"action": "start", "filename": max_filename}, wrong_host),
        ({"action": "start", "mixdown": True, "tracks": max_tracks}, wrong_host),
    ])
    for arguments, reason in cases:
        result = call("sv_render", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)


def check_shared_default_port():
    # Both instances try the same default port. Only contact the URLs registered by our fixtures.
    with fake_host(port=None) as first:
        first_url = _url
        with fake_host(port=None) as second:
            assert _url != first_url
            target = {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "sv_host_info"}}
            assert status_of(lambda: post(target, {"X-SV1-Pid": str(first.pid)})[0]) == 409
            assert json.loads(call("sv_host_info")["result"]["content"][0]["text"])["pid"] == second.pid
        assert _url == first_url
        assert json.loads(call("sv_host_info")["result"]["content"][0]["text"])["pid"] == first.pid


def main():
    subprocess.run([str(ROOT / "build" / "test_synth_wait.exe")], check=True)
    check_shared_default_port()
    with fake_host("--no-dwm") as host:
        # 等延迟显示的窗口和插件启动线程完成后，再调用 UI 工具。
        time.sleep(1)
        check_protocol(host, owner="user")
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
    with fake_host(owner="agent", session_id=uuid4().hex, port=port) as host:
        initialized = check_protocol(host, owner="agent")
        tools = list_tools()
        check_annotations(tools)
        check_snapshot(initialized, tools)
        schemas = {tool["name"]: tool["inputSchema"] for tool in tools}
        assert schemas["sv_check_project"] == {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        }
        assert schemas["sv_eval"] == {
            "type": "object",
            "properties": {"source": {"type": "string"}, "file": {"type": "string"}, "args": {"type": "object"}},
            "if": {"required": ["source"]},
            "then": {"not": {"required": ["file"]}},
            "else": {"required": ["file"]},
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
            },
            "required": ["path"],
            "additionalProperties": False,
        }
        assert schemas["sv_render"] == {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["start", "status", "wait", "waitSynthesis", "abort"]},
                "timeoutSeconds": {"type": "integer", "minimum": 1, "maximum": 300},
                "wait": {"type": "boolean"},
                "channels": {"type": "integer", "enum": [1, 2]},
                "sampleRate": {"type": "integer", "enum": [44100, 48000, 96000]},
                "bitDepth": {"type": "integer", "enum": [16, 24, 32]},
                "overwrite": {"type": "boolean"},
                "destination": {"type": "string"},
                "filename": {"type": "string"},
                "mixdown": {"type": "boolean"},
                "tracks": {"type": "array", "items": {"type": "string"}, "maxItems": 256},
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
