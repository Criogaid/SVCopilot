"""Compare real C Note scalar reads with file/official transaction snapshots.

Only an ownership-proven byte-exact sample host is accepted. Transactions use
one valid official setPitch plus undo/redo/undo, never raw writes. Read/worker
modes make no model changes. All modes record raw traffic and release handles.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
from revalidate_sample_reads import ROOT, sha
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process


JAVASCRIPT = r"""
const evidence=EVIDENCE, fields=FIELDS, gui=GUITHREADS;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTERPATH.toLowerCase());
if(!host || host.base.toString()!=='0x140000000' || !adapter) throw Error('Wrong modules');
for(const e of Object.values(evidence)) {
  const actual=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
  if(actual!==e.hex) throw Error('Loaded bytes differ: '+e.va);
}
const options={exceptions:'propagate',scheduling:'cooperative'};
const nativePitch=new NativeFunction(ptr(evidence.nativePitch.va),'int',['pointer'],options);
const sdk={
  pitch:new NativeFunction(adapter.getExportByName('sv_note_get_pitch'),'double',['pointer'],options),
  detune:new NativeFunction(adapter.getExportByName('sv_note_get_detune'),'int',['pointer'],options),
  mode:new NativeFunction(adapter.getExportByName('sv_note_get_pitch_auto_mode'),'int',['pointer'],options),
  detached:new NativeFunction(adapter.getExportByName('sv_note_is_detached'),'bool',['pointer'],options),
  onset:new NativeFunction(adapter.getExportByName('sv_note_get_onset'),'int64',['pointer'],options),
  duration:new NativeFunction(adapter.getExportByName('sv_note_get_duration'),'int64',['pointer'],options)
};
let pending=null, raw=null, events=[];
function inAdapter(address) {return address.compare(adapter.base)>=0 && address.compare(adapter.base.add(adapter.size))<0;}
function sdkValues(note) {return Object.fromEntries(Object.entries(sdk).map(([name,fn])=>{
  const value=fn(note);return [name,(name==='onset'||name==='duration')?value.toString():value];
}));}
function observe(kind,note,extra={}) {
  const event={kind,label:pending.label,tid:Process.getCurrentThreadId(),raw:note.toString(),...extra};
  try {
    if(!gui.includes(event.tid)) throw Error('Observation outside GUI');
    const saved=note.add(fields.snapshot).readPointer();
    event.state={canonicalPitch:note.add(fields.pitch).readS32(),snapshot:saved.toString(),
      snapshotPitch:saved.isNull()?null:saved.add(fields.pitch).readS32(),
      timeActive:note.add(fields.flag).readU8()};
    event.nativePitch=nativePitch(note);
    event.sdk=sdkValues(note);
  } catch(error) {event.error=String(error);}
  events.push(event);
}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
  onEnter(args) {
    const correctTypes=args[2].equals(ptr(fields.sourceTD)) && args[3].equals(ptr(fields.noteTD));
    this.capture=pending && pending.mode==='read' && correctTypes &&
      this.returnAddress.compare(ptr(evidence.pitch.va))>=0 && this.returnAddress.compare(ptr(evidence.pitch.end))<0;
    if(pending && pending.mode==='worker' && correctTypes && inAdapter(this.returnAddress))
      events.push({kind:'workerCast',label:pending.label,tid:Process.getCurrentThreadId(),raw:args[0].toString()});
  },
  onLeave(result) {if(this.capture) {if(raw) throw Error('Duplicate typed receiver');raw=ptr(result.toString());}}
});
Interceptor.attach(ptr(evidence.pitch.va),{
  onEnter(args) {this.armed=pending && pending.mode==='read';this.out=ptr(args[1].toString());},
  onLeave() {
    if(!this.armed) return;
    if(!raw || raw.isNull()) {events.push({kind:'read',error:'No typed Note'});return;}
    observe('read',raw,{officialTag:this.out.readPointer().toString(),officialPitch:this.out.add(8).readS32()});
  }
});
Interceptor.attach(ptr(evidence.nativePitch.va),{
  onEnter(args) {
    if(pending && pending.mode==='worker' && raw && args[0].equals(raw) && inAdapter(this.returnAddress))
      events.push({kind:'workerNativePitch',label:pending.label,tid:Process.getCurrentThreadId(),raw:raw.toString()});
  }
});
Interceptor.attach(ptr(evidence.prepare.va),{
  onEnter(args) {this.armed=pending && pending.mode==='mutation';},
  onLeave() {if(this.armed) observe('prepared',raw);}
});
Interceptor.attach(ptr(evidence.commit.va),{
  onEnter(args) {
    this.armed=false;
    if(!pending || pending.mode!=='mutation') return;
    const group=ptr(args[0].toString()), index=args[1].toInt32();
    const count=group.add(fields.noteCount).readS32();
    if(index<0 || index>=count) {events.push({kind:'commitBefore',error:'Bad Note index'});return;}
    const note=group.add(fields.noteArray).readPointer().add(8*index).readPointer();
    if(!raw || !raw.equals(note)) {events.push({kind:'commitBefore',error:'Wrong Note'});return;}
    this.armed=true;this.note=note;
    observe('commitBefore',note,{index});
  },
  onLeave() {if(this.armed) observe('commitAfter',this.note);}
});
rpc.exports={
  arm(mode,label) {if(pending) throw Error('Unconsumed phase');pending={mode,label};events=[];if(mode==='read')raw=null;},
  take() {pending=null;const result=events;events=[];return result;},
  worker() {if(!pending || pending.mode!=='worker' || !raw)throw Error('Worker not armed');return {tid:Process.getCurrentThreadId(),raw:raw.toString(),sdk:sdkValues(raw)};},
  identity() {return {host:host.path,adapter:adapter.path,guiThreads:gui};}
};
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("baseline", "transactions", "all-notes", "worker"), default="transactions")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "mode": args.mode,
              "source_sha256": sha(source), "tool_sha256": sha(Path(__file__)), "checks": [], "phases": [], "calls": 0,
              "limits": ["Six exported scalar getters; string getter ownership remains separate work.",
                         "A valid official pitch transaction constructs snapshots; no raw writes or invalid observer calls.",
                         "Raw objects stay alive through the held wrapper/current project; no dangling-pointer or arbitrary concurrent deletion proof."]}
    process = session = script = restore = None
    needs_restore = False
    handles, messages = set(), []
    log = (out / "rpc.jsonl").open("x", encoding="utf-8")

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, actual, expected):
        good = actual == expected
        report["checks"].append({"path": label, "actual": actual, "expected": expected, "passed": good})
        if not good: raise RuntimeError(label)

    def rpc(method, params=None):
        params = params or {}
        allowed = {"getProject", "getNumNoteGroupsInLibrary", "getNoteGroup", "getUUID", "getNumNotes", "getNote",
                   "getPitch", "getDetune", "getPitchAutoMode", "getOnset", "getDuration", "setPitch", "newUndoRecord"}
        if method not in {"bridge.call", "bridge.free", "sv_get_project_info", "ui.open_project", "sv_undo", "sv_redo"}:
            raise ValueError(method)
        if method == "bridge.call" and params["method"] not in allowed: raise ValueError(params)
        report["calls"] += 1
        row = {"request": {"jsonrpc": "2.0", "id": report["calls"], "method": method, "params": params}}
        connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            connection.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get("id") != row["request"]["id"] or "error" in frame:
                raise RuntimeError(frame)
            if method == "bridge.free": handles.discard(params["handle"])
            if method == "ui.open_project": handles.clear()
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            connection.close()
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()

    def call(method, handle=None, values=None):
        return rpc("bridge.call", {"method": method, "args": values or [], **({"handle": handle} if handle is not None else {})})

    def obj(method, handle=None, values=None):
        token = call(method, handle, values)["__handle__"]
        handles.add(token)
        return token

    def free(token): return rpc("bridge.free", {"handle": token})

    def take(label):
        events = script.exports_sync.take()
        report["phases"].append({"label": label, "events": events})
        save()
        check(label + ".instrumentation", [e["error"] for e in events if "error" in e], [])
        check(label + ".GUI", all(e["tid"] in report["identity"]["guiThreads"] for e in events), True)
        return events

    try:
        before = snapshot()
        report["before"] = before
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("owned process", [before, args.pid, owned["status"], owned["creation_flags"]],
              [owned["after"], owned["new_pid"], "deployed_and_open_readback_passed", "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        process = Process(args.pid)
        check("built DLL", sha(ROOT / "adapter/dwmapi.dll"), owned["installed_after_sha256"])
        check("installed DLL", sha(process.path.with_name("dwmapi.dll")), owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("source hash", sha(source), owned["fixture"]["sha256"])
        check("test copy", restore.is_relative_to(ROOT / "captures") and sha(restore) == sha(source), True)
        check("loaded test copy", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
        report.update(ownership={"path": str(owned_path), "sha256": sha(owned_path)}, adapter_sha256=owned["installed_after_sha256"],
                      restore={"path": str(restore), "sha256": sha(restore)})
        static = ROOT / "captures/revalidation-20261018/note-read-boundary-v1/static-v2"
        evidence = {}
        for label in ("pitch", "nativePitch", "dynamicCast", "prepare", "commit"):
            row = json.loads((static / (label + ".json")).read_text(encoding="utf-8"))
            check(label + ".input bytes", row["bytes_equal_flat_rva"], True)
            evidence[label] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        field_names = {"pitch": "SV_NOTE_FIELD_PITCH", "snapshot": "SV_NOTE_FIELD_PITCH_SNAPSHOT", "flag": "SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE",
                       "noteArray": "SV_GROUP_FIELD_NOTE_ARRAY", "noteCount": "SV_GROUP_FIELD_NOTE_COUNT",
                       "sourceTD": "SV_TD_NESTED_OBJECT", "noteTD": "SV_TD_NOTE"}
        fields = {k: int(re.search(r"^#define[ \t]+" + name + r"[ \t]+(0x[0-9a-fA-F]+)", layout, re.M)[1], 16) for k, name in field_names.items()}
        for name in ("sourceTD", "noteTD"): fields[name] = hex(fields[name])
        javascript = JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("FIELDS", json.dumps(fields)).replace("GUITHREADS", json.dumps(window_threads(args.pid))).replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report["identity"] = script.exports_sync.identity()
        fixture = json.loads(source.read_bytes().rstrip(b"\0"))
        library = {g["uuid"]: g for g in fixture["library"]}
        project = obj("getProject")
        check("library count", call("getNumNoteGroupsInLibrary", project), len(library))

        def read_note(group, index, saved, label, hold=False):
            note = obj("getNote", group, [index + 1])
            script.exports_sync.arm("read", label)
            pitch = call("getPitch", note)
            rows = take(label)
            check(label + ".one capture", len(rows), 1)
            row = rows[0]
            expected = {"pitch": saved["pitch"], "detune": saved.get("detune", 0), "mode": 1, "detached": False,
                        "onset": str(saved["onset"]), "duration": str(saved["duration"])}
            check(label + ".independent pitch", [pitch, row["officialPitch"], row["nativePitch"], row["sdk"]["pitch"]], [saved["pitch"]] * 4)
            check(label + ".official tag", row["officialTag"], "0x1415c0f80")
            check(label + ".C scalars", row["sdk"], expected)
            check(label + ".official detune", call("getDetune", note), expected["detune"])
            check(label + ".official auto mode", call("getPitchAutoMode", note), True)
            for field, getter in (("onset", "getOnset"), ("duration", "getDuration")):
                check(label + ".official " + field, str(call(getter, note)), expected[field])
            check(label + ".snapshot absent", row["state"]["snapshot"], "0x0")
            if not hold: free(note)
            return note

        count = 0
        for group_index in range(len(library) if args.mode == "all-notes" else 1):
            group = obj("getNoteGroup", project, [group_index + 1])
            uuid = call("getUUID", group)
            saved_group = library[uuid]
            check(uuid + ".count", call("getNumNotes", group), len(saved_group["notes"]))
            for note_index, saved in enumerate(saved_group["notes"] if args.mode == "all-notes" else saved_group["notes"][:1]):
                label = uuid + "/" + str(note_index)
                hold = args.mode != "all-notes"
                note = read_note(group, note_index, saved, label, hold)
                count += 1
                if args.mode == "worker":
                    script.exports_sync.arm("worker", "worker")
                    worker = script.exports_sync.worker()
                    report["worker"] = worker
                    events = take("worker")
                    check("worker outside GUI", worker["tid"] not in report["identity"]["guiThreads"], True)
                    check("worker C values", worker["sdk"], {"pitch": saved["pitch"], "detune": saved.get("detune", 0), "mode": 1, "detached": False,
                                                           "onset": str(saved["onset"]), "duration": str(saved["duration"])})
                    check("worker typed reads", len([e for e in events if e["kind"] == "workerCast"]), 6)
                    check("worker native pitch", len([e for e in events if e["kind"] == "workerNativePitch"]), 1)
                elif args.mode in ("baseline", "transactions"):
                    old = saved["pitch"]
                    new = old + 1 if old < 127 else old - 1
                    report["target"] = {"uuid": uuid, "index": note_index, "old": old, "new": new}
                    needs_restore = True
                    call("newUndoRecord", project)
                    script.exports_sync.arm("mutation", "setPitch")
                    call("setPitch", note, [new])
                    events = take("setPitch")
                    check("transaction events", [e["kind"] for e in events], ["prepared", "commitBefore", "commitAfter"])
                    prepared, commit, after = events
                    check("prepared old clone", [prepared["state"]["canonicalPitch"], prepared["state"]["snapshotPitch"], prepared["nativePitch"], prepared["sdk"]["pitch"]], [old] * 4)
                    check("commit canonical new snapshot old", [commit["state"]["canonicalPitch"], commit["state"]["snapshotPitch"], commit["nativePitch"]], [new, old, old])
                    check("commit C pitch", commit["sdk"]["pitch"], new if args.mode == "baseline" else old)
                    report["snapshot_comparison"] = {"SDK": commit["sdk"]["pitch"], "officialNative": commit["nativePitch"], "equal": commit["sdk"]["pitch"] == commit["nativePitch"]}
                    check("commit released clone", after["state"]["snapshot"], "0x0")
                    check("commit final values", [after["nativePitch"], after["sdk"]["pitch"]], [new, new])
                    free(note)
                    read_note(group, note_index, {**saved, "pitch": new}, "after")
                    for phase, method, key, expected in (("undo", "sv_undo", "undone", old), ("redo", "sv_redo", "redone", new), ("undo-final", "sv_undo", "undone", old)):
                        check(phase + ".result", rpc(method)[key], True)
                        read_note(group, note_index, {**saved, "pitch": expected}, phase)
                if hold and note in handles: free(note)
            free(group)
            print(f"Checked {count} Notes in {group_index + 1}/{len(library)} groups", flush=True)
        report["note_count"] = count
        check("covered note count", count, sum(len(group["notes"]) for group in library.values()) if args.mode == "all-notes" else 1)
        free(project)
        check("messages", messages, [])
        report["status"] = "baseline_snapshot_mismatch_confirmed" if args.mode == "baseline" else "note_scalar_reads_passed"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        for token in list(handles):
            try: free(token)
            except Exception as exc: report.update(status="cleanup_failed", cleanup_failure=repr(exc))
        if script: script.unload()
        if session: session.detach()
        if needs_restore:
            try:
                check("identity before restore", snapshot(), report["before"])
                rpc("ui.open_project", {"path": str(restore)})
                check("restored path", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
            except Exception as exc: report.update(status="restore_failed", restore_failure=repr(exc))
        if process:
            try:
                alive, code = process.state(10000)
                check("exact host survival10s", [alive, code], [True, None])
            except Exception as exc:
                report.update(status="survival_failed", survival_failure=repr(exc))
            finally:
                process.close()
        report.update(after=snapshot(), source_after_sha256=sha(source))
        if report["after"] != report.get("before"): report["status"] = "identity_changed"
        if sha(source) != report["source_sha256"] or (restore and sha(restore) != report["source_sha256"]): report["status"] = "source_changed"
        save()
        log.close()
        print(json.dumps({"status": report["status"], "calls": report["calls"], "checks": len(report["checks"])}), flush=True)
    return 0 if report["status"] in {"baseline_snapshot_mismatch_confirmed", "note_scalar_reads_passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
