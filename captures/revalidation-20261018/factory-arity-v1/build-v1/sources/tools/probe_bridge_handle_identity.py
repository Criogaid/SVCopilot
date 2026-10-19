"""Read-only handle reuse/reload probe on an ownership-proven sample host.

Reads track names; only registry free and internal reload of the unchanged test
copy alter state. No model setters, raw pointers, Lua, input, restart or saving.
Baseline explicitly expects wrong-object reads, never labels them parity.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import sys

from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, sha

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--cycles", type=int, default=520)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures") or not 1 <= args.cycles <= 2048:
        raise SystemExit("New captures directory and1..2048 cycles required")
    out.mkdir(parents=True)
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    data = json.loads(source.read_bytes().rstrip(b"\0"))
    names = [t["name"] for t in data["tracks"]]
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "baseline": args.baseline,
        "source_sha256": sha(source), "tool_sha256": sha(Path(__file__)), "calls": 0, "checks": [], "cycles": [],
        "limits": ["Registry identity across free/reallocation and same-copy reload only.",
                   "Does not prove cross-process tokens, model deletion/weak-target lifetime, raw C pointer safety, threads or undo."]}
    process = restore = None
    restore_needed = False
    log = (out / "rpc.jsonl").open("x", encoding="utf-8")

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, actual, expected):
        good = actual == expected
        report["checks"].append({"path": label, "actual": actual, "expected": expected, "passed": good})
        if not good: raise RuntimeError(label)

    def rpc(method, params=None, error=None):
        if method not in {"bridge.call", "bridge.free", "sv_get_project_info", "ui.open_project"}:
            raise ValueError(method)
        params = params or {}
        if method == "bridge.call" and params["method"] not in {"getProject", "getTrack", "getName", "Track.getName", "getNumTracks", "Project.getNumTracks"}:
            raise ValueError(params)
        report["calls"] += 1
        row = {"request": {"jsonrpc": "2.0", "id": report["calls"], "method": method, "params": params}}
        connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            connection.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame["id"] != row["request"]["id"]:
                raise RuntimeError("Invalid response")
            if error is not None:
                check("expected error", frame.get("error", {}).get("code"), error)
                return frame
            if "error" in frame: raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            connection.close()
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()

    def call(method, handle=None, values=None, error=None):
        return rpc("bridge.call", {"method": method, "args": values or [], **({"handle": handle} if handle is not None else {})}, error)

    def obj(method, handle=None, values=None):
        return call(method, handle, values)["__handle__"]

    def free(handle):
        return rpc("bridge.free", {"handle": handle})

    try:
        report["before"] = snapshot()
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("owned process", [report["before"], args.pid, owned["status"], owned["creation_flags"]],
            [owned["after"], owned["new_pid"], "deployed_and_open_readback_passed", "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        process = Process(args.pid)
        check("adapter identity", sha(process.path.with_name("dwmapi.dll")), sha(ROOT / "adapter/dwmapi.dll"))
        check("owned adapter", sha(process.path.with_name("dwmapi.dll")), owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("source baseline", sha(source), owned["fixture"]["sha256"])
        check("restore copy", restore.is_relative_to(ROOT / "captures") and sha(restore) == sha(source), True)
        check("loaded copy", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
        check("different track names", names[0] != names[1], True)
        report.update(ownership={"path": str(owned_path), "sha256": sha(owned_path)},
            restore={"path": str(restore), "sha256": sha(restore)}, adapter_sha256=owned["installed_after_sha256"])
        (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        restore_needed = True
        project = obj("getProject")
        first = obj("getTrack", project, [1])
        check("first name", call("getName", first), names[0])
        free(first)
        second = obj("getTrack", project, [2])
        report["reuse"] = {"old": first, "new": second, "old_name": names[0], "new_name": names[1]}
        check("free/reuse token equality", first == second, args.baseline)
        for method in ("getName", "Track.getName"):
            if args.baseline: check("baseline stale wrong-object read", call(method, first), names[1])
            else: call(method, first, error=-32004)
        free(first)
        if args.baseline: call("getName", second, error=-32004)
        else:
            check("stale free preserves new", call("getName", second), names[1])
            free(second)
        old_project = project
        rpc("ui.open_project", {"path": restore.as_posix()})
        project = obj("getProject")
        report["reload"] = {"old": old_project, "new": project}
        check("reload token equality", old_project == project, args.baseline)
        if args.baseline: check("baseline stale reload read", call("getNumTracks", old_project), len(names))
        else:
            for method in ("getNumTracks", "Project.getNumTracks"):
                call(method, old_project, error=-32004)
        free(old_project)
        if args.baseline:
            call("getNumTracks", project, error=-32004)
            project = obj("getProject")
        else:
            check("stale reload free preserves new", call("getNumTracks", project), len(names))
            # Any argument here violates arity, so even a broken stale-argument
            # guard cannot enter a native method with an invalid typed argument.
            call("getNumTracks", project, [{"__handle__": first}], error=-32602)
        if not args.baseline:
            seen = set()
            previous = None
            for i in range(args.cycles):
                current = obj("getTrack", project, [i % len(names) + 1])
                check("fresh token", current not in seen and current > 0, True)
                if previous is not None:
                    call("Track.getName", previous, error=-32004)
                    free(previous)
                check("cycle name", call("getName", current), names[i % len(names)])
                free(current)
                call("getName", current, error=-32004)
                seen.add(current)
                report["cycles"].append(current)
                previous = current
                if i % 100 == 99:
                    save()
                    print(f"Verified {i+1}/{args.cycles} handle lifetimes", flush=True)
            check("tokens above slot capacity", max(seen) > 512, True)
            for old in (first, second, old_project):
                call("getName", old, error=-32004)
        free(project)
        report["status"] = "baseline_alias_observed_restore_pending" if args.baseline else "identity_passed_restore_pending"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        if restore_needed:
            try:
                check("identity before restore", snapshot(), report["before"])
                check("copy before restore", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
                rpc("ui.open_project", {"path": restore.as_posix()})
                report["restored_info"] = rpc("sv_get_project_info")
                check("restored path", str(Path(report["restored_info"]["fileName"]).resolve()), str(restore))
                alive, code = process.state(10000)
                check("survival10s", [alive, code], [True, None])
                if report["status"].endswith("_restore_pending"):
                    report["status"] = "baseline_handle_alias_confirmed" if args.baseline else "identity_and_restore_passed"
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        report.update(after=snapshot(), source_after_sha256=sha(source))
        if report["after"] != report.get("before"): report["status"] = "identity_changed"
        if sha(source) != report["source_sha256"] or (restore and sha(restore) != report["source_sha256"]):
            report["status"] = "source_changed"
        save()
        log.close()
        if process: process.close()
        print(json.dumps({"status": report["status"], "calls": report["calls"], "checks": len(report["checks"])}), flush=True)
    return 0 if report["status"] in {"baseline_handle_alias_confirmed", "identity_and_restore_passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
