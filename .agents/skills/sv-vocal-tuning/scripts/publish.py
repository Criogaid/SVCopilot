"""核对公开工程和试听。仅在明确指定本次预览标识后复制文件，不改写 SVP 内容。"""

import argparse
import json
import os
import shutil
import tempfile
import wave
from contextlib import ExitStack
from pathlib import Path

from progress import digest, inspect, key, read, require, unique


def fingerprint(path):
    require(not path.is_symlink(), f"不能替换符号链接 {path}")
    return digest(path) if path.exists() else None


def check_backing(source, target):
    data = json.loads(source.read_bytes().rstrip(b"\0").decode("utf-8-sig"), object_pairs_hook=unique)
    for track in data["tracks"]:
        for ref in [track["mainRef"], *track["groups"]]:
            if ref.get("audio") or ref.get("isInstrumental"):
                name = ref["audio"]["filename"]
                original = (source.parent / name).resolve(strict=True)
                require(original.is_file() and (target.parent / name).resolve(strict=True) == original,
                        "伴奏位置变化，请用宿主在目标目录另存新文件后重核")


def stage(path, stack, source=None, record=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".sv-", delete=False) as f:
        tmp = Path(f.name)
        stack.callback(tmp.unlink, missing_ok=True)
        if source is not None:
            with source.open("rb") as stream:
                shutil.copyfileobj(stream, f)
        else:
            f.write(json.dumps(record, ensure_ascii=False, indent=2).encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    return tmp


def install(tmp, path, previous):
    if previous is None:
        os.link(tmp, path)  # 首次发布不能替换已有文件。
    else:
        require(fingerprint(path) == previous, f"文件已变化，保留外部修改 {path}")
        os.replace(tmp, path)


def publish(job, target, apply=None):
    job = job.resolve(strict=True)
    require(target.suffix.lower() == ".svp" and target.parent.is_dir(), "在现有目录内指定公开 SVP")
    target = target.parent.resolve() / target.name
    files = {"project": target, "mix": target.with_suffix(".wav")}
    state = job.with_name(job.name + ".public.json")
    pending = job.with_name(job.name + ".pending.json")
    document = read(job)
    report = inspect(job)
    require(read(job) == document, "进度表已变化")
    source = {k: (job.parent / document[k]).resolve(strict=True) for k in files}
    require(set(files.values()).isdisjoint([*source.values(), (job.parent / document["baseline"]).resolve()]),
            "公开路径必须与工作文件和基线分离")
    check_backing(source["project"], target)
    desired = {k: report["files"][k] for k in files}
    previous = fingerprint(state)
    saved = read(state) if previous else {}
    if saved:
        require(Path(saved["target"]) == target, "公开路径与上次发布不一致")
    old = saved.get("files", {})
    new = dict(target=str(target), files=desired, key=report["key"])
    current = {k: fingerprint(p) for k, p in files.items()}
    intent = dict(previous=previous, next=new)
    checkpoint = fingerprint(pending)
    if checkpoint:
        interrupted = read(pending)
        require(interrupted["next"] == new and (saved == new or interrupted == intent),
                "上次发布未结束，请先核对原来的选定版和目标")
        intent = interrupted
    changed = [k for k in files if current[k] != old.get(k)
               and not (checkpoint and current[k] == desired[k])]
    status = ("external_change" if changed else "interrupted" if checkpoint else "current" if saved == new
              else "behind" if previous else "unpublished")
    preview = key(intent)
    if apply is None or status == "current":
        return dict(state=status, target=str(target), check=changed, preview=None if changed else preview)
    require(not changed and apply == preview, "目标或选定版已变化，请先保留外部修改并重新核对")
    from tools.host_session import host_processes
    require(not host_processes(), "请先核对已打开的宿主和未保存改动")
    with ExitStack() as stack:
        copies = {}
        for k, dst in files.items():
            if current[k] != desired[k]:
                copies[k] = stage(dst, stack, source=source[k])
                require(digest(copies[k]) == desired[k], "复制期间源文件发生变化")
        if not checkpoint:
            install(stage(pending, stack, record=intent), pending, None)
        for k, tmp in copies.items():
            require(not host_processes() and read(job) == document and read(pending) == intent,
                    "宿主或发布任务已变化")
            install(tmp, files[k], current[k])
        require(all(fingerprint(p) == desired[k] for k, p in files.items()), "工程与混音未同步")
        require(read(job) == document and all(digest(p) == desired[k] for k, p in source.items()),
                "工作版本已变化，请保留现场核对")
        if saved != new:
            install(stage(state, stack, record=new), state, previous)
        require(read(state) == new and read(pending) == intent, "发布记录已变化")
        pending.unlink()
    return dict(state="current", target=str(target), key=report["key"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--apply", help="仅在核对工程和原生混音后传入本次 preview")
    args = parser.parse_args()
    try:
        print(json.dumps(publish(args.job, args.target, args.apply), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError, EOFError, wave.Error) as exc:
        parser.error(str(exc))
