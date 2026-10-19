"""Record a fresh offline baseline; never deploy, attach or mutate a live host."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to((ROOT / "captures").resolve()) or out.exists():
        raise SystemExit("Output must be a NEW directory below captures")
    manifest = json.loads((ROOT / args.archive / "manifest.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=False)
    report = {"started_utc": datetime.now(timezone.utc).isoformat(),
              "python": sys.version, "platform": platform.platform(),
              "tools": {name: shutil.which(name) for name in ("python", "gcc", "g++", "git", "uvx")},
              "checks": [], "limits": ["Offline tests use mock/stub host functions, not the real host ABI.",
                                         "No deployment or live mutation is performed by this script."]}

    def save() -> None:
        (out / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def run(name: str, argv: list[str], cwd: Path = ROOT, timeout: int = 300) -> None:
        print(f"Running {name}", flush=True)
        start = time.monotonic()
        with (out / f"{name}.log").open("wb") as log:
            try:
                result = subprocess.run(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
                code = result.returncode
                error = None
            except (OSError, subprocess.TimeoutExpired) as exc:
                code, error = None, repr(exc)
        entry = {"name": name, "argv": argv, "cwd": str(cwd), "exit_code": code,
                 "error": error, "seconds": round(time.monotonic() - start, 3),
                 "log": (out / f"{name}.log").relative_to(ROOT).as_posix()}
        report["checks"].append(entry)
        save()
        print(json.dumps(entry), flush=True)

    save()
    run("toolchain", ["gcc", "--version"])
    run("sdk-build", ["cmd.exe", "/d", "/c", "build_sdk.bat"], ROOT / "sdk")
    # Sequential: both batch builds write sdk/lib objects.
    run("adapter-build", ["cmd.exe", "/d", "/c", "build.bat"], ROOT / "adapter")
    # Codex may be a .cmd shim, which Windows CreateProcess cannot resolve
    # from the bare name. CMD owns the fixed literal command end to end.
    run("mcp-config", ["cmd.exe", "/d", "/c", "codex mcp get ida --json"])
    archive_errors = [item["path"] for item in manifest["records"]
                      if sha(ROOT / item["archive"]) != item["sha256"]]
    changed_sources = [item["path"] for item in manifest["implementation_baseline"]
                       if not (ROOT / item["path"]).is_file() or sha(ROOT / item["path"]) != item["sha256"]]
    report["archive_integrity"] = {"checked": len(manifest["records"]), "mismatches": archive_errors}
    report["implementation_preservation"] = {"checked": len(manifest["implementation_baseline"]),
                                              "changed": changed_sources}

    import pefile
    binaries = {}
    for name in ("adapter/dwmapi.dll", "sdk/lib/sv_mock.dll", "captures/synthv-unpacked-fixed.exe"):
        path = ROOT / name
        pe = pefile.PE(str(path), fast_load=True)
        pe.parse_data_directories(directories=[0, 1])
        exports = sorted(s.name.decode("ascii") for s in getattr(pe, "DIRECTORY_ENTRY_EXPORT", ()).symbols if s.name) if hasattr(pe, "DIRECTORY_ENTRY_EXPORT") else []
        imports = sorted(d.dll.decode("ascii") for d in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []))
        binaries[name] = {"sha256": sha(path), "bytes": path.stat().st_size,
                          "machine": hex(pe.FILE_HEADER.Machine), "image_base": hex(pe.OPTIONAL_HEADER.ImageBase),
                          "dynamic_base": bool(pe.OPTIONAL_HEADER.DllCharacteristics & 0x40),
                          "exports": exports, "imports": imports}
        pe.close()
    header = (ROOT / "sdk/include/sv_sdk.h").read_text(encoding="utf-8")
    public = sorted(set(re.findall(r"\b(sv_[A-Za-z0-9_]+)\s*\(", re.sub(r"/\*.*?\*/", "", header, flags=re.S))))
    report["public_functions"] = {"count": len(public), "names": public,
        "missing_adapter_exports": sorted(set(public) - set(binaries["adapter/dwmapi.dll"]["exports"])),
        "missing_mock_exports": sorted(set(public) - set(binaries["sdk/lib/sv_mock.dll"]["exports"]))}
    # The mock generator explicitly excludes the adapter's thread trampoline.
    # Other missing public exports remain unresolved contract gaps.
    mock_gaps = set(report["public_functions"]["missing_mock_exports"]) - {"sv_run_on_main_thread"}
    export_gaps = bool(report["public_functions"]["missing_adapter_exports"] or mock_gaps)
    report["export_contract"] = {"status": "unresolved" if export_gaps else "passed",
                                 "mock_exclusions": ["sv_run_on_main_thread"],
                                 "unresolved_mock_exports": sorted(mock_gaps)}
    report["binaries"] = binaries
    fixture = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    project = json.loads(fixture.read_text(encoding="utf-8-sig").rstrip("\x00"))
    report["sample_file"] = {"sha256": sha(fixture), "tracks": len(project["tracks"]),
        "bindings": sorted({t.get("mainRef", {}).get("database", {}).get("name", "") for t in project["tracks"]}),
        "limit": "File descriptors establish project references, not installation or activation."}
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    save()
    print(json.dumps({"output": out.relative_to(ROOT).as_posix(),
                      "archive_integrity": report["archive_integrity"],
                      "implementation_preservation": report["implementation_preservation"],
                      "public_functions": {k: v for k, v in report["public_functions"].items() if k != "names"}}, indent=2))
    if any(c["exit_code"] != 0 for c in report["checks"]) or archive_errors or changed_sources or export_gaps:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
