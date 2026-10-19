"""Recompute FX evidence from raw requests, C output bytes and source projects.

Does not trust the live tool's passed counters. No host calls or IDB changes.
"""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

from revalidate_sample_reads import ROOT, sha
from probe_structured_boundaries import differences


def current_getter_layout(run, output, report, result, check, load):
    """Admit only the reviewed zero-arity migration; recompile the public ABI."""
    from audit_c_abi_ida import without_comments
    from verify_track_removal_native import function_tokens
    from verify_model_scalars import compare_scalar_abi

    batch = ROOT / "captures/revalidation-20261018/fx-sdk-v1"
    if run != batch / "sdk-live-v4":
        raise ValueError("Current reuse requires the retained v4 C-byte evidence")
    frozen = batch / "verification-v1-sources"
    manifest = load(frozen / "manifest.json")
    for item in manifest:
        check("frozen digest " + item["path"], sha(frozen / item["path"]) == item["sha256"])
    check("captured public header provenance",
          sha(frozen / "sdk/include/sv_sdk.h") == report["layout_build"]["header_sha256"])
    relative = "sdk/backend/live/sv_fx.c"
    used = set()
    for name in ("fx_key", "fx_object", "fx_double", "fx_enabled", "fx_decode",
                 "fx_read_main", "sv_mixer_get_fx_params_v2"):
        old = function_tokens(frozen / relative, name)
        new = function_tokens(ROOT / relative, name)
        used.update(old)
        if name == "fx_read_main":
            # This exact call is authorized only by the fixed catalogue row below.
            new = " ".join(new).replace("! sv_thunk_arity_is_exact ( entry , 0 )",
                                          "! entry | | entry - > arity ! = 0").split()
        check("current getter consumer " + name, new == old)
    compare_scalar_abi(frozen, used, lambda name, actual, expected: check(name, actual == expected))
    tables = without_comments((ROOT / "sdk/backend/live/sv_thunk_tables.c").read_text(encoding="utf-8"))
    rows = re.findall(r'\{\s*"TrackMixer.getFxParams"\s*,([^}]+)\}', tables)
    check("fixed zero-argument closure", len(rows) == 1 and
          re.sub(r"\s", "", rows[0]) == "0x141599090ULL,0,0,NULL")
    helper = function_tokens(ROOT / "sdk/backend/live/sv_thunk_tables.h", "sv_thunk_arity_is_exact")
    check("exact arity helper", " ".join(helper) ==
          "sv_thunk_arity_is_exact ( const SvThunkTableEntry * e , int count ) { return e & & count > = 0 & & e - > arity_min = = count & & e - > arity_max = = count ; }")
    descriptor = ROOT / "sdk/tests/fx_snapshot_layout.c"
    check("same public descriptor source", sha(descriptor) == report["layout_build"]["source_sha256"])
    executable = output.with_suffix(".layout.exe")
    commands = [["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", "sdk/include",
                 str(descriptor), "-o", str(executable)], [str(executable)]]
    result["current_layout_commands"] = []
    for command in commands:
        outcome = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=60)
        result["current_layout_commands"].append({"argv": command, "returncode": outcome.returncode,
                                                  "stdout": outcome.stdout, "stderr": outcome.stderr})
        if outcome.returncode:
            raise RuntimeError("Public C layout compile/run failed")
    check("current compiled public ABI", json.loads(outcome.stdout) == report["public_layout"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--checkpoint", action="store_true", help="Also check current build/exports/identity/IDA and snapshot sources")
    mode.add_argument("--reuse-current", action="store_true", help="Require retained getter consumers/used ABI and recompile current public layout; no host calls")
    args = parser.parse_args()
    run, output = args.run.resolve(), args.out.resolve()
    if output.exists() or not output.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    result = {"status": "incomplete", "checks": [], "evidence": [], "tool_sha256": sha(Path(__file__))}

    def check(path, condition):
        result["checks"].append({"path": path, "passed": bool(condition)})

    def load(path):
        result["evidence"].append({"path": str(path), "sha256": sha(path)})
        return json.loads(path.read_text(encoding="utf-8"))

    def lines(path):
        result["evidence"].append({"path": str(path), "sha256": sha(path)})
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def compare(path, actual, expected):
        if isinstance(expected, dict):
            check(path+".keys", isinstance(actual, dict) and actual.keys() == expected.keys())
            if isinstance(actual, dict):
                for key in actual.keys() & expected.keys():
                    compare(path+"."+key, actual[key], expected[key])
        elif isinstance(expected, list):
            check(path+".count", isinstance(actual, list) and len(actual) == len(expected))
            if isinstance(actual, list):
                for i, (value, reference) in enumerate(zip(actual, expected)):
                    compare(f"{path}[{i}]", value, reference)
        elif type(expected) in (int, float):
            check(path, type(actual) in (int, float) and math.isfinite(actual) and abs(actual-expected) <= 1e-6)
        else:
            check(path, type(actual) is type(expected) and actual == expected)

    try:
        report = load(run / "report.json")
        check("run passed", report["status"] == "passed")
        check("tool snapshot", sha(run / "probe_fx_sdk_reads.py") == report["tool_sha256"])
        check("identity stable", report["before"] == report["after"])
        check("messages", report["messages"] == [])
        owned = load(Path(report["ownership"]["path"]))
        check("ownership digest", sha(Path(report["ownership"]["path"])) == report["ownership"]["sha256"])
        check("owned process", owned["after"] == report["before"] and owned["new_pid"] == report["before"]["pid"])
        check("detached spawn", owned["creation_flags"] == "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        check("loaded module path", Path(report["sdk_identity"]["adapter"]).resolve() == Path(report["before"]["path"]).with_name("dwmapi.dll").resolve())
        check("deployed hash", owned["installed_after_sha256"] == report["adapter_sha256"])
        source_path = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
        check("source unchanged", sha(source_path) == report["source_sha256"] == report["source_after_sha256"] == sha(run / "source-copy.svp"))
        source = json.loads(source_path.read_bytes().rstrip(b"\0"))
        check("restore exact copy", sha(Path(report["restore"]["path"])) == sha(source_path))
        check("sample and variation covered", [row["name"] for row in report["cases"]] == ["sample", "fx-varied"])
        layout = report["public_layout"]
        check("public layout source", sha(run / "fx_snapshot_layout.c") == report["layout_build"]["source_sha256"])
        check("public layout compiler", report["layout_build"]["returncode"] == 0)
        if args.reuse_current:
            current_getter_layout(run, output, report, result, check, load)
        else:
            check("public header identity", sha(ROOT / "sdk/include/sv_sdk.h") == report["layout_build"]["header_sha256"])
        check("stable C layout", layout["size"] == 200 and len(layout["fields"]) == 26)
        raw_image = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
        for name, item in report["static_evidence"].items():
            row = load(Path(item["path"]))
            check("static digest "+name, sha(Path(item["path"])) == item["sha256"])
            address = int(row["va"], 16)-0x140000000
            data = bytes.fromhex(row["bytes_hex"])
            check("flat RVA bytes "+name, data == raw_image[address:address+len(data)])
        for case in report["cases"]:
            directory, fixture_path = Path(case["path"]), Path(case["fixture"])
            fixture = json.loads(fixture_path.read_bytes().rstrip(b"\0"))
            check(case["name"]+" fixture digest", sha(fixture_path) == case["fixture_sha256"])
            if case["name"] == "fx-varied":
                changes = differences(source, fixture)
                check("variation confined to FX", bool(changes) and all(re.fullmatch(r"/tracks/\d+/mixer/fxParams/.+", row["path"]) for row in changes))
                fxs = [track["mixer"]["fxParams"] for track in fixture["tracks"]]
                check("reverb all three", {fx["reverb"]["type"] for fx in fxs} == {"clean", "hall", "room"})
                check("all effects enabled and disabled", all({fx[name]["enabled"] for fx in fxs} == {False, True} for name in ("room", "postRoomEq", "compressor", "reverb")))
            rpc = lines(directory / "rpc.jsonl")
            for i, row in enumerate(rpc):
                frame = json.loads(row["response"])
                check(f"{case['name']}.rpc[{i}]", "failure" not in row and row["http_status"] == 200 and
                      frame.get("id") == row["request"]["id"] and "error" not in frame and "result" in frame)
            reads = [row for row in rpc if row["request"]["params"].get("method") == "getFxParams"]
            tracks = [row["request"]["params"]["args"] for row in rpc if row["request"]["params"].get("method") == "getTrack"]
            check(case["name"]+" track ordering", tracks == [[i+1] for i in range(len(fixture["tracks"]))])
            sdk = lines(directory / "sdk.jsonl")
            check(case["name"]+" complete track coverage", len(reads) == len(sdk) == len(fixture["tracks"]))
            for index, (wire, row, track) in enumerate(zip(reads, sdk, fixture["tracks"])):
                label = f"{case['name']}/track/{index}"
                expected = track["mixer"]["fxParams"]
                compare(label+".official", json.loads(wire["response"])["result"], expected)
                response = row["response"]
                check(label+".label", row["request"] == {"label": "track/"+str(index), "cold": index == 0})
                check(label+".dropped", response["dropped"] == 0)
                calls, events = response["calls"], response["events"]
                check(label+".call sequence", [call["phase"] for call in calls] == ["normal", "repeat", "nullMixer", "nullOutput", "wrongTrack"] + (["coldRead"] if index == 0 else []))
                check(label+".retention", response["retained"] == calls[0]["bytes"])
                check(label+".retention owner", response["retainedBase"] == calls[0]["storage"] and response["retainedGuards"])
                check(label+".distinct allocations", all(call["storage"] != calls[0]["storage"] for call in calls[1:]))
                for call in calls:
                    path = label+"."+call["phase"]
                    valid = call["phase"] in {"normal", "repeat", "coldRead"}
                    check(path+".code", call["rc"] == (0 if valid else -3 if call["phase"] == "wrongTrack" else -2))
                    check(path+".worker", call["callerTid"] not in report["gui_threads"])
                    check(path+".guards", call["guards"])
                    trace = [event for event in events if event["phase"] == call["phase"]]
                    check(path+".GUI", all(event["tid"] in report["gui_threads"] for event in trace))
                    check(path+".no finish", not any(event["kind"] in {"nativeFinish", "sv_session_finish"} for event in trace))
                    bodies = [event for event in trace if event["kind"] == "getterResult"]
                    check(path+".body count", len(bodies) == (1 if valid else 0))
                    data = bytes(call["bytes"])
                    check(path+".C size", len(data) == layout["size"])
                    if valid and call["rc"] == 0:
                        compare(path+".JS", call["value"], expected)
                        for field in layout["fields"]:
                            keys = re.sub(r"\[(\d+)\]", r".\1", field["path"]).split(".")
                            reference = expected
                            for key in keys:
                                reference = reference[int(key)] if isinstance(reference, list) else reference[key]
                            offset = field["offset"]
                            if field["kind"] == "double":
                                decoded = struct.unpack_from("<d", data, offset)[0]
                            elif field["kind"] == "type":
                                reference = layout["types"][reference]
                                decoded = struct.unpack_from("<i", data, offset)[0]
                            else:
                                decoded = bool(data[offset])
                            compare(path+".Cbytes."+field["path"], decoded, reference)
                        if len(bodies) == 1:
                            compare(path+".host", bodies[0]["value"], expected)
                            body_index = trace.index(bodies[0])
                            check(path+".owned release after return", sum(event["kind"] == "cleanup" and event["object"] == bodies[0]["object"] for event in trace[body_index+1:]) == 1)
                    elif not valid:
                        check(path+".unchanged", data == b"\xa5"*layout["size"])
                if index == 0:
                    cold = [event["kind"] for event in events if event["phase"] == "coldRead"]
                    check(label+".cold env", response["ended"] == 0 and cold.count("sv_session_begin") == cold.count("sv_session_wire") == 1)
        if args.checkpoint:
            from audit_c_abi_ida import without_comments
            from revalidate_live_readonly import snapshot
            from verify_structured_boundary_evidence import exports
            batch = ROOT / "captures/revalidation-20261018/fx-sdk-v1"
            before, built = batch / "before-v1", batch / "built-sources-v1"
            for item in load(built / "manifest.json"):
                relative = Path(item["path"])
                path = built / relative
                check("compiled snapshot hash "+item["path"], sha(path) == item["sha256"])
                current = ROOT / relative
                check("compiled source unchanged "+item["path"], without_comments(current.read_text(encoding="utf-8")).split() == without_comments(path.read_text(encoding="utf-8")).split())
            for log, marker in (("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:")):
                check(log, marker in (batch / log).read_text(encoding="utf-8", errors="replace"))
            check("isolated FX boundary", "FX reader: 0 failures; 23 invocations/23 owned releases" in (batch / "native-regressions-v1.log").read_text(encoding="utf-8"))
            old_layout = (before / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
            new_layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
            macros = lambda text: dict(re.findall(r"^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)", without_comments(text), re.M))
            check("private layout values unchanged", macros(old_layout) == macros(new_layout))
            old_header = (before / "sdk/include/sv_sdk.h").read_text(encoding="utf-8")
            new_header = (ROOT / "sdk/include/sv_sdk.h").read_text(encoding="utf-8")
            check("legacy structs unchanged", old_header.split("} sv_fx_params_t;", 1)[0] == new_header.split("} sv_fx_params_t;", 1)[0])
            old_exports = set(exports(batch / "deployment-v1/installed-before.dll"))
            new_exports = set(exports(ROOT / "adapter/dwmapi.dll"))
            check("adapter only new export", new_exports-old_exports == {"sv_mixer_get_fx_params_v2"} and not old_exports-new_exports)
            check("mock exports include v2", "sv_mixer_get_fx_params_v2" in exports(ROOT / "sdk/lib/sv_mock.dll"))
            check("current exact identity", snapshot() == report["after"])
            check("current DLL hashes", sha(ROOT / "adapter/dwmapi.dll") == sha(Path(report["sdk_identity"]["adapter"])) == report["adapter_sha256"])
            checkpoint = load(batch / "ida-checkpoint-v1.json")
            check("IDA saved readback", checkpoint["status"] == "saved_and_readback_passed" and checkpoint["readback_count"] == 4)
            check("IDA saved hash", sha(Path(checkpoint["idb_path"])) == checkpoint["idb_sha256"])
            check("IDA notes hash", sha(Path(checkpoint["notes_path"])) == checkpoint["notes_sha256"])
            notes = load(Path(checkpoint["notes_path"]))
            check("IDA supported annotations", len(notes["rows"]) == 4 and all("fx-sdk-v1" in row["after"] and row["before"] in row["after"] for row in notes["rows"]))
            failed_deploy = load(batch / "deployment-v1/report.json")
            resumed = load(batch / "deployment-v2/report.json")
            check("failed deployment preserved", failed_deploy["status"] == "failed" and "new_pid" not in failed_deploy)
            check("terminal before resumed restart", resumed["resumed_from"]["terminal_evidence"]["winerror"] == 87 and resumed["resumed_from"]["listener_count"] == 0)
            check("failed helper compile preserved", load(batch / "sdk-live-v1/report.json")["layout_build"]["returncode"] == 1)
            check("failed JS setup preserved", load(batch / "sdk-live-v2/report.json")["status"] == "failed")
            failed_retention = load(batch / "sdk-live-v3/sample/report.json")
            failures = [row["path"] for row in failed_retention["checks"] if not row["passed"]]
            check("original retention failures preserved", failed_retention["status"] == "mismatches" and failures == [f"track/{i}.retained" for i in range(11)])
            # Reuse the maintained sample oracle while replacing transport with
            # exact recorded frames; no host getter or business RPC is called.
            import revalidate_sample_reads as sample_reads
            content = load(batch / "content-live-v1/report.json")
            frames = lines(batch / "content-live-v1/rpc.jsonl")
            check("restored content run", content["status"] == "passed" and content["before"] == content["after"] == report["after"])
            class Replay(sample_reads.Audit):
                def __init__(self):
                    self.report = {"checks": []}
                    self.index = 0
                    self.require_adapter_match = True
                def save(self):
                    pass
                def request(self, method, params=None):
                    frame = frames[self.index]
                    self.index += 1
                    request, response = frame["request"], json.loads(frame["response"])
                    check(f"content request {self.index}", request["method"] == method and request["params"] == (params or {}))
                    check(f"content response {self.index}", frame["http_status"] == 200 and response.get("id") == request["id"] and
                          "error" not in response and "failure" not in frame)
                    return response["result"]
            saved_fixture, saved_snapshot = sample_reads.FIXTURE, sample_reads.snapshot
            try:
                sample_reads.FIXTURE = Path(content["fixture"]["path"])
                sample_reads.snapshot = lambda: content["before"]
                replay = Replay()
                replay.run(True)
                for row in replay.report["checks"]:
                    check("content."+row["path"], row["passed"])
                check("all raw content consumed", replay.index == len(frames))
                result["content_comparisons"] = len(replay.report["checks"])
                result["content_rpc_calls"] = len(frames)
            finally:
                sample_reads.FIXTURE, sample_reads.snapshot = saved_fixture, saved_snapshot
            commands = [[sys.executable, "-X", "utf8", "tools/check_re_free.py", "--self-test"],
                        [sys.executable, "-X", "utf8", "tools/check_re_free.py"],
                        [sys.executable, "-X", "utf8", "-m", "py_compile", "tools/probe_fx_sdk_reads.py",
                         "tools/verify_fx_sdk_evidence.py", "tools/deploy_abi_read_fixes.py", "tools/test_deploy_resume.py", "tools/annotate_fx_sdk_ida.py"],
                        ["git", "diff", "--check"], ["gcc", "--version"], ["g++", "--version"]]
            result["commands"] = []
            for command in commands:
                outcome = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                result["commands"].append({"args": command, "returncode": outcome.returncode, "stdout": outcome.stdout, "stderr": outcome.stderr})
                check("command "+" ".join(command), outcome.returncode == 0)
            sources = [item["path"] for item in load(built / "manifest.json")]
            sources += ["docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md", "docs/BRIDGE_JSON.md",
                        "sdk/tests/fx_snapshot_layout.c", "tools/probe_fx_sdk_reads.py", "tools/verify_fx_sdk_evidence.py",
                        "tools/deploy_abi_read_fixes.py", "tools/test_deploy_resume.py", "tools/annotate_fx_sdk_ida.py"]
            destination = output.with_suffix("").with_name(output.stem+"-sources")
            if destination.exists():
                raise RuntimeError("Final sources destination exists")
            manifest = []
            for relative in sources:
                source = ROOT / relative
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                manifest.append({"path": relative, "sha256": sha(source)})
            (destination / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
            result["sources"] = str(destination)
        result["status"] = "passed" if all(row["passed"] for row in result["checks"]) else "failed"
    except Exception as exc:
        result.update(status="failed", failure=repr(exc))
        raise
    finally:
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "checks": len(result["checks"]), "failures": sum(not row["passed"] for row in result["checks"])}))
    return result["status"] != "passed"


if __name__ == "__main__":
    raise SystemExit(main())
