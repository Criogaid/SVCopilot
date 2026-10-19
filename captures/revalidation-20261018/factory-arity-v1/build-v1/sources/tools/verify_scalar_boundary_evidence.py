"""Recompute scalar/axis evidence from saved RPC/events and independent file math.

Checkpoint mode reads listener/disk identity and snapshots sources. No host RPC,
instrumentation, deployment or mutations. Old failed evidence remains unchanged.
"""
import argparse
import ast
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from audit_c_abi_ida import without_comments
from probe_structured_boundaries import differences
from revalidate_sample_reads import ROOT, sha

BLICK = 705600000


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def axis_expected(time):
    # Integrate disjoint tempo/meter intervals from the serialized definitions.
    tempos, meters = [], []
    t, b = Fraction(str(time["startTimeSeconds"])), Fraction(0)
    for i, m in enumerate(time["tempo"]):
        if i:
            old = time["tempo"][i - 1]
            t += (m["position"] - old["position"]) * Fraction(60, BLICK) / Fraction(str(old["bpm"]))
        tempos.append({**m, "positionSeconds": float(t)})
    for i, m in enumerate(time["meter"]):
        if i:
            old = time["meter"][i - 1]
            b += (m["index"] - old["index"]) * Fraction(old["numerator"] * 4 * BLICK, old["denominator"])
        assert b.denominator == 1
        meters.append({**m, "positionBlick": int(b)})
    return tempos, meters


def seconds_expected(time, blick):
    tempos, _ = axis_expected(time)
    mark = [m for m in tempos if m["position"] <= blick] or tempos[:1]
    m = mark[-1]
    return m["positionSeconds"] + float((blick - m["position"]) * Fraction(60, BLICK) / Fraction(str(m["bpm"])))


