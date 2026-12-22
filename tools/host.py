"""启动或正常关闭一个可跨步骤复用的专用宿主。

  python -X utf8 -m tools.host start PIDFILE   启动宿主，把 pid 写进新文件 PIDFILE，然后让它继续运行
  python -X utf8 -m tools.host stop PIDFILE    只关闭 PIDFILE 记录的那个宿主，并删除 PIDFILE

中间各步用 host_session.use_instance(pid) 或 tools.session.Session(PIDFILE, LOG) 连回去。
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

from tools import host_session as host
from tools.sv_instances import host_alive

READY_SECONDS = 90


class Recorded:
    """按 pid 代替 Popen 交给 stop_host。故意不提供 terminate：强关会丢失在线授权。"""

    def __init__(self, pid: int):
        self.pid, self.returncode = pid, None

    def poll(self) -> int | None:
        if self.returncode is None and not host_alive(self.pid):
            self.returncode = 0  # 不是子进程，取不到真实退出码
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        deadline = None if timeout is None else time.monotonic() + timeout
        while self.poll() is None:
            if deadline is not None and time.monotonic() > deadline:
                raise subprocess.TimeoutExpired("synthv-studio.exe", timeout)
            time.sleep(0.5)
        return self.returncode


def start(pid_file: Path) -> dict[str, object]:
    if pid_file.exists():
        pid = int(pid_file.read_text(encoding="ascii"))
        if host_alive(pid):
            raise RuntimeError(f"{pid_file} 记录的宿主 PID {pid} 仍在运行，直接复用它")
        pid_file.unlink()
    process, info = host.start_host()
    # 先记下 pid：后面即使等声库超时，也能用 stop 关掉它。
    pid_file.write_text(str(process.pid), encoding="ascii")
    deadline = time.monotonic() + READY_SECONDS
    while time.monotonic() < deadline:
        try:
            if host.call_tool("sv_list_singers")["catalog"] == "ready":
                return {"pid": process.pid, "productVersion": info["productVersion"]}
        except host.ToolError:
            pass  # 工程窗口还没建好
        time.sleep(0.5)
    raise RuntimeError(f"宿主 PID {process.pid} 已启动，但声库在 {READY_SECONDS} 秒内没有就绪")


def stop(pid_file: Path) -> dict[str, object]:
    pid = int(pid_file.read_text(encoding="ascii"))
    if not host_alive(pid):
        pid_file.unlink()
        return {"pid": pid, "stopped": False, "note": "宿主早已退出，只清理了记录"}
    # pid 可能已被另一个宿主重用，绝不关闭用户打开的那个。
    if host.use_instance(pid)["owner"] != "agent":
        raise RuntimeError(f"PID {pid} 是用户打开的宿主，不关闭")
    if host.stop_host(Recorded(pid)) is None:
        raise RuntimeError(f"宿主 PID {pid} 没有正常退出，仍在运行，请在它的窗口里处理。{pid_file} 已保留")
    pid_file.unlink()
    return {"pid": pid, "stopped": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("start", "stop"))
    parser.add_argument("pid_file", type=Path)
    args = parser.parse_args()
    try:
        result = (start if args.action == "start" else stop)(args.pid_file)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
