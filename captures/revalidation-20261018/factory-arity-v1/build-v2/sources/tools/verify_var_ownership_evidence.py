"""Verify the ownership batch's stored evidence and current process/build identity.

Does not run tests, mutate the host, close IDA or claim full ABI completion.
"""
import argparse
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import re
import shutil

from audit_c_abi_ida import without_comments
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, FIXTURE, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    batch, output = args.batch.resolve(), args.out.resolve()
    if (not batch.is_relative_to(ROOT / "captures") or not output.is_relative_to(batch)
            or output.exists()):
        raise SystemExit("Batch must be below captures; output must be NEW in batch")
    report = {"utc": datetime.now(timezone.utc).isoformat(), "checks": [],
              "tool_sha256": sha(Path(__file__)), "scope": "Ownership batch; full ABI goal remains incomplete."}

    def check(name, actual, expected):
        report["checks"].append({"name": name, "actual": actual, "expected": expected, "passed": actual == expected})

    def read(relative):
        return json.loads((batch / relative).read_text(encoding="utf-8"))

    deployment = read("deployment-v1/report.json")
    check("deployment", deployment["status"], "deployed_and_open_readback_passed")
    check("current_identity", snapshot(), deployment["after"])
    check("installed_adapter", sha(Path(deployment["after"]["path"]).with_name("dwmapi.dll")), deployment["installed_after_sha256"])
    check("built_adapter", sha(ROOT / "adapter/dwmapi.dll"), deployment["installed_after_sha256"])
    check("source_fixture", sha(FIXTURE), deployment["fixture"]["sha256"])
    check("test_fixture", sha(Path(deployment["fixture"]["copy"])), sha(FIXTURE))
    for folder, calls, checks in (("content-live-v1", 4907, 3770), ("curves-live-v1", 2006, 1318)):
        result = read(folder+"/report.json")
        check(folder+".status", result["status"], "passed")
        check(folder+".calls", result["calls"], calls)
        check(folder+".checks", len(result["checks"]), checks)
        check(folder+".comparisons", all(c["passed"] for c in result["checks"]), True)
    for folder, calls, events in (("lifetime-live-v1", 13, 94), ("lifetime-live-v2", 13, 94), ("lifetime-live-v4", 26, 164)):
        result, trace = read(folder+"/report.json"), read(folder+"/trace.json")
        check(folder+".status", result["status"], "passed")
        check(folder+".calls", result["calls"], calls)
        check(folder+".events", sum(len(o["events"]) for o in trace["operations"]), events)
        check(folder+".trace_errors", trace["failures"]+trace["messages"], [])
        check(folder+".comparisons", all(c["passed"] for c in result["checks"]), True)
    failed = read("lifetime-live-v3/report.json")
    check("preserved_v3_failure", failed["status"], "failed")
    check("v3_tool_classname_errors", [c["path"] for c in failed["checks"] if not c["passed"]],
          ["root.arrangement.type", "root.mainEditor.type"])
    reload = read("reload-live-v1/report.json")
    check("reload", reload["report"]["status"], "native_reload_and_stale_handle_check_passed")
    # Both processes existed briefly, but recorded host RPC intervals did not overlap.
    intervals = {}
    for name in ("lifetime-live-v2", "curves-live-v1"):
        rows = [json.loads(line) for line in (batch/name/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        intervals[name] = (datetime.fromisoformat(rows[0]["utc"]),
                           datetime.fromisoformat(rows[-1]["utc"])+timedelta(milliseconds=rows[-1]["elapsed_ms"]))
    check("trace_v2_and_curves_rpc_do_not_overlap", intervals["lifetime-live-v2"][1] < intervals["curves-live-v1"][0], True)
    report["rpc_intervals"] = {k: [t.isoformat() for t in v] for k,v in intervals.items()}

    raw = (ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
    check("static_input", sha(ROOT/"captures/synthv-unpacked-fixed.exe"),
          "a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3")
    for directory in (batch.parent/"var-lifetime-static", batch/"static-confirmation-v2", batch/"destructors",
                      batch/"destructor-bodies", batch/"handle-destructor", batch/"handle-cleanup"):
        index = json.loads((directory/"index.json").read_text(encoding="utf-8"))
        for function in index["functions"]:
            row = json.loads((directory/(function["label"]+".json")).read_text(encoding="utf-8"))
            start = int(row["va"],16)-0x140000000
            check(directory.name+"."+function["label"]+".bytes", bytes.fromhex(row["bytes_hex"]) == raw[start:start+len(row["bytes_hex"])//2], True)
        for table in index["tables"]:
            start = int(table["va"],16)-0x140000000
            check(directory.name+".table"+table["va"], bytes.fromhex(table["bytes_hex"]) == raw[start:start+len(table["bytes_hex"])//2], True)
    checkpoint = read("checkpoint.json")
    check("saved_idb", sha(Path(checkpoint["idb"])), checkpoint["idb_sha256"])
    check("annotation_count", len(checkpoint["annotation_readback"]), 19)
    check("annotation_readback", all(c["equal"] for c in checkpoint["annotation_readback"]), True)

    def definitions(path):
        return {name:value.strip() for name,value in re.findall(
            r"^#define[ \t]+(\w+)[ \t]+([^\n]+)",
            without_comments(path.read_text(encoding="utf-8")), re.M)}

    before = definitions(batch/"before/sv_layout.h")
    after = definitions(ROOT/"sdk/backend/live/sv_layout.h")
    check("prior_macro_count", len(before), 240)
    check("current_macro_count", len(after), 242)
    check("prior_240_macros_preserved", {k:after.get(k) for k in before}, before)
    check("new_layout_macros", sorted(after.keys()-before.keys()), ["SV_VAR_CLEANUP_OFFSET", "SV_VAR_COPY_OFFSET"])
    sources = ["sdk/backend/live/bridge.c", "sdk/backend/live/sv_thunk.c", "sdk/backend/live/sv_layout.h",
               "sdk/backend/live/sv_internal.h", "sdk/tests/run_native_regressions.py", "sdk/tests/test_thunk_values.c",
               "sdk/tests/test_bridge_json.c", "tools/deploy_abi_read_fixes.py", "tools/probe_var_lifetimes.py",
               "tools/verify_var_ownership_evidence.py"]
    saved = batch / (output.stem+"-sources")
    saved.mkdir()
    manifest = []
    for relative in sources:
        source = ROOT/relative
        destination = saved/relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        manifest.append({"path":relative,"sha256":sha(source),"copy_sha256":sha(destination)})
    (saved/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    report["source_manifest"] = str(saved/"manifest.json")
    report["status"] = "passed" if all(c["passed"] for c in report["checks"]) else "failed"
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"checks":len(report["checks"]),
                      "failed":[c["name"] for c in report["checks"] if not c["passed"]]}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
