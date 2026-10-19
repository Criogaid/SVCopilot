"""Recompute Note time evidence from raw observations and the unchanged fixture.

Optional checkpoint reads current listener identity and snapshots sources; it
does not call host methods, attach instrumentation, deploy or mutate models.
"""
import argparse
import ast
import json
from pathlib import Path
import re
import shutil

from revalidate_sample_reads import ROOT, sha
from verify_structured_boundary_evidence import exports


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true")
    parser.add_argument("--historical", action="store_true", help="Replay historical raw evidence; current consumer applicability is signed separately")
    args = parser.parse_args()
    if args.historical and args.checkpoint:parser.error('Historical replay does not checkpoint the current process')
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    batch = ROOT / "captures/revalidation-20261018/note-time-v1"
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    fixture, source_sha = read(source), sha(source)
    library = {g["uuid"]: g for g in fixture["library"]}
    checks, summaries = [], []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def common(name, status):
        run = batch / name
        report = read(run / "report.json")
        check(name + ".status", report["status"], status)
        check(name + ".identity", report["after"], report["before"])
        check(name + ".source", report["source_after_sha256"], source_sha)
        check(name + ".copy", sha(Path(report["restore"]["path"])), source_sha)
        check(name + ".tool", sha(run / "tool.py"), report["tool_sha256"])
        check(name + ".messages", report["messages"], [])
        if status != "failed":
            check(name + ".workflow_checks", all(c["passed"] and c["actual"] == c["expected"] for c in report["checks"]), True)
        raw_results = []
        for i, call in enumerate(report["calls"]):
            frame = json.loads(call["response"])
            check(f"{name}.rpc[{i}].http", call["http_status"], 200)
            check(f"{name}.rpc[{i}].id", frame["id"], call["request"]["id"])
            if "error" in frame:
                check(f"{name}.rpc[{i}].stale_error", [frame["error"]["code"], call["request"]["params"]["method"]], [-32004, "getNumTracks"])
            else:
                raw_results.append((call["request"], frame["result"]))
        summaries.append({"run": name, "status": status, "rpc": len(report["calls"]), "workflow_checks": len(report["checks"])})
        return report, raw_results

    failed1, _ = common("baseline-v1", "failed")
    check("baseline-v1.retained_cause", failed1["failure"], "RuntimeError('onset.undo.finish events')")
    failed2, _ = common("baseline-v2", "failed")
    check("baseline-v2.retained_cause", failed2["failure"], "RuntimeError('onset.redo.finish events')")
    worker_failed, _ = common("worker-read-v1", "failed")
    check("worker-v1.retained_cause", worker_failed["failure"], "RuntimeError('worker native call order')")
    worker_events = worker_failed["phases"][-1]["events"]
    target = int(worker_failed["worker"]["raw"], 16) + 0x38
    check("worker-v1.other_receivers_captured", any(int(e["secondary"], 16) != target for e in worker_events), True)

    baseline, _ = common("baseline-v3", "baseline_sdk_mismatch_confirmed")
    fixed, _ = common("sdk-snapshots-v1", "reads_and_restore_passed")
    for name, report, mismatch in (("baseline-v3", baseline, True), ("sdk-snapshots-v1", fixed, False)):
        target = report["target"]
        saved = library[target["group_uuid"]]["notes"][target["index"]]
        original = {k: str(saved[k]) for k in ("onset", "duration")}
        check(name + ".original", target["original"], original)
        phases = {p["label"]: p["events"] for p in report["phases"]}
        for key in ("onset", "duration"):
            changed = {**original, key: str(int(original[key]) + 16)}
            rows = {e["kind"]: e for e in phases[key]}
            check(name + key + ".event kinds", sorted(rows), ["commitAfter", "commitBefore", "prepared"])
            for kind, active, canonical, effective, sdk, unfinished in (
                ("prepared", 1, original, original, original, 1),
                ("commitBefore", 1, changed, original, changed if mismatch else original, 1),
                ("commitAfter", 0, changed, changed, changed, 0),
            ):
                row = rows[kind]
                actual = [row["state"]["active"], row["state"]["canonical"], row["native"], row["sdk"], row["unfinished"]]
                check(name + key + kind, actual, [active, canonical, effective, sdk, unfinished])
                if kind != "commitAfter":
                    check(name + key + kind + ".snapshot", row["state"]["saved"], original)
            for label, expected in (("before", original), ("after", changed), ("undo.read", original), ("redo.read", changed), ("undo-final.read", original)):
                row = phases[key + "." + label][0]
                check(name + key + label, [row["sdk"], row["native"], row["state"]["active"], row["officialOnset"]], [expected, expected, 0, expected["onset"]])
        for phase in report["phases"]:
            for row in phase["events"]:
                check(name + phase["label"] + ".GUI", row["tid"] in report["identity"]["guiThreads"] and "error" not in row, True)
        history = [e for p in report["phases"] for e in p["events"] if e["kind"] in ("undo", "redo")]
        finishes = [e for p in report["phases"] for e in p["events"] if e["kind"] == "finish"]
        check(name + ".history", [e["kind"] for e in history], ["undo", "redo", "undo"] * 2)
        check(name + ".history results", [e["result"] for e in history], [1] * 6)
        check(name + ".active finish", [e["finished"] for e in finishes], [1])
        setters = [c["request"]["params"] for c in report["calls"] if c["request"]["method"] == "bridge.call" and c["request"]["params"]["method"].startswith("set")]
        check(name + ".setters", [(p["method"], p["args"]) for p in setters], [("setOnset", [saved["onset"] + 16]), ("setDuration", [saved["duration"] + 16])])
        check(name + ".restored info", report["restored_info"]["fileName"], report["restore"]["path"])
    check("baseline vs fixed source", baseline["source_sha256"], fixed["source_sha256"])
    check("baseline vs fixed deployment changed", baseline["adapter_sha256"] != fixed["adapter_sha256"], True)

    all_notes, raw = common("all-notes-v1", "all_note_reads_passed")
    expected_notes = {uuid + "/" + str(i): {k: str(n[k]) for k in ("onset", "duration")} for uuid, g in library.items() for i, n in enumerate(g["notes"])}
    check("all-notes.labels", sorted(p["label"] for p in all_notes["phases"]), sorted(expected_notes))
    for phase in all_notes["phases"]:
        check(phase["label"] + ".one read", len(phase["events"]), 1)
        row, expected = phase["events"][0], expected_notes[phase["label"]]
        check(phase["label"] + ".values", [row["sdk"], row["native"], row["state"]["canonical"], row["state"]["active"], row["officialOnset"], row["officialTag"]], [expected, expected, expected, 0, expected["onset"], "0x1415c39b0"])
        check(phase["label"] + ".GUI", row["tid"] in all_notes["identity"]["guiThreads"] and "error" not in row, True)
    for field, method in (("onset", "getOnset"), ("duration", "getDuration")):
        values = [str(value) for request, value in raw if request["method"] == "bridge.call" and request["params"]["method"] == method]
        check("all-notes.raw_" + field, values, [expected_notes[p["label"]][field] for p in all_notes["phases"]])
    check("all-notes.count", all_notes["note_count"], len(expected_notes))
    check("all-notes.no mutations", any(r["method"] in ("ui.open_project", "sv_undo", "sv_redo") or r["params"].get("method", "").startswith("set") for r, _ in raw), False)

    worker, _ = common("worker-read-v2", "worker_reads_passed")
    check("worker.non-GUI caller", worker["worker"]["tid"] not in worker["identity"]["guiThreads"], True)
    check("worker.values", worker["worker"]["sdk"], worker["target"]["original"])
    rows = worker["phases"][-1]["events"]
    check("worker.native kinds", [e["kind"] for e in rows], ["onset", "duration"])
    deploy = read(batch / "deployment-v1/report.json")
    module = deploy["loaded_adapter_module"]
    for row in rows:
        check("worker.native receiver", int(row["secondary"], 16), int(worker["worker"]["raw"], 16) + 0x38)
        check("worker.native GUI", row["tid"] in worker["identity"]["guiThreads"], True)
        check("worker.return in adapter", module["BaseAddress"] <= int(row["returnAddress"], 16) < module["BaseAddress"] + module["ModuleMemorySize"], True)
    for report in (fixed, all_notes, worker):
        check("new deployment", [report["before"], report["adapter_sha256"]], [deploy["after"], deploy["installed_after_sha256"]])
    if not args.historical:check("exports unchanged", exports(ROOT / "adapter/dwmapi.dll"), exports(batch / "deployment-v1/installed-before.dll"))
    def macros(path):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
        return {k: v.strip() for k, v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M)}
    old_macros, current_macros = macros(batch / "before/sv_layout.h"), macros(ROOT / "sdk/backend/live/sv_layout.h")
    if not args.historical:check("layout.old values", {k: current_macros.get(k) for k in old_macros}, old_macros)
    additions = {"SV_NOTE_FIELD_TIME_INTERFACE": "0x38", "SV_VA_NOTE_TIME_VTABLE": "0x14159CCA8ULL", "SV_NOTE_TIME_SLOT_ONSET": "1", "SV_NOTE_TIME_SLOT_DURATION": "2", "SV_VA_NOTE_TIME_ONSET": "0x140BE9350ULL", "SV_VA_NOTE_TIME_DURATION": "0x140BE9330ULL", "SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE": "0x118", "SV_NOTE_FIELD_SNAPSHOT_ONSET": "0x120", "SV_NOTE_FIELD_SNAPSHOT_DURATION": "0x128"}
    if not args.historical:check("layout.nine additions", {k: current_macros[k] for k in current_macros.keys() - old_macros.keys()}, additions)
    else:check('used time ABI constants', {k:current_macros.get(k) for k in additions}, additions)
    image = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
    for path in sorted((batch / "static-v1").glob("0x*.json")):
        item = read(path)
        data, va = bytes.fromhex(item["bytes_hex"]), int(item["va"], 16)
        check(path.name + ".input bytes", image[va - 0x140000000:va - 0x140000000 + len(data)].hex(), data.hex())
    table = read(batch / "static-v1/note-time-vtable.json")
    table_va = int(table["va"], 16)
    check("secondary table bytes", image[table_va - 0x140000000:table_va - 0x140000000 + 24].hex(), table["bytes_hex"])
    check("secondary table entries", table["entries"], ["0x14076bbf0", "0x140be9350", "0x140be9330"])
    content = read(batch / "restored-content-v1/report.json")
    check("restored content", [content["status"], content["calls"], len(content["checks"]), all(c["passed"] for c in content["checks"])], ["passed", 4907, 3770, True])
    raw_content = (batch / "restored-content-v1/rpc.jsonl").read_text(encoding="utf-8").splitlines()
    check("restored content raw calls", len(raw_content), content["calls"])
    for name, marker in (("native-regressions-v1.log", "Dispatch completion/cancellation: 0 failures"), ("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:")):
        check(name, marker in (batch / name).read_text(encoding="utf-8"), True)
    checkpoint = read(batch / "ida-checkpoint-v2.json")
    check("ida.checkpoint", checkpoint["status"], "saved_and_readback_passed")
    check("ida.notes hash", sha(batch / "ida-notes-v2.json"), checkpoint["notes_sha256"])
    check("ida.input hash", sha(ROOT / "captures/synthv-unpacked-fixed.exe"), checkpoint["input_sha256"])
    sources = []
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        check("live identity", snapshot(), deploy["after"])
        check("ida.saved file", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
        for path in (source, Path(deploy["fixture"]["copy"])):
            check(str(path), sha(path), source_sha)
        for path in (ROOT / "adapter/dwmapi.dll", Path(deploy["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path), sha(path), deploy["installed_after_sha256"])
        paths = ["sdk/backend/live/sv_layout.h", "sdk/backend/live/sv_access.c", "sdk/tests/test_layout_semantics.c", "sdk/tests/run_native_regressions.py", "sdk/build_sdk.bat", "adapter/build.bat", "adapter/dwmapi.def", "tools/probe_note_time_snapshots.py", "tools/verify_note_time_evidence.py", "tools/revalidate_sample_reads.py", "tools/revalidate_live_readonly.py", "tools/probe_var_lifetimes.py", "tools/deploy_abi_read_fixes.py", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
        for relative in paths:
            path, dest = ROOT / relative, out / "sources" / relative
            if path.suffix == ".py":
                ast.parse(path.read_text(encoding="utf-8"), filename=relative)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            sources.append({"path": relative, "sha256": sha(path)})
            check(relative + ".snapshot", sha(dest), sha(path))
    out.mkdir(parents=True, exist_ok=True)
    result = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "verifier_sha256": sha(Path(__file__)), "checks": checks, "runs": summaries, "sources": sources, "limits": ["Recomputed saved evidence; not additional live coverage, universal undo, repaint, arbitrary stale-pointer safety or arbitrary GUI edit-state proof.", "Source comments updated after build; runtime code unchanged."]}
    (out / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "failed": [c["path"] for c in checks if not c["passed"]], "sources": len(sources)}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
