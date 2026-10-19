"""Compare exported Note time reads during actual host undo transactions.

Uses only an ownership-proven test host and unchanged sample copy. Official
bridge setters construct the snapshot state; Frida performs reads only, never
sets flags/fields or calls a mutation native function. Undo/redo/undo is checked
before restoring the byte-exact sample through the internal project-open API.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, sha
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process


JAVASCRIPT = r"""
const evidence=EVIDENCE, fields=FIELDS, gui=GUITHREADS;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTERPATH.toLowerCase());
if(!host || host.base.toString()!=='0x140000000' || !adapter) throw Error('Module mismatch');
for(const e of Object.values(evidence)) {
  const bytes=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
  if(bytes!==e.hex) throw Error('Loaded bytes differ '+e.va);
}
const opts={exceptions:'propagate',scheduling:'cooperative'};
const sdkOnset=new NativeFunction(adapter.getExportByName('sv_note_get_onset'),'int64',['pointer'],opts);
const sdkDuration=new NativeFunction(adapter.getExportByName('sv_note_get_duration'),'int64',['pointer'],opts);
const nativeOnset=new NativeFunction(ptr(evidence.onset.va),'int64',['pointer'],opts);
const nativeDuration=new NativeFunction(ptr(evidence.duration.va),'int64',['pointer'],opts);
let pending=null, events=[], raw=null;
for(const kind of ['onset','duration']) Interceptor.attach(ptr(evidence[kind].va), {
  onEnter(args) {
    if(!pending || pending.mode!=='worker' || !raw ||
       !args[0].equals(raw.add(fields.secondary)) ||
       this.returnAddress.compare(adapter.base)<0 ||
       this.returnAddress.compare(adapter.base.add(adapter.size))>=0) return;
    if(events.length>=16) throw Error('Worker event budget exceeded');
    events.push({kind,label:pending.label,tid:Process.getCurrentThreadId(),
      secondary:args[0].toString(),returnAddress:this.returnAddress.toString()});
  }
});
function state(note) {
  return {active:note.add(fields.flag).readU8(),
    canonical:{onset:note.add(fields.onset).readS64().toString(),duration:note.add(fields.duration).readS64().toString()},
    saved:{onset:note.add(fields.savedOnset).readS64().toString(),duration:note.add(fields.savedDuration).readS64().toString()}};
}
function observe(kind,note,extra={}) {
  const e={kind,label:pending.label,tid:Process.getCurrentThreadId(),raw:note.toString(),...extra};
  try {
    if(!gui.includes(e.tid)) throw Error('Read outside GUI thread');
    e.state=state(note);
    if(!note.add(fields.secondary).readPointer().equals(ptr(fields.vtable))) throw Error('Wrong Note secondary table');
    const secondary=note.add(fields.secondary);
    e.native={onset:nativeOnset(secondary).toString(),duration:nativeDuration(secondary).toString()};
    e.sdk={onset:sdkOnset(note).toString(),duration:sdkDuration(note).toString()};
  } catch(error) {e.error=String(error);}
  events.push(e);
}
Interceptor.attach(ptr(evidence.cast.va), {
  onEnter(args) {
    this.armed=pending && pending.mode==='read' &&
      this.returnAddress.compare(ptr(evidence.getOnset.va))>=0 &&
      this.returnAddress.compare(ptr(evidence.getOnset.end))<0 &&
      args[2].equals(ptr('0x1418ae200')) && args[3].equals(ptr('0x1418b0878'));
  },
  onLeave(result) {if(this.armed) {if(raw) throw Error('Duplicate Note cast');raw=ptr(result.toString());}}
});
Interceptor.attach(ptr(evidence.getOnset.va), {
  onEnter(args) {this.armed=pending && pending.mode==='read';this.out=ptr(args[1].toString());},
  onLeave() {
    if(!this.armed) return;
    if(!raw || raw.isNull()) {events.push({kind:'read',error:'No typed Note'});return;}
    observe('read',raw,{officialTag:this.out.readPointer().toString(),officialOnset:this.out.add(8).readS64().toString()});
  }
});
Interceptor.attach(ptr(evidence.prepare.va), {
  onEnter(args) {this.armed=pending && pending.mode==='mutation';this.group=ptr(args[0].toString());},
  onLeave() {
    if(this.armed) observe('prepared',raw,{group:this.group.toString(),unfinished:this.group.add(fields.unfinished).readS32()});
  }
});
Interceptor.attach(ptr(evidence.commit.va), {
  onEnter(args) {
    this.armed=false;
    if(!pending || pending.mode!=='mutation') return;
    const group=ptr(args[0].toString()), index=args[1].toInt32();
    const count=group.add(fields.noteCount).readS32();
    if(index<0 || index>=count) {events.push({kind:'commitBefore',error:'Invalid group index'});return;}
    const note=group.add(fields.noteArray).readPointer().add(8*index).readPointer();
    if(!raw || !note.equals(raw)) {events.push({kind:'commitBefore',error:'Commit target differs'});return;}
    this.armed=true;this.note=ptr(note.toString());this.group=group;
    observe('commitBefore',this.note,{group:group.toString(),index,unfinished:group.add(fields.unfinished).readS32()});
  },
  onLeave() {
    if(this.armed) observe('commitAfter',this.note,{group:this.group.toString(),unfinished:this.group.add(fields.unfinished).readS32()});
  }
});
for(const kind of ['undo','redo']) Interceptor.attach(ptr(evidence[kind].va), {
  onEnter(args) {this.armed=pending && pending.mode==='history';this.manager=ptr(args[0].toString());},
  onLeave(result) {if(this.armed) events.push({kind,label:pending.label,tid:Process.getCurrentThreadId(),manager:this.manager.toString(),result:result.toInt32()&255});}
});
Interceptor.attach(ptr(evidence.finish.va), {
  onEnter(args) {
    this.armed=pending && pending.mode==='history';this.env=ptr(args[0].toString());
    if(this.armed) this.observer=this.env.add(fields.observer).readPointer().toString();
  },
  onLeave() {if(this.armed) events.push({kind:'finish',label:pending.label,tid:Process.getCurrentThreadId(),observer:this.observer,finished:this.env.add(fields.finished).readU8()});}
});
rpc.exports={
  arm(mode,label) {if(pending) throw Error('Previous phase unconsumed');pending={mode,label};events=[];if(mode==='read')raw=null;},
  take() {pending=null;const result=events;events=[];return result;},
  workerRead() {
    if(!pending || pending.mode!=='worker' || !raw || raw.isNull()) throw Error('No held worker target');
    return {tid:Process.getCurrentThreadId(),raw:raw.toString(),
      sdk:{onset:sdkOnset(raw).toString(),duration:sdkDuration(raw).toString()}};
  },
  identity() {return {host:host.path,adapter:adapter.path,guiThreads:gui};}
};
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", action="store_true", help="Expect and retain old SDK canonical-vs-snapshot mismatch")
    parser.add_argument("--all-notes-only", action="store_true", help="Read every library Note time against file/native/C without mutations or reloading")
    parser.add_argument("--worker-only", action="store_true", help="Verify real C exports dispatch from a non-GUI caller while its Note is held")
    args = parser.parse_args()
    if sum((args.baseline, args.all_notes_only, args.worker_only)) > 1:
        parser.error("Baseline transactions, all-note reads and worker reads are separate modes")
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    out.mkdir(parents=True)
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "baseline": args.baseline,
              "tool_sha256": sha(Path(__file__)), "source_sha256": sha(source), "checks": [], "calls": [], "phases": [],
              "mode": "worker_read_only" if args.worker_only else ("all_notes_read_only" if args.all_notes_only else "transaction_snapshots"),
              "limits": ["No setters/reload in read-only modes; otherwise two valid official setter transactions used as read-test setup. No raw model writes.",
                         "No invalid-argument observer paths, arbitrary edit overlays or universal undo/notification parity."]}
    process = session = script = None
    restore = None
    need_restore = False
    messages = []
    handles = set()

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, actual, expected):
        good = actual == expected
        report["checks"].append({"path": label, "actual": actual, "expected": expected, "passed": good})
        if not good:
            raise RuntimeError(label)

    def rpc(method, params=None, error=None):
        allowed = {"sv_get_project_info", "session.status", "ui.open_project", "bridge.call", "bridge.free", "sv_undo", "sv_redo"}
        if method not in allowed:
            raise ValueError(method)
        if method == "bridge.call" and params["method"] not in {"getProject", "getNumNoteGroupsInLibrary", "getNoteGroup", "getUUID", "getNumNotes", "getNote", "getOnset", "getDuration", "newUndoRecord", "setOnset", "setDuration", "getNumTracks"}:
            raise ValueError(params)
        row = {"utc": datetime.now(timezone.utc).isoformat(), "request": {"jsonrpc": "2.0", "id": len(report["calls"])+1, "method": method, "params": params or {}}}
        report["calls"].append(row)
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            conn.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse(); raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get("id") != row["request"]["id"]:
                raise RuntimeError("Invalid response")
            if error is not None:
                check("expected error", frame.get("error", {}).get("code"), error)
                return frame
            if "error" in frame:
                raise RuntimeError(frame)
            result = frame["result"]
            if method == "bridge.free":
                handles.discard(params["handle"])
            elif method == "ui.open_project":
                handles.clear()
            return result
        except Exception as exc:
            row["failure"] = repr(exc); raise
        finally:
            conn.close(); save()

    def call(method, handle=None, values=None):
        params = {"method": method, "args": values or []}
        if handle is not None: params["handle"] = handle
        return rpc("bridge.call", params)

    def obj(method, handle=None, values=None):
        handle = call(method, handle, values)["__handle__"]
        handles.add(handle)
        return handle

    def take(label):
        events = script.exports_sync.take()
        report["phases"].append({"label": label, "events": events}); save()
        check(label + ".instrumentation", [e.get("error") for e in events if "error" in e], [])
        check(label + ".GUI", all(e["tid"] in report["identity"]["guiThreads"] for e in events), True)
        return events

    try:
        before = snapshot(); report["before"] = before
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("exact owned host", before == owned["after"] and before["pid"] == args.pid == owned["new_pid"] and owned["status"] == "deployed_and_open_readback_passed", True)
        check("detached ownership", owned["creation_flags"], "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        check("source matches ownership baseline", sha(source), owned["fixture"]["sha256"])
        process = Process(args.pid)
        check("adapter identity", sha(process.path.with_name("dwmapi.dll")), sha(ROOT / "adapter/dwmapi.dll"))
        check("owned adapter", sha(process.path.with_name("dwmapi.dll")), owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("restore copy", restore.is_relative_to(ROOT / "captures") and sha(restore) == sha(source), True)
        check("loaded sample", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
        report.update(ownership={"path": str(owned_path), "sha256": sha(owned_path)}, restore={"path": str(restore), "sha256": sha(restore)}, adapter_sha256=owned["installed_after_sha256"])
        layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names = {"flag": "SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE", "onset": "SV_NOTE_FIELD_ONSET", "duration": "SV_NOTE_FIELD_DURATION", "savedOnset": "SV_NOTE_FIELD_SNAPSHOT_ONSET", "savedDuration": "SV_NOTE_FIELD_SNAPSHOT_DURATION", "secondary": "SV_NOTE_FIELD_TIME_INTERFACE", "vtable": "SV_VA_NOTE_TIME_VTABLE", "noteCount": "SV_GROUP_FIELD_NOTE_COUNT", "noteArray": "SV_GROUP_FIELD_NOTE_ARRAY", "unfinished": "SV_GROUP_FIELD_UNFINISHED_EDITS", "observer": "SV_ENV_FIELD_OBSERVER"}
        fields = {k: int(re.search(r"^#define[ \t]+"+v+r"[ \t]+(0x[0-9a-fA-F]+)", layout, re.M)[1], 16) for k, v in names.items()}
        fields["vtable"] = hex(fields["vtable"])
        fields["finished"] = 0x90  # addressed finish instructions, diagnostic only
        addresses = {"onset": "0x140be9350", "duration": "0x140be9330", "getOnset": "0x140bbe9f0", "getDuration": "0x140bbe590", "prepare": "0x140c109b0", "commit": "0x140c104f0", "undo": "0x140f4a640", "redo": "0x140f4a4b0", "finish": "0x140b852e0"}
        static = ROOT / "captures/revalidation-20261018/note-time-v1/static-v1"
        evidence = {}
        for name, address in addresses.items():
            entry = json.loads((static / (address + ".json")).read_text(encoding="utf-8"))
            check(name + ".static bytes", entry["bytes_equal_flat_rva"], True)
            evidence[name] = {"va": entry["va"], "end": entry["end_va"], "hex": entry["bytes_hex"]}
        cast = json.loads((ROOT / "captures/revalidation-20261018/curve-sdk-v2/type-guard/dynamic_cast.json").read_text(encoding="utf-8"))
        evidence["cast"] = {"va": cast["va"], "hex": cast["bytes_hex"]}
        javascript = JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("FIELDS", json.dumps(fields)).replace("GUITHREADS", json.dumps(window_threads(args.pid))).replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8"); (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        session = frida.attach(args.pid); script = session.create_script(javascript)
        script.on("message", lambda m, data: messages.append(m)); script.load()
        report["identity"] = script.exports_sync.identity()
        fixture = json.loads(source.read_bytes().rstrip(b"\0"))
        project = obj("getProject")
        check("library size", call("getNumNoteGroupsInLibrary", project), len(fixture["library"]))
        group = obj("getNoteGroup", project, [1])
        uuid = call("getUUID", group); saved = next(g for g in fixture["library"] if g["uuid"] == uuid)
        check("note count", call("getNumNotes", group), len(saved["notes"]))
        check("fixture has two notes", len(saved["notes"]) >= 2, True)
        original = {k: str(saved["notes"][0][k]) for k in ("onset", "duration")}
        report["target"] = {"group_uuid": uuid, "index": 0, "original": original}

        def read_current(label, expected, hold=False, index=0):
            note = obj("getNote", group, [index + 1])
            script.exports_sync.arm("read", label)
            onset = call("getOnset", note); duration = call("getDuration", note)
            rows = take(label); check(label + ".one read", len(rows), 1)
            row = rows[0]
            check(label + ".bridge", {"onset": str(onset), "duration": str(duration)}, expected)
            check(label + ".official onset result", [row["officialTag"], row["officialOnset"]], ["0x1415c39b0", expected["onset"]])
            check(label + ".native", row["native"], expected); check(label + ".SDK", row["sdk"], expected)
            check(label + ".normal state", row["state"]["active"], 0)
            if not hold: rpc("bridge.free", {"handle": note})
            return note

        if args.worker_only:
            note = read_current("worker.before", original, True)
            script.exports_sync.arm("worker", "worker")
            worker = script.exports_sync.worker_read()
            report["worker"] = worker
            rows = take("worker")
            check("worker caller outside GUI", worker["tid"] not in report["identity"]["guiThreads"], True)
            check("worker SDK values", worker["sdk"], original)
            check("worker native call order", [e["kind"] for e in rows], ["onset", "duration"])
            check("worker adjusted receivers", [e["secondary"] for e in rows], [hex(int(worker["raw"], 16) + fields["secondary"])] * 2)
            rpc("bridge.free", {"handle": note})
            alive, code = process.state(10000)
            check("worker host survival10s", [alive, code], [True, None])
        for key, setter in (() if args.all_notes_only or args.worker_only else (("onset", "setOnset"), ("duration", "setDuration"))):
            note = read_current(key + ".before", original, True)
            expected = dict(original); expected[key] = str(int(original[key]) + 16)
            if key == "onset": check("onset remains ordered", int(expected[key]) < saved["notes"][1]["onset"], True)
            need_restore = True
            call("newUndoRecord", project)
            script.exports_sync.arm("mutation", key)
            call(setter, note, [int(expected[key])])
            rows = take(key)
            prepared_rows = [e for e in rows if e["kind"] == "prepared"]
            before_rows = [e for e in rows if e["kind"] == "commitBefore"]
            after_rows = [e for e in rows if e["kind"] == "commitAfter"]
            check(key + ".transaction events", [len(prepared_rows), len(before_rows), len(after_rows)], [1, 1, 1])
            prepared = prepared_rows[0]
            check(key + ".prepared state", prepared["state"], {"active": 1, "canonical": original, "saved": original})
            check(key + ".prepared unfinished", prepared["unfinished"], 1)
            before_row, after_row = before_rows[0], after_rows[0]
            check(key + ".snapshot active", before_row["state"]["active"], 1)
            check(key + ".new canonical", before_row["state"]["canonical"], expected)
            check(key + ".saved old values", before_row["state"]["saved"], original)
            check(key + ".official snapshot", before_row["native"], original)
            check(key + ".SDK during snapshot", before_row["sdk"], expected if args.baseline else original)
            report.setdefault("sdk_snapshot_comparisons", []).append({"field": key, "sdk": before_row["sdk"], "official": before_row["native"], "equal": before_row["sdk"] == before_row["native"]})
            check(key + ".snapshot cleared", after_row["state"]["active"], 0)
            check(key + ".unfinished cleared", after_row["unfinished"], 0)
            check(key + ".committed SDK", after_row["sdk"], expected)
            rpc("bridge.free", {"handle": note})
            read_current(key + ".after", expected)
            for stage, method, output, values in (("undo", "sv_undo", "undone", original), ("redo", "sv_redo", "redone", expected), ("undo-final", "sv_undo", "undone", original)):
                active = rpc("session.status")["active"]
                script.exports_sync.arm("history", key + "." + stage)
                check(key + "." + stage + ".result", rpc(method)[output], True)
                history = take(key + "." + stage)
                native_rows = [e for e in history if e["kind"] == stage.split("-")[0]]
                finish_rows = [e for e in history if e["kind"] == "finish"]
                check(key + "." + stage + ".native events", len(native_rows), 1)
                check(key + "." + stage + ".native result", native_rows[0]["result"], 1)
                check(key + "." + stage + ".finish events", len(finish_rows), int(active))
                if active:
                    check(key + "." + stage + ".finished flag", finish_rows[0]["finished"], 1)
                check(key + "." + stage + ".session inactive", rpc("session.status")["active"], False)
                read_current(key + "." + stage + ".read", values)
        if args.all_notes_only:
            rpc("bridge.free", {"handle": group})
            library = {g["uuid"]: g for g in fixture["library"]}
            seen, count = set(), 0
            for group_index in range(len(library)):
                group = obj("getNoteGroup", project, [group_index + 1])
                uuid = call("getUUID", group)
                check("unique known group", uuid in library and uuid not in seen, True)
                seen.add(uuid)
                notes = library[uuid]["notes"]
                check(uuid + ".count", call("getNumNotes", group), len(notes))
                for index, saved_note in enumerate(notes):
                    values = {k: str(saved_note[k]) for k in ("onset", "duration")}
                    read_current(uuid + "/" + str(index), values, index=index)
                    count += 1
                rpc("bridge.free", {"handle": group})
                print(f"Read {count} notes in {group_index + 1}/{len(library)} groups", flush=True)
            report["note_count"] = count
            check("all file notes", count, sum(len(g["notes"]) for g in library.values()))
            alive, code = process.state(10000)
            check("read-only host survival10s", [alive, code], [True, None])
        else:
            rpc("bridge.free", {"handle": group})
        rpc("bridge.free", {"handle": project})
        check("messages", messages, [])
        report["status"] = "worker_reads_passed" if args.worker_only else ("all_note_reads_passed" if args.all_notes_only else ("baseline_mismatch_observed_restore_pending" if args.baseline else "reads_passed_restore_pending"))
    except Exception as exc:
        report.update(status="failed", failure=repr(exc)); raise
    finally:
        for label, cleanup in (("unload", script.unload if script else None), ("detach", session.detach if session else None)):
            if cleanup:
                try:
                    cleanup()
                except Exception as exc:
                    report.setdefault("cleanup_failures", []).append({"stage": label, "failure": repr(exc)})
        if need_restore:
            try:
                check("identity before restore", snapshot(), report["before"])
                check("owned copy before restore", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
                stale = obj("getProject")
                rpc("ui.open_project", {"path": restore.as_posix()})
                rpc("bridge.call", {"handle": stale, "method": "getNumTracks", "args": []}, error=-32004)
                info = rpc("sv_get_project_info")
                check("restored info", [str(Path(info["fileName"]).resolve()), info["trackCount"]], [str(restore), 11])
                alive, code = process.state(10000); check("host survival10s", [alive, code], [True, None])
                report["restored_info"] = info
                if report["status"].endswith("_restore_pending"):
                    report["status"] = "baseline_sdk_mismatch_confirmed" if args.baseline else "reads_and_restore_passed"
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        if handles:
            try:
                check("identity before handle release", snapshot(), report["before"])
                for handle in list(handles):
                    rpc("bridge.free", {"handle": handle})
            except Exception as exc:
                report.setdefault("cleanup_failures", []).append({"stage": "handles", "failure": repr(exc)})
        if report.get("cleanup_failures"):
            report["status"] = "cleanup_failed"
        report.update(after=snapshot(), source_after_sha256=sha(source), messages=messages)
        if report["after"] != report.get("before"):
            report["status"] = "identity_changed"
        if sha(source) != report["source_sha256"] or (restore and sha(restore) != report["source_sha256"]): report["status"] = "fixture_bytes_changed"
        save()
        if process: process.close()
        print(json.dumps({"status": report["status"], "calls": len(report["calls"]), "checks": len(report["checks"])}), flush=True)
    return 0 if report["status"] in {"baseline_sdk_mismatch_confirmed", "reads_and_restore_passed", "all_note_reads_passed", "worker_reads_passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
