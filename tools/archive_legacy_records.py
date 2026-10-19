"""Quarantine inherited prose without deleting evidence or changing implementation.

Run once with --out docs/archive/<new-directory>. Original bytes, hashes and
the pre-archive working-tree diff are retained before documentation is replaced
with archive pointers. Instructions, skills and compliance text remain active
and are snapshotted, not rewritten. Existing output directories are refused.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          stdout=subprocess.PIPE).stdout


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    out = (ROOT / args.out).resolve()
    archive_root = (ROOT / "docs/archive").resolve()
    if not out.is_relative_to(archive_root) or out == archive_root:
        raise SystemExit("Output must be a NEW directory below docs/archive")
    if out.exists():
        raise SystemExit("Refusing existing output directory")

    # Enumerate first, including ignored local notes; exclude vendor and archives.
    records = set(ROOT.glob("*.md"))
    for folder in ("docs", ".agents", ".agent-tools", ".serena", "sdk", "adapter", "tools"):
        for path in (ROOT / folder).rglob("*.md"):
            rel = path.relative_to(ROOT)
            if "archive" not in rel.parts and "third_party" not in rel.parts:
                records.add(path)
    capture_inventory = []
    for path in sorted((ROOT / "captures").rglob("*")):
        if path.is_file():
            stat = path.stat()
            capture_inventory.append({"path": path.relative_to(ROOT).as_posix(),
                                      "bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns})

    baseline = []
    extensions = {".c", ".cpp", ".h", ".py", ".bat", ".def"}
    for folder in ("sdk", "adapter", "tools"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.is_file() and path.suffix in extensions and "__pycache__" not in path.parts:
                baseline.append({"path": path.relative_to(ROOT).as_posix(),
                                 "sha256": digest(path)})
    for filename in ("Synthesizer V Studio 2 Pro - Sample Project.svp",
                     "captures/synthv-unpacked-fixed.exe"):
        path = ROOT / filename
        if path.is_file():
            baseline.append({"path": filename, "sha256": digest(path)})

    status = git("status", "--porcelain=v1", "--untracked-files=all").decode("utf-8")
    diff = git("diff", "--binary", "HEAD")
    out.mkdir(parents=True, exist_ok=False)
    entries = []
    # Complete and verify EVERY copy before replacing any current document.
    for path in sorted(records):
        rel = path.relative_to(ROOT)
        target = out / "originals" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        original = path.read_bytes()
        target.write_bytes(original)
        sha = hashlib.sha256(original).hexdigest()
        if digest(target) != sha:
            raise RuntimeError(f"Archive verification failed: {rel}")
        replace = rel.parts[0] == "docs" or rel.as_posix() == "README.md"
        entries.append({"path": rel.as_posix(), "archive": target.relative_to(ROOT).as_posix(),
                        "sha256": sha, "bytes": len(original),
                        "disposition": "archived_with_pointer" if replace else "snapshot_retained_active"})
    (out / "working-tree-before.patch").write_bytes(diff)
    (out / "working-tree-before.txt").write_text(status, encoding="utf-8")
    manifest = {"created_utc": datetime.now(timezone.utc).isoformat(),
                "head": git("rev-parse", "HEAD").decode().strip(),
                "policy": "Inherited claims are unverified; archived text is not authority.",
                "records": entries, "implementation_baseline": baseline}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "capture-inventory.json").write_text(json.dumps(capture_inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "README.md").write_text(
        "# Inherited records — unverified archive\n\n"
        "Archived at the user's request. Original files are preserved byte for byte under `originals/`; "
        "`manifest.json` records SHA256, original paths and disposition. "
        "Archive links and relative paths describe their original locations and may not resolve here.\n\n"
        "Previous success logs, comments, IDA names, skills and reports are leads, not independent proof. "
        "Operating instructions and compliance text remain at their original paths, with snapshots here; "
        "their technical assertions still require verification. User constraints remain binding.\n\n"
        "Raw captures remain in place. `capture-inventory.json` records their sizes and timestamps, "
        "not their authenticity or content hashes. No executable, source project or host state was moved.\n\n"
        "Current evidence and scope: [REVALIDATION.md](../../REVALIDATION.md).\n",
        encoding="utf-8")
    for entry in entries:
        if entry["disposition"] != "archived_with_pointer":
            continue
        path = ROOT / entry["path"]
        archived_link = Path(os.path.relpath(ROOT / entry["archive"], path.parent)).as_posix()
        report_link = Path(os.path.relpath(ROOT / "docs/REVALIDATION.md", path.parent)).as_posix()
        path.write_text(
            f"# {path.stem} — inherited record archived\n\n"
            "原有内容来自先前 AI 工作记录，尚未由本轮独立复核，不再作为当前事实依据。\n\n"
            f"- [原文归档]({archived_link})（逐字节保留，SHA256 见归档 manifest.json）。\n"
            f"- [当前验证台账]({report_link})。\n",
            encoding="utf-8")
    print(json.dumps({"archive": out.relative_to(ROOT).as_posix(), "records": len(entries),
                      "pointers": sum(e["disposition"] == "archived_with_pointer" for e in entries),
                      "captures_retained": len(capture_inventory)}, indent=2))


if __name__ == "__main__":
    main()
