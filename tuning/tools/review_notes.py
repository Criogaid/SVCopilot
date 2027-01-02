"""Read supplementary listening and feedback without editing or re-signing a production."""

from pathlib import Path

from tools.json_records import fields, read, require, revision, text
from tools.performance import window
from tools.production_files import RoundFiles, archived_lock, local, report_path
from tools.project_clock import TIME_EPS, finite_seconds, sample_index
from tools.render_evidence import verified_batch, wav


def _subject(index, records, version, source):
    root = index.parent
    doc = records.read(index)
    require(text(version) in doc["projects"], "没有登记该工程版本")
    name = doc["projects"][version]
    project = local(root, name)
    identity = [index.name, version, name, records.digest(project)]
    spans, basis = {}, "project"
    if source is not None:
        if "render" in source:
            fields(source, ("render",))
            path = report_path(root, source["render"])
            files = verified_batch(root, path, project, records, archived=archived_lock(root, doc)).metadata
            spans = {track: (0, row) for track, row in files.items()}
            basis = "render"
        else:
            fields(source, ("audio", "origin", "track"))
            path = report_path(root, source["audio"])
            spans[text(source["track"])] = finite_seconds(source["origin"]), wav(path)
            basis = "declared"
        identity.extend([source, records.digest(path)])
    return revision(identity), basis, spans


def template(index, records, version, source=None):
    """Output only a material identity. Never infer a listening, a quote or approval."""
    if source is not None:
        kind = "render" if "render" in source else "audio"
        relative = report_path(index.parent, source[kind]).relative_to(index.parent)
        source = {**source, kind: relative.as_posix()}
    key, _, _ = _subject(index, records, version, source)
    row = dict(version=version, key=key, feedback=[])
    if source is not None:
        row.update(source=source, heard=[])
    return row


def _validate(row, spans, heard):
    if heard:
        fields(row, ("listener", "track", "window", "question", "finding"))
        require(row["listener"] in ("model", "user"), "注明实际听者")
        text(row["question"])
        text(row["finding"])
    else:
        fields(row, ("quote",), ("track", "window"))
        text(row["quote"])
    track = text(row["track"]) if "track" in row else None
    if track and (heard or spans):
        require(track in spans, "没有对应的试听声部")
    if "window" not in row:
        return
    a, b = window(row["window"])
    if spans:
        origin, info = spans[track] if track else next(iter(spans.values()))
        rate = info["sampleRate"]
        require(origin - TIME_EPS <= a < b <= origin + info["frames"]/rate + TIME_EPS and
                sample_index(a, origin, rate) < sample_index(b, origin, rate), "记录越出实际音频范围或不足一帧")


def supplement(index: Path, state, records):
    """Read only this index's optional companion. A bad note never unlocks a take."""
    if records.history:
        return
    path = index.with_suffix(".observations.json")
    if not path.exists():
        return
    notes = state["observations"] = dict(file=path.name, heard=[], feedback=[], issues=[])
    try:
        entries = read(report_path(index.parent, path.name))
        require(isinstance(entries, list), "补充记录需按版本和材料列出")
    except (OSError, ValueError) as exc:
        notes["issues"].append(str(exc))
        return
    # A malformed source referenced only by a listening note cannot taint the
    # authoritative record fingerprint. Reuse only successfully checked batches.
    optional = RoundFiles()
    optional.batches = records.batches
    for i, entry in enumerate(entries, 1):
        try:
            fields(entry, ("version", "key"), ("feedback", "source", "heard"))
            version = text(entry["version"])
            key, basis, spans = _subject(index, optional, version, entry.get("source"))
            require(entry["key"] == key, "工程、版本或听审来源已变化")
            require(entry.get("feedback") or entry.get("heard"), "空模板，不记作听审或反馈")
            for kind in ("feedback", "heard"):
                rows = entry.get(kind, [])
                if not isinstance(rows, list):
                    notes["issues"].append(f"{i} / {version} / {kind} 须逐条列出")
                    continue
                for pos, row in enumerate(rows, 1):
                    try:
                        _validate(row, spans, kind == "heard")
                        notes[kind].append(dict(row, version=version, basis=basis, entry=i))
                    except (TypeError, ValueError, OverflowError) as exc:
                        notes["issues"].append(f"{i} / {version} / {kind} #{pos}：{exc}")
        except (OSError, KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError) as exc:
            notes["issues"].append(f"{i}：{exc}")
