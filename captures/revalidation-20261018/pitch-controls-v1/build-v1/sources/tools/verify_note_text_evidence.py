"""Replay Note text raw traffic/native observations and checkpoint sources.

No host API calls: checkpoint only reads live process/disk identity.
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
    parser.add_argument("--checkpoint", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    batch = ROOT / "captures/revalidation-20261018/note-text-v1"
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    fixture = read(source)
    library = {group["uuid"]: group for group in fixture["library"]}
    checks, summaries, snapshots = [], [], []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def expected(key):
        saved = library[key[0]]["notes"][key[1]]
        return {"lyrics": saved.get("lyrics", ""), "phonemes": saved.get("phonemes", ""),
                "language": saved.get("attributes", {}).get("languageOverride", "")}

    before = json.loads((batch / "before/manifest.json").read_text(encoding="utf-8-sig"))
    for row in before:
        check("before snapshot " + row["path"], sha(batch / "before" / row["path"]), row["sha256"])

    getters = {"getLyrics": "lyrics", "getPhonemes": "phonemes", "getLanguageOverride": "language"}
    for name, baseline, retention in (("baseline-v1", True, False), ("sdk-live-v2", False, False), ("retention-v1", False, True)):
        run = batch / name
        flow = read(run / "report.json")
        check(name + ".status", flow["status"], "baseline_aliasing_no_dispatch_confirmed" if baseline else "note_text_retention_passed" if retention else "note_text_reads_passed")
        check(name + ".tool", sha(run / "tool.py"), flow["tool_sha256"])
        check(name + ".checks", all(c["passed"] for c in flow["checks"]), True)
        check(name + ".identity", flow["after"], flow["before"])
        check(name + ".copy", sha(Path(flow["fixture"]["path"])), sha(source))
        check(name + ".recorded copy", flow["fixture"]["sha256"], sha(source))
        owned_path = Path(flow["ownership"]["path"])
        check(name + ".ownership hash", sha(owned_path), flow["ownership"]["sha256"])
        owned = read(owned_path)
        check(name + ".owned identity", flow["before"], owned["after"])
        check(name + ".owned DLL", flow["adapter_sha256"], owned["installed_after_sha256"])
        rows = [json.loads(line) for line in (run / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(name + ".calls", len(rows), flow["calls"])
        models, seen, current_lyrics = {}, {}, {}
        target = None
        for i, row in enumerate(rows, 1):
            label = name + ".rpc" + str(i)
            request, response = row["request"], json.loads(row["response"])
            check(label + ".transport", [row["http_status"], response.get("id"), response.get("error"), row.get("failure")], [200, request["id"], None, None])
            method, params, result = request["method"], request["params"], response["result"]
            if method == "bridge.call":
                method, token, values = params["method"], params.get("handle"), params["args"]
                if token is not None:
                    check(label + ".live receiver", token in models, True)
                if method == "getProject":
                    models[result["__handle__"]] = ("project", None)
                elif method == "getNoteGroup":
                    models[result["__handle__"]] = ("group", fixture["library"][values[0]-1]["uuid"])
                elif method == "getNote":
                    models[result["__handle__"]] = ("note", (models[token][1], values[0]-1))
                elif method == "getUUID":
                    check(label + ".UUID", result, models[token][1])
                elif method == "getNumNoteGroupsInLibrary":
                    check(label + ".library count", result, len(library))
                elif method == "getNumNotes":
                    check(label + ".note count", result, len(library[models[token][1]]["notes"]))
                elif method in getters:
                    key, field = models[token][1], getters[method]
                    wanted = current_lyrics.get(key, expected(key)[field]) if field == "lyrics" else expected(key)[field]
                    check(label + ".independent file or controlled edit", result, wanted)
                    seen[key] = seen.get(key, []) + [field]
                elif retention and method == "newUndoRecord":
                    check(label + ".project bracket", models[token][0], "project")
                elif retention and method == "setLyrics":
                    target = models[token][1]
                    check(label + ".controlled setter", values, [expected(target)["lyrics"] + " RV 验证 🎵"])
                    current_lyrics[target] = values[0]
                else:
                    check(label + ".unexpected method", method, "allowlisted read")
            elif method == "bridge.free":
                check(label + ".owned free", params["handle"] in models, True)
                models.pop(params["handle"], None)
                check(label + ".freed", result, {"freed": True})
            elif method == "sv_get_project_info":
                check(label + ".project path", str(Path(result["fileName"]).resolve()), flow["fixture"]["path"])
                check(label + ".tracks", result["trackCount"], len(fixture["tracks"]))
            elif retention and method in ("sv_undo", "sv_redo"):
                check(label + ".history result", result["redone" if method == "sv_redo" else "undone"], True)
                current_lyrics[target] = expected(target)["lyrics"] + (" RV 验证 🎵" if method == "sv_redo" else "")
            elif retention and method == "ui.open_project":
                check(label + ".released before reload", models, {})
                check(label + ".reload input", str(Path(params["path"]).resolve()), flow["fixture"]["path"])
                check(label + ".reload result", str(Path(result["fileName"]).resolve()), flow["fixture"]["path"])
            else:
                check(label + ".unexpected RPC", method, "allowlisted read")
        check(name + ".all handles released", models, {})
        required = {(fixture["library"][0]["uuid"], 0)} if baseline or retention else {(u, i) for u, g in library.items() for i in range(len(g["notes"]))}
        check(name + ".raw coverage", sorted(seen), sorted(required))
        for key, fields in seen.items():
            check(name + str(key) + ".three reads plus history", fields, ["lyrics", "phonemes", "language"] + (["lyrics"]*4 if retention else []))
        check(name + ".C coverage", sorted((item["uuid"], item["index"]) for item in flow["reads"]), sorted(required))
        c_calls = 0
        for item in flow["reads"]:
            key = (item["uuid"], item["index"])
            wanted = expected(key)
            label = name + str(key)
            check(label + ".expected", item["expected"], wanted)
            check(label + ".official", item["official"], wanted)
            for capture in item["observations"]:
                check(label + ".single body", len(capture["observations"]), 1)
                obs = capture["observations"][0]
                check(label + obs["key"] + ".text", obs["text"], wanted[obs["key"]])
                check(label + obs["key"] + ".native alias", obs["result"], obs["native"])
                check(label + obs["key"] + ".STRING tag", obs["tag"], "0x1415c3a50")
                check(label + obs["key"] + ".GUI", obs["tid"] in flow["identity"]["gui"], True)
                if "sdk" in obs:
                    c_calls += 3
                    check(label + ".C simultaneous values", obs["sdk"]["values"], wanted)
                    check(label + ".C Note", obs["sdk"]["raw"], obs["raw"])
                    for field in wanted:
                        check(label + field + ".C native pointer alias", obs["sdk"]["pointers"][field] == obs["nativePointers"][field], baseline)
                    check(label + ".C GUI casts", all(e["raw"] == obs["raw"] and e["target"] == "0x1418b0878" and e["tid"] in flow["identity"]["gui"] for e in capture["events"]), True)
            if "worker" in item:
                worker = item["worker"]
                c_calls += 3
                check(label + ".worker values", worker["values"], wanted)
                check(label + ".worker caller", worker["tid"] not in flow["identity"]["gui"], True)
                check(label + ".worker cast count", len(worker["events"]), 0 if baseline else 3)
                check(label + ".worker GUI casts", all(e["raw"] == worker["raw"] and e["tid"] in flow["identity"]["gui"] for e in worker["events"]), True)
            if retention:
                history = item["history"]
                check(label + ".history phases", [h["phase"] for h in history], ["edited", "undo", "redo", "undo-final"])
                for phase in history:
                    check(label + phase["phase"] + ".official history", phase["official"], wanted["lyrics"] + (" RV 验证 🎵" if phase["phase"] in ("edited", "redo") else ""))
                    check(label + phase["phase"] + ".retained", phase["retained"]["values"], wanted)
                    check(label + phase["phase"] + ".same caller", phase["retained"]["tid"], item["worker"]["tid"])
        summaries.append({"name": name, "calls": len(rows), "notes": len(seen), "C_calls": c_calls, "raw_sha256": sha(run / "rpc.jsonl")})

    raw = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
    for label in ("lyrics", "phonemes", "language", "dynamicCast"):
        row = read(batch / "static-v1" / (label + ".json"))
        start, end = int(row["va"], 16)-0x140000000, int(row["end_va"], 16)-0x140000000
        check(label + ".complete input bytes", row["bytes_hex"], raw[start:end].hex())
        for name in ("baseline-v1", "sdk-live-v2", "retention-v1"):
            text = (batch / name / "probe.js").read_text(encoding="utf-8")
            literal = json.loads(re.search(r"const evidence=(.*?), fields=", text)[1])
            check(name + label + ".loaded-byte guard", literal[label], {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]})
    for name, marker in (("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:"),
                         ("note-text-test-v2.log", "0 failures, 25/25 copies freed")):
        check(name, marker in (batch / name).read_text(encoding="utf-8"), True)
    failed = read(batch / "sdk-live-v1/report.json")
    check("retained failed probe", [failed["status"], failed["failure"]], ["failed", "RuntimeError('GUI C casts')"])
    check("failed probe exact process survived", failed["after"], failed["before"])
    scalar = read(batch / "scalars-live-v1/report.json")
    check("scalar regression status", scalar["status"], "note_scalar_reads_passed")
    scalar_notes = []
    for phase in scalar["phases"]:
        uuid, index = phase["label"].split("/")
        saved = library[uuid]["notes"][int(index)]
        wanted = {"pitch": saved["pitch"], "detune": saved.get("detune", 0), "mode": 1, "detached": False,
                  "onset": str(saved["onset"]), "duration": str(saved["duration"])}
        check("scalar " + phase["label"] + ".one event", len(phase["events"]), 1)
        event = phase["events"][0]
        check("scalar " + phase["label"] + ".C vs file", event["sdk"], wanted)
        check("scalar " + phase["label"] + ".official/native", [event["officialPitch"], event["nativePitch"]], [wanted["pitch"]]*2)
        scalar_notes.append((uuid, int(index)))
    check("scalar regression coverage", sorted(scalar_notes), sorted((u,i) for u,g in library.items() for i in range(len(g["notes"]))))

    # Reuse the inspected file projection, supplying recorded responses only.
    # Recompute every comparison; do not trust the saved passed flags.
    import revalidate_sample_reads as reads
    content = read(batch / "content-live-v1/report.json")
    content_rows = [json.loads(line) for line in (batch / "content-live-v1/rpc.jsonl").read_text(encoding="utf-8").splitlines()]
    class ReplayAudit(reads.Audit):
        def __init__(self):
            self.report = {"checks": []}
            self.require_adapter_match = True
            self.index = 0

        def save(self):
            pass  # Replay keeps comparisons in memory; never rewrites live logs.

        def request(self, method, params=None):
            row = content_rows[self.index]
            self.index += 1
            request, response = row["request"], json.loads(row["response"])
            check("content RPC" + str(self.index) + ".request", [request["method"], request["params"]], [method, params or {}])
            check("content RPC" + str(self.index) + ".transport", [row["http_status"], response.get("id"), response.get("error"), row.get("failure")], [200, request["id"], None, None])
            return response["result"]
    old_fixture, old_snapshot = reads.FIXTURE, reads.snapshot
    try:
        reads.FIXTURE = Path(content["fixture"]["path"])
        reads.snapshot = lambda: content["before"]
        replay = ReplayAudit()
        replay.run(True)
        for item in replay.report["checks"]:
            checks.append({**item, "path": "content replay." + item["path"]})
        check("content all responses consumed", replay.index, len(content_rows))
        check("content comparison count", len(replay.report["checks"]), 3770)
    finally:
        reads.FIXTURE, reads.snapshot = old_fixture, old_snapshot

    automation = read(batch / "automation-live-v1/report.json")
    curves = {g["uuid"]+"/"+kind: value["points"] for g in fixture["library"]+[t["mainGroup"] for t in fixture["tracks"]] for kind,value in g["parameters"].items()}
    automation_rows = [json.loads(line) for line in (batch / "automation-live-v1/sdk.jsonl").read_text(encoding="utf-8").splitlines()]
    check("Automation SDK coverage", sorted(row["request"]["label"] for row in automation_rows), sorted(curves))
    c_calls = 0
    for row in automation_rows:
        label, value = row["request"]["label"], row["response"]
        kind, points = label.split("/")[1], curves[label]
        c_calls += 6 + len(points)//2
        check(label + ".type survives point reads", [value["type"], value["retainedType"]], [kind]*2)
        check(label + ".counts", [value["count"], len(value["points"]), row["request"]["expectedCount"]], [len(points)//2]*3)
        for index, point in enumerate(value["points"]):
            check(label + f".point{index}.blick", [point["rc"], point["blick"]], [0, str(points[index*2])])
            check(label + f".point{index}.value", abs(point["value"] - points[index*2+1]) < 1e-6, True)
        for key, code in (("onePast", -7), ("negative", -3), ("nullCurve", -3)):
            check(label + "." + key + ".error", value[key]["rc"], code)
            check(label + "." + key + ".unchanged output", value[key]["bytes"], [165]*16)
        check(label + ".null output", value["nullOut"]["rc"], -3)
        check(label + ".unique typed pointer", len(row["captures"]), 1)
        capture = row["captures"][0]
        check(label + ".held raw", [capture["source"], capture["typed"]], [row["request"]["raw"]]*2)
        check(label + ".typed on GUI", capture["tid"] in automation["module_identity"]["guiThreads"], True)
    summaries.append({"name": "automation-live-v1", "calls": automation["calls"], "curves": len(automation_rows), "C_calls": c_calls, "points": sum(len(p)//2 for p in curves.values())})
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        deployment = read(batch / "deployment-v1/report.json")
        check("checkpoint identity", snapshot(), deployment["after"])
        for path in (ROOT / "adapter/dwmapi.dll", Path(deployment["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path), sha(path), deployment["installed_after_sha256"])
        check("PE exports unchanged", exports(ROOT / "adapter/dwmapi.dll"), exports(batch / "deployment-v1/installed-before.dll"))
        def macros(path):
            text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
            return dict(re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M))
        check("all layout values unchanged", macros(ROOT / "sdk/backend/live/sv_layout.h"), macros(batch / "before/sdk/backend/live/sv_layout.h"))
        checkpoint = read(batch / "ida-checkpoint-v1.json")
        check("IDA saved and readback", checkpoint["status"], "saved_and_readback_passed")
        check("IDA readback count", checkpoint["readback_count"], 3)
        check("IDA disk hash", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
        check("IDA notes hash", sha(batch / "ida-notes-v1.json"), checkpoint["notes_sha256"])
        for name in ("content-live-v1", "automation-live-v1"):
            flow = read(batch / name / "report.json")
            check(name + ".status", flow["status"], "passed")
            check(name + ".checks", all(c["passed"] for c in flow["checks"]), True)
            check(name + ".identity", flow["before"], deployment["after"])
            check(name + ".identity after", flow["after"], deployment["after"])
            check(name + ".fixture", flow["fixture"]["sha256"], sha(source))
        check("scalar exact process", scalar["after"], deployment["after"])
        files = ["sdk/backend/live/sv_access.c", "sdk/backend/live/sv_automation.c", "sdk/backend/live/sv_caller_text.h",
                 "sdk/backend/live/sv_layout.h", "sdk/include/sv_sdk.h", "sdk/tests/test_note_text_reads.c",
                 "sdk/tests/test_automation_reads.c", "sdk/tests/run_native_regressions.py", "sdk/core/sv_rpc_scalar.c",
                 "sdk/backend/live/sv_rpc_legacy.c", "tools/probe_note_text_reads.py", "tools/verify_note_text_evidence.py",
                 "tools/revalidate_sample_reads.py", "tools/revalidate_live_readonly.py", "tools/probe_var_lifetimes.py", "sdk/tests/test_bridge_live.py",
                 "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
        for name in files:
            path, copy = ROOT / name, out / "sources" / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
            check(name + ".snapshot", sha(copy), sha(path))
            snapshots.append({"path": name, "sha256": sha(copy)})
    report = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "checks": checks, "runs": summaries,
              "sources": snapshots, "tool_sha256": sha(Path(__file__)), "limits": ["Read-only saved evidence replay, no new ABI calls.", "No model deletion, arbitrary dangling pointers, whole SDK or CRUD completion claim."]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(checks), "failures": [c["path"] for c in checks if not c["passed"]]}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
