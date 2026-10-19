"""Recompute varied structured and public SDK read evidence without host calls."""
import argparse
import ast
import copy
import json
from pathlib import Path
import re
import shutil

import pefile
from probe_structured_boundaries import differences
from revalidate_sample_reads import ROOT, sha


def compare(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        result = [] if a.keys() == b.keys() else [path + ".keys"]
        return result + [p for k in a.keys() & b.keys() for p in compare(a[k], b[k], path + "." + k)]
    if isinstance(a, list) and isinstance(b, list):
        result = [] if len(a) == len(b) else [path + ".length"]
        return result + [p for i, (x, y) in enumerate(zip(a, b)) for p in compare(x, y, f"{path}[{i}]")]
    if type(a) in (int, float) and type(b) in (int, float):
        return [] if abs(a-b) <= 1e-6 else [path]
    return [] if type(a) is type(b) and a == b else [path]


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def exports(path):
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    result = sorted(s.name.decode("ascii") for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name)
    pe.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true", help="Also verify current deployment/IDA state and snapshot relevant sources")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    batch = ROOT / "captures/revalidation-20261018/structured-boundary-v1"
    source = read(ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp")
    source_sha = sha(ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp")
    checks, summaries = [], []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    failed_flow = read(batch / "matrix-sdk-v1/report.json")
    failed_reads = read(batch / "matrix-sdk-v1/attributes-varied-reads/report.json")
    failures = [c for c in failed_reads["checks"] if not c["passed"]]
    check("retained_retval_probe_failure.status", failed_flow["status"], "failed")
    check("retained_retval_probe_failure.count", len(failures), 535)
    check("retained_retval_probe_failure.only_sdk", all(c["path"].startswith("sdk/") for c in failures), True)
    passed_flow = read(batch / "matrix-sdk-v2/report.json")
    check("retval_retest.same_dll", failed_flow["adapter_sha256"], passed_flow["adapter_sha256"])
    check("retval_retest.same_inputs", {r["name"]: r["sha256"] for r in failed_flow["fixtures"]},
          {r["name"]: r["sha256"] for r in passed_flow["fixtures"]})
    check("retval_failure_source_preserved", "rawNote=result" in (batch / "matrix-sdk-v1/tool.py").read_text(encoding="utf-8"), True)
    check("retained_retval_probe_failure.restored", Path(failed_flow["restored_info"]["fileName"]), Path(failed_flow["restore"]["path"]))
    # Keep JSON report values serializable after the path comparison.
    checks[-1].update(actual=str(checks[-1]["actual"]), expected=str(checks[-1]["expected"]))
    for run_name in ("matrix-v1", "matrix-sdk-v2"):
        run = batch / run_name
        flow = read(run / "report.json")
        check(run_name + ".status", flow["status"], "reads_and_restore_passed")
        check(run_name + ".identity", flow["after"], flow["before"])
        check(run_name + ".source", flow["source_after_sha256"], source_sha)
        check(run_name + ".source_copy", sha(run / "source-copy.svp"), source_sha)
        check(run_name + ".restore_copy", sha(Path(flow["restore"]["path"])), source_sha)
        check(run_name + ".messages", flow["messages"], [])
        check(run_name + ".workflow_checks", all(c["passed"] for c in flow["checks"]), True)
        check(run_name + ".tool_snapshot", sha(run / "tool.py"), flow["tool_sha256"])
        check(run_name + ".decoder_snapshot", sha(run / "probe-owner.py"), flow["probe_owner_sha256"])
        for i, row in enumerate(flow["calls"]):
            frame = json.loads(row["response"])
            check(f"{run_name}.rpc[{i}].http", row["http_status"], 200)
            check(f"{run_name}.rpc[{i}].id", frame["id"], row["request"]["id"])
            if "error" in frame:
                check(f"{run_name}.rpc[{i}].stale_code", frame["error"]["code"], -32004)
                check(f"{run_name}.rpc[{i}].stale_method", row["request"]["params"]["method"], "getNumTracks")
        for fixture in flow["fixtures"]:
            data = read(Path(fixture["path"]))
            check(run_name + "/" + fixture["name"] + ".file_hash", sha(Path(fixture["path"])), fixture["sha256"])
            delta = differences(source, data)
            check(fixture["name"] + ".manifest_changes", delta, fixture["changes"])
            pattern = (r"^/tracks/\d+/mixer/fxParams/" if fixture["name"] == "fx-varied" else
                       r"^/library/\d+/notes/\d+/(?:attributes(?:/|$)|detune$)")
            check(fixture["name"] + ".only_scoped_changes", all(re.match(pattern, d["path"]) for d in delta), True)
            sub = run / (fixture["name"] + "-reads")
            report = read(sub / "report.json")
            check(str(sub) + ".status", report["status"], "passed")
            check(str(sub) + ".all_checks", all(c["passed"] for c in report["checks"]), True)
            check(str(sub) + ".identity", report["after"], flow["before"])
            raw_rpc = [json.loads(s) for s in (sub / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
            check(str(sub) + ".requests", len(raw_rpc), report["calls"])
            wire = {"attributes": [], "fx": [], "language": [], "detune": []}
            for i, row in enumerate(raw_rpc):
                frame = json.loads(row["response"])
                check(f"{sub}.rpc[{i}]", [row["http_status"], frame["id"], "error" in frame], [200, row["request"]["id"], False])
                key = {"getAttributes": "attributes", "getFxParams": "fx", "getLanguageOverride": "language", "getDetune": "detune"}.get(row["request"]["params"].get("method"))
                if key:
                    wire[key].append(frame["result"])
            library = {g["uuid"]: g for g in data["library"]}
            count = {"attributes": 0, "fx": 0, "sdk": 0}
            omitted = []
            for line in (sub / "native.jsonl").read_text(encoding="utf-8").splitlines():
                capture = json.loads(line)
                label = capture["label"]
                if "sdk_events" in capture:
                    rows = capture["sdk_events"]
                    check(label + ".sdk_count", len(rows), 1)
                    row = rows[0]
                    check(label + ".sdk_gui", row["tid"] in flow["module_identity"]["guiThreads"], True)
                    check(label + ".sdk_error", "error" in row, False)
                    check(label + ".sdk_copied_cast", row["raw"], row["cast"])
                    check(label + ".sdk_live_storage", compare(row["storage"], row["value"]), [])
                    check(label + ".sdk_types", [type(row["value"]["language"]).__name__, type(row["value"]["detune"]).__name__], ["str", "int"])
                    uuid, index = label.split("/")
                    note = library[uuid]["notes"][int(index)]
                    expected = {"language": note.get("attributes", {}).get("languageOverride", ""), "detune": note.get("detune", 0)}
                    check(label + ".sdk_file", compare(row["value"], expected), [])
                    check(label + ".sdk_official", row["value"], {"language": wire["language"][count["sdk"]], "detune": wire["detune"][count["sdk"]]})
                    count["sdk"] += 1
                    continue
                rows = capture["events"]
                bodies = [r for r in rows if r["kind"] in ("attributes", "fx")]
                check(label + ".body_count", len(bodies), 1)
                body = bodies[0]
                kind = body["kind"]
                check(label + ".native_gui", body["tid"] in flow["module_identity"]["guiThreads"], True)
                check(label + ".native_error", any("error" in r for r in rows), False)
                check(label + ".root_cleanup", len([r for r in rows if r["kind"] == "ownedCleanup" and r["object"] == body["object"] and r["tid"] == body["tid"]]), 1)
                check(label + ".wire_native", compare(wire[kind][count[kind]], body["value"]), [])
                count[kind] += 1
                if kind == "fx":
                    expected = data["tracks"][int(label.split("/")[1])]["mixer"]["fxParams"]
                else:
                    uuid, index = label.split("/")
                    expected = copy.deepcopy(library[uuid]["notes"][int(index)].get("attributes", {}))
                    expected.setdefault("phonemes", [])
                    expected.setdefault("languageOverride", "")
                    expected.setdefault("phonesetOverride", "")
                    for pi, phone in enumerate(expected["phonemes"]):
                        if "alt" in phone:
                            check(label + f".phonemes[{pi}].saved_alt", phone["alt"], 0)
                            del phone["alt"]
                            omitted.append(f"attributes/{label}.phonemes[{pi}].alt")
                check(label + ".native_file_projection", compare(body["value"], expected), [])
            expected_attributes = 0 if fixture["settings"]["fx_only"] else sum(len(g["notes"]) for g in library.values())
            check(str(sub) + ".counts", count, {"attributes": expected_attributes, "fx": len(data["tracks"]), "sdk": expected_attributes if run_name == "matrix-sdk-v2" else 0})
            check(str(sub) + ".wire_counts", [len(wire[k]) for k in wire], [count["attributes"], count["fx"], count["sdk"], count["sdk"]])
            check(str(sub) + ".alt_differences", sorted(omitted), sorted(r["path"] for r in report.get("file_only_differences", [])))
            summaries.append({"run": run_name, "case": fixture["name"], "counts": count,
                              "fx_types": sorted({t["mixer"]["fxParams"]["reverb"]["type"] for t in data["tracks"]}),
                              "enabled_effects": sum(e["enabled"] is True for t in data["tracks"] for e in t["mixer"]["fxParams"].values())})
    deploy = read(batch / "deployment-v1/report.json")
    old = exports(batch / "deployment-v1/installed-before.dll")
    current = exports(ROOT / "adapter/dwmapi.dll")
    check("exports.added", sorted(set(current)-set(old)), ["sv_note_get_detune", "sv_note_get_language_override"])
    check("exports.removed", sorted(set(old)-set(current)), [])
    check("installed.exports", exports(Path(deploy["after"]["path"]).with_name("dwmapi.dll")), current)
    header = re.sub(r"/\*.*?\*/", "", (ROOT / "sdk/include/sv_sdk.h").read_text(encoding="utf-8"), flags=re.S)
    declared = set(re.findall(r"\b(sv_[A-Za-z0-9_]+)\s*\(", header))
    snapshots = []
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        check("current.listener", snapshot(), deploy["after"])
        for path in (ROOT / "adapter/dwmapi.dll", Path(deploy["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path) + ".sha256", sha(path), deploy["installed_after_sha256"])
        check("restore.source_bytes", sha(Path(deploy["fixture"]["copy"])), source_sha)
        for filename, marker in (("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:")):
            check(filename, marker in (batch / filename).read_text(encoding="utf-8"), True)
        checkpoint = read(batch / "ida-checkpoint-v1.json")
        check("ida.saved", checkpoint["status"], "saved_and_readback_passed")
        check("ida.disk_hash", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
        check("ida.notes_hash", sha(batch / "ida-notes-v1.json"), checkpoint["notes_sha256"])
        def no_comments(path):
            return re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
        def macros(path):
            return {k: v.strip() for k, v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", no_comments(path), re.M)}
        check("layout.macro_values_unchanged", macros(ROOT / "sdk/backend/live/sv_layout.h"), macros(batch / "before-exports/sv_layout.h"))
        check("SDK.getter_code_unchanged", re.sub(r"\s+", "", no_comments(ROOT / "sdk/backend/live/sv_access.c")),
              re.sub(r"\s+", "", no_comments(batch / "before-exports/sv_access.c")))
        checks[-1].update(actual="complete C source compared after comment/whitespace removal", expected="complete C source compared after comment/whitespace removal")
        restored = read(batch / "restored-content-v1/report.json")
        check("restored_content.status", restored["status"], "passed")
        check("restored_content.checks", len(restored["checks"]), 3770)
        check("restored_content.all", all(c["passed"] for c in restored["checks"]), True)
        static = read(batch / "static-v2/index.json")
        check("static.extractor", sha(ROOT / "tools/extract_structured_boundaries_ida.py"), static["tool_sha256"])
        for row in static["functions"].values():
            check(row["path"], sha(Path(row["path"])), row["sha256"])
        source_dir = out.with_name(out.stem + "-sources")
        if source_dir.exists():
            raise SystemExit("Source snapshot output already exists")
        names = ["adapter/dwmapi.def", "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_layout.h",
                 "sdk/backend/live/bridge.c", "sdk/include/sv_sdk.h", "sdk/backend/live/sv_thunk_tables.c",
                 "sdk/sv_mock.def", "tools/probe_structured_boundaries.py", "tools/probe_structured_reads.py",
                 "tools/extract_structured_boundaries_ida.py", "tools/verify_structured_boundary_evidence.py",
                 "tools/revalidate_sample_reads.py", "tools/revalidate_live_readonly.py",
                 "tools/probe_var_lifetimes.py", "tools/deploy_abi_read_fixes.py",
                 "docs/SESSION_STATE.md", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/BRIDGE_JSON.md"]
        for name in names:
            path, dest = ROOT / name, source_dir / name
            if path.suffix == ".py":
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            check(name + ".snapshot", sha(path), sha(dest))
            snapshots.append({"path": name, "sha256": sha(path), "snapshot": str(dest)})
    result = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "checks": checks,
              "summaries": summaries, "public_export_gap": sorted(declared-set(current)),
              "verifier_sha256": sha(Path(__file__)),
              "snapshots": snapshots, "mock_public_export_gap": sorted(declared-set(exports(ROOT / "sdk/lib/sv_mock.dll"))-{ "sv_run_on_main_thread" }),
              "limits": ["Saved evidence consistency, not additional host execution or complete ABI verification.",
                         "Public export enumeration uses lexical declarations; implementation and behavior require separate evidence."]}
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "remaining_adapter_exports": result["public_export_gap"]}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
