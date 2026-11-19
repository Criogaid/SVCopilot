"""实机检查：在本脚本启动的 Synthesizer V 宿主上，通过 MCP 端点核对 Lua 执行、固定工具和 sv_eval 开关。

会安装 mcp/dwmapi.dll、启动并结束宿主两次。只操作自己启动的进程；写入只发生在该宿主的空白工程上，
样例工程文件不会被打开，结束时核对它的哈希没有变化。
运行前不能有其它宿主在运行。用法：python mcp/tests/live_check.py
"""
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mcp" / "tools"))
from host_session import ToolError, call_tool, install_dll, rpc, start_host, stop_host  # noqa: E402

FIXTURE = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
EVAL_SWITCH = "SV_MCP_ENABLE_EVAL"

ADD_NOTE = """
local project = SV:getProject()
project:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName("mcp live check")
local note = SV:create("Note")
note:setTimeRange(0, SV.QUARTER)
note:setPitch(60)
note:setLyrics("la")
group:addNote(note)
project:addNoteGroup(group)
local reference = SV:create("NoteGroupReference")
reference:setTarget(group)
project:getTrack(1):addGroupReference(reference)
return group:getNumNotes()
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tool_names():
    return [tool["name"] for tool in rpc("tools/list")["result"]["tools"]]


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
            assert host.poll() is None, f"host exited with {host.returncode} while loading"
            if time.time() > deadline:
                raise AssertionError(f"project never became available: {error}")
            time.sleep(1)


def run_host(env, arguments, body):
    host, info = start_host(env, arguments)
    try:
        assert info["productVersion"] == "2.3.0.0", info
        body(host)
        assert host.poll() is None, f"host exited with {host.returncode} during the check"
    finally:
        code = stop_host(host)
    print(f"  host pid {info['pid']} terminated, exit code {code}")


def without_eval(host):
    assert tool_names() == ["sv_host_info", "sv_project_overview"], tool_names()
    assert "error" in rpc("tools/call", {"name": "sv_eval", "arguments": {"source": "return 7"}})
    overview = wait_for_project(host)
    print("  overview:", overview)
    assert isinstance(overview["fileName"], str)
    assert len(overview["tracks"]) >= 1 and isinstance(overview["tracks"][0]["name"], str)


def with_eval(host):
    assert tool_names() == ["sv_host_info", "sv_project_overview", "sv_eval"], tool_names()
    wait_for_project(host)
    assert eval_lua("return 7") == 7
    print("  runtime error:", expect_tool_error("error('boom')"))
    assert eval_lua("return 7") == 7
    print("  compile error:", expect_tool_error("return ("))
    print("  host method error:", expect_tool_error("return SV:getProject():getTrack(99):getName()"))
    assert eval_lua("return 7") == 7
    assert eval_lua("return SV:getProject():getNumTracks()") >= 1

    before = call_tool("sv_project_overview")
    assert eval_lua(ADD_NOTE) == 1
    after = call_tool("sv_project_overview")
    print("  before:", before["tracks"][0], "after:", after["tracks"][0])
    assert after["tracks"][0]["groups"] == before["tracks"][0]["groups"] + 1
    assert after["tracks"][0]["notes"] == before["tracks"][0]["notes"] + 1


def main():
    fixture_hash = sha256(FIXTURE)
    print("installed dll sha256", install_dll(ROOT / "mcp" / "dwmapi.dll"))
    print("phase 1: default tools, blank project")
    run_host({EVAL_SWITCH: ""}, [], without_eval)
    print("phase 2: sv_eval enabled, blank project")
    run_host({EVAL_SWITCH: "1"}, [], with_eval)
    assert sha256(FIXTURE) == fixture_hash, "source fixture changed"
    print("fixture sha256 unchanged:", fixture_hash)
    print("mcp live check: passed")


if __name__ == "__main__":
    main()
