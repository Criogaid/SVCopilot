"""启动或正常关闭一个可跨步骤复用的专用宿主。

  python -X utf8 -m tools.host start PIDFILE   启动宿主，写入数字 PIDFILE 和身份 PIDFILE.json
  python -X utf8 -m tools.host stop PIDFILE    核对本次启动，正常退出后清理两份记录

中间各步用 host_session.use_instance(pid) 或 tools.session.Session(PIDFILE, LOG) 连回去。
"""

import argparse
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from tools import host_session as host
from tools.sv_instances import Identity, host_alive

READY_SECONDS = 90


class Recorded:
    """按 pid 代替 Popen 交给 stop_host。故意不提供 terminate：强关会丢失在线授权。"""

    def __init__(self, identity: Identity):
        self.sv_identity = identity
        self.pid, self.returncode = identity.pid, None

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


def _sidecar(pid_file: Path) -> Path:
    return pid_file.with_name(pid_file.name + ".json")


@contextmanager
def _lifecycle(pid_file: Path):
    """同一路径的跨进程启动、清理互斥。Windows 句柄关闭时自动移除锁。"""
    lock = pid_file.with_name(pid_file.name + ".lock")
    temporary = getattr(os, "O_TEMPORARY", 0)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY | temporary)
    try:
        yield
    finally:
        os.close(fd)
        if not temporary:
            lock.unlink()


def _record(pid_file: Path) -> tuple[int, Identity | None]:
    pid = int(pid_file.read_text(encoding="ascii"))
    try:
        data = json.loads(_sidecar(pid_file).read_text(encoding="ascii"))
    except FileNotFoundError:
        return pid, None  # 旧版数字记录，仅在进程已退出时可清理
    if not isinstance(data, dict):
        raise ValueError(f"{pid_file} 启动身份记录无效")
    target = Identity.from_entry(data)
    if target.pid != pid or target.owner != "agent":
        raise RuntimeError(f"启动身份 PID {target.pid} ({target.owner}) 与专用宿主 PID {pid} 不符")
    return pid, target


def read_identity(pid_file: Path) -> Identity:
    pid, target = _record(pid_file)
    if target is None:
        raise RuntimeError(f"PID {pid} 缺启动身份，不能仅凭 PID 接管；请用原版本正常退出后重新启动")
    return target


def _forget(pid_file: Path, pid: int, target: Identity | None):
    if _record(pid_file) != (pid, target):
        raise RuntimeError(f"{pid_file} 已被替换，保留新记录")
    if target is not None:
        _sidecar(pid_file).unlink()
    pid_file.unlink()


def _launch(pid_file: Path):
    """先独占记录，再启动；直到两份记录都写好，进程才交给调用方。"""
    sidecar = _sidecar(pid_file)
    if sidecar.exists():
        raise FileExistsError(f"已有启动记录：{sidecar}")
    created = {}
    process = None
    try:
        with pid_file.open("x", encoding="ascii") as record:
            created[pid_file] = os.fstat(record.fileno())
            process, info = host.start_host(bind=False)
            with sidecar.open("x", encoding="ascii") as identity:
                created[sidecar] = os.fstat(identity.fileno())
                json.dump(process.sv_identity._asdict(), identity)
            record.write(str(process.pid))
        return process, info
    except BaseException:
        if process is None or host.close_owned(process) is not None:
            for path, original in reversed(created.items()):
                try:
                    if os.path.samestat(original, path.stat()):
                        path.unlink()
                except OSError as exc:
                    print(f"未能清理 {path}：{exc}", file=sys.stderr)
        else:
            print(f"启动记录不完整，宿主 PID {process.pid} 未确认退出，请在窗口处理", file=sys.stderr)
        raise


def _ready(process, info) -> dict[str, object]:
    deadline = time.monotonic() + READY_SECONDS
    while time.monotonic() < deadline:
        try:
            with host.at_instance(process.sv_identity):
                if host.call_tool("sv_list_singers")["catalog"] == "ready":
                    return {"pid": process.pid, "productVersion": info["productVersion"]}
        except host.ToolError:
            pass  # 工程窗口还没建好
        time.sleep(0.5)
    raise RuntimeError(f"宿主 PID {process.pid} 已启动，但声库在 {READY_SECONDS} 秒内没有就绪")


def start(pid_file: Path) -> dict[str, object]:
    with _lifecycle(pid_file):
        if pid_file.exists():
            pid, target = _record(pid_file)
            if host_alive(pid):
                raise RuntimeError(f"{pid_file} 记录的宿主 PID {pid} 仍在运行，请核对启动记录后复用")
            _forget(pid_file, pid, target)
        # CLI 超时保留已写好的记录，便于在后续步骤正常关闭。
        return _ready(*_launch(pid_file))


@contextmanager
def temporary(pid_file: Path):
    """临时任务不接管旧记录，清理时只使用刚取得的进程句柄。"""
    with _lifecycle(pid_file):
        process, info = _launch(pid_file)
        try:
            _ready(process, info)
            yield process.sv_identity
        finally:
            if host.close_owned(process) is not None:
                try:
                    _forget(pid_file, process.pid, process.sv_identity)
                except (OSError, RuntimeError, ValueError) as exc:
                    print(f"未清理临时宿主记录：{exc}", file=sys.stderr)
            else:
                print(f"临时宿主 PID {process.pid} 未确认退出，保留 {pid_file}", file=sys.stderr)


def stop(pid_file: Path) -> dict[str, object]:
    with _lifecycle(pid_file):
        pid, target = _record(pid_file)
        if not host_alive(pid):
            _forget(pid_file, pid, target)
            return {"pid": pid, "stopped": False, "note": "宿主早已退出，只清理了记录"}
        if target is None:
            raise RuntimeError(f"PID {pid} 缺启动身份，请用原版本正常退出")
        target.require_current()
        if host.stop_host(Recorded(target)) is None:
            raise RuntimeError(f"宿主 PID {pid} 没有正常退出，仍在运行，请在它的窗口里处理。{pid_file} 已保留")
        _forget(pid_file, pid, target)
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
