"""Verify the curve-load checkpoint without changing the host or old evidence."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil

from revalidate_sample_reads import ROOT, FIXTURE, sha
from revalidate_live_readonly import snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be a NEW JSON path below captures")
    batch = ROOT / "captures/revalidation-20261018/curve-load-v1"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "checks": [],
              "tool_sha256": sha(Path(__file__)), "limits": ["Point-in-time evidence consistency; not full ABI/undo/overlay validation."]}

    def check(label, actual, expected):
        report["checks"].append({"label": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))

    static_input = ROOT / "captures/synthv-unpacked-fixed.exe"
    image = static_input.read_bytes()
    check("static input identity", sha(static_input), "a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3")
    check("source identity", sha(FIXTURE), "577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098")
    fixture_before = read(ROOT / "captures/revalidation-20261018/curve-sdk-v2/boundary-v1/report.json")
    historical = Path(fixture_before["fixture"]["path"])
    check("historical failed fixture unchanged", sha(historical), fixture_before["fixture"]["sha256"])
    rows = list((batch / "static-v1").glob("0x*.json"))
    for path in rows:
        row = read(path)
        start, end = int(row["va"], 16), int(row["end_va"], 16)
        check("static bytes " + row["va"], row["bytes_hex"], image[start-0x140000000:end-0x140000000].hex())
        check("static equality flag " + row["va"], row["bytes_equal_flat_rva"], True)

    before = (batch / "before/sv_layout.h").read_text(encoding="utf-8")
    current = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
    def macros(text):
        return {m[1]: m[2].split("/*")[0].strip() for m in re.finditer(r"^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)", text, re.M)}
    old, new = macros(before), macros(current)
    check("previous macro count", len(old), 243)
    check("previous macro values preserved", {k: new.get(k) for k in old}, old)
    added = {k: new[k] for k in new.keys() - old.keys()}
    check("new definitions", added, {
        "SV_AUTO_FIELD_TYPE_ID": "0x40", "SV_AUTO_FIELD_TYPE_SUFFIX": "0x48",
        "SV_AUTO_FIELD_BASE_TREE": "0x50", "SV_AUTO_FIELD_BASE_COUNT": "0x58",
        "SV_AUTO_FIELD_OVERLAY_TREE": "0x60", "SV_AUTO_FIELD_OVERLAY_COUNT": "0x68",
        "SV_VA_READER_NORMALIZE_TRACK": "0x140C33C60ULL", "SV_VA_AUTO_CLEAR_NATIVE": "0x140BE3B60ULL"})
    matrix = read(batch / "matrix-v5/report.json")
    check("matrix status", matrix["status"], "observations_and_restore_passed")
    check("matrix scenarios", {c["fixture"] for c in matrix["cases"]},
          {f"{place}-{population}-{kind}" for place in ("main", "library")
           for population in ("empty", "populated") for kind in ("mouthOpening", "pitchDelta")})
    for case in matrix["cases"]:
        expected_count = 0 if case["fixture"].startswith("main-") else 4
        check(case["fixture"] + " official count", len(case["official_points"]), expected_count)
        check(case["fixture"] + " SDK count", case["sdk"]["count"], expected_count)
        check(case["fixture"] + " current base count", case["captures"][0]["storage"]["baseCount"], str(expected_count))
        fixture = next(f for f in matrix["fixtures"] if f["label"] == case["fixture"])
        parsed = next(e for e in case["load_events"]["events"] if e["kind"] == "groupLoad" and e.get("uuid") == fixture["group_uuid"])
        curve_type = 0 if fixture["kind"] == "pitchDelta" else 8
        parsed_curve = next(c for c in parsed["curves"] if c["type"] == curve_type)
        check(case["fixture"] + " parsed points", parsed_curve["baseCount"], "4")
        check(case["fixture"] + " same live object", parsed_curve["pointer"], case["captures"][0]["source"])

    final = read(batch / "normalization-v1/report.json")
    check("normalization status", final["status"], "observations_and_restore_passed")
    for case in final["cases"]:
        label = case["fixture"]
        events = case["load_events"]["events"]
        norm = next(e for e in events if e["kind"] == "normalizeMain")
        check(label + " normalize GUI thread", norm["tid"], 67572)
        check(label + " zero main after normalize", [c["baseCount"] for c in norm["after"]["curves"]], ["0"] * 9)
        for name, rc in (("onePast", -7), ("negative", -3), ("nullCurve", -3), ("nullOut", -3)):
            check(label + " SDK rejection " + name, case["sdk"][name]["rc"], rc)
        if label.startswith("main-populated"):
            check("populated main notes before/after", [norm["before"]["notes"], norm["after"]["notes"]], [12, 0])
            migrated = [g for g in case["loaded_groups"] if g["uuid"] != "f414bf62-a074-4a67-9d48-041c6cb08bd0"]
            check("new library retains populated main", [(g["notes"], g["sdk_count"]) for g in migrated], [(12, 4)])
            check("new reference added", case["track_group_count"], 3)
        if label == "historical-main-600-pitchDelta":
            check("historical normalized before count", norm["before"]["curves"][0]["baseCount"], "600")
            clears = [e for e in events if e["kind"] == "curveClear" and e["before"]["baseCount"] == "600"]
            check("historical one observed clear", len(clears), 1)
            check("historical clear callsite/flag/after", [clears[0]["caller"], clears[0]["flag"], clears[0]["after"]["baseCount"]], ["0x140c33f8a", 1, "0"])
            check("historical note-free temp removed", [norm["library"], case["loaded_groups"], case["track_group_count"]], [[], [], 1])
        for event in case["inspect_native_events"]["events"]:
            check(label + " inspected SDK event thread", event["tid"], 67572)
            check(label + " inspected SDK event error", event.get("error"), None)

    for folder in ("matrix-v2", "matrix-v5", "clear-trace-v1", "migration-v2", "normalization-v1"):
        run = read(batch / folder / "report.json")
        check(folder + " capture source", sha(batch / folder / "tool.py"), run["tool_sha256"])
        check(folder + " checks", [c["label"] for c in run["checks"] if not c["passed"]], [])
        check(folder + " source unchanged", run["source_after_sha256"], run["source_sha256"])
        for fixture in run["fixtures"]:
            check(folder + " fixture unchanged " + fixture["label"], sha(Path(fixture["path"])), fixture["sha256"])
        for observation in run["calls"]:
            frame = json.loads(observation["response"])
            check(folder + " RPC id " + str(observation["request"]["id"]), frame["id"], observation["request"]["id"])

    restored = read(batch / "restored-content-v1/report.json")
    check("restored content status", restored["status"], "passed")
    check("restored content comparisons", [len(restored["checks"]), sum(not c["passed"] for c in restored["checks"])], [3770, 0])
    check("current host identity", snapshot(), final["before"])
    check("restored copy hash", sha(Path(final["restore_fixture"]["path"])), sha(FIXTURE))
    installed = Path(final["before"]["path"]).with_name("dwmapi.dll")
    check("adapter identity", [sha(installed), sha(ROOT / "adapter/dwmapi.dll")],
          ["b44bae9f6a3efee12e4149a0833e152d5ea45a966414a055cfc55ebc15d62edc"] * 2)
    checkpoint = read(batch / "ida-checkpoint.json")
    check("IDA save checkpoint", checkpoint["status"], "saved_and_readback_passed")
    check("saved IDB on disk", sha(Path(checkpoint["save_tool_result"]["path"])), checkpoint["idb_sha256"])
    notes = read(batch / "ida-notes.json")["notes"]
    check("IDA exact note readback", [len(notes), all(n["readback_equal"] for n in notes)], [5, True])
    sources = out.parent / (out.stem + "-sources")
    sources.mkdir(exist_ok=False)
    paths = [Path(__file__), ROOT / "tools/probe_curve_load_matrix.py", ROOT / "tools/revalidate_sdk_curves.py",
             ROOT / "tools/revalidate_sample_reads.py", ROOT / "tools/revalidate_live_readonly.py",
             ROOT / "tools/probe_var_lifetimes.py", ROOT / "sdk/tests/test_bridge_live.py",
             ROOT / "sdk/backend/live/sv_layout.h", ROOT / "sdk/backend/live/sv_automation.c",
             ROOT / "docs/C_ABI_REVALIDATION.md", ROOT / "docs/REVALIDATION.md", ROOT / "docs/SESSION_STATE.md"]
    report["sources"] = []
    for path in paths:
        dest = sources / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
        report["sources"].append({"path": str(path), "snapshot": str(dest), "sha256": sha(dest)})
    report["status"] = "passed" if all(c["passed"] for c in report["checks"]) else "failed"
    # Set values are a comparison convenience; store deterministic JSON lists.
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2,
                              default=lambda obj: sorted(obj) if isinstance(obj, set) else str(obj)) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(report["checks"])}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
