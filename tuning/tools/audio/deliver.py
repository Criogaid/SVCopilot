"""交付前的一次性核对：重开工程，从零合成并导出全部出声的轨和总混，再报告文件、峰值和相对旧版的变化。

在 tuning/ 里用 .venv 运行，宿主先用 tools.host start PIDFILE 启动：
  .venv/Scripts/python.exe -X utf8 -m tools.audio.deliver PIDFILE 工程.svp 导出目录 文件名
  加 --save          先把宿主里正打开的工程另存为 工程.svp
  加 --capture 前缀  在实际导出宿主中同步记录人声分组、计算音高和音素边界
  加 --old 旧工程.svp --old-report 旧版.deliver.json   核对同版导出后比较工程与声音变化
  加 --old-root 歌曲目录   用于旧工程和报告放在同一子目录、旧分轨或采集表在其他子目录的情况
  只有旧音频时，可把 --old-report 换成 --old-audio 旧导出目录 旧文件名，版本和零点由调用者确认

宿主把合成结果按工程编号缓存在磁盘上，另存的版本共用一份，重开和重启都沿用，个别句子因此会留着改动途中的
唱法。导出另起一个宿主来做：工作宿主开着这个工程时，它用不了那份缓存，会全部重新合成，得到的就是别人打开这份
文件听到的声音。导出完关闭它，工作宿主照常运行。

media 仅记录宿主列出的原始素材路径，不另读素材或验证其版本。binding.files 核对实际导出的音频。
只报告事实，不判断好坏。导出失败、伴奏丢失或文件损坏时报错退出。
"""

import argparse
import math
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from tools import host
from tools.audio.changes import compare_windows
from tools.audio.common import RATE, db, load, write
from tools.json_records import read
from tools.project_clock import sample_index
from tools.project_diff import Project, diff
from tools.production_files import RoundFiles, check_states, digest, file_states, identity, local
from tools.render_capture import check_capture_phones, check_capture_score
from tools.render_evidence import verify_render
from tools.session import LOG_SUFFIXES, MIX, Session, error_text, export_label, export_labels

# 改一个字时，宿主常把前后一两秒一起重新合成。
MARGIN = 2.0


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
    """按宿主的文件名规则列出同一前缀的 WAV，不能把无法读取的目录视为空目录。"""
    prefix = export_label(name) + "_"
    result = {}
    try:
        entries = sorted(folder.iterdir())
    except FileNotFoundError:
        return {}  # 新导出目录可以尚未创建。
    for path in entries:
        stem = export_label(path.stem)
        if path.suffix.casefold() != ".wav" or not stem.startswith(prefix):
            continue
        label = stem[len(prefix):]
        if label in result:
            raise ValueError(f"导出文件名无法区分：{result[label]} 和 {path}")
        result[label] = path
    return result


def old_exports(project: Project, audio: tuple[Path, str] | None, report: Path | None, states: dict,
                root: Path | None = None):
    """按旧工程的实际轨名定位。只有同版导出报告能证明文件和工程的对应关系。"""
    records = RoundFiles()
    source = {"project": str(project.path), "projectSha256": records.digest(project.path), "origin": 0}
    if report is not None:
        assert root is not None
        report = report.resolve(strict=True)
        previous = records.read(report)
        # Keep the same inputs fixed beyond verify_render(), until the end of the new render.
        inputs = list(previous["files"].values())
        if "capture" in previous:
            inputs.extend(previous["capture"][key] for key in ("groups", "phones"))
        states.update(file_states(local(root, row["path"]) for row in inputs))
        batch = verify_render(root, previous, project.path, records)
        files, details = batch.paths, batch.metadata
        hashes = {k: v["sha256"] for k, v in details.items()}
        source.update(source="deliver", report={"path": str(report), "sha256": records.digest(report)})
    else:
        assert audio is not None
        folder, prefix = audio
        labels = export_labels(project.audible())
        files = {labels[k]: p.resolve(strict=True) for k, p in exported(folder, prefix).items() if k in labels}
        if not files:
            raise ValueError(f"{folder} 里没有与旧工程对应的 {prefix}_*.wav")
        if len({identity(p) for p in files.values()}) != len(files):
            raise ValueError("旧分轨与总混不能指向同一份文件")
        states.update(file_states(files.values()))
        for path in files.values():
            try:
                info = sf.info(path)
            except (OSError, RuntimeError) as exc:
                raise ValueError(f"无法读取旧版音频 {path}：{exc}") from exc
            if info.samplerate != RATE or info.channels not in (1, 2) or not info.frames:
                raise ValueError(f"{path} 需采样率 {RATE} Hz 且含有单声道或双声道采样")
        hashes = {k: records.digest(p) for k, p in files.items()}
        source.update(source="declared", basis="旧音频与工程的对应关系和工程零点由调用者声明，未核对旧版导出报告")
    source["files"] = {k: {"path": str(p), "sha256": hashes[k]} for k, p in files.items()}
    return files, source


