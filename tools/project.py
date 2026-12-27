"""从分唱表在专用宿主里新建工程，或采集已有工程的分组、音高和音素。"""

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import host_session as host
from tools.phrase_capture import capture as capture_phones
from tools.json_records import read

LUA = Path(__file__).resolve().parent / "lua"


def lua(name: str, args: Mapping[str, object]):
    return host.call_tool("sv_eval", {"source": (LUA / name).read_text("utf-8"), "args": args})


def fresh(path: Path, extension: str) -> Path:
    path = path.absolute()
    if not path.parent.is_dir() or path.suffix.lower() != extension or path.exists() or path.is_symlink():
        raise ValueError(f"请在已有目录中指定新的 {extension} 文件，当前路径为 {path}")
    return path


@contextmanager
def session() -> Iterator[int]:
    process, _ = host.start_host()
    try:
        deadline = time.monotonic() + 90
        while process.poll() is None and time.monotonic() < deadline:
            info = host.call_tool("sv_host_info")
            if info["pid"] != process.pid:
                raise RuntimeError("端口对应的宿主已经变化")
            if info["project"] and info["window"]:
                if (
                    info["project"] != {"fileName": "", "modified": False}
                    or not info["window"]["enabled"]
                    or info["window"]["otherWindows"]
                ):
                    raise RuntimeError("专用宿主未处于新建空白状态，请检查工程和窗口")
                if host.call_tool("sv_list_singers")["catalog"] == "ready":
                    yield process.pid
                    return
            time.sleep(0.5)
        raise RuntimeError("专用宿主或声库未能就绪")
    finally:
        code = host.stop_host(process)
        if code:
            message = f"专用宿主退出码为 {code}"
            if sys.exception() is None:
                raise RuntimeError(message)
            print(message, file=sys.stderr)


def _blank_identity(copy: Path) -> tuple[int, str, bytes]:
    """只核对已经打开的专用空白工作副本，不根据分唱表切换工程。"""
    info = host.call_tool("sv_host_info")
    current, window = info["project"], info["window"]
    if (info["owner"] != "agent" or not current or current["modified"] is not False
            or not window or not window["enabled"] or window["otherWindows"]
            or not copy.is_file() or copy.is_symlink() or copy.suffix.lower() != ".svp"
            or Path(current["fileName"]) != copy.absolute()):
        raise RuntimeError("请核对专用宿主、已打开的空白副本路径、保存状态与窗口")
    return info["pid"], current["fileName"], hashlib.sha256(copy.read_bytes()).digest()


