"""Read-only sample audit: explicit getter allowlist, no Lua/setter/lifecycle calls.

The file is the independent expected value, not a second host getter. Bridge
handles are released after use. The source fixture and listener identity must
remain unchanged; on transport/encoding failure no business call is retried.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path
import time

from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
GETTERS = frozenset("""getProject getNumTracks getFileName getDuration getTimeAxis
getNumNoteGroupsInLibrary getNoteGroup getTrack getName getNumGroups
getGroupReference getMixer getTarget getTimeOffset getPitchOffset isMain
isInstrumental isMuted getUUID getNumNotes getNote getPitch getOnset
getLyrics getPhonemes getDetune getLanguageOverride getGainDecibel getPan isSolo
getAllTempoMarks getAllMeasureMarks""".split())
RPC_READS = frozenset("""session.status bridge.ping sv_get_project_info
sv_get_track_info sv_get_track_name sv_get_notes sv_timeaxis_info
sv_timeaxis_get_tempo sv_timeaxis_get_meter""".split())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RpcError(RuntimeError):
    def __init__(self, frame):
        super().__init__(frame)
        self.frame = frame


class Audit:
    def __init__(self, out):
        self.out = out
        self.report = {"utc": datetime.now(timezone.utc).isoformat(),
                       "status": "incomplete", "checks": [], "calls": 0,
                       "limits": ["Current installed adapter; disk hashes do not prove loaded image bytes.",
                                  "One existing fixture, no mutation, bounds, undo, repaint or string ownership proof.",
                                  "Bridge may create an SDK script environment; audit never evaluates Lua or finishes it."]}
        self.methods = Counter()
        self.require_adapter_match = False
        self.ensure_ascii = True
        self.log = (out / "rpc.jsonl").open("x", encoding="utf-8")

    def save(self):
        self.report["methods"] = dict(self.methods)
        (self.out / "report.json").write_text(json.dumps(self.report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def request(self, method, params=None):
        if method not in RPC_READS | {"bridge.call", "bridge.free"}:
            raise ValueError(f"RPC not permitted: {method}")
        params = {} if params is None else params
        if method == "bridge.call" and params.get("method") not in GETTERS:
            raise ValueError(f"Getter not permitted: {params}")
        self.report["calls"] += 1
        frame = {"jsonrpc": "2.0", "id": self.report["calls"], "method": method, "params": params}
        self.methods[params.get("method", method) if isinstance(params, dict) else method] += 1
        obs = {"utc": datetime.now(timezone.utc).isoformat(), "request": frame}
        wire = json.dumps(frame, allow_nan=False, ensure_ascii=self.ensure_ascii)
        obs["request_json"] = wire
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=5)
        start = time.monotonic()
        try:
            conn.request("POST", "/", wire.encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(65537)
            obs.update(http_status=response.status, response=raw.decode("utf-8"))
            if response.status != 200 or len(raw) > 65536:
                raise RuntimeError("Invalid HTTP response")
            result = json.loads(raw)
            if result.get("id") != frame["id"]:
                raise RuntimeError(result)
            if "error" in result:
                raise RpcError(result)
            if "result" not in result:
                raise RuntimeError(result)
            # Production dispatcher has a separately reproduced 1 s completion
            # flaw. A slow reply is not accepted as evidence of completed work.
            if time.monotonic() - start >= 0.9:
                raise RuntimeError("Slow reply: dispatcher completion cannot be assumed")
            return result["result"]
        except Exception as exc:
            obs["failure"] = repr(exc)
            raise
        finally:
            obs["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
            self.log.write(json.dumps(obs, ensure_ascii=False) + "\n")
            self.log.flush()
            conn.close()

    def call(self, method, handle=None, args=None):
        params = {"method": method, "args": args or []}
        if handle is not None:
            params["handle"] = handle
        return self.request("bridge.call", params)

    def obj(self, method, handle=None, args=None):
        result = self.call(method, handle, args)
        if not isinstance(result, dict) or type(result.get("__handle__")) is not int:
            raise RuntimeError(f"Expected object handle: {method}: {result!r}")
        return result["__handle__"]

    def free(self, handle):
        self.request("bridge.free", {"handle": handle})

    def check(self, path, actual, expected, tolerance=None):
        passed = (abs(actual - expected) <= tolerance if tolerance is not None
                  and isinstance(actual, (int, float)) else actual == expected)
        self.report["checks"].append({"path": path, "actual": actual,
                                      "expected": expected, "passed": passed})
        return passed

    def field(self, path, method, handle, expected, tolerance=None):
        return self.check(path, self.call(method, handle), expected, tolerance)

    def group(self, handle, expected, path, notes):
        self.field(path + ".uuid", "getUUID", handle, expected["uuid"])
        self.field(path + ".name", "getName", handle, expected["name"])
        count = self.call("getNumNotes", handle)
        if not self.check(path + ".numNotes", count, len(expected["notes"])):
            raise RuntimeError("Note count mismatch; do not index an uncertain group")
        if not notes:
            return
        for index, note in enumerate(expected["notes"]):
            nh = self.obj("getNote", handle, [index + 1])
            for field, getter, default in (("pitch", "getPitch", None), ("onset", "getOnset", None),
                                           ("duration", "getDuration", None), ("lyrics", "getLyrics", ""),
                                           ("phonemes", "getPhonemes", ""), ("detune", "getDetune", 0)):
                self.field(f"{path}.notes[{index}].{field}", getter, nh, note.get(field, default))
            self.field(f"{path}.notes[{index}].languageOverride", "getLanguageOverride", nh,
                       note.get("attributes", {}).get("languageOverride", ""))
            self.free(nh)

    def run(self, content):
        self.report["before"] = snapshot()
        self.report["fixture"] = {"path": str(FIXTURE), "sha256": sha(FIXTURE)}
        self.report["disk_files"] = [{"path": str(p), "sha256": sha(p)} for p in
                                     (ROOT / "adapter/dwmapi.dll", Path(self.report["before"]["path"]).with_name("dwmapi.dll"))]
        if self.require_adapter_match and len({x["sha256"] for x in self.report["disk_files"]}) != 1:
            raise RuntimeError("Installed adapter differs from current build")
        fixture = json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
        self.request("session.status")
        self.request("bridge.ping")
        info = self.request("sv_get_project_info")
        self.check("legacy.project.trackCount", info["trackCount"], len(fixture["tracks"]))
        if not self.check("legacy.project.fileName", Path(info["fileName"]).resolve(), FIXTURE.resolve()):
            # Convert Path values before serializing the evidence.
            self.report["checks"][-1].update(actual=str(info["fileName"]), expected=str(FIXTURE))
            raise RuntimeError("Loaded project path differs from preferred fixture")
        self.report["checks"][-1].update(actual=str(info["fileName"]), expected=str(FIXTURE))
        if not content:
            return
        project = self.obj("getProject")
        if not self.field("bridge.project.numTracks", "getNumTracks", project, len(fixture["tracks"])):
            raise RuntimeError("Track count mismatch")
        self.field("bridge.project.fileName", "getFileName", project, info["fileName"])
        # Two host paths agree is consistency only, not independent duration semantics.
        self.check("consistency.project.duration", self.call("getDuration", project), info["durationBlick"])
        library = {group["uuid"]: group for group in fixture["library"]}
        if not self.field("bridge.project.libraryCount", "getNumNoteGroupsInLibrary", project, len(library)):
            raise RuntimeError("Library count mismatch")
        seen = set()
        for index in range(len(library)):
            gh = self.obj("getNoteGroup", project, [index + 1])
            uuid = self.call("getUUID", gh)
            if uuid not in library or uuid in seen:
                raise RuntimeError(f"Unknown/duplicate library UUID {uuid}")
            seen.add(uuid)
            self.group(gh, library[uuid], f"library[{uuid}]", True)
            self.free(gh)
            self.save()
            print(f"library {index + 1}/{len(library)} checked", flush=True)
        for index, track in enumerate(fixture["tracks"]):
            path = f"tracks[{index}]"
            th = self.obj("getTrack", project, [index + 1])
            self.field(path + ".name", "getName", th, track["name"])
            refs = [track["mainRef"], *track["groups"]]
            if not self.field(path + ".numGroups", "getNumGroups", th, len(refs)):
                raise RuntimeError("Reference count mismatch")
            legacy = self.request("sv_get_track_info", {"trackIndex": index})
            for key, expected in (("name", track["name"]), ("numGroups", len(refs)),
                                  ("mainGroupUuid", track["mainGroup"]["uuid"])):
                self.check(f"legacy.{path}.{key}", legacy[key], expected)
            mh = self.obj("getMixer", th)
            for key, getter, default in (("gainDecibel", "getGainDecibel", 0), ("pan", "getPan", 0),
                                          ("mute", "isMuted", False), ("solo", "isSolo", False)):
                self.field(f"{path}.mixer.{key}", getter, mh, track["mixer"].get(key, default),
                           1e-6 if key in ("gainDecibel", "pan") else None)
            self.free(mh)
            for ri, ref in enumerate(refs):
                rp = f"{path}.refs[{ri}]"
                rh = self.obj("getGroupReference", th, [ri + 1])
                for getter, expected in (("getTimeOffset", ref["blickOffset"]), ("getPitchOffset", ref["pitchOffset"]),
                                         ("isMain", ri == 0), ("isInstrumental", ref["isInstrumental"]),
                                         ("isMuted", ref["mute"])):
                    self.field(rp + "." + getter, getter, rh, expected)
                gh = self.obj("getTarget", rh)
                group = track["mainGroup"] if ri == 0 else library[ref["groupID"]]
                self.group(gh, group, rp + ".target", ri == 0)
                legacy_notes = self.request("sv_get_notes", {"track": index, "ref": ri, "max": 8})
                self.check("legacy." + rp + ".total", legacy_notes["total"], len(group["notes"]))
                expected_notes = [{"p": n["pitch"], "on": n["onset"], "d": n["duration"],
                                   "dt": n.get("detune", 0), "l": n.get("lyrics", ""), "ph": n.get("phonemes", ""),
                                   "lang": n.get("attributes", {}).get("languageOverride", "")} for n in group["notes"][:8]]
                self.check("legacy." + rp + ".prefix8", legacy_notes["notes"], expected_notes)
                self.free(gh)
                self.free(rh)
            self.free(th)
            self.save()
            print(f"track {index + 1}/{len(fixture['tracks'])} checked", flush=True)
        self.free(project)
        time_info = self.request("sv_timeaxis_info")
        for kind, method, key in (("tempo", "sv_timeaxis_get_tempo", "tempoCount"),
                                  ("meter", "sv_timeaxis_get_meter", "meterCount")):
            self.check("legacy.time." + key, time_info[key], len(fixture["time"][kind]))
            for i, mark in enumerate(fixture["time"][kind]):
                actual = self.request(method, {"index": i})
                expected = ({"index": i, "blick": mark["position"], "bpm": mark["bpm"]}
                            if kind == "tempo" else {"index": i, "blick": 0, "measure": mark["index"],
                                                     "numerator": mark["numerator"], "denominator": mark["denominator"]})
                if kind == "meter" and mark["index"] != 0:
                    raise RuntimeError("Fixture needs an independent meter position calculation")
                self.check(f"legacy.time.{kind}[{i}]", actual, expected)
        self.request("session.status")


def main():
    global FIXTURE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--content", action="store_true")
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--require-adapter-match", action="store_true")
    args = parser.parse_args()
    FIXTURE = args.fixture.resolve()
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to(ROOT / "captures") or out.exists():
        raise SystemExit("Output must be a NEW directory below captures")
    out.mkdir(parents=True)
    audit = Audit(out)
    audit.require_adapter_match = args.require_adapter_match
    audit.report["tool_sha256"] = sha(Path(__file__))
    try:
        audit.run(args.content)
        audit.report["status"] = "mismatches" if any(not c["passed"] for c in audit.report["checks"]) else "passed"
    except Exception as exc:
        audit.report.update(status="failed", failure=repr(exc))
        raise
    finally:
        audit.report["after"] = snapshot()
        audit.report["fixture_after_sha256"] = sha(FIXTURE)
        if audit.report["before"] != audit.report["after"] or audit.report["fixture"]["sha256"] != sha(FIXTURE):
            audit.report["status"] = "identity_or_fixture_changed"
        audit.save()
        audit.log.close()
        print(json.dumps({k: audit.report[k] for k in ("status", "calls")}, ensure_ascii=False))
    return 0 if audit.report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
