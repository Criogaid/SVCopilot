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
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from urllib.error import URLError

from tools import host_session as host
from tools.host import read_identity
from tools.host_session import at_instance
from tools.phrase_capture import capture as capture_phones
from tools.sv_instances import Identity, host_alive

CAPTURE = Path(__file__).resolve().parent / "lua/capture.lua"

PARAMS = ("pitchDelta", "loudness", "tension", "breathiness", "voicing", "gender", "vibratoEnv", "toneShift")
SUMMARY_CHARS = 1200


def _summary(value: object) -> object:
    text = json.dumps(value, ensure_ascii=False)
    return value if len(text) <= SUMMARY_CHARS else text[:SUMMARY_CHARS] + "..."


def _track_labels(tracks: Iterable[str]) -> dict[str, str]:
    """宿主写文件名时把空格换成下划线，这里建立文件名片段到轨名的对应。"""
    labels: dict[str, str] = {}
    for name in tracks:
        label = name.replace(" ", "_")
        if label in labels or name in ("mix", "MixDown"):
            raise ValueError(f"tracks 中的 {name!r} 无法与混音或其他分轨区分")
        labels[label] = name
    return labels


class Session:
    def __init__(self, pid_file: Path, log: Path, *, expected: Identity | None = None):
        self.pid_file = Path(pid_file)
        self.identity = read_identity(self.pid_file)
        if expected is not None and self.identity != expected:
            raise RuntimeError("专用宿主启动记录已被替换，拒绝接管")
        self.pid = self.identity.pid
        self.log = Path(log)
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

    def _call(self, tool: str, /, **args: object):
        self._check_record()
        event: dict[str, object] = {
            "time": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "tool": tool,
            "args": _summary(args),
        }
        try:
            with at_instance(self.identity):
                result = host.call_tool(tool, args)
            event["result"] = _summary(result)
            return result
        except Exception as exc:
            event["error"] = str(exc)
            reason = exc.reason if isinstance(exc, URLError) else exc
            if isinstance(reason, ConnectionError):
                event["host"] = self._connection_status()
                raise ConnectionError(f"{event['host']}。{exc}") from exc
            raise
        finally:
            with self.log.open("a", encoding="utf-8") as log:
                print(json.dumps(event, ensure_ascii=False), file=log)

    def check_host(self):
        """每项操作前核对启动记录和当前端点，拒绝中途换宿主。"""
        info = self._call("sv_host_info")
        if not self.identity.answers(info):
            raise RuntimeError(f"需要专用宿主 PID {self.pid}，端点 PID {info.get('pid')} 或启动登记不符")
        return info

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
            if path.exists():
                raise FileExistsError(f"拒绝覆盖已有文件：{path}")
        self.wait_synthesis()
        project = self.check_host()["project"]["fileName"]
        self.lua(CAPTURE, {"path": project, "tracks": list(tracks), "params": list(params),
                           "stepSeconds": step_seconds, "output": groups.as_posix()})
        self._check_record()
        with at_instance(self.identity):
            capture_phones(groups, phones)
        return groups, phones

    def render(self, destination: Path, filename: str, *, tracks: list[str] | tuple[str, ...] | None = None,
               mixdown: bool | None = None, range_seconds: tuple[float, float] | None = None,
               bit_depth: int | None = None, channels: int | None = None,
               sample_rate: int | None = None) -> dict[str, Path]:
        """导出并返回 {轨名或 "mix": 文件}。已有同名文件时宿主会拒绝。省略的设置沿用工程。"""
        destination = Path(destination).resolve()
        options: dict[str, object] = {}
        labels = None
        if tracks is not None:
            labels = _track_labels(tracks)
            options["tracks"] = list(tracks)
        if mixdown is not None:
            options["mixdown"] = mixdown
        if range_seconds is not None:
            options["range"] = list(range_seconds)
        for key, value in (("bitDepth", bit_depth), ("channels", channels), ("sampleRate", sample_rate)):
            if value is not None:
                options[key] = value
        self.check_host()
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
        prefix = filename.replace(" ", "_") + "_"
        files: dict[str, Path] = {}
        for path in paths:
            if not path.is_file() or not path.stat().st_size:
                raise RuntimeError(f"导出文件缺失或为空：{path}")
            stem = path.stem.replace(" ", "_")
            label = stem[len(prefix):]
            if label == "MixDown":
                key = "mix"
            else:
                if labels is None:
                    labels = _track_labels(t["name"] for t in self._call("sv_project_overview")["tracks"])
                key = labels.get(label)
            if path.parent != destination or not stem.startswith(prefix) or key is None or key in files:
                raise RuntimeError(f"无法唯一识别导出文件：{path}")
            files[key] = path
        if tracks is not None and set(files) - {"mix"} != set(tracks):
            raise RuntimeError(f"分轨清单与 tracks 不符：{files}")
        if mixdown is not None and ("mix" in files) != mixdown:
            raise RuntimeError(f"混音清单与 mixdown 不符：{files}")
        return files

    def save_as(self, path: Path):
        path = Path(path).resolve()
        if path.exists():
            raise FileExistsError(f"拒绝覆盖已有文件：{path}")
        self.check_host()
        saved = self._call("sv_save_project", path=str(path))
        if Path(saved["path"]) != path or not path.is_file() or not path.stat().st_size:
            raise RuntimeError(f"另存未生成预期工程 {path}：{saved}")
        return saved
