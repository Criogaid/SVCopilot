"""在 tools.host 启动的专用宿主里逐步操作工程，每次调用都记日志，并核对宿主和输出文件。

  session = Session(Path("host.pid"), Path("calls.jsonl"))
  session.open_project(工程)
  session.lua(Path("tools/lua/write_curve.lua"), {...})
  session.edit(Path("tools/lua/notes.lua"), {...})  # 先预览，再以完整预览为条件写入
  session.wait_synthesis()
  files = session.render(目录, "take1", tracks=["主唱"], mixdown=False)
  session.save_as(新工程)
  session.capture(["主唱"], 目录 / "B")  # B.groups.json 与 B.phones.json
"""

import json
import ntpath
import os
import sys
import time
from collections.abc import Iterable
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from stat import S_ISREG
from typing import BinaryIO
from urllib.error import URLError

from tools import host_session as host
from tools.host import read_identity
from tools.host_session import at_instance
from tools.json_records import unique
from tools.phrase_capture import capture as capture_phones
from tools.sv_instances import Identity, host_alive

CAPTURE = Path(__file__).resolve().parent / "lua/capture.lua"

PARAMS = ("pitchDelta", "loudness", "tension", "breathiness", "voicing", "gender", "vibratoEnv", "toneShift")
SUMMARY_CHARS = 1200
LOG_SUFFIXES = (".jsonl", ".ndjson", ".log", ".txt")
LOG_EDGE = 4096
LOG_WAIT = 2.
MIX = "mix"


def error_text(exc: BaseException) -> str:
    """命令行省略调用栈时仍保留异常备注，包括宿主失败时的日志警告。"""
    return "\n".join((str(exc), *getattr(exc, "__notes__", ())))


def _summary(value: object) -> object:
    # 一批音素可能有上百万个音符，摘要只编码需要的前缀。
    pieces = (value,) if isinstance(value, str) else json.JSONEncoder(ensure_ascii=False).iterencode(value)
    text = ""
    for piece in pieces:
        text += piece
        if len(text) > SUMMARY_CHARS:
            return text[:SUMMARY_CHARS] + "..."
    return value


def export_label(name: str) -> str:
    """只用于磁盘文件名。工程里的轨名始终逐字匹配。"""
    # Full Unicode case folding expands ß into ss and ligatures into
    # several letters. These are distinct filenames on the host.
    return ntpath.normcase(name.replace(" ", "_"))


def export_labels(tracks: Iterable[str], *, mixdown: bool | None = None) -> dict[str, str]:
    """文件名片段 → 原始轨名或总混。未明确关闭总混时保留宿主的 MixDown 后缀。"""
    labels = {} if mixdown is False else {export_label("MixDown"): MIX}
    for name in tracks:
        label = export_label(name)
        # mix 是返回值的保留键。Mix 是另一条合法的轨，文件名也不与 MixDown 重合。
        if name == MIX or label in labels:
            raise ValueError(f"tracks 中的 {name!r} 无法与混音或其他分轨区分")
        labels[label] = name
    return labels


@contextmanager
def _locked_log(stream: BinaryIO):
    """只在核对或追加期间互斥。宿主调用可嵌套，不能在等待宿主时持锁。"""
    def lock(acquire):
        if os.name == "nt":
            import msvcrt
            # 先丢弃上一次核对的读缓冲，确保 CRT 也在第 0 字节。空文件同样可锁。
            stream.seek(0, os.SEEK_END)
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK if acquire else msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB if acquire else fcntl.LOCK_UN)

    deadline = time.monotonic() + LOG_WAIT
    while True:
        try:
            lock(True)
            break
        except (PermissionError, BlockingIOError) as exc:
            if time.monotonic() >= deadline:
                raise TimeoutError("会话日志正被占用") from exc
            time.sleep(.01)
    try:
        yield
    finally:
        lock(False)


def _log_state(info: os.stat_result, first: bytes, last: bytes, lines: int) -> tuple:
    # Windows 连续两次等长写入可能有相同的时间戳，也核对首尾。
    stamp = info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns
    return stamp, info.st_size, first[:LOG_EDGE], last[-LOG_EDGE:], lines


