"""Validate one SV2 export against its saved project without importing an audio runtime."""

from hashlib import sha256
from typing import NamedTuple
from pathlib import Path

from tools.json_records import require
from tools.phrase_audio import FLOAT, PCM, wav_layout
from tools.production_files import check_blind_asset, check_states, digest, file_states, identity, local, report_path
from tools.project_clock import finite_seconds, sample_index, seconds
from tools.project_diff import Project
from tools.render_capture import check_capture_phones, check_capture_score

FORMATS = {(PCM, 16): "PCM_16", (PCM, 24): "PCM_24", (FLOAT, 32): "FLOAT"}


class RenderBatch(NamedTuple):
    paths: dict[str, Path]
    metadata: dict
    voices: frozenset[str]
    states: dict


def wav(path: Path):
    with path.open("rb") as stream:
        (kind, channels, rate, bits), size = wav_layout(stream, exact_bits=True)
        fmt = FORMATS.get((kind, bits))
        require(fmt and channels in (1, 2) and rate > 0, f"{path.name} 不支持的 WAV 布局")
        frame = channels * bits // 8
        require(size and not size % frame and stream.tell() + size <= path.stat().st_size,
                f"{path.name} WAV 数据不完整")
        audio = sha256()
        remaining = size
        while remaining:
            chunk = stream.read(min(remaining, 1024 * 1024))
            require(chunk, f"{path.name} WAV 数据被截断")
            audio.update(chunk)
            remaining -= len(chunk)
    return {"sampleRate": rate, "channels": channels, "format": fmt,
            "frames": size // frame, "sha256": digest(path), "audioSha256": audio.hexdigest()}


def _asset(root, original_root, name):
    # An archived song can have the original absolute paths in its signed
    # reports. Rebase the entire tree, never read back through the original.
    path = Path(name)
    if path.is_absolute():
        require(path.is_relative_to(original_root), "导出材料不在同一歌曲目录")
        path = path.relative_to(original_root)
    path = local(root, str(path))
    check_blind_asset(path)
    return path


def _capture(report, project, saved, voices, asset, records, duration):
    entry = report["capture"]
    tables = []
    for key in ("groups", "phones"):
        row = entry[key]
        path = asset(row["path"])
        require(row["sha256"] == records.digest(path), f"{key} 采集表内容变化")
        tables.append(records.read(path))
    data, timing = tables
    require(asset(data["path"]) == project, "采集的工程与导出工程不符")
    require(sorted(voices) == sorted(entry["tracks"]) and set(voices) <= report["files"].keys(),
            "采集声部与实际导出不符")
    capture = check_capture_score(saved, voices, data)
    syllables = check_capture_phones(data, timing, capture=capture, duration=duration)
    # A first consonant may precede zero. The whole audible track cannot be
    # verified by a table whose every sounding phone fell outside the render.
    for track in voices:
        require(any(max(a, 0) < min(b, duration)
                    for word in syllables.get(track, {}).values() for _, a, b in word.phones),
                f"{track} 整轨没有落在导出范围内的合成音素")


def check_duration(files, window):
    start, end = map(seconds, window)
    mix = files["mix"]
    rate = mix["sampleRate"]
    require(start < end <= mix["frames"] / rate and sample_index(start, 0, rate) < sample_index(end, 0, rate),
            "复核窗口不足一个采样或超出实际导出帧数")


def _source_root(root, original, project, archived):
    original_root = root
    if original.is_absolute() and not original.is_relative_to(root):
        require(archived, "导出工程越出制作目录")
        relative = project.relative_to(root)
        require(len(original.parents) >= len(relative.parts), "保全目录中的工程路径不对应")
        original_root = original.parents[len(relative.parts) - 1]
        require(original_root.name and original == original_root / relative,
                "不是当前整合工程的导出")
    return original_root


def verified_batch(root, path, project, records, *, archived=False):
    """One read of the same saved batch across takes, lock, review notes and handoff."""
    key = (root, path, project, archived)
    if key not in records.batches:
        before = file_states([path])
        batch = verify_render(root, records.read(path), project, records, archived=archived)
        records.batches[key] = batch, before | batch.states
    batch, states = records.batches[key]
    check_states(states)
    return batch


def verify_render(root, report, project, records, *, window=None, archived=False):
    """Resolve the complete batch locally. File length comes from WAV frames, not rounded text."""
    original = Path(report["project"])
    original_root = _source_root(root, original, project, archived)

    def asset(name):
        return _asset(root, original_root, name)

    require(asset(original) == project, "不是当前整合工程的导出")
    binding = report.get("binding")
    require(isinstance(binding, dict) and seconds(binding["origin"]) == 0 and binding["project"] == records.digest(project),
            "缺少同版工程与零点依据；旧报告只能参考，正式交接需重导")
    rows = report["files"]
    require("mix" in rows and len(rows) > 1 and not rows.keys() & set(report["silencedTracks"]),
            "需总混及未静音的实际分轨")
    require(rows.keys() == binding["files"].keys(), "导出内容标识与清单不符")
    paths = {name: asset(row["path"]) for name, row in rows.items()}
    sources = [project, *paths.values()]
    if "capture" in report:
        sources.extend(asset(report["capture"][key]["path"]) for key in ("groups", "phones"))
    before = file_states(sources)
    saved = Project(project)
    audible = set(saved.audible())
    require(audible | {"mix"} == rows.keys(), "工程实际出声轨道与导出不符")
    voices = frozenset(n for n in audible if not saved.tracks[n]["mainRef"]["isInstrumental"])
    files, seen = {}, set()
    for name, row in rows.items():
        path = paths[name]
        info = wav(path)
        require(info["sha256"] == binding["files"][name], f"{name} 导出后内容变化")
        require(info["sampleRate"] == 48000 and info["format"] == "FLOAT" and info["channels"] == 2
                and row["bytes"] == path.stat().st_size and row["seconds"] == round(info["frames"] / 48000, 3)
                and all(row[key] == info[key] for key in ("sampleRate", "format", "channels")),
                f"{name} 与整批 48 kHz 双声道浮点导出不符")
        require(identity(path) not in seen, f"{name} 重复引用同一音频")
        seen.add(identity(path))
        require(row["peakDb"] is not None, f"{name} 整轨静音")
        finite_seconds(row["peakDb"])
        require(seconds(row["peakAt"]) <= row["seconds"] and type(row["overFullScale"]) is int
                and 0 <= row["overFullScale"] <= info["frames"], f"{name} 峰值位置或超零计数异常")
        files[name] = {**info, "path": str(path.relative_to(root)), "peakDb": row["peakDb"],
                       "peakAt": row["peakAt"], "overFullScale": row["overFullScale"]}
    require(len({r["frames"] for r in files.values()}) == 1, "分轨与总混帧数不一")
    if window is not None:
        check_duration(files, window)
    if "capture" in report:
        mix = files["mix"]
        _capture(report, project, saved, voices, asset, records, mix["frames"]/mix["sampleRate"])
    check_states(before)
    return RenderBatch(paths, files, voices, before)


def _check_comparison(root, report, current, project, take, interval, tracks, records, archived):
    """The selected file and the comparison with its baseline are separate facts."""
    old = report.get("versusOld")
    if old is None:
        return False
    original = Path(old["project"])
    origin = _source_root(root, original, project, archived)

    def asset(name):
        return _asset(root, origin, name)

    require(asset(original) == project, "对照工程不是本次基线")
    if "projectSha256" not in old:
        return False
    require(old["projectSha256"] == records.digest(project) and seconds(old["origin"]) == 0, "对照工程或零点不符")
    if old["source"] != "deliver":
        for track, entry in old["files"].items():
            require(entry["sha256"] == records.digest(asset(entry["path"])), f"{track} 对照文件已变化")
        return False

    source = asset(old["report"]["path"])
    require(records.digest(source) == old["report"]["sha256"], "对照报告已变化")
    other = take(source, project)
    previous, before = other.paths, other.metadata
    paths, batch = current.paths, current.metadata
    voices = other.voices & current.voices
    require(voices and set(tracks) <= voices, "两批导出缺共同目标人声，不能用伴奏代替人声对照")
    if interval is not None:
        check_duration(before, interval)
    common = paths.keys() & previous.keys()
    require(common == old["files"].keys() == old["soundChanges"].keys()
            and set(old["notCompared"]) == paths.keys() - common, "缺少目标声部或共同分轨的实际对照")
    require({identity(p) for p in paths.values()}.isdisjoint(map(identity, previous.values())),
            "两版引用同一导出文件，不能作为独立对照")
    for name in common:
        entry = old["files"][name]
        require(asset(entry["path"]) == previous[name] and entry["sha256"] == before[name]["sha256"],
                f"{name} 对照文件不符")
        a, b = before[name]["frames"], batch[name]["frames"]
        require(old["soundChanges"][name]["coverage"] == dict(
            sampleRate=batch[name]["sampleRate"], frames={"A": a, "B": b}, commonFrames=min(a, b)),
            f"{name} 共有帧数与实际对照不符")
    return True


def _json_object(path):
    # Older evidence can be plain text. Do not rely on the suffix or a fixed
    # prefix length to decide whether a signed JSON report should be checked.
    with path.open("rb") as source:
        chunk = source.read(4096).removeprefix(b"\xef\xbb\xbf")
        while chunk and not chunk.strip():
            chunk = source.read(4096)
        return chunk.lstrip().startswith(b"{")


def material_status(root, uses, projects, records, *, archived=False):
    """Check each use, including rejected B, without changing historical keys."""
    def take(path, project):
        return verified_batch(root, path, project, records, archived=archived)

    companions = {identity(p) for p in root.glob("*.observations.json") if p.is_file() and not p.is_symlink()}
    verified, declared, failed = set(), set(), set()
    unverified_comparisons, issues = set(), []
    for name, version, interval, baseline, tracks in uses:
        try:
            path = report_path(root, name)
            require(not path.name.casefold().endswith(".observations.json") and identity(path) not in companions,
                    "听审和反馈旁注不能作为测量或技术报告")
            data = records.read(path) if _json_object(path) else None
            if not isinstance(data, dict) or not (
                    "mixMinusStems" in data or "silencedTracks" in data or
                    "files" in data and ("project" in data or "binding" in data)):
                declared.add(name)
                continue
            batch = take(path, projects[version])
            if interval is not None:
                check_duration(batch.metadata, interval)
            require(batch.voices and set(tracks) <= batch.voices, "导出缺少目标人声，不能用伴奏代替")
            if baseline is not None and not _check_comparison(
                    root, data, batch, projects[baseline], take, interval, tracks, records, archived):
                unverified_comparisons.add(name)
            verified.add(name)
        except (OSError, KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError) as exc:
            failed.add(name)
            issues.append(f"{name} / {version} 材料不符：{exc}")
    return {"verified": sorted(verified - failed), "declared": sorted(declared),
            "unverified_comparisons": sorted(unverified_comparisons), "issues": list(dict.fromkeys(issues))}
