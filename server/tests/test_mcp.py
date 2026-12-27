"""离线检查：假宿主加载 server/dwmapi.dll 后，MCP 握手和工具调用可用，工具在界面线程执行；
经宿主 Lua 引擎实现的工具在未核对的宿主里拒绝执行。"""
import ctypes
import json
import os
import select
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from mp3_fixture import SAMPLES_PER_FRAME, SILENT_FRAME, wav_header

ROOT = Path(__file__).resolve().parents[1]
host_url = ""  # 假宿主在独立目录登记后才允许发送请求。


def post(payload, headers=None):
    request = urllib.request.Request(
        host_url, data=json.dumps(payload).encode(), method="POST",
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


def request_fake_exit(pid):
    # 只让这个子进程的 SvMcpFakeHost 消息循环正常返回，DLL 才能在卸载时删除登记。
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
def fake_host(owner: str = "user", *, hook_dir: str | None = None):
    global host_url
    with TemporaryDirectory() as local:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = {**os.environ, "LOCALAPPDATA": local, "SVMCP_PORT": str(port)}
        env.pop("SVMCP_OWNER", None)  # 默认值也要测，不继承调用者的设置。
        if owner == "agent":
            env["SVMCP_OWNER"] = owner
        command = [str(ROOT / "build" / "synthv-studio.exe"), str(ROOT / "dwmapi.dll")]
        if hook_dir is not None:
            command.append("--hook")
        process = subprocess.Popen(command, env=env, cwd=hook_dir,
                                   stdin=subprocess.PIPE if hook_dir is not None else None)
        registration = Path(local) / "sv2-mcp" / "instances" / f"{process.pid}.json"
        try:
            for _ in range(50):
                if registration.exists():
                    break
                assert process.poll() is None, f"fake host exited with {process.returncode}"
                time.sleep(0.1)
            else:
                raise AssertionError(f"fake host did not register at {registration}")
            entry = json.loads(registration.read_text(encoding="utf-8"))
            assert entry["pid"] == process.pid and entry["port"] == port and entry["owner"] == owner, entry
            assert isinstance(entry["startedAt"], int) and entry["startedAt"] > 0, entry
            host_url = f"http://127.0.0.1:{port}/mcp"
            yield process
        finally:
            host_url = ""
            if process.stdin is not None:
                process.stdin.close()
            if process.poll() is None:
                request_fake_exit(process.pid)
            code = process.wait(timeout=5)
            assert code == 0, f"fake host exited with {code}"
            assert not registration.exists(), registration


def check_concurrent_tools(host: subprocess.Popen[bytes], folder: Path):
    # 假宿主还没开始泵消息。每次 sv_eval 派发后才会出现下一个文件，不能靠回包顺序判断执行顺序。
    (folder / "first.lua").write_text("return 7", encoding="utf-8")
    url = urlsplit(host_url)
    with ExitStack() as stack:
        pending: dict[str, HTTPConnection] = {}
        for name in ("first", "second", "third"):
            connection = HTTPConnection(url.netloc, timeout=5)
            stack.callback(connection.close)
            arguments = {"file": str(folder / f"{name}.lua")}
            payload = {"jsonrpc": "2.0", "id": name, "method": "tools/call",
                       "params": {"name": "sv_eval", "arguments": arguments}}
            connection.request("POST", url.path, json.dumps(payload), {"Content-Type": "application/json"})
            pending[name] = connection
            # 错开发送，给前一个请求进入工具队列的时间。放行前不应有任何工具返回。
            assert connection.sock is not None
            ready, _, _ = select.select([connection.sock], [], [], 0.1)
            assert not ready, f"tool returned before UI dispatch after sending {name}"
        assert host.stdin is not None
        host.stdin.close()
        for name, connection in pending.items():
            with connection.getresponse() as response:
                reply = json.load(response)
                assert response.status == 200 and reply["id"] == name, reply
                result = reply["result"]
                assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (name, result)
                assert result["content"][0]["text"].startswith("This host build is not the verified"), (name, result)


def check_connections(host: subprocess.Popen[bytes]):
    # 连上后不发数据，保持空连接直到三个独立的 HTTP 请求都完成。
    url = urlsplit(host_url)
    assert url.hostname and url.port
    with socket.create_connection((url.hostname, url.port), timeout=5):
        threads: set[int] = set()
        for _ in range(3):
            result = call("sv_host_info")["result"]
            assert result["isError"] is False, result
            info = json.loads(result["content"][0]["text"])
            assert info["pid"] == host.pid and info["uiThreadId"] > 0, info
            threads.add(info["uiThreadId"])
        assert len(threads) == 1, threads


def check_protocol(host, owner="user"):
    status, reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-03-26"}})
    assert status == 200 and reply is not None and reply["id"] == 1
    initialized = reply["result"]
    assert initialized["protocolVersion"] == "2025-03-26"
    assert "tools" in initialized["capabilities"]
    instructions = initialized["instructions"]
    assert isinstance(instructions, str) and instructions.strip() and len(instructions) < 4096, instructions
    assert "sv_synth_changes" in instructions, instructions
    for term in ("gain, pan, mute and solo", "vocal and audio tracks", "Spatial effects, EQ and compression"):
        assert term in instructions, instructions
    assert "only imported audio" not in instructions, instructions

    assert post({"jsonrpc": "2.0", "method": "notifications/initialized"}) == (202, None)
    assert post({"jsonrpc": "2.0", "id": "p", "method": "ping"})[1] == {"jsonrpc": "2.0", "id": "p", "result": {}}

    result = call("sv_host_info")["result"]
    assert result["isError"] is False
    info = json.loads(result["content"][0]["text"])
    assert info["pid"] == host.pid
    assert info["port"] == urlsplit(host_url).port, info
    assert info["owner"] == owner, info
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
    assert status_of(lambda: urllib.request.urlopen(host_url, timeout=5).status) == 405
    return initialized


def check_snapshot(initialized, tools):
    path = ROOT.parent / "tools" / "sv_mcp_snapshot.json"
    regenerate = f"Regenerate the snapshot with python -X utf8 tools/sv_mcp_proxy.py --write-snapshot --url {host_url}"
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise AssertionError(regenerate) from error
    assert snapshot == {
        "serverInfo": initialized["serverInfo"],
        "instructions": initialized["instructions"],
        "tools": tools,
    }, regenerate


def check_annotations(tools):
    read_only = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True}
    edit = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False}
    assign = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True}
    add_track = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False}
    expected = {
        "sv_host_info": ("Host info", read_only),
        "sv_project_overview": ("Project overview", read_only),
        "sv_eval": ("Run Lua", edit),
        "sv_list_singers": ("List singers", read_only),
        "sv_set_singer": ("Set singer", assign),
        "sv_vocal_mode_inheritance": ("Vocal mode inheritance", assign),
        "sv_extract_notes": ("Extract notes from audio", add_track),
        "sv_phoneme_timing": ("Phoneme timing", read_only),
        "sv_synth_changes": ("Synthesized audio changes", read_only),
        "sv_save_project": ("Save project", edit),
        "sv_add_audio_track": ("Add audio track", add_track),
        "sv_open_project": ("Open project", edit),
        "sv_render": ("Render audio", edit),
    }
    assert [tool["name"] for tool in tools] == list(expected)
    for tool in tools:
        title, hints = expected[tool["name"]]
        annotations = tool["annotations"]
        assert set(annotations) == {"title", "openWorldHint", *hints}, tool
        assert annotations["title"] == title and annotations["openWorldHint"] is False, tool
        for key, value in hints.items():
            assert annotations[key] is value, (tool, key)