def overlaps(a: list[float], b: list[float], margin: float) -> bool:
    return a[0] < b[1] + margin and a[1] > b[0] - margin


def explain(edits: list[dict], sound: dict[str, dict], *, incomplete=None, hits=None) -> list[dict[str, object]]:
    """标出邻近改动。只有整段都有两版分轨时，才能判断该处未检出变化。"""
    for name, result in sound.items():
        for row in result["changes"]:
            row["edits"] = [
                f"{e['group'] or e['track']}: {', '.join(fields)}" for e in edits if name in (e["track"], MIX)
                and (fields := [f for f, spans in e["fields"].items()
                                if any(overlaps(s, [row["start"], row["end"]], MARGIN) for s in spans)])]
    silent, partial, absent = [], [], []
    for e in edits:
        heard = sound.get(e["track"])
        # Direct calls with a list of change windows predate frame metadata.
        end, period = float("inf"), 0.
        counts = heard.get("coverage") if heard is not None else None
        if counts:
            end = counts["commonFrames"] / counts["sampleRate"]
            period = 1 / counts["sampleRate"]
        for field, spans in e["fields"].items():
            missing, cut, outside = [], [], []
            for span in spans:
                a, b = span
                # Point controls have a position. A positive duration shorter
                # than one sample cannot support a no-change claim.
                if (heard is None or a >= end or b <= 0 and a < 0
                        or a == b and counts and sample_index(a, 0, counts["sampleRate"]) >= counts["commonFrames"]
                        or a < b and b - a + math.ulp(a) + math.ulp(b) < period):
                    outside.append(span)
                elif a < 0 or b > end:
                    cut.append(span)
                elif hits is not None:
                    if (a, b) not in hits[e["track"]]:
                        missing.append(span)
                elif not any(r["start"] <= a < r["end"] if a == b else overlaps(span, [r["start"], r["end"]], 0)
                             for r in heard["changes"]):
                    missing.append(span)
            for items, result in ((missing, silent), (cut, partial), (outside, absent)):
                if items:
                    result.append({"track": e["track"], "group": e["group"], "field": field, "spans": items})
    if incomplete is not None:
        incomplete.update(editsPartiallyCompared=partial, editsNotCompared=absent)
    return silent


def versus(old: Project, new: Project, old_files: dict[str, Path], files: dict[str, Path]) -> dict[str, object]:
    changes = diff(old, new, exact=True)
    sound, hits, uncompared = {}, {}, []
    for name, path in files.items():
        before = old_files.get(name)
        if before is None:
            uncompared.append(name)
            continue
        a, b = sf.info(before), sf.info(path)
        if a.samplerate != b.samplerate:
            raise ValueError(f"{before} 与 {path} 的采样率不同，无法逐采样比较")
        windows = {tuple(s) for e in changes["edits"] if e["track"] == name for spans in e["fields"].values()
                   for s in spans}
        sound[name], hits[name] = compare_windows(load(before), load(path), -80.0, 0.25, [], windows)
        sound[name]["coverage"] = {"sampleRate": a.samplerate, "frames": {"A": a.frames, "B": b.frames},
                                   "commonFrames": min(a.frames, b.frames)}
    result = {"projectChanges": changes, "soundChanges": sound, "notCompared": uncompared}
    result["editsWithoutSoundChange"] = explain(changes["edits"], sound, incomplete=result, hits=hits)
    return result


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
    with TemporaryDirectory() as tmp:
        groups, phones = exporter.capture(voices, Path(tmp) / "export")
        data, timing = read(groups), read(phones)
        if Path(data["path"]).resolve() != project.path:
            raise ValueError("采集的工程或分组与导出工程不符")
        capture = check_capture_score(project, voices, data)
        check_capture_phones(data, timing, capture=capture)
        return {"groups": groups.read_bytes(), "phones": phones.read_bytes()}


