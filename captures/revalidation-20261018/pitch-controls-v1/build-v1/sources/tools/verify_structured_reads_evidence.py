"""Recompute structured-read comparisons from saved raw RPC/native evidence.

No host calls, deployment or mutation. The sample's saved alt:0 omission is
recorded explicitly; no other file fields may be removed from expectations.
This checks consistency of captured evidence, not additional host behavior.
"""
import argparse
import copy
import json
from pathlib import Path

from revalidate_sample_reads import ROOT, sha
from generate_thunk_catalogue import render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run, out = args.run.resolve(), args.out.resolve()
    if not run.is_relative_to(ROOT / "captures") or not out.is_relative_to(ROOT / "captures") or out.exists():
        raise SystemExit("Input/output must be below captures; output must be new")
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    checks = []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def compare(label, actual, expected):
        if isinstance(actual, dict) and isinstance(expected, dict):
            check(label + ".keys", sorted(actual), sorted(expected))
            for key in actual.keys() & expected.keys():
                compare(label + "." + key, actual[key], expected[key])
        elif isinstance(actual, list) and isinstance(expected, list):
            check(label + ".length", len(actual), len(expected))
            for i, (a, e) in enumerate(zip(actual, expected)):
                compare(f"{label}[{i}]", a, e)
        elif type(actual) in (int, float) and type(expected) in (int, float):
            check(label + ".within_1e-6", abs(actual - expected) <= 1e-6, True)
        else:
            check(label, actual, expected)

    check("run.status", report["status"], "passed")
    check("run.bridge_json", report["bridge_json"], True)
    check("host.identity", report["after"], report["before"])
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    fixture = Path(report["fixture"]["path"])
    for label, path, expected in (("fixture", fixture, report["fixture"]["sha256"]),
                                  ("source", source, report["source_before_sha256"]),
                                  ("tool", run / "tool.py", report["tool_sha256"])):
        check(label + ".sha256", sha(path), expected)
    check("fixture.source_equal", sha(fixture), sha(source))
    for row in report["disk_files"]:
        check(row["path"] + ".sha256", sha(Path(row["path"])), row["sha256"])
    for row in report["static_evidence"].values():
        check(row["path"] + ".sha256", sha(Path(row["path"])), row["sha256"])
    check("capture.messages", report["messages"], [])
    check("capture.report_checks", all(c["passed"] for c in report["checks"]), True)
    fixture_data = json.loads(fixture.read_bytes().rstrip(b"\0"))
    library = {g["uuid"]: g for g in fixture_data["library"]}
    rpc_rows = [json.loads(line) for line in (run / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
    check("rpc.count", len(rpc_rows), report["calls"])
    wires = {"attributes": [], "fx": []}
    for i, row in enumerate(rpc_rows):
        check(f"rpc[{i}].http", row["http_status"], 200)
        frame = json.loads(row["response"])
        check(f"rpc[{i}].id", frame["id"], row["request"]["id"])
        check(f"rpc[{i}].error", "error" in frame, False)
        method = row["request"]["params"].get("method")
        kind = {"getAttributes": "attributes", "getFxParams": "fx"}.get(method)
        if kind:
            wires[kind].append(frame["result"])
    omitted = []
    counts = {"attributes": 0, "fx": 0}
    seen = set()
    for line in (run / "native.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        rows = record["events"]
        bodies = [r for r in rows if r["kind"] in counts]
        check(record["label"] + ".body_count", len(bodies), 1)
        if len(bodies) != 1:
            continue
        body = bodies[0]
        kind, label = body["kind"], body["label"]
        check(label + ".duplicate", label in seen, False)
        seen.add(label)
        check(label + ".thread", body["tid"] in report["module_identity"]["guiThreads"], True)
        check(label + ".errors", any("error" in r or "cleanup_error" in r for r in rows), False)
        cleanup = [r for r in rows if r["kind"] == "ownedCleanup" and r["object"] == body["object"] and r["tid"] == body["tid"]]
        check(label + ".owned_cleanup", len(cleanup), 1)
        compare("wire/" + label, wires[kind][counts[kind]], body["value"])
        counts[kind] += 1
        if kind == "attributes":
            uuid, index = label.split("/")
            expected = copy.deepcopy(library[uuid]["notes"][int(index)].get("attributes", {}))
            expected.setdefault("phonemes", [])
            expected.setdefault("languageOverride", "")
            expected.setdefault("phonesetOverride", "")
            for pi, phone in enumerate(expected["phonemes"]):
                if "alt" in phone:
                    check(f"file/{label}.phonemes[{pi}].alt", phone["alt"], 0)
                    omitted.append(f"attributes/{label}.phonemes[{pi}].alt")
                    del phone["alt"]
        else:
            expected = fixture_data["tracks"][int(label.split("/")[1])]["mixer"]["fxParams"]
        compare("file_projection/" + label, body["value"], expected)
    check("counts.recorded", counts, report["counts"])
    check("counts.attributes", counts["attributes"], sum(len(g["notes"]) for g in library.values()))
    check("counts.fx", counts["fx"], len(fixture_data["tracks"]))
    for kind in counts:
        check(kind + ".wire_count", counts[kind], len(wires[kind]))
    check("file_only_differences", sorted(omitted), sorted(r["path"] for r in report["file_only_differences"]))
    check("no_synthesized_alt", any(r["wire_present"] for r in report["file_only_differences"]), False)
    maps = {kind: json.loads((ROOT / f"captures/thunk-{kind}.json").read_text(encoding="utf-8")) for kind in ("tables", "arities", "returns")}
    check("catalogue.exact_render", render(maps["tables"], maps["arities"], maps["returns"]), (ROOT / "sdk/backend/live/sv_thunk_tables.c").read_text(encoding="utf-8"))
    # Avoid embedding a full duplicate catalogue in the check report.
    checks[-1]["actual"] = checks[-1]["expected"] = "full C source compared"
    result = {"status": "passed" if all(c["passed"] for c in checks) else "failed",
              "run": str(run), "verifier_sha256": sha(Path(__file__)), "counts": counts,
              "file_only_alt_omissions": len(omitted), "checks": checks,
              "limits": ["Saved evidence consistency; no new host behavior or broader ABI coverage."]}
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "counts": counts}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