def wire_meter(m):
    return {"position": m["index"], **{k: m[k] for k in ("numerator", "denominator", "positionBlick")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true")
    parser.add_argument("--offline-checks", action="store_true", help="Compile public/private headers as C/C++ and run public/core guard")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    batch = ROOT / "captures/revalidation-20261018/scalar-boundary-v1"
    source_path = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    source, source_hash, checks, summaries = read(source_path), sha(source_path), [], []

    def check(label, actual, expected, tolerance=None):
        good = abs(actual - expected) <= tolerance if tolerance is not None else actual == expected
        checks.append({"path": label, "actual": actual, "expected": expected, "tolerance": tolerance, "passed": good})

    def compare(label, actual, expected):
        if isinstance(expected, dict) and isinstance(actual, dict):
            check(label + ".keys", sorted(actual), sorted(expected))
            for k in actual.keys() & expected.keys(): compare(label + "." + k, actual[k], expected[k])
        elif isinstance(expected, list) and isinstance(actual, list):
            check(label + ".length", len(actual), len(expected))
            for i, (a, e) in enumerate(zip(actual, expected)): compare(label + "/" + str(i), a, e)
        else:
            check(label, actual, expected, 1e-9 if type(expected) is float else None)

    first = read(batch / "matrix-v1/report.json")
    check("preserved schema failure", [first["status"], first["failure"]], ["failed", "RuntimeError('sample.official.meter/0.keys')"])
    check("schema failure did not load fixture", any(c["request"]["method"] == "ui.open_project" for c in first["calls"]), False)
    failure = next(c for c in first["checks"] if not c["passed"])
    check("schema actual", failure["actual"], ["denominator", "numerator", "position", "positionBlick"])
    check("schema wrong expectation", failure["expected"], ["denominator", "index", "numerator", "positionBlick"])
    check("failed probe identity stable", first["after"], first["before"])
    check("failed probe source stable", first["source_after_sha256"], source_hash)
    previous_fixtures = None
    for name in ("matrix-v2", "matrix-v3"):
        run = batch / name
        flow = read(run / "report.json")
        check(name + ".status", flow["status"], "reads_and_restore_passed")
        check(name + ".checks", all(c["passed"] for c in flow["checks"]), True)
        check(name + ".identity", flow["after"], flow["before"])
        check(name + ".tool", sha(run / "tool.py"), flow["tool_sha256"])
        check(name + ".source", flow["source_after_sha256"], source_hash)
        check(name + ".source copy", sha(run / "source-copy.svp"), source_hash)
        check(name + ".restored copy", sha(Path(flow["restore"]["path"])), source_hash)
        check(name + ".restored path", flow["restored_info"]["fileName"], flow["restore"]["path"])
        check(name + ".messages", flow["messages"], [])
        cases = {"sample": source}
        fixture_hashes = {}
        for f in flow["fixtures"]:
            data = read(Path(f["path"]))
            cases[f["name"]] = data
            fixture_hashes[f["name"]] = f["sha256"]
            check(name + f["name"] + ".hash", sha(Path(f["path"])), f["sha256"])
            check(name + f["name"] + ".diff", differences(source, data), f["changes"])
            allowed = r"/(time/(tempo|meter|startTimeSeconds)|tracks/\d+/(mixer/(gainDecibel|pan|mute|solo)|(mainRef|groups/\d+)/(pitchOffset|mute)))($|/)"
            check(name + f["name"] + ".scope", all(re.match(allowed, d["path"]) for d in f["changes"]), True)
        if previous_fixtures is not None: check("same inputs v2/v3", fixture_hashes, previous_fixtures)
        previous_fixtures = fixture_hashes
        check(name + ".causal origin difference", differences(cases["timing-markers"], cases["time-origin"]),
            [{"path": "/time/startTimeSeconds", "before": 0.0, "after": 17.25}])
        check(name + ".meter independent positions", [m["positionBlick"] for m in axis_expected(cases["timing-markers"]["time"])[1]],
            [0, 4 * BLICK, 13 * BLICK, 41 * BLICK // 2, 69 * BLICK // 2])
        case, models = "sample", {}
        for i, row in enumerate(flow["calls"]):
            request, frame = row["request"], json.loads(row["response"])
            check(f"{name}.rpc{i}", [row["http_status"], frame["id"]], [200, request["id"]])
            if "error" in frame:
                check(name + ".stale", [frame["error"]["code"], request["params"].get("method")], [-32004, "getNumTracks"])
                continue
            params, value = request["params"], frame["result"]
            if request["method"] == "ui.open_project":
                path = Path(params["path"]).resolve()
                case = next((f["name"] for f in flow["fixtures"] if Path(f["path"]) == path), "sample")
                models.clear()
            elif request["method"] == "bridge.free":
                models.pop(params["handle"], None)
            elif request["method"] == "bridge.call":
                method, values = params["method"], params["args"]
                owner = models.get(params.get("handle"))
                data = cases[case]
                tempos, meters = axis_expected(data["time"])
                if method == "getProject": models[value["__handle__"]] = ("project", data)
                elif method == "getNumTracks": check(name + ".wire track count", value, len(data["tracks"]))
                elif method == "getNumGroups": check(name + ".wire ref count", value, 1 + len(owner[1]["groups"]))
                elif method == "getTimeAxis": models[value["__handle__"]] = ("axis", data["time"])
                elif method == "getTrack": models[value["__handle__"]] = ("track", data["tracks"][values[0] - 1])
                elif method == "getMixer": models[value["__handle__"]] = ("mixer", owner[1]["mixer"])
                elif method == "getGroupReference": models[value["__handle__"]] = ("ref", [owner[1]["mainRef"], *owner[1]["groups"]][values[0] - 1])
                elif method == "getAllTempoMarks": compare(name + ".wire tempos", value, tempos)
                elif method == "getAllMeasureMarks": compare(name + ".wire meters", value, [wire_meter(m) for m in meters])
                elif method in ("getTempoMarkAt", "getMeasureMarkAt", "getMeasureMarkAtBlick"):
                    selected = tempos if method == "getTempoMarkAt" else meters
                    key = {"getTempoMarkAt": "position", "getMeasureMarkAt": "index", "getMeasureMarkAtBlick": "positionBlick"}[method]
                    expected = next((m for m in reversed(selected) if m[key] <= values[0]), selected[0])
                    compare(name + ".wire lookup", value, expected if method == "getTempoMarkAt" else wire_meter(expected))
                elif method == "getSecondsFromBlick": check(name + ".wire seconds", value, seconds_expected(data["time"], values[0]), 1e-9)
                elif method == "getBlickFromSeconds":
                    mark = next((m for m in reversed(tempos) if m["positionSeconds"] <= values[0]), tempos[0])
                    expected = mark["position"] + int((values[0] - mark["positionSeconds"]) * BLICK * mark["bpm"] / 60)
                    check(name + ".wire inverse", value, expected, 1)
                elif owner and owner[0] in ("mixer", "ref") and method in ("getPitchOffset", "getTimeOffset", "isMuted", "isSolo", "getGainDecibel", "getPan"):
                    key = {"getPitchOffset": "pitchOffset", "getTimeOffset": "blickOffset", "isMuted": "mute", "isSolo": "solo", "getGainDecibel": "gainDecibel", "getPan": "pan"}[method]
                    compare(name + ".wire scalar", value, owner[1][key])
        c_calls = native_calls = 0
        for phase in flow["phases"]:
            parts = phase["label"].split("/")
            data = cases[parts[0]]
            check(name + phase["label"] + ".one event", len(phase["events"]), 1)
            event = phase["events"][0]
            check(name + phase["label"] + ".GUI", event["tid"] in flow["identity"]["guiThreads"] and "error" not in event, True)
            sdk, body = event["sdk"], event["body"]
            if body == "projectAxis":
                check(name + ".C axis", int(sdk["axis"], 16), int(event["raw"], 16) + 0x48); c_calls += 1
            elif body == "trackMixer":
                expected = data["tracks"][int(parts[2])]["mixer"]
                check(name + ".C mixer pointer", int(sdk["mixer"], 16), int(event["raw"], 16) + 0x50)
                compare(name + ".C mixer", {k: sdk[k] for k in ("mute", "solo", "gainDecibel", "pan")}, {k: expected[k] for k in ("mute", "solo", "gainDecibel", "pan")}); c_calls += 5
            elif body == "refPitch":
                track = data["tracks"][int(parts[2])]
                ref = [track["mainRef"], *track["groups"]][int(parts[4])]
                compare(name + ".C reference", sdk, {"pitchOffset": ref["pitchOffset"], "blickOffset": str(ref["blickOffset"])}); c_calls += 2
            elif body in ("allTempos", "allMeters"):
                tempos, meters = axis_expected(data["time"])
                check(name + ".counts", [sdk["tempoCount"], sdk["meterCount"]], [len(tempos), len(meters)])
                check(name + ".origin", sdk["origin"], data["time"]["startTimeSeconds"], 1e-9)
                for kind, marks, key in (("tempo", tempos, "position"), ("meter", meters, "positionBlick")):
                    expected = [{**m, key: str(m[key])} for m in marks]
                    observed = sdk["storage"][kind + "s"]
                    if kind == "meter": observed = [{k: v for k, v in m.items() if k != "flags"} for m in observed]
                    compare(name + ".storage " + kind, observed, expected)
                    expected_c = [{k: v for k, v in m.items() if k != "positionSeconds"} for m in expected]
                    compare(name + ".C marks " + kind, [r["value"] for r in sdk[kind + "s"]], expected_c)
                    check(name + ".C status", [r["rc"] for r in sdk[kind + "s"]], [0] * len(marks))
                    for key, index, rc in (("negative", -1, -3), ("onePast", len(marks), -7), ("nullAxis", 0, -3)):
                        compare(name + ".C bounds", sdk[kind + "Bounds"][key], {"index": index, "rc": rc, "unchanged": True})
                    check(name + ".C null output", sdk[kind + "Bounds"]["nullOut"], -3)
                c_calls += 2 + len(tempos) + len(meters) + 8
            elif body in ("seconds", "blicks"):
                match = re.fullmatch(r"(tempo|meter)(-?\d+)", parts[2])
                query = int(match[2])
                if body == "seconds": check(name + ".direct native seconds", sdk["value"], seconds_expected(data["time"], query), 1e-9)
                else: check(name + ".direct native inverse", int(sdk["value"]), query, 1)
                native_calls += 1
        check(name + ".public C calls", c_calls, 688)
        check(name + ".native conversion count", native_calls, 0 if name == "matrix-v2" else 160)
        summaries.append({"run": name, "rpc": len(flow["calls"]), "checks": len(flow["checks"]), "public_C_calls": c_calls, "direct_native_conversions": native_calls})
    image = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
    for sub in ("static-v1", "conversion-v1"):
        index = read(batch / sub / "index.json")
        for row in index["functions"]:
            entry = read(batch / sub / (row["label"] + ".json"))
            va, raw = int(entry["va"], 16), bytes.fromhex(entry["bytes_hex"])
            check(sub + row["label"], image[va - 0x140000000:va - 0x140000000 + len(raw)].hex(), raw.hex())
        for row in index["tables"]:
            va, raw = int(row["va"], 16), bytes.fromhex(row["bytes_hex"])
            check("closure table", image[va - 0x140000000:va - 0x140000000 + len(raw)].hex(), raw.hex())
    for name in ("sv_access.c", "sv_live.c"):
        before = re.sub(r"\s+", "", without_comments((batch / "before" / name).read_text(encoding="utf-8")))
        after = re.sub(r"\s+", "", without_comments((ROOT / "sdk/backend/live" / name).read_text(encoding="utf-8")))
        check(name + ".code unchanged", after, before)
    def macros(path):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
        return {k: v.strip() for k, v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M)}
    old, current = macros(batch / "before/sv_layout.h"), macros(ROOT / "sdk/backend/live/sv_layout.h")
    check("layout prior values", {k: current.get(k) for k in old}, old)
    check("layout additions", {k: current[k] for k in current.keys() - old.keys()}, {"SV_TD_PROJECT": "0x1418C6A80ULL", "SV_TA_FIELD_START_SECONDS": "0x58", "SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE": "0x140C07D00ULL", "SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE": "0x140C07E30ULL"})
    content = read(batch / "restored-content-v1/report.json")
    check("restored full content", [content["status"], content["calls"], len(content["checks"]), all(c["passed"] for c in content["checks"])], ["passed", 4907, 3770, True])
    checkpoint = read(batch / "ida-checkpoint-v1.json")
    check("IDA checkpoint", checkpoint["status"], "saved_and_readback_passed")
    check("IDA notes hash", sha(batch / "ida-notes-v1.json"), checkpoint["notes_sha256"])
    offline = []
    if args.offline_checks:
        commands = [
            (["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-I", "sdk/include", "-I", "sdk/backend/live", "-x", "c", "-"], True),
            (["g++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-I", "sdk/include", "-I", "sdk/backend/live", "-x", "c++", "-"], True),
            ([sys.executable, "-X", "utf8", "tools/check_re_free.py", "--self-test"], False),
            ([sys.executable, "-X", "utf8", "tools/check_re_free.py"], False),
        ]
        for command, headers in commands:
            code = '#include "sv_sdk.h"\n#include "sv_mock.h"\n#include "sv_rpc_dispatcher.h"\n#include "sv_layout.h"\n' if headers else None
            run = subprocess.run(command, input=code, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
            offline.append({"command": command, "returncode": run.returncode, "stdout": run.stdout, "stderr": run.stderr})
            check("offline " + " ".join(command), run.returncode, 0)
    sources = []
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        flow = read(batch / "matrix-v3/report.json")
        check("live process identity", snapshot(), flow["after"])
        check("saved IDB", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
        check("source hash", sha(source_path), flow["source_sha256"])
        for path in (ROOT / "adapter/dwmapi.dll", Path(flow["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path), sha(path), flow["adapter_sha256"])
        paths = ["sdk/backend/live/sv_layout.h", "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_live.c",
            "tools/probe_scalar_boundaries.py", "tools/extract_scalar_boundaries_ida.py", "tools/audit_c_abi_ida.py",
            "tools/verify_scalar_boundary_evidence.py", "tools/probe_structured_boundaries.py", "tools/probe_var_lifetimes.py",
            "tools/revalidate_sample_reads.py", "tools/revalidate_live_readonly.py", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
        for relative in paths:
            path, dest = ROOT / relative, out / "sources" / relative
            if path.suffix == ".py": ast.parse(path.read_text(encoding="utf-8"), filename=relative)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            sources.append({"path": relative, "sha256": sha(path)})
            check(relative + ".snapshot", sha(dest), sha(path))
    out.mkdir(parents=True, exist_ok=True)
    result = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "verifier_sha256": sha(Path(__file__)),
        "checks": checks, "runs": summaries, "sources": sources, "offline_checks": offline, "limits": ["Recomputed saved evidence; no new host behavior coverage.",
        "Inverse conversions allow1 blick rounding error; loaded meter fourth int32 remains opaque."]}
    (out / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "sources": len(sources),
        "failed": [c["path"] for c in checks if not c["passed"]], "runs": summaries}))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
