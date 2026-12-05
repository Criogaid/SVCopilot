"""实机检查：在本脚本启动的 Synthesizer V 宿主上，通过 MCP 端点核对固定工具和 sv_eval。

会安装 server/dwmapi.dll、启动并结束宿主一次。只操作自己启动的进程；写入只发生在该宿主的空白工程上。
运行前不能有其它宿主在运行。用法：python -X utf8 server/tests/live_check.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from host_session import ToolError, call_tool, install_dll, rpc, start_host, stop_host  # noqa: E402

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


def check(host):
    assert tool_names() == ["sv_host_info", "sv_project_overview", "sv_eval", "sv_list_singers", "sv_set_singer"], tool_names()
    overview = wait_for_project(host)
    print("  overview:", overview)
    assert isinstance(overview["fileName"], str)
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

    before = call_tool("sv_project_overview")
    assert eval_lua(ADD_NOTE) == 1
    after = call_tool("sv_project_overview")
    print("  before:", before["tracks"][0], "after:", after["tracks"][0])
    assert after["tracks"][0]["groups"] == before["tracks"][0]["groups"] + 1
    assert after["tracks"][0]["notes"] == before["tracks"][0]["notes"] + 1

    singers = call_tool("sv_list_singers")
    print("  installed singers:", [s["name"] for s in singers["installed"]])
    print("  track 1 db before:", singers["tracks"][0]["database"])
    assert len(singers["tracks"]) >= 1
    try:
        call_tool("sv_set_singer", {"trackIndex": 1, "singer": "__nonexistent_singer__"})
        raise AssertionError("expected ToolError for nonexistent singer")
    except ToolError as error:
        print("  unknown singer rejected:", error)
    if singers["installed"]:
        chosen = singers["installed"][0]["name"]
        bound = call_tool("sv_set_singer", {"trackIndex": 1, "singer": chosen})
        print("  track 1 db after:", bound["database"])
        assert bound["database"]["name"] == chosen
        listed_after = call_tool("sv_list_singers")
        assert listed_after["tracks"][0]["database"]["name"] == chosen


def main():
    print("installed dll sha256", install_dll(ROOT / "server" / "dwmapi.dll"))
    host, info = start_host()
    try:
        check(host)
        assert host.poll() is None, f"host exited with {host.returncode} during the check"
    finally:
        code = stop_host(host)
    print(f"  host pid {info['pid']} terminated, exit code {code}")
    print("mcp live check: passed")


if __name__ == "__main__":
    main()
