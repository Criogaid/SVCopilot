"""交付前的一次性核对：重开工程，从零合成并导出全部出声的轨和总混，再报告文件、峰值和相对旧版的变化。

用根目录的 .venv 运行，宿主先用 tools.host start PIDFILE 启动：
  .venv/Scripts/python.exe -X utf8 -m tools.audio.deliver PIDFILE 工程.svp 导出目录 文件名
  加 --save          先把宿主里正打开的工程另存为 工程.svp
  加 --capture 前缀  在实际导出宿主中同步记录人声分组、计算音高和音素边界
  加 --old 旧工程.svp --old-audio 旧导出目录 旧文件名   比较工程改动与声音变化是否对得上

宿主把合成结果按工程编号缓存在磁盘上，另存的版本共用一份，重开和重启都沿用，个别句子因此会留着改动途中的
唱法。导出另起一个宿主来做：工作宿主开着这个工程时，它用不了那份缓存，会全部重新合成，得到的就是别人打开这份
文件听到的声音。导出完关闭它，工作宿主照常运行。

只报告事实，不判断好坏。导出失败、伴奏丢失或文件损坏时报错退出。
"""

import argparse
import os
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from tools import host
from tools.audio.changes import compare
from tools.audio.common import RATE, db, load, write
from tools.json_records import read
from tools.phrase_captions import group_keys
from tools.project_diff import Project, diff
from tools.production_files import digest
from tools.session import Session

# 改一个字时，宿主常把前后一两秒一起重新合成。
MARGIN = 2.0
MIX = "mix"


def measure(path: Path) -> tuple[dict[str, object], np.ndarray]:
    samples, rate = sf.read(path, dtype="float32", always_2d=True)
    if not np.isfinite(samples).all():
        raise ValueError(f"{path} 含有非有限的采样值")
    level = np.abs(samples).max(axis=1)
    peak = float(level.max(initial=0.0))
    return {
        "path": str(path), "bytes": path.stat().st_size, "seconds": round(len(samples) / rate, 3),
        "sampleRate": rate, "channels": samples.shape[1], "format": sf.info(path).subtype,
        "peakDb": db(peak ** 2) if peak else None, "peakAt": round(int(level.argmax()) / rate, 3) if peak else None,
        "overFullScale": int((level > 1).sum()),
    }, samples


def survey(files: dict[str, Path]) -> dict[str, object]:
    """各文件的格式与峰值，以及总混减去各分轨之和还剩多少。"""
    report, total = {}, None
    for name in sorted(files, key=lambda n: n == MIX):
        report[name], samples = measure(files[name])
        if name == MIX:
            if total is None or total.shape != samples.shape:
                raise ValueError("总混与分轨的长度或声道数不同")
            total -= samples
        else:
            if total is not None and total.shape != samples.shape:
                raise ValueError(f"{name} 与其他分轨的长度或声道数不同")
            total = samples.astype(np.float64) if total is None else total + samples
    left = np.abs(total).max(axis=1)
    worst = int(left.argmax())
    return {"files": report, "mixMinusStems": {
        "peakDb": db(float(left[worst]) ** 2), "at": round(worst / report[MIX]["sampleRate"], 3)}}


def exported(folder: Path, name: str) -> dict[str, Path]:
    """目录里已有的导出：{文件名里的轨名片段: 文件}。空格与下划线视为相同，宿主会改写轨名里的空格。"""
    prefix = name.replace(" ", "_") + "_"
    stems = {p.stem.replace(" ", "_"): p for p in sorted(folder.glob("*.wav"))}
    return {stem[len(prefix):]: p for stem, p in stems.items() if stem.startswith(prefix)}


def overlaps(a: list[float], b: list[float], margin: float) -> bool:
    return a[0] < b[1] + margin and a[1] > b[0] - margin


