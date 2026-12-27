"""Read-only preflight for a saved, explicitly named production project.

The host, permission to edit, the musical scope and Save As are separate checks.
No production record is required for an ordinary song.
"""

import json
from pathlib import Path

from tools.json_records import require, revision, unique
from tools.performance import pending_freeze, protections
from tools.production import check_edit, production, projects
from tools.production_files import RoundFiles, check_states, file_state, file_states, identity, local

LOCK_DIR = "05_VocalLock"
OUTPUT = Path(__file__).resolve().parents[1] / "output"


class _EditFiles(RoundFiles):
    """Catch a replacement while validating, including a nested Take or an old lock."""

    def __init__(self, target, copy_of):
        super().__init__()
        self.before = file_states([target, copy_of])
        self.saved = {}

    def _observe(self, path):
        if path not in self.before:
            self.before[path] = file_state(path)

    def read(self, path):
        self._observe(path)
        return super().read(path)

    def digest(self, path):
        self._observe(path)
        return super().digest(path)

    def save_as_identity(self, path):
        self._observe(path)
        if path not in self.saved:
            self.saved[path] = _save_as_identity(path)
        return self.saved[path]


def _marked(folder):
    return any((folder / name).exists() for name in ("production.json", "studio.json", "VOCAL_LOCK.md", LOCK_DIR))


def _song_root(folder):
    """Bound the walk by path, without reading unrelated ancestor directories."""
    require(folder.name and folder not in (OUTPUT.parent, OUTPUT), "请使用单首歌的制作目录")
    if folder.is_relative_to(OUTPUT):
        return OUTPUT / folder.relative_to(OUTPUT).parts[0]
    for parent in folder.parents:
        if parent.name.casefold() == "output":
            return parent / folder.relative_to(parent).parts[0]
    # An exported song may keep its working index in an arbitrarily named
    # folder. Check only the immediate parent for production markers.
    parent = folder.parent
    if parent.name and parent != OUTPUT.parent and (
            folder.name.casefold() in {"projects", "takes", "03_recording", "04_vocalediting"}
            or _marked(parent) or next(parent.glob("production.*.json"), None)):
        return parent
    return folder


def _indexes(root, index, records):
    """Only this directory's JSON and its explicit studio/rework links.

    An old or broken lock is still a reason to protect files. Never use a
    sibling's keys as permission or require it to pass a new approval review.
    """
    if root != index.parent and index.is_relative_to(root):
        require(not _marked(root), f"上级目录已有制作或定稿记录，请从歌曲目录核对：{root}")
    pending = [p for p in root.iterdir() if p.suffix.casefold() == ".json" and not p.is_dir()]
    if root == index.parent:
        pending.append(index)
    seen = set()
    while pending:
        path = pending.pop().resolve(strict=True)
        require(path.parent == root, f"制作索引需在同一歌曲目录：{path}")
        if path in seen:
            continue
        seen.add(path)
        try:
            doc = records.read(path)
        except (OSError, ValueError) as exc:
            raise ValueError(f"无法排除同目录的制作记录 {path.name}：{exc}") from exc
        if not isinstance(doc, dict):
            continue
        if "production" in doc and (len(doc) == 1 or "session" in doc):
            pending.append(local(root, doc["production"]))
        if not ({"main", "brief"} <= doc.keys() or
                "lock" in doc and ("projects" in doc or path.name.casefold().startswith("production."))):
            continue
        if "rework" in doc:
            pending.append(local(root, doc["rework"]["from"]))
        yield path, doc


def _archived(root, declared, resolved):
    return (LOCK_DIR.casefold() in {p.casefold() for p in declared.parts + resolved.parts}
            or resolved.is_relative_to((root / LOCK_DIR).resolve()))


def _target(root, target):
    path = local(root, str(target.absolute()))
    require(path.suffix.casefold() == ".svp", "写前目标需要已保存的 .svp 工程")
    require(not _archived(root, target.absolute(), path), "保全目录不可作为写入目标")
    require(target.absolute() == path and path.stat().st_nlink == 1,
            "实际目标是链接、联接点或存在同一文件别名，请用独立工作副本")
    return path


