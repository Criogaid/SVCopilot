"""Reload only a byte-exact sample copy in an explicitly identified test host.

Exercises native project open with a live SDK environment and an outstanding
bridge handle. Never modifies the source fixture, saves projects or evaluates Lua.
"""
from dataclasses import asdict
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import sys

from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, FIXTURE, sha

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process, Report, BridgeTest, handle_value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--fixture", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    fixture = args.fixture.resolve()
    out = (ROOT / args.out).resolve()
    if not fixture.is_relative_to(ROOT / "captures") or fixture == FIXTURE or sha(fixture) != sha(FIXTURE):
        raise SystemExit("Only a byte-exact sample copy under captures is permitted")
    if not out.is_relative_to(ROOT / "captures") or out.exists():
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    before = snapshot()
    if before["pid"] != args.pid:
        raise SystemExit("Listener differs from explicit test host PID")
    process = Process(args.pid)
    report = Report(args.pid, str(process.path), sha(process.path.with_name("dwmapi.dll")))
    test = BridgeTest(process, report)
    metadata = {"utc": datetime.now(timezone.utc).isoformat(), "before": before,
                "tool_sha256": sha(Path(__file__)), "fixture": str(fixture), "source_sha256": sha(FIXTURE),
                "limit": "Stale handle checked before any new bridge handle allocation; no general generation/ABA proof."}
    try:
        if report.adapter_sha256 != sha(ROOT / "adapter/dwmapi.dll"):
            raise RuntimeError("Installed/local adapter mismatch")
        loaded = test.result("sv_get_project_info", {})
        if Path(loaded["fileName"]).resolve() != fixture:
            raise RuntimeError("Test host is not already on the sample copy")
        metadata["session_before"] = test.result("session.status", {})
        handle = handle_value(test.call("getProject", []))
        metadata["session_with_handle"] = test.result("session.status", {})
        if not metadata["session_with_handle"]["active"]:
            raise RuntimeError("Fixture did not establish an active environment")
        metadata["open_result"] = test.result("ui.open_project", {"path": str(fixture)})
        stale = test.request("bridge.call", {"handle": handle, "method": "getNumTracks", "args": []})
        if stale.get("error", {}).get("code") != -32004:
            raise RuntimeError(f"Old handle not rejected: {stale}")
        info = test.result("sv_get_project_info", {})
        expected = json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
        if Path(info["fileName"]).resolve() != fixture or info["trackCount"] != len(expected["tracks"]):
            raise RuntimeError("Reload content identity mismatch")
        metadata["session_after"] = test.result("session.status", {})
        report.alive, report.exit_code = process.state(10000)
        if not report.alive or snapshot() != before:
            raise RuntimeError("Exact host exited or listener changed")
        if sha(FIXTURE) != metadata["source_sha256"] or sha(fixture) != sha(FIXTURE):
            raise RuntimeError("Fixture bytes changed")
        report.status = "native_reload_and_stale_handle_check_passed"
    except Exception as exc:
        report.status, report.failure = "failed", repr(exc)
        raise
    finally:
        metadata.update(report=asdict(report), after=snapshot(), fixture_after_sha256=sha(fixture))
        (out / "report.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        process.close()
        print(json.dumps({"status": report.status, "calls": len(report.calls)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
