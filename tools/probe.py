"""在本次启动的专用空白宿主里试运行一个 Lua 文件。"""

import argparse
import json
import time
from pathlib import Path

from tools import host_session as host

# 校验和试验共用一次 UI 线程派发。确认当前仍是空白工程后才运行脚本。
PROBE = """
local job = SVMCP.args
local p = SV:getProject()
assert(p:getFileName() == "" and p:getNumTracks() == 1 and p:getNumNoteGroupsInLibrary() == 0
       and p:getTrack(1):getNumGroups() == 1
       and p:getTrack(1):getGroupReference(1):getTarget():getNumNotes() == 0,
       "The experiment needs a blank project")
SVMCP.args = nil
return assert(load(job.source, "@probe.lua", "t"))()
"""
READY_SECONDS = 60


def run_probe(script: Path):
    source = script.read_text(encoding="utf-8-sig")
    process, _ = host.start_host()
    try:
        # MCP 端点可能比工程窗口更早可用。这里只重试只读检查，绝不重放试验。
        deadline = time.monotonic() + READY_SECONDS
        while True:
            if not host.owns_mcp(process):
                raise RuntimeError("MCP 端点已变更，停止试验")
            try:
                host.call_tool("sv_project_overview")
                break
            except host.ToolError as exc:
                if "No project window" not in str(exc) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.5)

        result = host.call_tool("sv_eval", {
            "source": PROBE,
            "args": {"source": source},
        })
    finally:
        code = host.stop_host(process)
    if code is None:
        raise RuntimeError(f"试验已执行，专用宿主 {process.mcp_pid} 仍在运行，请先核对工程")
    if code != 0:
        raise RuntimeError(f"试验已执行，专用宿主退出码为 {code}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="在隔离实例中执行一次的本地 Lua 文件")
    try:
        result = run_probe(parser.parse_args().script)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
