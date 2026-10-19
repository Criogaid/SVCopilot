"""Checkpoint structured-read sources, evidence and the exact live identity.

Reads listener ownership only. No RPC, debugger, deployment or model writes.
"""
import argparse
import ast
import json
from pathlib import Path
import re
import shutil

from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    out.mkdir(parents=True)
    batch = ROOT / "captures/revalidation-20261018/structured-reads-v1"
    checks = []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    deploy = read(batch / "deployment-v1/report.json")
    check("deployment.status", deploy["status"], "deployed_and_open_readback_passed")
    check("listener.identity", snapshot(), deploy["after"])
    check("deployment.flags", deploy["creation_flags"], "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
    check("source.hash", sha(Path(deploy["fixture"]["source"])), deploy["fixture"]["sha256"])
    check("copy.hash", sha(Path(deploy["fixture"]["copy"])), deploy["fixture"]["sha256"])
    for path in (ROOT / "adapter/dwmapi.dll", Path(deploy["after"]["path"]).with_name("dwmapi.dll")):
        check(str(path), sha(path), deploy["installed_after_sha256"])
    for run, calls, count in (("bridge-live-v1", 1526, 6901), ("deployed-content-v1", 4907, 3770),
                               ("deployed-curves-v1", 2006, 1318)):
        report = read(batch / run / "report.json")
        check(run + ".status", report["status"], "passed")
        check(run + ".calls", report["calls"], calls)
        check(run + ".checks", len(report["checks"]), count)
        check(run + ".all_checks", all(c["passed"] for c in report["checks"]), True)
        check(run + ".identity", report["after"], deploy["after"])
        raw = [json.loads(line) for line in (batch / run / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(run + ".raw_requests", len(raw), calls)
    native = read(batch / "native-v1/report.json")
    check("native.original_failure", native["status"], "failed")
    check("native.original_mismatches", sum(not c["passed"] for c in native["checks"]), 107)
    check("fx.native.status", read(batch / "fx-native-v1/report.json")["status"], "passed")
    for name, marker in (("native-regressions-v1.log", "Bridge JSON: 14 failures"),
                         ("native-regressions-v2.log", "Bridge JSON: 4 failures"),
                         ("native-regressions-v3.log", "Dispatch completion/cancellation: 0 failures"),
                         ("bridge-final-v1.log", "Bridge JSON: 0 failures"),
                         ("sdk-build-v1.log", "SDK Build SUCCESS:"),
                         ("adapter-build-v1.log", "Build SUCCESS:")):
        check(name + ".marker", marker in (batch / name).read_text(encoding="utf-8"), True)
    verification = read(batch / "verification-v1.json")
    check("raw_verification.status", verification["status"], "passed")
    check("raw_verification.all", all(c["passed"] for c in verification["checks"]), True)
    check("raw_verification.tool", sha(ROOT / "tools/verify_structured_reads_evidence.py"), verification["verifier_sha256"])
    checkpoint = read(batch / "ida-checkpoint-v1.json")
    check("ida.status", checkpoint["status"], "saved_and_readback_passed")
    check("ida.file", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
    check("ida.notes", sha(batch / "ida-notes-v1.json"), checkpoint["notes_sha256"])
    check("ida.input", sha(ROOT / "captures/synthv-unpacked-fixed.exe"), checkpoint["input_sha256"])
    def macros(path):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
        return {name: value.strip() for name, value in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M)}
    check("layout.macro_values", macros(ROOT / "sdk/backend/live/sv_layout.h"), macros(batch / "before/sv_layout.h"))
    for kind in ("tables", "arities", "returns"):
        before = read(batch / f"before/thunk-{kind}.json")
        current = read(ROOT / f"captures/thunk-{kind}.json")
        check(kind + ".old_entries", {k: current.get(k) for k in before}, before)
        check(kind + ".additions", sorted(current.keys() - before.keys()), [] if kind == "returns" else ["TrackMixer.getFxParams"])
    fixture = read_fixture(Path(deploy["fixture"]["copy"]))
    fx_objects = [track["mixer"]["fxParams"] for track in fixture["tracks"]]
    coverage = {"unique_fx_configurations": len({json.dumps(fx, sort_keys=True) for fx in fx_objects}),
                "enabled_effects": sum(effect["enabled"] is True for fx in fx_objects for effect in fx.values())}
    sources = ["sdk/backend/live/bridge.c", "sdk/backend/live/sv_layout.h", "sdk/backend/live/sv_live.c",
               "sdk/backend/live/sv_thunk.c", "sdk/backend/live/sv_thunk_tables.c", "sdk/backend/live/AGENTS.md",
               "sdk/tests/test_bridge_json.c", "sdk/core/sv_bridge_json.h", "sdk/core/sv_bridge_json.c",
               "tools/probe_structured_reads.py", "tools/extract_structured_bindings_ida.py",
               "tools/generate_thunk_catalogue.py", "tools/verify_structured_reads_evidence.py",
               "tools/checkpoint_structured_reads.py", "tools/revalidate_sample_reads.py",
               "tools/revalidate_live_readonly.py", "tools/probe_var_lifetimes.py", "tools/deploy_abi_read_fixes.py",
               "docs/BRIDGE_JSON.md", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
    manifest = []
    for relative in sources:
        path, dest = ROOT / relative, out / "sources" / relative
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
        manifest.append({"path": relative, "sha256": sha(path)})
        check(relative + ".snapshot", sha(dest), sha(path))
    evidence = []
    for path in sorted(batch.rglob("*.json")):
        if path.is_relative_to(out) or "before" in path.parts or "resume-before" in path.parts:
            continue
        evidence.append({"path": str(path.relative_to(batch)), "sha256": sha(path)})
    result = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "checks": checks,
              "coverage": coverage, "sources": manifest, "evidence": evidence,
              "limits": ["Evidence/source checkpoint, not new host ABI coverage.",
                         "Final layout and public getter comment updates happened after build; behavior unchanged."]}
    (out / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "sources": len(sources), "coverage": coverage}))
    return 0 if result["status"] == "passed" else 1


def read_fixture(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


if __name__ == "__main__":
    raise SystemExit(main())