def _check_log(stream: BinaryIO, path: Path, checked: tuple | None = None) -> tuple:
    """重连或文件有变化时逐行检查实际追加的文件，保留原有 UTF-8、BOM 和 CRLF。"""
    info = os.fstat(stream.fileno())
    error = f"请为调用日志使用独立的新文件或已有会话日志：{path}"
    if info.st_nlink != 1 or not S_ISREG(info.st_mode) or not os.path.samestat(info, path.lstat()):
        raise ValueError(error)
    stream.seek(0, os.SEEK_END)
    stream.seek(0)
    first = last = stream.read(LOG_EDGE)
    if info.st_size > LOG_EDGE:
        stream.seek(-LOG_EDGE, os.SEEK_END)
        last = stream.read(LOG_EDGE)
    start = number = 0
    if checked and checked[0][:2] == (info.st_dev, info.st_ino):
        _, size, head, tail, lines = checked
        if checked == _log_state(info, first, last, lines):
            return checked
        # 别的 Session 可在请求期间追加。先核对旧边界，再只解析新增的完整行。
        stream.seek(size-len(tail))
        if info.st_size < size or not first.startswith(head) or stream.read(len(tail)) != tail:
            raise ValueError(f"会话日志被截短或替换：{path}")
        if info.st_size > size:
            start, number = size, lines
    stream.seek(start)
    for number, line in enumerate(stream, number+1):
        try:
            event = json.loads(line.decode("utf-8-sig" if number == 1 else "utf-8"), object_pairs_hook=unique)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"{error}（第 {number} 行）") from exc
        if (not line.endswith(b"\n") or not isinstance(event, dict) or not isinstance(event.get("tool"), str)
                or not event["tool"].startswith("sv_") or "args" not in event or "time" not in event
                or ("result" in event) == ("error" in event)):
            raise ValueError(f"{error}（第 {number} 行）")
    return _log_state(info, first, last, number)


def _append_log(stream: BinaryIO, path: Path, checked: tuple, event: dict) -> tuple:
    row = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8", "backslashreplace")
    with _locked_log(stream):
        _, size, first, last, lines = _check_log(stream, path, checked)
        # 单次无缓冲写入，磁盘写满时关闭日志不会再次 flush 并掩盖原始宿主错误。
        if stream.seek(0, os.SEEK_END) != size or os.write(stream.fileno(), row) != len(row):
            raise OSError("会话日志追加不完整")
        info = os.fstat(stream.fileno())
        stream.seek(size)
        if info.st_size != size + len(row) or stream.read(len(row)) != row:
            raise OSError("会话日志追加内容不符")
        return _log_state(info, first + row, last + row, lines+1)