def check_eval():
    wrong_host = "This host build is not the verified"
    bad_input = 'Invalid arguments: expected either "source" (Lua text) or "file"'
    bad_source = 'Invalid arguments: "source" must be a string without NUL characters.'
    bad_file = 'Invalid arguments: "file" must be a non-empty path without NUL characters.'
    relative = 'Invalid arguments: "file" must be an absolute path'
    bad_args = 'Invalid arguments: "args" must be an object'
    cases = [
        ({}, bad_input),
        ({"source": "return 7", "file": "C:/test.lua"}, bad_input),
        ({"source": "return 7", "extra": 1}, bad_input),
        ({"source": "return 7", "args": {}, "extra": 1}, bad_input),
        ({"source": 7}, bad_source),
        ({"source": "return 7\0"}, bad_source),
        ({"file": 7}, bad_file),
        ({"file": ""}, bad_file),
        ({"file": "C:/test\0.lua"}, bad_file),
        ({"file": "test.lua"}, relative),
        ({"file": "C:test.lua"}, relative),
        ({"file": "C:/test.lua", "args": []}, bad_args),
        ({"source": "return 7", "args": []}, bad_args),
        ({"source": "return 7", "args": "text"}, bad_args),
        ({"source": "return 7", "args": 1}, bad_args),
        ({"source": "return 7", "args": None}, bad_args),
        ({"source": "return 7"}, wrong_host),
        ({"source": "return type(SVMCP.setVocalModeInherited)"}, wrong_host),
        ({"source": "return SVMCP.undoState"}, wrong_host),
        ({"source": "return SVMCP.args", "args": {"list": [1, None, True]}}, wrong_host),
    ]

    def expect_error(arguments, reason):
        result = call("sv_eval", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)

    for arguments, reason in cases:
        expect_error(arguments, reason)

    with TemporaryDirectory() as folder:
        path = Path(folder) / "调声.lua"
        script = {"file": str(path)}
        expect_error(script, '"file" could not be opened;')
        path.write_bytes(b"return 7\0")
        expect_error(script, '"file" contains NUL bytes;')
        path.write_text("return SVMCP.args", encoding="utf-8-sig")
        expect_error({**script, "args": {"n": 7}}, wrong_host)
        expect_error({"file": path.as_posix()}, wrong_host)
        # 用本地扩展路径覆盖双反斜杠前缀，不访问网络共享。
        expect_error({"file": rf"\\?\{path}"}, wrong_host)
        path.write_bytes(b" " * (16 * 1024 * 1024))
        expect_error(script, wrong_host)
        with path.open("ab") as stream:
            stream.write(b" ")
        expect_error(script, '"file" is larger than 16 MiB.')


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
    bad_groups = "Invalid arguments: pass groups alone (or with range) as an array of 1 to 256 targets."
    bad_range = ('Invalid arguments: "range" must be [startSeconds, endSeconds] on the project timeline '
                 "with start < end.")
    wrong_host = "This host build is not the verified"
    cases = [
        ([], 'Invalid arguments: expected an object with "trackIndex".'),
        ({}, bad_args),
        ({"range": [0, 1]}, bad_args),
        ({"groupIndex": 1}, bad_args),
        ({"trackIndex": 1.5}, bad_args),
        ({"trackIndex": 1, "groupIndex": "2"}, bad_args),
        ({"trackIndex": 1, "extra": 1}, bad_args),
        ({"trackIndex": 0}, bad_index),
        ({"trackIndex": 4097}, bad_index),
        ({"trackIndex": 1, "groupIndex": 0}, bad_index),
        ({"trackIndex": 1, "groupIndex": 65537}, bad_index),
        ({"trackIndex": 1}, wrong_host),
        ({"trackIndex": 1, "range": [-2.5, -1]}, wrong_host),
        ({"trackIndex": 4096, "groupIndex": 65536}, wrong_host),
    ]
    target = {"trackIndex": 2, "groupIndex": 3}
    for value in (None, "0,1", [], [0], [0, 1, 2], ["0", 1], [-1, "1"], [None, 1], [-1, None],
                  [False, 1], [-1, True], [1, 1], [2, 1]):
        cases.append(({**target, "range": value}, bad_range))
        cases.append(({"groups": [target], "range": value}, bad_range))
    for groups in (None, {}, "A", [], [{"trackIndex": 1}] * 257):
        cases.append(({"groups": groups}, bad_groups))
    for bad in ([], {}, {"trackIndex": 1.1}, {"trackIndex": True}, {"trackIndex": 0},
                {**target, "range": [0, 1]},
                {**target, "extra": 1}, {**target, "groupIndex": 65537}, {**target, "groupIndex": None}):
        cases.append(({"groups": [target, bad]}, "Invalid arguments: groups entry 2:"))
    cases.extend([
        ({"groups": [target], "trackIndex": 1}, bad_groups),
        ({"groups": [target], "range": [0, 1], "trackIndex": 1}, bad_groups),
        ({"groups": [target], "groupIndex": 3}, bad_groups),
        ({"groups": [target], "extra": 0}, bad_groups),
        ({"groups": [target]}, wrong_host),
        ({"groups": [target], "range": [-0.5, 1]}, wrong_host),
        ({"groups": [{"trackIndex": i} for i in range(1, 257)]}, wrong_host),
    ])
    for arguments, reason in cases:
        result = call("sv_phoneme_timing", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert result["content"][0]["text"].startswith(reason), (arguments, result)


def check_synth_changes():
    def rejected(arguments):
        result = call("sv_synth_changes", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        return result["content"][0]["text"]

    invalid = 'Invalid arguments: expected only "action", either "mark" or "compare".'
    for arguments in ([], {}, {"extra": "mark"}, {"action": "mark", "extra": 1},
                      {"action": "compare", "timeoutSeconds": 1}):
        assert rejected(arguments) == invalid, arguments
    for action in (None, True, 1, [], {}, "", "reset", "mark\0other"):
        assert rejected({"action": action}) == invalid, action

    no_mark = 'There is no mark to compare with. Call this with action "mark" before editing.'
    assert rejected({"action": "compare"}) == no_mark
    assert rejected({"action": "mark"}).startswith("This host build is not the verified")
    assert rejected({"action": "compare"}) == no_mark
    assert call("sv_host_info")["result"]["isError"] is False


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

    def expect_refusal(arguments, reason):
        result = call("sv_add_audio_track", arguments)["result"]
        assert result["isError"] is True and result["_meta"]["sv-mcp/luaExecuted"] is False, (arguments, result)
        assert reason in result["content"][0]["text"], (arguments, result)

    for arguments, reason in cases:
        expect_refusal(arguments, reason)

    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve()

        def reject_file(source, reason):
            before = {p: p.read_bytes() for p in folder.iterdir()}
            expect_refusal({"path": str(source)}, reason)
            assert set(folder.iterdir()) == before.keys(), (source, list(folder.iterdir()))
            for path, content in before.items():
                assert path.read_bytes() == content, path

        mp3 = folder / "伴奏.Mp3"
        wav = mp3.with_suffix(".wav")
        frames = 8
        mp3.write_bytes(SILENT_FRAME * frames)
        unverified = "This host build is not the verified"
        reject_file(mp3, unverified)
        wav.write_bytes(b"keep this file")
        reject_file(mp3, unverified)
        # 与解码结果逐字节相同，复用后导入失败也必须保留。
        samples = frames * SAMPLES_PER_FRAME
        wav.write_bytes(wav_header(samples) + bytes(samples * 4))
        reject_file(mp3, unverified)

        mp3.write_bytes(b"damaged MP3")
        reject_file(mp3, "The audio file could not be decoded;")
        ogg = folder / "voice.ogg"
        ogg.write_bytes(b"OggS" + bytes(24) + b"OpusHead")
        reject_file(ogg, "This Ogg file holds Opus audio, which the host imports as silence. "
                         "Convert it to WAV or FLAC first.")
        ogg.write_bytes(b"OggS" + bytes(24) + b"\x01vorbis\0")
        reject_file(ogg, unverified)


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

    # 假宿主读不到合成器。四次合法请求若都误等 0.5 秒，合计至少要 2 秒。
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
                  '"wait", "overwrite", "destination", "filename", "mixdown", "tracks", "range", '
                  '"channels", "sampleRate" and "bitDepth".')
    bad_timeout = ('Invalid arguments: timeoutSeconds must be an integer from 1 to 300 and only goes with '
                   '"waitSynthesis", "wait", or "start" with wait=true.')
    bad_action = 'Invalid arguments: "action" must be "start", "status", "wait", "waitSynthesis" or "abort".'
    bad_wait = 'Invalid arguments: "wait" is a boolean and only goes with action "start".'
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
        ({"action": "wait", "timeoutSeconds": 1, "extra": 1}, bad_object),
        ({"action": "start", "wait": True, "timeoutSeconds": 1, "extra": 1}, bad_object),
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
    for value in ("1,2", [1], [0, 1, 2], ["1", 2], [1, "2"], [False, 1], [-1, 1], [1, 1], [2, 1], [0, 86401]):
        cases.append(({"action": "start", "range": value}, bad_range))
    for action in ("status", "wait", "abort"):
        cases.extend([
            ({"action": action, "wait": True}, bad_wait),
            ({"action": action, "wait": False}, bad_wait),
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
    for options in ({"action": "waitSynthesis"}, {"action": "wait"}, {"action": "start", "wait": True}):
        for value in (None, 0, -1, 301, True, False, "3", 1.5, 1.0):
            cases.append(({**options, "timeoutSeconds": value}, bad_timeout))
        cases.extend(({**options, "timeoutSeconds": n}, wrong_host) for n in (1, 15, 300))
    for option in ("wait", "overwrite", "range", "filename", "extra"):
        cases.append(({"action": "waitSynthesis", option: False}, "Invalid arguments: waitSynthesis accepts only"))
    for action in ("start", "status", "abort"):
        cases.append(({"action": action, "timeoutSeconds": 15}, bad_timeout))
    cases.append(({"action": "start", "wait": False, "timeoutSeconds": 15}, bad_timeout))
    cases.append(({"action": "start", "overwrite": True}, wrong_host))
    cases.extend([
        ({"action": "start", "wait": False}, wrong_host),
        ({"action": "start", "wait": True, "range": [0.5, 1.5]}, wrong_host),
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
    with fake_host() as host:
        initialized = check_protocol(host)
        tools = list_tools()
        check_snapshot(initialized, tools)
        check_annotations(tools)
        eval_description = next(tool["description"] for tool in tools if tool["name"] == "sv_eval")
        assert "only imported audio" not in eval_description
        for term in ("getGainDecibel/setGainDecibel", "getPan/setPan", "isMuted/setMuted", "isSolo/setSolo",
                     "Spatial effects, EQ and compression are always unavailable"):
            assert term in eval_description, (term, eval_description)
        schemas = {tool["name"]: tool["inputSchema"] for tool in tools}
        assert schemas["sv_project_overview"] == {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        }
        assert schemas["sv_eval"] == {
            "type": "object",
            "properties": {"source": {"type": "string"}, "file": {"type": "string"}, "args": {"type": "object"}},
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
                "range": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
            },
            "if": {"required": ["groups"]},
            "then": {"propertyNames": {"enum": ["groups", "range"]}},
            "else": {"required": ["trackIndex"]},
            "additionalProperties": False,
        }
        assert schemas["sv_synth_changes"] == {
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["mark", "compare"]}},
            "required": ["action"],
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
                "wait": {"type": "boolean"},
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
        assert "This host build is not the verified" in refused["content"][0]["text"], refused
        check_eval()
        assert call("sv_list_singers")["result"]["isError"] is True
        assert call("sv_list_singers", {"extra": 1})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 0, "singer": "Mai 2"})["result"]["isError"] is True
        assert call("sv_set_singer", {"trackIndex": 1})["result"]["isError"] is True
        check_vocal_mode_inheritance()
        check_extract_notes()
        check_phoneme_timing()
        check_synth_changes()
        check_save_project()
        check_add_audio_track()
        check_open_project()
        check_render()
        assert host.poll() is None
    with TemporaryDirectory() as folder, fake_host(owner="agent", hook_dir=folder) as host:
        check_concurrent_tools(host, Path(folder))
        check_connections(host)
        check_protocol(host, owner="agent")
    print("mcp offline check: passed")


if __name__ == "__main__":
    sys.exit(main())
