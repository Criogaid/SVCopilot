"""在本次启动的专用空白宿主里试运行一个 Lua 文件。"""

import argparse
import json
import secrets
import time
from pathlib import Path

from tools import host_session as host

# 校验和试验共用一次 UI 线程派发。即使端口在两次请求之间换了进程，也不能在新进程里运行脚本。
PROBE = """
local job = SVMCP.args
assert(os.getenv(job.key) == job.ticket, "Not the host started for this experiment")
local p = SV:getProject()
assert(p:getFileName() == "" and p:getNumTracks() == 1 and p:getNumNoteGroupsInLibrary() == 0
       and p:getTrack(1):getNumGroups() == 1
       and p:getTrack(1):getGroupReference(1):getTarget():getNumNotes() == 0,
       "The experiment needs a blank project")
SVMCP.args = nil
return assert(load(job.source, "@probe.lua", "t"))()
"""
TICKET_ENV = "SVMCP_PROBE_TICKET"
READY_SECONDS = 60


def run_probe(script: Path):
    source = script.read_text(encoding="utf-8-sig")
    ticket = secrets.token_hex(24)
    # 试验要核对未验证的接口与效果参数，所以这个专用宿主里 sv_eval 不过滤 SV 方法。
    process, _ = host.start_host(extra_env={TICKET_ENV: ticket, "SVMCP_FULL_API": "1"})
    try:
        # MCP 端点可能比工程窗口更早可用。这里只重试只读检查，绝不重放试验。
        deadline = time.monotonic() + READY_SECONDS
        while True:
            if process.poll() is not None:
                raise RuntimeError(f"专用宿主已退出，退出码 {process.returncode}")
            if host.call_tool("sv_host_info")["pid"] != process.pid:
                raise RuntimeError("MCP 端点已变更，停止试验")
            try:
                host.call_tool("sv_project_overview")
                break
            except host.ToolError as exc:
                if "No project window" not in str(exc) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.5)

        return host.call_tool("sv_eval", {
            "source": PROBE,
            "args": {"key": TICKET_ENV, "ticket": ticket, "source": source},
        })
    finally:
        host.stop_host(process)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="在隔离实例中执行一次的本地 Lua 文件")
    try:
        result = run_probe(parser.parse_args().script)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