def _save_as_identity(path):
    """Match Save As rewrites (docs/sv-lua-api.md), never replace a lock key.

    Preserve every track in file order, even when Project cannot pair tracks
    by name. Keep all note and library IDs and compare actual media paths.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig").rstrip("\0"), object_pairs_hook=unique)
        if not isinstance(data, dict) or not {"library", "tracks", "time"} <= data.keys():
            return None
        for track in data["tracks"]:
            group, main = track["mainGroup"], track["mainRef"]
            if not group["notes"] and group["uuid"] == main["groupID"]:
                del group["uuid"], main["groupID"]
            main.pop("uuid", None)
            for ref in (main, *track["groups"]):
                ref.pop("timestampLMR", None)
                ref.pop("timestampLRSR", None)
                audio = ref.get("audio") or {}
                if audio.get("filename"):
                    audio["filename"] = str((path.parent / audio["filename"]).resolve())
        return revision(data)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError):
        # Legacy opaque files retain their path, file identity and byte checks.
        return None


def _protect(index, records, files, target, version, base):
    root = index.parent
    song = _song_root(root)
    current = records.read(index)
    parent_base = base if "rework" in current else None
    target_id = identity(target)
    if parent_base is not None:
        require(target_id != identity(files[parent_base]), "原定稿不得就地改动，另存独立工作副本后用 --copy-of 核验")
    # A sibling lock can sit above the selected index, or below it next to
    # the actual project. Each index owns its own relative paths.
    folders = {d for path in (target, files[version], files[base]) for d in path.parents if d.is_relative_to(song)}
    locked, finals = {}, {}
    for folder in sorted(folders):
        has_lock = False
        for other, doc in _indexes(folder, index, records):
            if other == index:
                continue
            try:
                paths = projects(folder, doc.get("projects", {}))
            except (OSError, ValueError) as exc:
                raise ValueError(f"请核实另一制作索引 {other} 的工程：{exc}") from exc
            require(all(identity(p) != target_id for p in paths.values()),
                    f"实际目标也登记在另一制作索引 {other}，不得就地改动")
            if "lock" not in doc:
                continue
            has_lock = True
            require(paths, f"另一制作索引 {other} 有定稿记录但缺少工程")
            for path in paths.values():
                locked[records.digest(path)] = other
            final = doc["lock"].get("version") if isinstance(doc["lock"], dict) else None
            if isinstance(final, str) and final in paths:
                finals[paths[final]] = other
        require(has_lock or not (folder / "VOCAL_LOCK.md").exists(),
                f"{folder} 有 VOCAL_LOCK.md 但缺少对应定稿索引，请核实")
    for key, path in files.items():
        # production.rework already authenticated the exact parent, current
        # version, path and scope. Only this one read-only link may be shared.
        if key == parent_base:
            continue
        require(not _archived(root, root / current["projects"][key], path), "保全副本不能作为另轮工程")
        if locked and (owner := locked.get(records.digest(path))):
            raise ValueError(f"{key} 复用已锁轮次 {owner.name} 的工程，需核实返工来源")
    if locked and (owner := locked.get(records.digest(target))):
        require(version == parent_base and records.digest(target) == records.digest(files[version]),
                f"工作副本复用了已锁轮次 {owner.name} 的其他工程")
    # Don't parse every historical project. Only compare locked endpoints to
    # the current chain's source and target, excluding the authenticated parent.
    endpoints = {files[key] for key in (version, base) if key != parent_base}
    if version != parent_base:
        endpoints.add(target)
    if endpoints and finals:
        saved = {key: owner for path, owner in finals.items() if (key := records.save_as_identity(path))}
        for path in endpoints:
            if saved and (owner := saved.get(records.save_as_identity(path))):
                raise ValueError(f"{path} 与已锁轮次 {owner} 的定稿仅有另存差异，需核实返工来源")


def _score_edits(plan, temporary=()):
    # Combine explicit guards before expanding aliases, just as for a trial.
    guards = dict(plan, frozen=sorted(set(plan["frozen"]).union(temporary)))
    blocked, _ = protections(guards, set(plan["modes"]))
    return sorted(set(plan.get("score_edits", ())) - blocked)


def check_target(index: Path, *, target: Path | None = None, copy_of: Path | None = None,
                 take: str | None = None):
    """Review a round and, when supplied, the actual current host file."""
    index = index.resolve(strict=True)
    root = index.parent
    if target is not None:
        path = _target(root, target)
        records = _EditFiles(path, copy_of)
    else:
        records = RoundFiles()
    state = production(index, records=records)
    check_edit(state)
    if target is None:
        require(copy_of is None and take is None, "--copy-of 和 --take 需要 --target")
        state["edit_check"] = dict(kind="round_only", target=None,
                                   note="仅查本轮状态，未核实实际工程。写前请加 --target")
        return state

    doc = records.read(index)
    require("current_project" in state, "请先登记本轮已保存的基线工程")
    performance = doc["main"]
    if take is not None:
        performance = next((t["performance"] for t in doc.get("takes", []) if t["id"] == take), None)
        require(performance is not None, "指定的 Take 不存在")
    plan = records.read(local(root, performance))
    version = state["current_version"] if take is None else state["sources"][take]["version"]
    files = projects(root, doc["projects"])
    source = files[version]
    _protect(index, records, files, path, version, state["sources"]["BASE"]["version"])

    kind = "current_project"
    if copy_of is None:
        require(path == source, f"目标与当前选定工程 {version} {source} 不符，刚另存的副本需加 --copy-of")
    else:
        require(copy_of.resolve(strict=True) == source, f"副本来源与本链选定工程 {version} {source} 不符")
        require(path not in files.values() and identity(path) != identity(source),
                "工作副本必须另存为独立且尚未登记的新文件")
        kind = "working_copy"
        # Identical bytes in a different folder can still point to different media.
        if path.parent != source.parent or records.digest(path) != records.digest(source):
            expected = records.save_as_identity(source)
            require(expected and expected == records.save_as_identity(path),
                    "工作副本与选定来源存在工程差异或无法核实，请先核对另存结果")
    limits = {entry["id"]: entry for entry in state["effective_scope"]}
    scope = [{**entry, **limits[entry["id"]]} for entry in plan["scope"]]
    pending = {r["id"]: sorted(values) for r in scope if (values := pending_freeze(plan, r["id"]))}
    chain_edits = _score_edits(plan)
    trial_edits = {pid: _score_edits(plan, temporary) for pid, temporary in pending.items()}
    state["edit_check"] = dict(kind=kind, target=str(path), source=str(source), version=version, take=take,
                               performance=performance, scope=scope, frozen=plan["frozen"], trial_frozen=pending,
                               chain_score_edits=chain_edits, trial_score_edits=trial_edits,
                               score_edits=sorted(set(chain_edits).intersection(*trial_edits.values())),
                               source_sha256=records.digest(source), target_sha256=records.digest(path),
                               note="chain_score_edits 为整链长期例外，trial_score_edits 逐句扣除临时冻结，score_edits 取交集。"
                                    "只核对磁盘文件。另核用户授权、宿主当前路径和未保存状态。修改后另存新文件")
    check_states(records.before)
    return state
