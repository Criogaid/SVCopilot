"""Replay saved handle RPCs against file expectations; optionally checkpoint.

No host calls, instrumentation or lifecycle actions. Successful probe summaries
are checked against raw requests/responses, not used as the expected model.
"""
import argparse
import json
from pathlib import Path
import re
import shutil

from revalidate_sample_reads import ROOT, sha


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    checks, runs = [], []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    names = [track["name"] for track in read(source)["tracks"]]
    source_hash = sha(source)
    baseline = ROOT / "captures/revalidation-20261018/handle-identity-v1/baseline-v1"
    for run, old_behavior in ((baseline, True), (args.live.resolve(), False)):
        flow = read(run / "report.json")
        tag = run.name
        rows = [json.loads(line) for line in (run / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(tag + ".status", flow["status"], "baseline_handle_alias_confirmed" if old_behavior else "identity_and_restore_passed")
        check(tag + ".calls", len(rows), flow["calls"])
        check(tag + ".source", flow["source_sha256"], source_hash)
        check(tag + ".source after", flow["source_after_sha256"], source_hash)
        check(tag + ".identity", flow["after"], flow["before"])
        check(tag + ".probe checks", all(item["passed"] for item in flow["checks"]), True)
        check(tag + ".tool snapshot", sha(run / "tool.py"), flow["tool_sha256"])
        check(tag + ".fixture", sha(Path(flow["restore"]["path"])), source_hash)
        owned_path = Path(flow["ownership"]["path"])
        check(tag + ".ownership hash", sha(owned_path), flow["ownership"]["sha256"])
        owned = read(owned_path)
        check(tag + ".owned process", flow["before"], owned["after"])
        check(tag + ".owned adapter", flow["adapter_sha256"], owned["installed_after_sha256"])

        active, retired, acquired, returned_tracks = {}, set(), [], []
        stale_receivers = stale_arguments = stale_frees = reloads = 0
        for ordinal, row in enumerate(rows, 1):
            label = tag + ".rpc" + str(ordinal)
            request, frame = row["request"], json.loads(row["response"])
            check(label + ".transport", [row["http_status"], frame.get("id"), row.get("failure")], [200, request["id"], None])
            params, method = request["params"], request["method"]
            if method == "bridge.call":
                name, token, arguments = params["method"], params.get("handle"), params.get("args", [])
                stale_arg = any(isinstance(arg, dict) and arg.get("__handle__") not in active for arg in arguments)
                if stale_arg:
                    stale_arguments += 1
                    check(label + ".stale argument", frame.get("error", {}).get("code"), -32602)
                    continue
                if token is not None and token not in active:
                    stale_receivers += 1
                    check(label + ".stale receiver", frame.get("error", {}).get("code"), -32004)
                    continue
                check(label + ".no invocation error", frame.get("error"), None)
                result = frame.get("result")
                if name == "getProject" or name == "getTrack":
                    model = ("project", None) if name == "getProject" else ("track", arguments[0] - 1)
                    if name == "getTrack": check(label + ".project receiver", active.get(token), ("project", None))
                    new = result["__handle__"]
                    check(label + ".positive int32", type(new) is int and 1 <= new <= 2147483647, True)
                    if not old_behavior:
                        check(label + ".no retired revival", new in retired, False)
                        if new in active: check(label + ".active identity", active[new], model)
                    active[new] = model
                    acquired.append((ordinal, new, model))
                    if name == "getTrack": returned_tracks.append(new)
                elif name in ("getName", "Track.getName"):
                    check(label + ".track receiver", active[token][0], "track")
                    check(label + ".independent track name", result, names[active[token][1]])
                elif name in ("getNumTracks", "Project.getNumTracks"):
                    check(label + ".project receiver", active[token], ("project", None))
                    check(label + ".independent track count", result, len(names))
                else:
                    check(label + ".unexpected method", name, "allowlisted getter")
            elif method == "bridge.free":
                token = params["handle"]
                check(label + ".free", frame.get("result"), {"freed": True})
                if token not in active: stale_frees += 1
                active.pop(token, None)
                retired.add(token)
            elif method in ("sv_get_project_info", "ui.open_project"):
                result = frame.get("result", {})
                check(label + ".fixture name", str(Path(result["fileName"]).resolve()), flow["restore"]["path"])
                check(label + ".track count", result["trackCount"], len(names))
                if method == "ui.open_project":
                    check(label + ".open input", str(Path(params["path"]).resolve()), flow["restore"]["path"])
                    check(label + ".open status", result["status"], "ok")
                    retired.update(active)
                    active.clear()
                    reloads += 1
            else:
                check(label + ".unexpected RPC", method, "allowlisted RPC")
        check(tag + ".free reuse", flow["reuse"]["old"] == flow["reuse"]["new"], old_behavior)
        check(tag + ".reload reuse", flow["reload"]["old"] == flow["reload"]["new"], old_behavior)
        check(tag + ".raw first track IDs", returned_tracks[:2], [flow["reuse"]["old"], flow["reuse"]["new"]])
        projects = [token for _, token, model in acquired if model[0] == "project"]
        check(tag + ".raw project IDs", projects[:2], [flow["reload"]["old"], flow["reload"]["new"]])
        check(tag + ".two internal reloads", reloads, 2)
        check(tag + ".registry cleaned", active, {})
        if old_behavior:
            frames = [json.loads(row["response"]) for row in rows]
            check(tag + ".raw stale bare wrong object", frames[6]["result"], names[1])
            check(tag + ".raw stale qualified wrong object", frames[7]["result"], names[1])
            check(tag + ".raw stale free invalidated replacement", frames[9]["error"]["code"], -32004)
            check(tag + ".raw reload stale read", frames[12]["result"], len(names))
            check(tag + ".raw reload stale free", frames[14]["error"]["code"], -32004)
        else:
            cycles = flow["cycles"]
            check(tag + ".at least 520 cycles", len(cycles) >= 520, True)
            check(tag + ".raw cycles", returned_tracks[2:], cycles)
            check(tag + ".unique lifetime IDs", len(set(cycles)), len(cycles))
            check(tag + ".IDs exceed slot capacity", max(cycles) > 512, True)
            check(tag + ".stale arguments exercised", stale_arguments >= 1, True)
            check(tag + ".stale frees after reuse", stale_frees >= len(cycles), True)
            check(tag + ".stale receivers", stale_receivers >= len(cycles) * 2, True)
        runs.append({"path": str(run), "report_sha256": sha(run / "report.json"),
                     "rpc_sha256": sha(run / "rpc.jsonl"), "calls": len(rows),
                     "stale_receivers": stale_receivers, "stale_arguments": stale_arguments,
                     "stale_frees": stale_frees, "reloads": reloads})

    snapshots = []
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        live = read(args.live.resolve() / "report.json")
        batch = args.live.resolve().parent
        identity = snapshot()
        check("checkpoint.process", identity, live["after"])
        check("checkpoint.local DLL", sha(ROOT / "adapter/dwmapi.dll"), live["adapter_sha256"])
        check("checkpoint.installed DLL", sha(Path(identity["path"]).with_name("dwmapi.dll")), live["adapter_sha256"])
        check("PE exports unchanged", exports(ROOT / "adapter/dwmapi.dll"), exports(batch / "deployment-v1/installed-before.dll"))

        def macros(path):
            text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
            return {k: v.strip() for k, v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M)}

        prior_layout = ROOT / "captures/revalidation-20261018/scalar-boundary-v1/verification-v2/sources/sdk/backend/live/sv_layout.h"
        check("layout values unchanged", macros(ROOT / "sdk/backend/live/sv_layout.h"), macros(prior_layout))
        check("layout valued macros", len(macros(prior_layout)), 264)
        for filename, marker in (("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:")):
            check(filename, marker in (batch / filename).read_text(encoding="utf-8"), True)

        # These are independent regression runs with their own file comparisons.
        # Replay all raw handle traffic too, to detect reuse hidden by values
        # coincidentally matching across objects. No slot formula is assumed.
        for name in ("content-live-v1", "curves-live-v1", "lifetime-live-v1", "structured-live-v1"):
            folder = batch / name
            flow = read(folder / "report.json")
            check(name + ".status", flow["status"], "passed")
            check(name + ".identity", flow["before"], identity)
            check(name + ".identity after", flow["after"], identity)
            check(name + ".file comparisons", all(c["passed"] for c in flow["checks"]), True)
            check(name + ".file SHA", flow["fixture_after_sha256"], source_hash)
            check(name + ".no blocked reads", flow.get("blocked", []), [])
            rows = [json.loads(line) for line in (folder / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
            check(name + ".calls", len(rows), flow["calls"])
            active, retired = set(), set()

            def object_ids(value):
                if isinstance(value, dict):
                    if "__handle__" in value: yield value["__handle__"]
                    for child in value.values(): yield from object_ids(child)
                elif isinstance(value, list):
                    for child in value: yield from object_ids(child)

            for index, row in enumerate(rows, 1):
                label = name + ".rpc" + str(index)
                request, frame = row["request"], json.loads(row["response"])
                check(label + ".transport", [row["http_status"], frame.get("id"), row.get("failure"), frame.get("error")],
                      [200, request["id"], None, None])
                method, params = request["method"], request["params"]
                if method == "bridge.free":
                    token = params["handle"]
                    active.discard(token)
                    retired.add(token)
                elif method == "bridge.call":
                    token = params.get("handle")
                    if token is not None: check(label + ".live receiver", token in active, True)
                    for token in object_ids(params.get("args", [])):
                        check(label + ".live argument", token in active, True)
                for token in object_ids(frame.get("result")):
                    check(label + ".token range", type(token) is int and 1 <= token <= 2147483647, True)
                    check(label + ".no retired revival", token in retired, False)
                    active.add(token)
            check(name + ".all acquired references freed", sorted(active), [])
            runs.append({"path": str(folder), "calls": len(rows), "checks": len(flow["checks"]),
                         "report_sha256": sha(folder / "report.json"), "rpc_sha256": sha(folder / "rpc.jsonl")})
        lifetime = read(batch / "lifetime-live-v1/trace.json")
        check("lifetime.trace errors", lifetime["messages"] + lifetime["failures"], [])
        gui = read(batch / "lifetime-live-v1/report.json")["window_thread_ids"]
        events = [event for operation in lifetime["operations"] for event in operation["events"]]
        check("lifetime.native GUI thread", all(event["tid"] in gui for event in events), True)
        check("lifetime.no dropped events", sum(operation["dropped"] for operation in lifetime["operations"]), 0)
        check("lifetime.native events present", len(events) > 0, True)
        structured = read(batch / "structured-verification-v1.json")
        check("structured.raw evidence replay", structured["status"], "passed")
        check("structured.raw domain coverage", structured["counts"], {"attributes": 451, "fx": 11})
        check("structured.replay verifier", structured["verifier_sha256"], sha(ROOT / "tools/verify_structured_reads_evidence.py"))
        files = ["sdk/core/sv_bridge_json.h", "sdk/core/sv_bridge_json.c", "sdk/backend/live/bridge.c",
                 "sdk/backend/mock/sv_mock_bridge.c", "sdk/backend/live/sv_layout.h",
                 "sdk/tests/test_bridge_json.c", "sdk/tests/test_mock_bridge.c", "docs/BRIDGE_JSON.md",
                 "tools/probe_bridge_handle_identity.py", "tools/verify_bridge_handle_identity.py",
                 "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md",
                 "tools/probe_var_lifetimes.py", "tools/probe_structured_reads.py",
                 "tools/verify_structured_reads_evidence.py",
                 "tools/revalidate_sample_reads.py", "tools/revalidate_sample_curves.py",
                 "tools/revalidate_live_readonly.py", "tools/deploy_abi_read_fixes.py", "adapter/dwmapi.def"]
        for name in files:
            path, copy = ROOT / name, out / "sources" / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
            check("snapshot." + name, sha(copy), sha(path))
            snapshots.append({"path": name, "sha256": sha(copy)})
    report = {"status": "passed" if all(c["passed"] for c in checks) else "failed",
              "verifier_sha256": sha(Path(__file__)),
              "checks": checks, "runs": runs, "sources": snapshots, "source_sha256": source_hash,
              "limits": ["Registry identity only; no cross-process IDs or deleted-model weak-target validity proof.",
                         "Exhaustion and full simultaneous capacity are isolated C tests, not live host coverage."]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(checks), "failed": [c["path"] for c in checks if not c["passed"]]}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