def deliver(session: Session, project: Path, folder: Path, name: str, *, save: bool,
            old: Path | None, old_audio: tuple[Path, str] | None = None, old_report: Path | None = None,
            old_root: Path | None = None, capture: Path | None = None) -> dict[str, object]:
    if (old_audio is not None) + (old_report is not None) != int(old is not None):
        raise ValueError("--old 需要配合 --old-report 或 --old-audio，二选一")
    if old_report is not None and old is not None:
        # Only caller-specified paths can establish the song boundary.
        pair = old.resolve(strict=True), old_report.resolve(strict=True)
        old_root = (old_root.resolve(strict=True) if old_root is not None else
                    Path(os.path.commonpath([p.parent for p in pair])))
        if old_root == old_root.parent or not old_root.is_dir() or not all(p.is_relative_to(old_root) for p in pair):
            raise ValueError("--old-root 需要是包含旧工程和旧报告的歌曲目录")
    elif old_root is not None:
        raise ValueError("--old-root 需要 --old-report")
    project, folder = project.resolve(), folder.resolve()
    targets = capture_paths(capture, session.log) if capture is not None else {}
    states = file_states((old, old_report))
    before = Project(old) if old else None
    if before:
        old_files, old_source = old_exports(before, old_audio, old_report, states, old_root)
    log = session.log.resolve()
    if any(log == p.resolve() or log.exists() and p.exists() and log.samefile(p) for p in (project, *states)):
        raise ValueError("日志不能指向工程、旧音频、旧导出报告或采集表")
    if exists := exported(folder, name):
        raise FileExistsError(f"导出目录已有同名文件：{next(iter(exists.values()))}")
    check_states(states)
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
    export_labels(tracks)  # 在采集、启动导出宿主和创建目录之前排除文件名冲突。
    silenced = [n for n in saved.tracks if n not in tracks]
    if MIX in silenced:
        raise ValueError("未出声的 mix 轨无法与报告中的总混区分")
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
    states.update(file_states(files.values()))
    report: dict[str, object] = {
        "project": str(project), "opened": {k: v for k, v in opened.items() if k != "path"},
        "media": media, "mediaBinding": "path-only",
        "binding": {"origin": 0, "project": saved_hash,
                    "files": {name: digest(path) for name, path in files.items()}},
        "silencedTracks": silenced, **survey(files)}
    if before:
        comparison = versus(before, saved, old_files, files)
        old_source["files"] = {k: v for k, v in old_source["files"].items() if k in files}
        report["versusOld"] = {**old_source, **comparison}
    check_states(states)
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
    parser.add_argument("--old-root", type=Path,
                        help="旧版材料所在的歌曲目录，默认取 --old 与 --old-report 的最近共同目录")
    previous = parser.add_mutually_exclusive_group()
    previous.add_argument("--old-report", type=Path, help="同一歌曲目录中的旧版 deliver 报告，核对工程、零点与分轨")
    previous.add_argument("--old-audio", nargs=2, metavar=("目录", "文件名"),
                          help="仅凭文件名选取旧音频，由调用者确认与 --old 同版且从工程零点开始")
    parser.add_argument("--log", type=Path, help=f"独立的宿主调用日志（{'、'.join(LOG_SUFFIXES)}），默认写在 PIDFILE 旁")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    if bool(args.old) != bool(args.old_audio or args.old_report):
        parser.error("--old 需要配合 --old-report 或 --old-audio，二选一")
    if args.old_root and not args.old_report:
        parser.error("--old-root 需要 --old-report")
    if args.output and args.output.exists():
        parser.error(f"{args.output} 已存在")
    try:
        log = args.log or args.pid_file.with_suffix(".calls.jsonl")
        if args.output and log.resolve() == args.output.resolve():
            raise ValueError("日志与报告不能重名")
        if args.capture:
            capture_paths(args.capture, log, args.output)
        session = Session(args.pid_file, log)
        report = deliver(session, args.project, args.folder, args.name, save=args.save, old=args.old, capture=args.capture,
                         old_report=args.old_report, old_root=args.old_root,
                         old_audio=(Path(args.old_audio[0]), args.old_audio[1]) if args.old_audio else None)
        write(report, args.output)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        parser.exit(1, f"核对未完成：{error_text(exc)}\n")


if __name__ == "__main__":
    main()
