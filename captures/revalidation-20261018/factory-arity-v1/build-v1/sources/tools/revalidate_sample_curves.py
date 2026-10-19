"""Read existing curves; compare type/mode and saved control point values.

Nested result encoding failures are recorded as blocked coverage, not ABI
failures or passes. No mutation or blanket execution of old live suites.
"""
import argparse
import json
from pathlib import Path

import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

reads.GETTERS |= frozenset({"getParameter", "getType", "getInterpolationMethod", "getAllPoints", "get"})


class Curves(reads.Audit):
    def curve_group(self, handle, group):
        for kind, curve in group["parameters"].items():
            path = f"groups[{group['uuid']}].parameters[{kind}]"
            ah = self.obj("getParameter", handle, [kind])
            self.field(path + ".type", "getType", ah, kind)
            self.field(path + ".mode", "getInterpolationMethod", ah, curve["mode"])
            points = curve["points"]
            if len(points) % 2:
                raise RuntimeError("Expected interleaved file points")
            expected = [points[i:i+2] for i in range(0, len(points), 2)]
            try:
                actual = self.call("getAllPoints", ah)
            except reads.RpcError as exc:
                if exc.frame["error"].get("code") not in (-32603, -32006):
                    raise
                self.report.setdefault("blocked", []).append({"path": path + ".allPoints",
                    "error": exc.frame["error"], "file_point_count": len(expected),
                    "meaning": "RPC result unavailable; not proof that host getter failed"})
            else:
                if not expected:
                    self.check(path + ".allPoints", actual, [])
                else:
                    count = len(actual) if isinstance(actual, list) else None
                    if not self.check(path + ".allPoints.count", count, len(expected)):
                        raise RuntimeError("Unexpected complete point collection")
                    for index, (point, wanted) in enumerate(zip(actual, expected)):
                        if not isinstance(point, list) or len(point) != 2:
                            raise RuntimeError("Expected [blick,value] point")
                        self.check(f"{path}.allPoints[{index}].blick", point[0], wanted[0])
                        self.check(f"{path}.allPoints[{index}].value", point[1], wanted[1], 1e-6)
            for index, (blick, value) in enumerate(expected):
                self.check(f"{path}.controlPoints[{index}].value", self.call("get", ah, [blick]), value, 1e-6)
            self.free(ah)

    def run(self, content):
        super().run(False)
        fixture = json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
        project = self.obj("getProject")
        library = {g["uuid"]: g for g in fixture["library"]}
        for index in range(len(library)):
            gh = self.obj("getNoteGroup", project, [index + 1])
            uuid = self.call("getUUID", gh)
            self.curve_group(gh, library[uuid])
            self.free(gh)
            print(f"library curves {index + 1}/{len(library)}", flush=True)
            self.save()
        for i, track in enumerate(fixture["tracks"]):
            th = self.obj("getTrack", project, [i+1])
            rh = self.obj("getGroupReference", th, [1])
            gh = self.obj("getTarget", rh)
            self.field(f"tracks[{i}].main.uuid", "getUUID", gh, track["mainGroup"]["uuid"])
            self.curve_group(gh, track["mainGroup"])
            for handle in (gh, rh, th):
                self.free(handle)
        self.free(project)
        self.request("session.status")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, default=reads.FIXTURE)
    parser.add_argument("--require-adapter-match", action="store_true")
    args = parser.parse_args()
    reads.FIXTURE = args.fixture.resolve()
    out = (reads.ROOT / args.out).resolve()
    if not out.is_relative_to(reads.ROOT / "captures") or out.exists():
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    audit = Curves(out)
    audit.require_adapter_match = args.require_adapter_match
    audit.report["tool_sha256"] = reads.sha(Path(__file__))
    audit.report["client_sha256"] = reads.sha(Path(reads.__file__))
    try:
        audit.run(True)
        audit.report["status"] = ("mismatches" if any(not c["passed"] for c in audit.report["checks"])
                                  else "partial" if audit.report.get("blocked") else "passed")
    except Exception as exc:
        audit.report.update(status="failed", failure=repr(exc))
        raise
    finally:
        audit.report["after"] = snapshot()
        audit.report["fixture_after_sha256"] = reads.sha(reads.FIXTURE)
        if audit.report.get("before") != audit.report["after"] or audit.report.get("fixture", {}).get("sha256") != reads.sha(reads.FIXTURE):
            audit.report["status"] = "identity_or_fixture_changed"
        audit.save()
        audit.log.close()
        print(json.dumps({k: audit.report[k] for k in ("status", "calls")}, ensure_ascii=False))
    return 0 if audit.report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
