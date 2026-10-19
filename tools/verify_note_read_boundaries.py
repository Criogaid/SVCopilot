"""Recompute Note scalar/snapshot evidence from raw RPC and native events.

No host calls or instrumentation. Checkpoint mode reads disk/process identity
and snapshots final sources; it does not perform additional ABI verification.
"""
import argparse
import json
from pathlib import Path
import re
import shutil

from revalidate_sample_reads import ROOT, sha


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def current_capabilities(batch, check):
    """Reuse the actual scalar reads and separate detached transfer evidence."""
    from audit_c_abi_ida import without_comments
    from verify_model_scalars import compare_scalar_consumers, compare_scalar_abi
    from verify_track_removal_native import function_tokens
    frozen=batch/'verification-v3/sources'
    for row in read(batch/'verification-v3/report.json')['sources']:
        if row['path'] in ('sdk/backend/live/sv_access.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h'):
            check('frozen Note source '+row['path'],sha(frozen/row['path']),row['sha256'])
    names=('sv_note_is_detached',
           'sv_note_get_pitch_auto_mode','sv_note_set_pitch_auto_mode')
    compare_scalar_consumers(frozen,{'sdk/backend/live/sv_access.c':names,
        'sdk/backend/live/sv_layout.h':('sv_memory_readable','sv_is_host_object')},check)
    def pitch_enum(root):
        return re.search(r'typedef\s+enum\s*\{[^{}]*\}\s*sv_pitch_mode_t\s*;',
                         without_comments((root/'sdk/include/sv_sdk.h').read_text(encoding='utf-8')))[0].split()
    check('public mode enum values',pitch_enum(ROOT),pitch_enum(frozen))
    access='sdk/backend/live/sv_access.c'
    rename=lambda items:[{'note_read_main':'note_read_scalar_main','NoteRead':'NoteScalarRead'}.get(t,t) for t in items]
    used=set()
    for old_name,new_name in (('note_read_scalar_main','note_read_main'),('note_read_scalar','note_read_scalar')):
        old=function_tokens(frozen/access,old_name);current=rename(function_tokens(ROOT/access,new_name))
        if new_name=='note_read_main':
            # These appended text-only cases cannot match DETACHED/MODE.
            first=current.index('NOTE_READ_LYRICS')-1;last=current.index('}',first)+1
            check('text-only extension',current[first:first+9],['case','NOTE_READ_LYRICS',':','case','NOTE_READ_PHONEMES',':','case','NOTE_READ_LANGUAGE',':'])
            current=current[:first]+current[last:]
        else:
            before=['{','.','note','=','note',',','.','operation','=','operation','}']
            i=current.index('{',current.index('read'))
            check('designated scalar initialization',current[i:i+len(before)],before)
            current=current[:i]+['{','note',',','operation',',','0','}']+current[i+len(before):]
        check('unchanged reachable scalar callback '+new_name,current,old);used.update(old)
    compare_scalar_abi(frozen,used,check)
    declaration=lambda root,name:re.findall(r'\w+|[^\w\s]',re.search(r'typedef\s+(?:struct|enum)\s*\{[^{}]*\}\s*'+name+r'\s*;',without_comments((root/access).read_text(encoding='utf-8')))[0])
    current=rename(declaration(ROOT,'NoteRead'));tail=['char','*','text',';'];i=current.index('char')
    check('unused text output tail',current[i:i+len(tail)],tail)
    check('scalar callback fields',current[:i]+current[i+len(tail):],declaration(frozen,'NoteScalarRead'))
    current=declaration(ROOT,'NoteReadOperation');i=current.index('NOTE_READ_LYRICS')
    check('appended text operation discriminators',current[i:i+5],['NOTE_READ_LYRICS',',','NOTE_READ_PHONEMES',',','NOTE_READ_LANGUAGE'])
    check('scalar operation discriminators',current[:i-1]+current[i+5:],declaration(frozen,'NoteReadOperation'))
    evidence=ROOT/'captures/revalidation-20261019/note-capabilities'
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    for file in (evidence/'static').glob('*.json'):
        body=read(file)
        if 'bytes_hex' not in body:continue
        a,b=int(body['va'],16),int(body['end_va'],16)
        check('complete original capability bytes '+file.stem,
              body['bytes_hex'],raw[a-0x140000000:b-0x140000000].hex())
    own=read(evidence/'registration/registrations.json')['methods']
    base=read(evidence/'inherited-registration/registrations.json')['methods']
    check('complete own registration set',len(own),25)
    check('complete inherited registration set',sorted(base),
          ['NestedObject.getIndexInParent','NestedObject.getParent','NestedObject.isMemoryManaged'])
    check('getter registered once',own['Note.getPitchAutoMode']['arity'],0)
    check('no official pitch-mode setter or detached method',
          any(n.endswith(('.setPitchAutoMode','.isDetached')) for n in (*own,*base)),False)
    check('no literal mode setter in original narrow/wide bytes',
          any(s in raw for s in (b'setPitchAutoMode\0','setPitchAutoMode\0'.encode('utf-16le'))),False)
    detached=read(ROOT/'captures/revalidation-20261018/note-attributes-v1/detached-replay-v2/report.json')
    check('independently replayed detached transfer',detached['status'],'passed_raw_detached_attribute_transfer')
    for row in detached['inputs']:check('retained detached evidence '+row['path'],sha(Path(row['path'])),row['sha256'])
    return [dict(path=p,sha256=sha(ROOT/p)) for p in
            ('sdk/backend/live/sv_access.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true")
    parser.add_argument("--current-capabilities",action="store_true",help="Scoped current detached/mode admission; no host calls")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    batch = ROOT / "captures/revalidation-20261018/note-read-boundary-v1"
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    library = {group["uuid"]: group for group in read(source)["library"]}
    checks, summaries = [], []

    def check(label, actual, expected):
        checks.append({"path": label, "actual": actual, "expected": expected, "passed": actual == expected})

    current_sources=current_capabilities(batch,check) if args.current_capabilities else []

    for name, mode in (("baseline-v1", "baseline"), ("transactions-v1", "transactions"),
                       ("all-notes-v1", "all-notes"), ("worker-v1", "worker")):
        run = batch / name
        flow = read(run / "report.json")
        check(name + ".mode", flow["mode"], mode)
        check(name + ".status", flow["status"], "baseline_snapshot_mismatch_confirmed" if mode == "baseline" else "note_scalar_reads_passed")
        check(name + ".checks", all(c["passed"] for c in flow["checks"]), True)
        check(name + ".source", flow["source_sha256"], sha(source))
        check(name + ".source after", flow["source_after_sha256"], sha(source))
        check(name + ".fixture", sha(Path(flow["restore"]["path"])), sha(source))
        check(name + ".identity", flow["after"], flow["before"])
        check(name + ".tool", sha(run / "tool.py"), flow["tool_sha256"])
        owned_path = Path(flow["ownership"]["path"])
        check(name + ".ownership", sha(owned_path), flow["ownership"]["sha256"])
        owned = read(owned_path)
        check(name + ".owned process", flow["before"], owned["after"])
        check(name + ".owned DLL", flow["adapter_sha256"], owned["installed_after_sha256"])
        rows = [json.loads(line) for line in (run / "rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(name + ".calls", len(rows), flow["calls"])
        models, retired, pitches = {}, set(), {}
        target = flow.get("target")
        read_notes = set()
        for index, row in enumerate(rows, 1):
            label = name + ".rpc" + str(index)
            request, frame = row["request"], json.loads(row["response"])
            check(label + ".transport", [row["http_status"], frame.get("id"), frame.get("error"), row.get("failure")], [200, request["id"], None, None])
            method, params, value = request["method"], request["params"], frame.get("result")
            if method == "bridge.call":
                method, token, values = params["method"], params.get("handle"), params.get("args", [])
                if token is not None: check(label + ".receiver", token in models, True)
                if method in ("getProject", "getNoteGroup", "getNote"):
                    new = value["__handle__"]
                    check(label + ".fresh lifetime", new in retired, False)
                    if method == "getProject": model = ("project", None)
                    elif method == "getNoteGroup": model = ("group", None)
                    else: model = ("note", (models[token][1], values[0] - 1))
                    models[new] = model
                elif method == "getUUID":
                    check(label + ".group in file", value in library, True)
                    models[token] = ("group", value)
                elif method == "getNumNoteGroupsInLibrary": check(label + ".library count", value, len(library))
                elif method == "getNumNotes": check(label + ".note count", value, len(library[models[token][1]]["notes"]))
                elif method == "setPitch":
                    key = models[token][1]
                    saved = library[key[0]]["notes"][key[1]]["pitch"]
                    check(label + ".controlled pitch", values, [saved + 1 if saved < 127 else saved - 1])
                    pitches[key] = values[0]
                elif method in ("getPitch", "getDetune", "getPitchAutoMode", "getOnset", "getDuration"):
                    key = models[token][1]
                    saved = library[key[0]]["notes"][key[1]]
                    expected = {"getPitch": pitches.get(key, saved["pitch"]), "getDetune": saved.get("detune", 0),
                                "getPitchAutoMode": True, "getOnset": saved["onset"], "getDuration": saved["duration"]}[method]
                    check(label + ".file or controlled history value", value, expected)
                    if method == "getPitch": read_notes.add(key)
                elif method != "newUndoRecord": check(label + ".unexpected method", method, "allowlisted method")
            elif method == "bridge.free":
                token = params["handle"]
                models.pop(token, None)
                retired.add(token)
                check(label + ".free", value, {"freed": True})
            elif method in ("sv_undo", "sv_redo"):
                check(label + ".history result", value["undone" if method == "sv_undo" else "redone"], True)
                pitches[(target["uuid"], target["index"])] = target["new"] if method == "sv_redo" else target["old"]
            elif method in ("sv_get_project_info", "ui.open_project"):
                check(label + ".fixture path", str(Path(value["fileName"]).resolve()), flow["restore"]["path"])
                if method == "ui.open_project":
                    check(label + ".open input", str(Path(params["path"]).resolve()), flow["restore"]["path"])
                    retired.update(models)
                    models.clear()
                    pitches.clear()
            else: check(label + ".unexpected RPC", method, "allowlisted RPC")
        check(name + ".clean handles", sorted(models), [])
        sdk_calls, mutation = 0, []
        for phase in flow["phases"]:
            label = phase["label"]
            for event in phase["events"]:
                check(name + ".event GUI", event["tid"] in flow["identity"]["guiThreads"], True)
                check(name + ".event error", event.get("error"), None)
                if "sdk" not in event: continue
                sdk_calls += len(event["sdk"])
                if event["kind"] == "read":
                    if "/" in label:
                        uuid, note_index = label.split("/")
                        saved = library[uuid]["notes"][int(note_index)]
                        expected_pitch = saved["pitch"]
                    else:
                        saved = library[target["uuid"]]["notes"][target["index"]]
                        expected_pitch = target["new"] if label in ("after", "redo") else target["old"]
                    expected = {"pitch": expected_pitch, "detune": saved.get("detune", 0), "mode": 1, "detached": False}
                    if "onset" in event["sdk"]:
                        expected.update(onset=str(saved["onset"]), duration=str(saved["duration"]))
                    check(name + ".C read " + label, event["sdk"], expected)
                    check(name + ".official read " + label, [event["officialTag"], event["officialPitch"], event["nativePitch"]], ["0x1415c0f80", expected_pitch, expected_pitch])
                    check(name + ".normal snapshot " + label, event["state"]["snapshot"], "0x0")
                else: mutation.append(event)
        if mode in ("baseline", "transactions"):
            old = library[target["uuid"]]["notes"][target["index"]]["pitch"]
            new = old + 1 if old < 127 else old - 1
            check(name + ".target file", [target["old"], target["new"]], [old, new])
            check(name + ".transaction events", [e["kind"] for e in mutation], ["prepared", "commitBefore", "commitAfter"])
            prepared, commit, after = mutation
            check(name + ".prepared clone", [prepared["state"]["canonicalPitch"], prepared["state"]["snapshotPitch"], prepared["nativePitch"], prepared["sdk"]["pitch"]], [old] * 4)
            check(name + ".canonical-vs-snapshot", [commit["state"]["canonicalPitch"], commit["state"]["snapshotPitch"], commit["nativePitch"], commit["sdk"]["pitch"]], [new, old, old, new if mode == "baseline" else old])
            check(name + ".baseline comparison", flow["snapshot_comparison"]["equal"], mode != "baseline")
            check(name + ".committed clone cleared", after["state"]["snapshot"], "0x0")
            check(name + ".committed C/native", [after["nativePitch"], after["sdk"]["pitch"]], [new, new])
        if mode == "all-notes":
            expected_notes = {(uuid, index) for uuid, group in library.items() for index in range(len(group["notes"]))}
            check(name + ".all file Notes", sorted(read_notes), sorted(expected_notes))
            check(name + ".real C calls", sdk_calls, len(expected_notes) * 6)
        if mode == "worker":
            worker = flow["worker"]
            check(name + ".worker outside GUI", worker["tid"] not in flow["identity"]["guiThreads"], True)
            saved = library[next(iter(read_notes))[0]]["notes"][next(iter(read_notes))[1]]
            check(name + ".worker C values", worker["sdk"], {"pitch": saved["pitch"], "detune": saved.get("detune", 0), "mode": 1, "detached": False, "onset": str(saved["onset"]), "duration": str(saved["duration"])})
            events = next(p["events"] for p in flow["phases"] if p["label"] == "worker")
            check(name + ".typed GUI reads", len([e for e in events if e["kind"] == "workerCast"]), 6)
            check(name + ".native GUI pitch", len([e for e in events if e["kind"] == "workerNativePitch"]), 1)
            check(name + ".same held receiver", all(e["raw"] == worker["raw"] for e in events), True)
            sdk_calls += len(worker["sdk"])
        summaries.append({"run": name, "calls": len(rows), "C_calls": sdk_calls, "checks": len(flow["checks"]), "raw_sha256": sha(run / "rpc.jsonl")})

    raw = (ROOT / "captures/synthv-unpacked-fixed.exe").read_bytes()
    static = read(batch / "static-v2/index.json")
    check("static.input", static["input_sha256"], sha(ROOT / "captures/synthv-unpacked-fixed.exe"))
    for entry in static["functions"]:
        row = read(batch / "static-v2" / (entry["label"] + ".json"))
        start, end = int(row["va"], 16) - 0x140000000, int(row["end_va"], 16) - 0x140000000
        check(entry["label"] + ".complete bytes", row["bytes_hex"], raw[start:end].hex())
    for table in static["tables"]:
        start = int(table["va"], 16) - 0x140000000
        check(table["va"] + ".closure bytes", table["bytes_hex"], raw[start:start + 24].hex())
    test = (ROOT / "sdk/tests/test_layout_semantics.c").read_text(encoding="utf-8")
    encoded = re.search(r"const unsigned char getter\[\] = \{([^}]+)\}", test)[1]
    code = bytes(int(part.strip(), 0) for part in encoded.split(",") if part.strip())
    check("offline complete native instructions", code.hex(), read(batch / "static-v2/nativePitch.json")["bytes_hex"])
    snapshots = []
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        deployment = read(batch / "deployment-v1/report.json")
        check("checkpoint.listener", snapshot(), deployment["after"])
        for path in (ROOT / "adapter/dwmapi.dll", Path(deployment["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path), sha(path), deployment["installed_after_sha256"])
        check("checkpoint.PE exports", exports(ROOT / "adapter/dwmapi.dll"), exports(batch / "deployment-v1/installed-before.dll"))
        def macros(path):
            text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
            return {k: v.strip() for k, v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)", text, re.M)}
        old, current = macros(batch / "before-sources/sdk/backend/live/sv_layout.h"), macros(ROOT / "sdk/backend/live/sv_layout.h")
        check("layout.previous values", {k: current.get(k) for k in old}, old)
        check("layout.additions", {k: current[k] for k in current.keys() - old.keys()}, {"SV_NOTE_FIELD_PITCH_SNAPSHOT": "0x130", "SV_VA_NOTE_PITCH_NATIVE": "0x140BEA770ULL"})
        for name, marker in (("sdk-build-v1.log", "SDK Build SUCCESS:"), ("adapter-build-v1.log", "Build SUCCESS:")):
            check(name, marker in (batch / name).read_text(encoding="utf-8"), True)
        content = read(batch / "restored-content-v1/report.json")
        check("restored sample", [content["status"], content["calls"], all(c["passed"] for c in content["checks"])], ["passed", 4907, True])
        checkpoint = read(batch / "ida-checkpoint-v2.json")
        check("IDA.saved and readback", checkpoint["status"], "saved_and_readback_passed")
        check("IDA.disk", sha(Path(checkpoint["idb_path"])), checkpoint["idb_sha256"])
        check("IDA.notes", sha(batch / "ida-notes-v2.json"), checkpoint["notes_sha256"])
        files = ["sdk/backend/live/sv_access.c", "sdk/backend/live/sv_layout.h", "sdk/include/sv_sdk.h",
                 "sdk/tests/test_layout_semantics.c", "sdk/tests/run_native_regressions.py",
                 "tools/extract_note_read_boundaries_ida.py", "tools/probe_note_read_boundaries.py",
                 "tools/verify_note_read_boundaries.py", "docs/C_ABI_REVALIDATION.md", "docs/REVALIDATION.md", "docs/SESSION_STATE.md"]
        for name in files:
            path, copy = ROOT / name, out / "sources" / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
            check(name + ".snapshot", sha(copy), sha(path))
            snapshots.append({"path": name, "sha256": sha(copy)})
    report = {"status": "passed" if all(c["passed"] for c in checks) else "failed", "checks": checks, "runs": summaries,
              "sources": snapshots, "current_capability_sources":current_sources,
              "verifier_sha256": sha(Path(__file__)), "limits": ["Saved evidence replay; no new live calls.", "String ownership, arbitrary dangling pointers and other classes' direct C getters remain unverified."]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(checks), "failures": [c["path"] for c in checks if not c["passed"]]}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