class Session:
    def __init__(self, pid_file: Path, log: Path, *, expected: Identity | None = None):
        self.pid_file = Path(pid_file)
        self.identity = read_identity(self.pid_file)
        if expected is not None and self.identity != expected:
            raise RuntimeError("专用宿主启动记录已被替换，拒绝接管")
        self.pid = self.identity.pid
        self.log = Path(log)
        self._checked_log: tuple | None = None
        self._known_crashes = self._crash_summaries()

    def _crash_summaries(self) -> set[Path]:
        return {p for p in Path(host.CRASH_DIR).glob(f"synthv-{self.pid}-*.txt") if p.is_file()}

    def _connection_status(self) -> str:
        if host_alive(self.pid):
            return f"专用宿主 PID {self.pid} 仍在运行，但 MCP 连接中断"
        fresh = sorted(self._crash_summaries() - self._known_crashes)
        if fresh:
            return f"专用宿主 PID {self.pid} 已退出，新的崩溃摘要：" + "、".join(map(str, fresh))
        return f"专用宿主 PID {self.pid} 已退出，没有崩溃记录（可能是被手动关闭）"

    def _check_record(self):
        if read_identity(self.pid_file) != self.identity:
            raise RuntimeError(f"专用宿主 PID {self.pid} 启动记录已变，请重新建立会话")

    def _record_receipt(self, log: BinaryIO, checked: tuple, event: dict):
        if not ("result" in event or "error" in event):
            # Interrupted between returning from the host and assigning the receipt.
            message = f"{event['tool']} 已发起，回执未确认，请先核对宿主状态，勿自动重放"
            if failure := sys.exception():
                failure.add_note(message)
                return
            raise RuntimeError(message)
        key = "error" if "error" in event else "result"
        failure = sys.exception() if key == "error" else None
        interrupted = None
        try:
            try:
                event[key] = _summary(event[key])
            except KeyboardInterrupt as exc:
                # 只补算本地摘要。保留回执后传出中断，宿主请求和日志追加均不重试。
                interrupted = exc
                event[key] = _summary(event[key])
            self._checked_log = _append_log(log, self.log, checked, event)
        except (OSError, ValueError, KeyboardInterrupt) as exc:
            self._checked_log = None
            detail = str(exc) or type(exc).__name__
            message = f"{event['tool']} 已发起，日志写入未确认，请先核对宿主状态，勿自动重放：{detail}"
            if isinstance(exc, KeyboardInterrupt):
                exc.add_note(message)
                raise
            if interrupted is not None:
                interrupted.add_note(message)
            elif failure is not None:
                failure.add_note(message)
            else:
                raise RuntimeError(message) from exc
        if interrupted is not None:
            raise interrupted

    def _call(self, tool: str, /, **args: object):
        event: dict[str, object] = {
            "target": self.identity._asdict(),
            "tool": tool,
            "args": _summary(args),
        }
        # Session.edit 把 apply 追加在整份计划之后，摘要可能恰好只留下预览的前缀。
        script_args = args.get("args")
        if (tool == "sv_eval" and isinstance(event["args"], str) and isinstance(script_args, dict)
                and isinstance(script_args.get("apply"), bool)):
            event["requestedApply"] = script_args["apply"]
        if (self.log.suffix.lower() not in LOG_SUFFIXES or ":" in self.log.name
                or self.log.is_symlink() or self.log.exists() and not self.log.is_file()):
            raise ValueError(f"调用日志需要独立文件，扩展名限 {'、'.join(LOG_SUFFIXES)}")
        with self.log.open("a+b") as log:
            with _locked_log(log):
                checked = self._checked_log = _check_log(log, self.log, self._checked_log)
            # 等锁和核对旧日志时启动记录可能已变。发出请求前才核对并计时。
            self._check_record()
            event["time"] = datetime.now().astimezone().isoformat(timespec="milliseconds")
            try:
                with at_instance(self.identity):
                    result = host.call_tool(tool, args)
            except BaseException as exc:
                event["error"] = str(exc) or type(exc).__name__
                reason = exc.reason if isinstance(exc, URLError) else exc
                if isinstance(reason, ConnectionError):
                    try:
                        event["host"] = self._connection_status()
                    except (OSError, RuntimeError) as secondary:
                        exc.add_note(f"未能核对宿主状态：{secondary}")
                    else:
                        raise ConnectionError(f"{event['host']}。{exc}") from exc
                raise
            else:
                event["result"] = result
            finally:
                self._record_receipt(log, checked, event)
        # 保留真实回执，采集入口的每次身份查询也必须与启动登记相符。
        if tool == "sv_host_info" and not self.identity.answers(result):
            raise RuntimeError(f"需要专用宿主 PID {self.pid}，端点 PID {result.get('pid')} 或启动登记不符")
        return result

    def check_host(self):
        """每项操作前核对启动记录和当前端点，拒绝中途换宿主。"""
        return self._call("sv_host_info")

    def open_project(self, path: Path, *, expected: dict[str, tuple[int, int]] | None = None,
                     discard_changes: bool = False):
        """打开工程。expected 给出 {轨名: (组数, 音符数)} 时同时核对轨道结构。"""
        path = Path(path).resolve()
        self.check_host()
        opened = self._call("sv_open_project", path=str(path), noteCleanup="keep", discardChanges=discard_changes)
        if Path(opened["path"]) != path:
            raise RuntimeError(f"要求打开 {path}，宿主打开了 {opened['path']}")
        if expected is not None:
            overview = self._call("sv_project_overview")
            tracks = overview["tracks"]
            actual = {t["name"]: (t["groups"], t["notes"]) for t in tracks}
            if len(tracks) != len(expected) or actual != expected:
                raise RuntimeError(f"轨道结构不符：预期 {expected}，实际 {actual}")
        return opened

    def overview(self) -> dict:
        self.check_host()
        return self._call("sv_project_overview")

    def wait_synthesis(self, timeout_seconds: int = 180):
        self.check_host()
        return self._call("sv_render", action="waitSynthesis", timeoutSeconds=timeout_seconds)

    def singers(self) -> list[dict]:
        """已安装的声库，含版本与声线模式名。"""
        self.check_host()
        return self._call("sv_list_singers")["installed"]

    def set_singer(self, track_index: int, singer: str, language: str = ""):
        """给一条轨换歌手，序号从 1 开始。"""
        self.check_host()
        return self._call("sv_set_singer", trackIndex=track_index, singer=singer, languageOverride=language)

    def lua(self, script: Path, args: dict[str, object]):
        self.check_host()
        return self._call("sv_eval", file=str(Path(script).resolve(strict=True)), args=args)

    def edit(self, script: Path, args: dict[str, object]) -> dict[str, object]:
        """用支持 apply 与 expected 的脚本（notes、expression、perform、bake）修改：预览后立即写入，返回预览和结果。

        需要先看预览再决定时，改用两次 lua。
        """
        if {"apply", "expected"} & args.keys():
            raise ValueError("edit 自己填写 apply 和 expected")
        preview = self.lua(script, args)
        return {"preview": preview, "result": self.lua(script, {**args, "apply": True, "expected": preview})}

    def capture(self, tracks: Iterable[str], prefix: Path, *, params: Iterable[str] = PARAMS,
                step_seconds: float = 0.005) -> tuple[Path, Path]:
        """等合成完成后，把当前工程的分组和实测音素写到 <prefix>.groups.json 与 <prefix>.phones.json。"""
        prefix = Path(prefix).resolve()
        groups, phones = (prefix.with_name(f"{prefix.name}.{kind}.json") for kind in ("groups", "phones"))
        for path in (groups, phones):
            if path.exists() or path.is_symlink():
                raise FileExistsError(f"拒绝覆盖已有文件：{path}")
        self.wait_synthesis()
        project = self.check_host()["project"]["fileName"]
        receipt = self.lua(CAPTURE, {"path": project, "tracks": list(tracks), "params": list(params),
                                     "stepSeconds": step_seconds, "output": groups.as_posix(), "returnUndo": True})
        capture_phones(groups, phones, call=self._call, expected_undo=receipt.get("undo"))
        return groups, phones

    def render(self, destination: Path, filename: str, *, tracks: list[str] | tuple[str, ...] | None = None,
               mixdown: bool | None = None, range_seconds: tuple[float, float] | None = None,
               bit_depth: int | None = None, channels: int | None = None,
               sample_rate: int | None = None) -> dict[str, Path]:
        """导出并返回 {轨名或 "mix": 文件}。已有同名文件时宿主会拒绝。省略的设置沿用工程。

        未指定 tracks 时检查所有轨名。若只需导出其中一部分，可显式列出本次分轨。
        只需总混时用 tracks=[] 和 mixdown=True。
        """
        destination = Path(destination).resolve()
        options: dict[str, object] = {}
        if tracks is not None:
            labels = export_labels(tracks, mixdown=mixdown)
            options["tracks"] = list(tracks)
            self.check_host()
        else:
            # 概览不含逐轨导出开关。沿用工程设置时先核实所有可能参与的轨道。
            labels = export_labels((t["name"] for t in self.overview()["tracks"]), mixdown=mixdown)
        if mixdown is not None:
            options["mixdown"] = mixdown
        if range_seconds is not None:
            options["range"] = list(range_seconds)
        for key, value in (("bitDepth", bit_depth), ("channels", channels), ("sampleRate", sample_rate)):
            if value is not None:
                options[key] = value
        started = self._call("sv_render", action="start", destination=str(destination), filename=filename, **options)
        done = self._call("sv_render", action="wait")
        while done["state"] != "idle":  # 一次 wait 最多 300 秒
            done = self._call("sv_render", action="wait")
        export = done["lastExport"]
        if not export or export["aborted"] is not False:
            raise RuntimeError(f"导出未正常结束：{done}")
        paths = [Path(p) for p in started["files"]]
        written = [Path(f["path"]) for f in export["files"] if f["written"] is True]
        if not paths or len(written) != len(export["files"]) or sorted(written) != sorted(paths):
            raise RuntimeError(f"导出清单不符或文件未写完：{started}，{export}")

        # 宿主按工程顺序写文件，所以按文件名认轨。
        prefix = export_label(filename) + "_"
        files: dict[str, Path] = {}
        for path in paths:
            if not path.is_file() or not path.stat().st_size:
                raise RuntimeError(f"导出文件缺失或为空：{path}")
            stem = export_label(path.stem)
            key = labels.get(stem[len(prefix):])
            if path.parent != destination or not stem.startswith(prefix) or key is None or key in files:
                raise RuntimeError(f"无法唯一识别导出文件：{path}")
            files[key] = path
        if tracks is not None and set(files) - {MIX} != set(tracks):
            raise RuntimeError(f"分轨清单与 tracks 不符：{files}")
        if mixdown is not None and (MIX in files) != mixdown:
            raise RuntimeError(f"混音清单与 mixdown 不符：{files}")
        return files

    def save(self, path: Path):
        """原地保存。path 须是宿主当前工程，防止写进别的文件。"""
        path = Path(path).resolve()
        current = self.check_host()["project"]["fileName"]
        if not current or Path(current) != path:
            raise RuntimeError(f"宿主当前工程是 {current}，不是 {path}")
        return self._call("sv_save_project")

    def save_as(self, path: Path):
        path = Path(path).resolve()
        if path.exists():
            raise FileExistsError(f"拒绝覆盖已有文件：{path}")
        self.check_host()
        saved = self._call("sv_save_project", path=str(path))
        if Path(saved["path"]) != path or not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"另存未生成预期工程 {path}：{saved}")
        return saved
