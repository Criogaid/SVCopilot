"""Replay curve overlay evidence against the independent, unchanged SVP file.

No attachment, native calls, model changes or IDB writes. --checkpoint also
checks current process/DLL/IDA identities, guards and snapshots final sources.
"""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments

ROOT = reads.ROOT
BATCH = ROOT / "captures/revalidation-20261018/automation-overlay-v1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--content-run", type=Path)
    parser.add_argument("--checkpoint", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output, run = args.out.resolve(), args.run.resolve()
    if output.exists() or not output.is_relative_to(BATCH) or not run.is_relative_to(BATCH):
        raise SystemExit("Use a new batch output and existing batch run")
    report = {"status": "incomplete", "checks": [], "evidence": [], "tool_sha256": reads.sha(Path(__file__)),
              "limits": ["Core Automation stage/shift/commit with 4 sample points, partial/all keys and +16blick/zero value delta.",
                         "No full GUI drag/controller, concurrent lifetime, collision, arbitrary bounds or public setter proof.",
                         "Official all-selected empty getter is an observed limitation, not complete transient reading support."]}

    def check(path, condition):
        report["checks"].append({"path": path, "passed": bool(condition)})

    def load(path):
        path = Path(path)
        report["evidence"].append({"path": str(path), "sha256": reads.sha(path)})
        return json.loads(path.read_text(encoding="utf-8"))

    def compare(path, actual, expected):
        if isinstance(expected, dict):
            check(path+".keys", isinstance(actual, dict) and actual.keys() == expected.keys())
            if isinstance(actual, dict):
                for key in expected.keys() & actual.keys():
                    compare(path+"."+key, actual[key], expected[key])
        elif isinstance(expected, list):
            check(path+".length", isinstance(actual, list) and len(actual) == len(expected))
            if isinstance(actual, list):
                for i, (a, b) in enumerate(zip(actual, expected)):
                    compare(f"{path}[{i}]", a, b)
        elif type(expected) in (float, int):
            check(path, type(actual) in (float, int) and math.isfinite(actual) and abs(actual-expected) <= 1e-6)
        else:
            check(path, type(actual) is type(expected) and actual == expected)

    def frames(path):
        report["evidence"].append({"path": str(path), "sha256": reads.sha(path)})
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for i, row in enumerate(rows):
            response = json.loads(row["response"])
            check(f"{path.name}.frame[{i}]", row["http_status"] == 200 and "failure" not in row and
                  response.get("id") == row["request"]["id"] and "error" not in response and "result" in response)
            check(f"{path.name}.serialized[{i}]", json.loads(row["request_json"]) == row["request"])
        return rows

    def events(path, rows, phase, expected, calls, label, curve=None):
        subset = [e for e in rows if e["phase"] == phase]
        check(path+".observed", bool(subset))
        for i, e in enumerate(subset):
            check(f"{path}.event[{i}].thread-label", e["tid"] in live["gui"] and e["label"] == label)
        owned = [(i, e) for i, e in enumerate(subset) if e["kind"] == "ownedPoints"]
        check(path+".owned_count", len(owned) == calls)
        check(path+".body_count", sum(e["kind"] == "points" for e in subset) == calls)
        check(path+".SDK_release_count", sum(e["kind"] == "arrayRelease" for e in subset) == calls)
        for j, (i, e) in enumerate(owned):
            compare(f"{path}.owned[{j}].points", e["points"], expected)
            check(f"{path}.owned[{j}].body", i > 0 and subset[i-1]["kind"] == "points" and
                  subset[i-1]["tag"] == live["layout"]["arrayTag"] and subset[i-1]["count"] == len(expected))
            # Result address reuse is permitted between calls. Bound the
            # cleanup search to the next BODY return, rather than comparing
            # global pointer sets or counting recursive pair releases.
            end = owned[j+1][0]-1 if j+1 < len(owned) else len(subset)
            following = subset[i+1:end]
            check(f"{path}.owned[{j}].SDK_cleanup_then_native", len(following) >= 2 and
                  following[0]["kind"] == "arrayRelease" and following[1]["kind"] == "ownedRelease" and
                  following[1]["owner"] == e["owner"])
            # The next getter can reuse this freed outer address for a pair
            # and release it before its BODY returns. Only adapter-origin
            # cleanup events identify the SDK-owned outer cleanup here.
            check(f"{path}.owned[{j}].one_SDK_cleanup", sum(x["kind"] == "arrayRelease" for x in following) == 1)
        if curve:
            operation = {"stageNative": "stage", "shiftNative": "shift", "commitNative": "commit"}[phase]
            native = [e for e in subset if e["kind"] == "native."+operation]
            check(path+".native_entry", len(native) == 1 and native[0]["curve"] == curve)
            if operation != "stage":
                notify = [e for e in subset if e["kind"] == "notify" and e["source"] == curve]
                check(path+".sync_notify", bool(notify) and all(e["async"] == 0 and e["operation"] != "0x0" for e in notify))

    try:
        live = load(run / "report.json")
        check("partial official limit status", live["status"] == "passed_with_official_read_limit")
        check("no instrumentation errors", live["messages"] == [])
        check("original tool snapshot", reads.sha(run / "tool.py") == live["tool_sha256"])
        owned_path = Path(live["ownership"]["path"])
        owned = load(owned_path)
        check("ownership digest", reads.sha(owned_path) == live["ownership"]["sha256"])
        check("owned stable identity", live["before"] == live["after"] == owned["after"] and live["before"]["pid"] == owned["new_pid"])
        check("detached ownership", owned["creation_flags"] == "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        check("module identity", live["module_identity"]["base"] == "0x140000000" and
              live["module_identity"]["host"] == live["before"]["path"] and live["module_identity"]["guiThreads"] == live["gui"] and bool(live["gui"]))
        source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
        check("unchanged sample/copy", reads.sha(source) == reads.sha(Path(live["restore"])) == live["source_sha256"])
        fixture = json.loads(source.read_bytes().rstrip(b"\0"))
        # Fixed fixture identity is independent of the live probe's selection
        # algorithm and its stored expected/shifted_expected fields.
        group = next(g for g in fixture["library"] if g["uuid"] == "f414bf62-a074-4a67-9d48-041c6cb08bd0")
        check("fixture coverage", len(group["notes"]) == 12 and live["parameter"] == "mouthOpening" and live["group_uuid"] == group["uuid"])
        flat = group["parameters"]["mouthOpening"]["points"]
        original = [[str(flat[i]), flat[i+1]] for i in range(0, len(flat), 2)]
        check("four point fixture", len(original) == 4)
        compare("saved oracle", live["expected"], original)
        image = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
        for name, item in live["static_evidence"].items():
            static = load(Path(item["path"]))
            check(name+" evidence digest", reads.sha(Path(item["path"])) == item["sha256"])
            a, b = int(static["va"], 16)-0x140000000, int(static["end_va"], 16)-0x140000000
            check(name+" flat RVA bytes", bytes.fromhex(static["bytes_hex"]) == image[a:b])
        rpc = frames(run / "reads/rpc.jsonl")
        official_points = [json.loads(row["response"])["result"] for row in rpc if row["request"]["method"] == "bridge.call" and row["request"]["params"]["method"] == "getAllPoints"]
        check("all official history reads", len(official_points) == 8)
        check("two selection cases", [c["label"] for c in live["cases"]] == ["partial", "all"])
        total_calls = total_events = 0
        for ci, case in enumerate(live["cases"]):
            label, response = case["label"], case["response"]
            keys = [p[0] for p in (original[1:3] if label == "partial" else original)]
            compare(label+" request", case["request"], {"label": label, "keys": keys, "delta": "16", "expected": original})
            compare(label+" callback request", response["request"], case["request"])
            shifted = sorted([[str(int(t)+16) if t in keys else t, v] for t, v in original], key=lambda p: int(p[0]))
            compare(label+" stored shifted", case["shifted_expected"], shifted)
            check(label+" GUI dispatch", response["dispatchCompleted"] and response["callerTid"] in live["gui"] and response["workerTid"] not in live["gui"])
            check(label+" no dropped/failure", response["dropped"] == 0 and "failure" not in response)
            check(label+" key ownership/history boundary", response["headerStillOwned"] and response["boundary"] == 0)
            check(label+" typed capture", len(response["captures"]) == 1 and response["captures"][0]["typed"] == response["curve"] and response["curve"] != "0x0")
            check(label+" four stages", [s["stage"] for s in response["snapshots"]] == ["before", "staged", "shifted", "committed"])
            for snap in response["snapshots"]:
                state = snap["stage"]
                logical = shifted if state in {"shifted", "committed"} else original
                hidden = label == "all" and state in {"staged", "shifted"}
                visible = [] if hidden else logical
                compare(label+"."+state+".SDK", snap["points"], visible)
                check(label+"."+state+".count-boundary", snap["count"] == len(visible) and snap["onePast"] == -7 and snap["untouched"] and snap["tid"] in live["gui"])
                selected_original = [p for p in original if p[0] in keys]
                selected_shifted = [[str(int(t)+16), v] for t, v in selected_original]
                trees = {"base": logical, "selected": [], "original": [], "working": []}
                if state in {"staged", "shifted"}:
                    trees = {"base": [p for p in original if p[0] not in keys], "selected": selected_shifted if state == "shifted" else selected_original,
                             "original": selected_original, "working": logical}
                compare(label+"."+state+".four_trees", snap["trees"], trees)
                calls = len(visible)+2
                events(label+"."+state, response["events"], state, visible, calls, label)
                total_calls += calls
            for phase in ("stageNative", "shiftNative", "commitNative"):
                events(label+"."+phase, response["events"], phase, [], 0, label, response["curve"])
            check(label+" complete event phase set", {e["phase"] for e in response["events"]} == {"before", "staged", "shifted", "committed", "stageNative", "shiftNative", "commitNative"})
            total_events += len(response["events"])
            compare(label+" official commit", [[str(t), v] for t, v in official_points[ci*4]], shifted)
            check(label+" history sequence", [h["kind"] for h in case["history"]] == ["undo", "redo", "undo"])
            for hi, history in enumerate(case["history"]):
                reference = shifted if hi == 1 else original
                read, p = history["read"], f"{label}.history[{hi}]"
                check(p+" C history", history["value"] == 1 and history["callerTid"] not in live["gui"])
                check(p+" worker read", read["callerTid"] == history["callerTid"] == read["snapshot"]["tid"] and read["snapshot"]["trees"] is None and read["dropped"] == 0)
                compare(p+" SDK", read["snapshot"]["points"], reference)
                check(p+" boundary", read["snapshot"]["count"] == 4 and read["snapshot"]["onePast"] == -7 and read["snapshot"]["untouched"])
                events(p, read["events"], "workerRead", reference, 6, label+"."+history["kind"])
                compare(p+" official", [[str(t), v] for t, v in official_points[ci*4+hi+1]], reference)
                total_calls += 6
                total_events += len(read["events"])
        check("two explicit official read limits", [(l["case"], l["stage"], l["base_count"], l["selected_count"], l["returned"]) for l in live["official_read_limits"]] == [("all", "staged", 0, 4, []), ("all", "shifted", 0, 4, [])])
        lifecycle = live["calls"]
        check("restoration sequence", [r["request"]["method"] for r in lifecycle] == ["sv_get_project_info", "sv_get_project_info", "ui.open_project", "sv_get_project_info"])
        for i, row in enumerate(lifecycle):
            frame = json.loads(row["response"])
            check(f"lifecycle[{i}]", row["http_status"] == 200 and frame.get("id") == row["request"]["id"] and "error" not in frame and "failure" not in row and Path(frame["result"]["fileName"]).resolve() == Path(live["restore"]).resolve())
        required_final = {"exact survival 10s", "identity unchanged", "source unchanged", "copy unchanged", "restored project"}
        check("recorded cleanup checks", required_final <= {c["path"] for c in live["checks"] if c["passed"]})
        report.update(C_count_point_calls=total_calls, C_history_calls=6, observed_events=total_events, live_rpc_calls=len(rpc), lifecycle_rpc_calls=len(lifecycle))

        if args.content_run:
            content_path = args.content_run.resolve()
            content, rows = load(content_path / "report.json"), frames(content_path / "rpc.jsonl")
            check("restored content identity", content["status"] == "passed" and content["before"] == content["after"] == live["after"])
            check("restored fixture bytes", content["fixture"]["sha256"] == content["fixture_after_sha256"] == live["source_sha256"])
            class Replay(reads.Audit):
                def __init__(self):
                    self.report = {"checks": []}
                    self.index = 0
                    self.require_adapter_match = True
                def save(self):
                    pass
                def request(self, method, params=None):
                    row = rows[self.index]
                    self.index += 1
                    request, frame = row["request"], json.loads(row["response"])
                    check(f"content.request[{self.index}]", request["method"] == method and request["params"] == (params or {}))
                    return frame["result"]
            saved_fixture, saved_snapshot = reads.FIXTURE, reads.snapshot
            try:
                reads.FIXTURE, reads.snapshot = Path(live["restore"]), lambda: content["before"]
                replay = Replay()
                replay.run(True)
                for c in replay.report["checks"]:
                    check("content."+c["path"], c["passed"])
                check("content all frames consumed", replay.index == len(rows))
                report.update(content_rpc_calls=len(rows), content_comparisons=len(replay.report["checks"]))
            finally:
                reads.FIXTURE, reads.snapshot = saved_fixture, saved_snapshot

        if args.checkpoint:
            from revalidate_live_readonly import snapshot
            check("current owned identity", snapshot() == live["after"])
            check("current DLL digests", reads.sha(ROOT / "adapter/dwmapi.dll") == reads.sha(Path(live["module_identity"]["adapter"])) == live["adapter_sha256"] == owned["installed_after_sha256"])
            notes = load(BATCH / "ida-checkpoint-v1.json")
            check("saved IDB readback", notes["status"] == "saved_and_readback_passed" and notes["readback_count"] == 10)
            check("saved IDB digest", reads.sha(Path(notes["idb_path"])) == notes["idb_sha256"])
            check("IDA notes digest", reads.sha(Path(notes["notes_path"])) == notes["notes_sha256"])
            annotations = load(Path(notes["notes_path"]))
            check("IDA old notes preserved", len(annotations["rows"]) == 10 and all(r["before"] in r["after"] and "automation-overlay-v1" in r["after"] for r in annotations["rows"]))
            macros = lambda text: dict(re.findall(r"^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)", without_comments(text), re.M))
            old = macros((BATCH / "before-v1/sdk/backend/live/sv_layout.h").read_text(encoding="utf-8"))
            current = macros((ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8"))
            added = {"SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE", "SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT", "SV_AUTO_FIELD_WORKING_TREE", "SV_AUTO_FIELD_WORKING_COUNT",
                     "SV_VA_AUTO_STAGE_SELECTED", "SV_VA_AUTO_SHIFT_SELECTED", "SV_VA_AUTO_COMMIT_SELECTED", "SV_AUTO_NODE_LEFT", "SV_AUTO_NODE_PARENT", "SV_AUTO_NODE_RIGHT", "SV_AUTO_NODE_NIL", "SV_AUTO_NODE_BLICK", "SV_AUTO_NODE_VALUE"}
            check("layout values preserved", len(old) == 272 and len(current) == 285 and current.keys()-old.keys() == added and all(current[k] == v for k, v in old.items()))
            for relative, before in [("sdk/backend/live/sv_automation.c", BATCH / "before-v1/sdk/backend/live/sv_automation.c"),
                                     ("sdk/include/sv_sdk.h", ROOT / "captures/revalidation-20261018/fx-sdk-v1/verification-v1-sources/sdk/include/sv_sdk.h")]:
                check("comments-only "+relative, without_comments((ROOT / relative).read_text(encoding="utf-8")).split() == without_comments(before.read_text(encoding="utf-8")).split())
            check("v2 failed evidence preserved", load(BATCH / "live-v2/report.json")["failure"] == "RuntimeError('partial observed native stage')")
            check("v1 missing events preserved", all(c["response"]["events"] == [] for c in load(BATCH / "live-v1/report.json")["cases"]))
            commands = [[sys.executable, "-X", "utf8", "tools/check_re_free.py", "--self-test"], [sys.executable, "-X", "utf8", "tools/check_re_free.py"],
                        [sys.executable, "-X", "utf8", "-m", "py_compile", "tools/probe_automation_overlay.py", "tools/verify_automation_overlay.py", "tools/annotate_automation_overlay_ida.py"], ["git", "diff", "--check"]]
            report["commands"] = []
            for command in commands:
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                report["commands"].append({"args": command, "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
                check("command "+" ".join(command), result.returncode == 0)
            destination = output.with_name(output.stem+"-sources")
            if destination.exists():
                raise RuntimeError("Source snapshot already exists")
            sources = ["sdk/backend/live/sv_layout.h", "sdk/backend/live/sv_automation.c", "sdk/include/sv_sdk.h", "tools/probe_automation_overlay.py", "tools/verify_automation_overlay.py",
                       "tools/annotate_automation_overlay_ida.py", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
            manifest = []
            for relative in sources:
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
                manifest.append({"path": relative, "sha256": reads.sha(target)})
            (destination / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
            report["sources"] = str(destination)
        report["status"] = "passed" if all(c["passed"] for c in report["checks"]) else "failed"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({"status": report["status"], "checks": len(report["checks"]), "failures": sum(not c["passed"] for c in report["checks"]), "failed_paths": [c["path"] for c in report["checks"] if not c["passed"]][:12]}))
    return report["status"] != "passed"


if __name__ == "__main__":
    raise SystemExit(main())