def build(plan: dict[str, object], destination: Path, backing: Path | None, *,
          blank_copy: Path | None = None) -> dict[str, object]:
    target = fresh(destination, ".svp")
    if backing is not None and not backing.is_file():
        raise ValueError(f"找不到伴奏 {backing}")
    if not isinstance(plan, dict):
        raise TypeError("分唱表需要 JSON 对象")
    tracks = plan.get("tracks")
    if not isinstance(tracks, list) or plan.keys() & {"blankId", "blankPath", "expected"}:
        raise ValueError("分唱表需要 tracks 数组，不得提供预检信息或空白副本路径")
    if "tempo" in plan and not isinstance(plan["tempo"], list):
        raise TypeError("tempo 需要后续变速点数组")
    for t in tracks:
        if not isinstance(t, dict) or not isinstance(t.get("groups"), list):
            raise TypeError("每条轨道需要 groups 数组")
        if not all(isinstance(g, dict) and isinstance(g.get("notes"), list) for g in t["groups"]):
            raise ValueError("每个分组需要 notes 数组")
    identity = _blank_identity(blank_copy) if blank_copy is not None else None
    if identity:
        plan = {**plan, "blankPath": identity[1]}
    summary = lua("build.lua", plan)
    catalog = host.call_tool("sv_list_singers")
    singers = {s["name"] for s in catalog["installed"]}
    for track in tracks:
        if track["singer"] not in singers:
            raise ValueError(f"当前可用声库中没有 {track['singer']}，请按 sv_list_singers 的结果选用")
    if blank_copy is not None:
        if _blank_identity(blank_copy) != identity:
            raise RuntimeError("专用宿主或空白副本已变化，请重新预检")
        plan = {**plan, "expected": summary}
    created = lua("build.lua", {**plan, "blankId": summary["blankId"]})
    if created != {**summary, "applied": True}:
        raise RuntimeError("实际写入结果与预检不一致")

    def working_overview():
        current = host.call_tool("sv_project_overview")
        if identity and current["fileName"] != identity[1]:
            raise RuntimeError("当前工程已切换，停止处理空白副本")
        return current

    for t in tracks:
        order = {row["name"]: i for i, row in enumerate(working_overview()["tracks"], 1)}
        bound = host.call_tool(
            "sv_set_singer", {"trackIndex": order[t["name"]], "singer": t["singer"], "languageOverride": t["language"]}
        )
        if bound["database"]["name"] != t["singer"]:
            raise RuntimeError(f"声库绑定未生效，请检查 {t['name']}")
    if backing:
        if identity:
            working_overview()
        # 宿主处理不好的格式（MP3 等）会转成旁边的 WAV 再导入，以返回的路径为准。
        imported = Path(host.call_tool("sv_add_audio_track", {"path": str(backing.resolve())})["path"])
    host.call_tool("sv_render", {"action": "waitSynthesis"})

    def check_media(current):
        if backing:
            audio = [t for t in current["tracks"] if t["instrumental"]]
            if len(audio) != 1 or not audio[0]["audioExists"] or Path(audio[0]["audioPath"]) != imported:
                raise RuntimeError("伴奏路径复核失败")

    if backing or identity:
        check_media(working_overview())
    saved = host.call_tool("sv_save_project", {"path": str(target)})
    if Path(saved["path"]) != target:
        raise RuntimeError("另存后的工程路径不一致")
    opened = host.call_tool("sv_open_project", {"path": str(target)})
    if Path(opened["path"]) != target:
        raise RuntimeError("重新打开的工程路径不一致")
    observed = host.call_tool("sv_project_overview")
    check_media(observed)
    bindings = {t["trackName"]: t["database"] for t in host.call_tool("sv_list_singers")["tracks"]}
    vocals = sorted((t for t in observed["tracks"] if not t["instrumental"]), key=lambda t: t["displayOrder"])
    if len(vocals) != len(tracks) or Path(observed["fileName"]) != target:
        raise RuntimeError("重开后的轨道数或工程路径不一致")
    for t, result in zip(tracks, vocals, strict=True):
        db = bindings[t["name"]]
        if (
            t["name"] != result["name"]
            or db["name"] != t["singer"]
            or (db["languageOverride"] or db["language"]) != t["language"]
            or len(t["groups"]) + 1 != result["groups"]
            or sum(len(g["notes"]) for g in t["groups"]) != result["notes"]
        ):
            raise RuntimeError(f"重开后轨序、歌手、语种或音符数量不一致，请检查 {t['name']}")
    return {
        "path": str(target),
        "groups": created["groups"],
        "notes": created["notes"],
        "tracks": [t["name"] for t in vocals],
    }


def capture(path: Path, output: Path, tracks: list[str], phones: Path | None) -> dict[str, object]:
    source = path.resolve(strict=True)
    output = fresh(output, ".json")
    if phones and fresh(phones, ".json") == output:
        raise ValueError("分组表和音素表需要两个不同的文件名")
    host.call_tool("sv_open_project", {"path": str(source), "noteCleanup": "keep"})
    host.call_tool("sv_render", {"action": "waitSynthesis"})
    observed = host.call_tool("sv_project_overview")
    if Path(observed["fileName"]) != source:
        raise RuntimeError("重开后的工程路径不一致")
    names = tracks or [t["name"] for t in observed["tracks"] if not t["instrumental"] and t["notes"]]
    with TemporaryDirectory() as work:
        temp = Path(work) / "groups.json"
        args = {
            "path": observed["fileName"],
            "tracks": names,
            "params": ["pitchDelta", "loudness", "tension"],
            "stepSeconds": 0.005,
            "output": str(temp),
        }
        if phones:
            args["returnUndo"] = True
        result = lua("capture.lua", args)
        data = read(temp)
        if result["groups"] != len(data["groups"]) or result["bytes"] != temp.stat().st_size:
            raise RuntimeError("采集文件与宿主返回的数量不一致")
        with output.open("xb") as stream:
            stream.write(temp.read_bytes())
    if phones:
        result["phones"] = capture_phones(output, phones, expected_undo=result.pop("undo", None))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="task", required=True)
    new = commands.add_parser("build", help="按分唱表创建并重开新工程")
    new.add_argument("plan", type=Path)
    new.add_argument("destination", type=Path)
    new.add_argument("--backing", type=Path)
    snapshot = commands.add_parser("capture", help="读取已保存工程的非主组，可同时采集音素")
    snapshot.add_argument("project", type=Path)
    snapshot.add_argument("output", type=Path)
    snapshot.add_argument("--track", dest="tracks", action="append", default=[])
    snapshot.add_argument("--phones", type=Path)
    args = parser.parse_args()
    try:
        with session():
            if args.task == "build":
                result = build(read(args.plan), args.destination, args.backing)
            else:
                result = capture(args.project, args.output, args.tracks, args.phones)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"操作未完成，请检查当前工程与已生成的文件。{exc}\n")


if __name__ == "__main__":
    main()