def explain(edits: list[dict], sound: dict[str, dict]) -> list[dict[str, object]]:
    """给每段声音变化补上附近的工程改动，返回没有引起声音变化的改动。"""
    for name, result in sound.items():
        for row in result["changes"]:
            row["edits"] = [
                f"{e['group'] or e['track']}: {', '.join(fields)}" for e in edits if name in (e["track"], MIX)
                and (fields := [f for f, spans in e["fields"].items()
                                if any(overlaps(s, [row["start"], row["end"]], MARGIN) for s in spans)])]
    silent = []
    for e in edits:
        heard = sound.get(e["track"])
        if heard is None:
            continue
        for field, spans in e["fields"].items():
            missing = [s for s in spans if not any(overlaps(s, [r["start"], r["end"]], 0) for r in heard["changes"])]
            if missing:
                silent.append({"track": e["track"], "group": e["group"], "field": field, "spans": missing})
    return silent


def versus(old: Project, new: Project, old_files: dict[str, Path], files: dict[str, Path]) -> dict[str, object]:
    changes = diff(old, new)
    sound, uncompared = {}, []
    for name, path in files.items():
        before = old_files.get("MixDown" if name == MIX else name.replace(" ", "_"))
        if before is None:
            uncompared.append(name)
            continue
        if sf.info(before).samplerate != sf.info(path).samplerate:
            raise ValueError(f"{before} 与 {path} 的采样率不同，无法逐采样比较")
        sound[name] = compare(load(before), load(path), -80.0, 0.25, [])
    silent = explain(changes["edits"], sound)
    return {"projectChanges": changes, "soundChanges": sound, "notCompared": uncompared,
            "editsWithoutSoundChange": silent}


@contextmanager
def uncached_host(working: Session) -> Iterator[Session]:
    """另起一个宿主，用完正常关闭。working 须一直开着要导出的工程，否则新宿主会接手那份缓存。"""
    # 每次运行用自己的记录，同时进行的两次核对才不会关掉对方的宿主。
    pid_file = working.pid_file.with_suffix(f".export-{os.getpid()}.pid")
    with host.temporary(pid_file) as identity:
        yield Session(pid_file, working.log, expected=identity)


def capture_paths(prefix: Path, *reserved: Path | None) -> dict[str, Path]:
    paths = {kind: prefix.with_name(f"{prefix.name}.{kind}.json") for kind in ("groups", "phones")}
    for path in paths.values():
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"采集文件已存在：{path}")
        if any(path.resolve() == other.resolve() for other in reserved if other is not None):
            raise ValueError(f"采集文件与日志或报告重名：{path}")
    return {k: p.resolve() for k, p in paths.items()}


def capture_export(exporter: Session, project: Project, voices: list[str]) -> dict[str, bytes]:
    # Non-main notes in the capture use project coordinates, including both reference offsets.
    def score(notes, time=0, pitch=0):
        return tuple((n["onset"] + time, n["duration"], n["pitch"] + pitch, n["lyrics"]) for n in notes)

    with TemporaryDirectory() as tmp:
        groups, phones = exporter.capture(voices, Path(tmp) / "export")
        data, timing = read(groups), read(phones)
        rows = data["groups"]
        expected = Counter((name, ref["groupID"], ref["blickOffset"],
                            score(group["notes"], ref["blickOffset"], ref.get("pitchOffset", 0)))
                           for name in voices for ref, group in project.references(project.tracks[name]).values()
                           if group["notes"])
        actual = Counter((g["track"], g["id"], g["offset"], score(g["notes"])) for g in rows)
        if Path(data["path"]).resolve() != project.path or not actual or actual != expected:
            raise ValueError("采集的工程或分组与导出工程不符")
        keys = group_keys(rows)
        if not isinstance(timing, dict) or set(keys) != timing.keys() or any(
                not isinstance(timing[k], list) or len(timing[k]) != len(g["notes"])
                for k, g in zip(keys, rows, strict=True)):
            raise ValueError("导出音素表与分组覆盖不符")
        return {"groups": groups.read_bytes(), "phones": phones.read_bytes()}


def deliver(session: Session, project: Path, folder: Path, name: str, *, save: bool,
            old: Path | None, old_audio: tuple[Path, str] | None, capture: Path | None = None) -> dict[str, object]:
    project, folder = project.resolve(), folder.resolve()
    targets = capture_paths(capture, session.log) if capture is not None else {}
    before = Project(old) if old else None
    old_files = exported(*old_audio) if old_audio else {}
    if old_audio and not old_files:
        raise ValueError(f"{old_audio[0]} 里没有 {old_audio[1]}_*.wav")
    if exists := exported(folder, name):
        raise FileExistsError(f"导出目录已有同名文件：{next(iter(exists.values()))}")
    if save:
        session.save_as(project)
    opened = session.open_project(project)
    overview = session.overview()
    media = [t["audioPath"] for t in overview["tracks"] if t["instrumental"] and t["audioPath"]]
    if lost := [t["name"] for t in overview["tracks"] if t["instrumental"] and not t["audioExists"]]:
        raise FileNotFoundError(f"找不到这些轨的音频文件：{', '.join(lost)}")
    saved = Project(project)
    saved_hash = digest(project)
    tracks = saved.audible()
    if not tracks:
        raise ValueError("工程里没有会出声的轨道")
    if targets:
        voices = [n for n in tracks if not saved.tracks[n]["mainRef"]["isInstrumental"]]
        if not voices:
            raise ValueError("没有可采集的人声轨")
        if any(saved.tracks[n]["mainGroup"]["notes"] for n in voices):
            raise ValueError("人声主组含音符，当前采集只支持非主组")
        targets["groups"].parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)
    with uncached_host(session) as exporter:
        exporter.open_project(project)
        if targets:
            tables = capture_export(exporter, saved, voices)
        files = exporter.render(folder, name, tracks=tracks, mixdown=True, bit_depth=32, channels=2, sample_rate=RATE)
    if digest(project) != saved_hash:
        raise RuntimeError("工程在导出期间发生变化，不能作为同版交接依据")
    report: dict[str, object] = {
        "project": str(project), "opened": {k: v for k, v in opened.items() if k != "path"}, "media": media,
        "binding": {"origin": 0, "project": saved_hash,
                    "files": {name: digest(path) for name, path in files.items()}},
        "silencedTracks": [n for n in saved.tracks if n not in tracks], **survey(files)}
    if before:
        report["versusOld"] = {"project": str(before.path), **versus(before, saved, old_files, files)}
    if targets:
        snapshots: dict[str, object] = {"tracks": voices}
        for kind, target in targets.items():
            with target.open("xb") as stream:
                stream.write(tables[kind])
            snapshots[kind] = {"path": str(target), "sha256": digest(target)}
        report["capture"] = snapshots
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pid_file", type=Path, help="tools.host start 写下的 PIDFILE")
    parser.add_argument("project", type=Path)
    parser.add_argument("folder", type=Path, help="导出目录，不存在时新建")
    parser.add_argument("name", help="导出文件名前缀，目录里不能已有同名文件")
    parser.add_argument("--save", action="store_true", help="先把宿主里正打开的工程另存为 project")
    parser.add_argument("--capture", type=Path, metavar="PREFIX", help="从同一导出宿主采集 PREFIX.groups.json 和 PREFIX.phones.json")
    parser.add_argument("--old", type=Path, help="改动前的工程")
    parser.add_argument("--old-audio", nargs=2, metavar=("目录", "文件名"), help="改动前的导出，须与 --old 同版")
    parser.add_argument("--log", type=Path, help="宿主调用日志，默认写在 PIDFILE 旁")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    if bool(args.old) != bool(args.old_audio):
        parser.error("--old 和 --old-audio 需要一起给出")
    if args.output and args.output.exists():
        parser.error(f"{args.output} 已存在")
    try:
        log = args.log or args.pid_file.with_suffix(".calls.jsonl")
        if args.capture:
            capture_paths(args.capture, log, args.output)
            if args.output and log.resolve() == args.output.resolve():
                raise ValueError("日志与报告不能重名")
        session = Session(args.pid_file, log)
        report = deliver(session, args.project, args.folder, args.name, save=args.save, old=args.old, capture=args.capture,
                         old_audio=(Path(args.old_audio[0]), args.old_audio[1]) if args.old_audio else None)
        write(report, args.output)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"核对未完成：{exc}\n")


if __name__ == "__main__":
    main()
