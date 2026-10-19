"""Observe curve deserialization across type, placement and note population.

Only an ownership-proven disposable host is used. New fixtures preserve original
references/voices. No host setters, Lua eval, input simulation or source edits.
File points are recorded as input, not presumed to survive host deserialization.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import sys

import frida
import revalidate_sdk_curves as sdk
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, FIXTURE, sha
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trace-load", action="store_true", help="Observe independently disassembled deserialization functions")
    parser.add_argument("--case", action="append", help="Run only these generated case labels")
    parser.add_argument("--include-original-failure", action="store_true", help="Also observe the unchanged historical 600-point input")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete",
              "tool_sha256": sha(Path(__file__)), "sdk_probe_owner_sha256": sha(Path(sdk.__file__)),
              "source_sha256": sha(FIXTURE), "calls": [], "cases": [], "checks": [],
              "limits": ["Read/deserialization experiment, not setter or undo validation.",
                         "No editing overlays or generation/ABA proof."]}
    process = session = script = None
    restore = None
    need_restore = False
    messages = []

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, condition):
        report["checks"].append({"label": label, "passed": bool(condition)})
        if not condition:
            raise RuntimeError(label)

    def rpc(method, params=None, error=None):
        row = {"utc": datetime.now(timezone.utc).isoformat(), "request": {
            "jsonrpc": "2.0", "id": len(report["calls"]) + 1, "method": method, "params": params or {}}}
        report["calls"].append(row)
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            conn.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get("id") != row["request"]["id"]:
                raise RuntimeError("Invalid RPC frame")
            if error is not None:
                if frame.get("error", {}).get("code") != error:
                    raise RuntimeError(frame)
                return frame
            if "error" in frame:
                raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            conn.close()
            save()

    def call(method, handle=None, values=None):
        params = {"method": method, "args": values or []}
        if handle is not None:
            params["handle"] = handle
        return rpc("bridge.call", params)

    def obj(method, handle=None, values=None):
        return call(method, handle, values)["__handle__"]

    try:
        before = snapshot()
        report["before"] = before
        owned_path = args.owned_report.resolve()
        check("ownership report below captures", owned_path.is_relative_to(ROOT / "captures"))
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("dedicated process identity", before["pid"] == args.pid == owned["new_pid"] and
              before == owned["after"] and owned["status"] == "deployed_and_open_readback_passed")
        process = Process(args.pid)
        check("adapter disk identity", sha(process.path.with_name("dwmapi.dll")) ==
              sha(ROOT / "adapter/dwmapi.dll") == owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("restore byte-exact copy", restore.is_relative_to(ROOT / "captures") and sha(restore) == sha(FIXTURE))
        check("loaded owned sample", Path(rpc("sv_get_project_info")["fileName"]).resolve() == restore)
        report["ownership"] = {"path": str(owned_path), "sha256": sha(owned_path)}
        report["restore_fixture"] = {"path": str(restore), "sha256": sha(restore)}
        gui = window_threads(args.pid)
        root = ROOT / "captures/revalidation-20261018"
        paths = {"type": root / "curve-sdk-v2/static/getType_body.json",
                 "points": root / "curve-sdk-v2/static/getAllPoints_body.json",
                 "cast": root / "curve-sdk-v2/type-guard/dynamic_cast.json",
                 "arrayRelease": root / "curve-sdk-v1/var-lifetime-static/cleanup_ref.json",
                 "stringRelease": root / "curve-sdk-v1/ownership-v1/static-confirmation-v2/string_cleanup.json"}
        evidence = {}
        for kind, path in paths.items():
            row = json.loads(path.read_text(encoding="utf-8"))
            check("static bytes " + kind, row["bytes_equal_flat_rva"])
            evidence[kind] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        if args.trace_load:
            for kind, address in (("groupLoad", "0x140c3cc80"), ("curveLoad", "0x140c39440"),
                                  ("trackConvert", "0x140c480e0"), ("releaseAllocation", "0x1409e598c"),
                                  ("normalizeMain", "0x140c33c60"), ("curveClear", "0x140be3b60")):
                row = json.loads((root / "curve-load-v1/static-v1" / (address + ".json")).read_text(encoding="utf-8"))
                check("static load bytes " + kind, row["bytes_equal_flat_rva"])
                evidence[kind] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        # Diagnostic storage offsets independently matched to copy core
        # 0x140BE55B0 in curve-load-v1/static-v1; observe on official GUI cast.
        original = "typed:result.toString(),tid:Process.getCurrentThreadId()"
        replacement = ("typed:result.toString(),storage:result.isNull()?null:{"
                       "baseHead:result.add(0x50).readPointer().toString(),"
                       "baseCount:result.add(0x58).readU64().toString(),"
                       "overlayHead:result.add(0x60).readPointer().toString(),"
                       "overlayCount:result.add(0x68).readU64().toString()},tid:Process.getCurrentThreadId()")
        check("probe insertion unique", sdk.JAVASCRIPT.count(original) == 1)
        javascript = sdk.JAVASCRIPT.replace(original, replacement).replace("EVIDENCE", json.dumps(evidence)).replace(
            "GUITHREADS", json.dumps(gui)).replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        if args.trace_load:
            javascript += r"""
let loadEvents = [], loadDropped = 0, watchedHeads = new Map();
function loadPush(e) { if(loadEvents.length < 2048) loadEvents.push(e); else loadDropped++; }
function diagnosticText(p) {
  for(let n=0;n<128;n++) if(p.add(n).readU8()===0) return n ? p.readUtf8String(n) : '';
  throw Error('Diagnostic String exceeds 127 bytes');
}
function storage(p) {
  return {pointer:p.toString(),type:p.add(0x40).readU32(),
    suffix:diagnosticText(p.add(0x48).readPointer()),
    baseCount:p.add(0x58).readU64().toString(),overlayCount:p.add(0x68).readU64().toString()};
}
for(const kind of ['groupLoad','curveLoad','trackConvert']) Interceptor.attach(ptr(evidence[kind].va), {
  onEnter(args) {
    this.target = kind === 'groupLoad' ? args[2] : args[1];
    this.tid = Process.getCurrentThreadId();
    this.caller = this.returnAddress.toString();
  },
  onLeave(rv) {
    const e={kind,tid:this.tid,caller:this.caller,result:rv.toString(),target:this.target.toString()};
    try {
      if(kind === 'curveLoad') {
        e.curve=storage(this.target);
        if(e.curve.baseCount!=='0') {
          const head=this.target.add(0x50).readPointer().toString();
          watchedHeads.set(head,{...e.curve,head});
        }
      }
      if(kind === 'groupLoad') {
        e.uuid=diagnosticText(this.target.add(0x40).readPointer());
        e.notes=this.target.add(0x94).readS32();
        const count=this.target.add(0x54).readS32(), data=this.target.add(0x48).readPointer();
        e.curves=[];
        if(count<0 || count>32) throw Error('Unexpected curve pointer count '+count);
        for(let i=0;i<count;i++) e.curves.push(storage(data.add(8*i).readPointer()));
      }
    } catch(error) {e.error=String(error);}
    loadPush(e);
  }
});
Interceptor.attach(ptr(evidence.releaseAllocation.va), {
  onEnter(args) {
    const address=args[0].toString(), match=watchedHeads.get(address);
    if(!match) return;
    watchedHeads.delete(address);
    loadPush({kind:'releaseWatchedTreeHead',curve:match,tid:Process.getCurrentThreadId(),
      caller:this.returnAddress.toString(),
      backtrace:Thread.backtrace(this.context,Backtracer.ACCURATE).map(p=>p.toString())});
  }
});
function groupStorage(p) {
  const r={pointer:p.toString(),uuid:diagnosticText(p.add(0x40).readPointer()),notes:p.add(0x94).readS32(),curves:[]};
  const count=p.add(0x54).readS32(), data=p.add(0x48).readPointer();
  if(count<0 || count>32) throw Error('Unexpected curve count');
  for(let i=0;i<count;i++) r.curves.push(storage(data.add(8*i).readPointer()));
  return r;
}
Interceptor.attach(ptr(evidence.normalizeMain.va), {
  onEnter(args) {
    this.track=args[1];this.project=args[0].readPointer().readPointer();
    this.before=groupStorage(this.track.add(0x120));
  },
  onLeave() {
    const e={kind:'normalizeMain',tid:Process.getCurrentThreadId(),before:this.before};
    try {
      e.after=groupStorage(this.track.add(0x120));e.library=[];
      const count=this.project.add(0xbc).readS32(),data=this.project.add(0xb0).readPointer();
      if(count<0 || count>128) throw Error('Unexpected library size');
      for(let i=0;i<count;i++) e.library.push(groupStorage(data.add(8*i).readPointer()));
    } catch(error) {e.error=String(error);}
    loadPush(e);
  }
});
Interceptor.attach(ptr(evidence.curveClear.va), {
  onEnter(args) {this.curve=args[0];this.before=storage(args[0]);this.flag=args[1].toUInt32()&255;this.caller=this.returnAddress.toString();},
  onLeave() {loadPush({kind:'curveClear',tid:Process.getCurrentThreadId(),caller:this.caller,flag:this.flag,
    before:this.before,after:storage(this.curve)});}
});
rpc.exports.loadEvents = function() { const result={events:loadEvents,dropped:loadDropped};loadEvents=[];loadDropped=0;return result; };
rpc.exports.count = function(label,raw) {
  if(captures.filter(c=>c.label===label && c.source===raw && c.typed!=='0x0').length!==1)
    throw Error('Count pointer lacks unique live cast');
  current=label;phase='sdkInspectCount';
  try {return getCount(ptr(raw));} finally {current=null;phase=null;}
};
"""
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report["module_identity"] = script.exports_sync.identity()
        source = json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
        source_group = next(g for g in source["library"] if g["uuid"] == "f414bf62-a074-4a67-9d48-041c6cb08bd0")
        source_track, source_ref = next((t, r) for t in source["tracks"] for r in t["groups"]
                                        if r["groupID"] == source_group["uuid"])
        points = source_group["parameters"]["mouthOpening"]["points"]
        check("four source points", len(points) == 8)
        fixtures = []
        for placement in ("main", "library"):
            for population in ("empty", "populated"):
                for kind in ("mouthOpening", "pitchDelta"):
                    label = f"{placement}-{population}-{kind}"
                    data = copy.deepcopy(source)
                    track, group = copy.deepcopy(source_track), copy.deepcopy(source_group)
                    track["groups"] = [copy.deepcopy(source_ref)]
                    data["tracks"], data["library"] = [track], [group]
                    target = track["mainGroup"] if placement == "main" else group
                    target["notes"] = copy.deepcopy(source_group["notes"]) if population == "populated" else []
                    target["parameters"][kind]["points"] = list(points)
                    check(label + " references unchanged", track["mainRef"] == source_track["mainRef"] and
                          track["groups"][0] == source_ref)
                    path = out / (label + ".svp")
                    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
                    fixtures.append({"label": label, "path": str(path), "sha256": sha(path), "placement": placement,
                                     "kind": kind, "group_uuid": target["uuid"], "notes": len(target["notes"]), "file_points": list(points),
                                     "pitchControls": target["pitchControls"]})
        if args.case:
            check("requested cases exist", set(args.case) <= {f["label"] for f in fixtures})
            fixtures = [f for f in fixtures if f["label"] in args.case]
        if args.include_original_failure:
            path = root / "curve-sdk-v2/boundary-v1/curve-600.svp"
            historical = json.loads(path.read_bytes().rstrip(b"\0"))
            target = historical["tracks"][0]["mainGroup"]
            fixtures.append({"label": "historical-main-600-pitchDelta", "path": str(path), "sha256": sha(path),
                             "placement": "main", "kind": "pitchDelta", "group_uuid": target["uuid"],
                             "notes": len(target["notes"]), "file_points": target["parameters"]["pitchDelta"]["points"],
                             "pitchControls": target.get("pitchControls")})
        report["fixtures"] = fixtures
        for fixture in fixtures:
            check("identity before open", snapshot() == before and process.state()[0])
            need_restore = True
            rpc("ui.open_project", {"path": Path(fixture["path"]).as_posix()})
            check("opened fixture", Path(rpc("sv_get_project_info")["fileName"]).resolve() == Path(fixture["path"]))
            row = {"fixture": fixture["label"]}
            report["cases"].append(row)
            if args.trace_load:
                row["load_events"] = script.exports_sync.load_events()
                save()
                check("load trace no drops or errors", row["load_events"]["dropped"] == 0 and
                      all("error" not in e for e in row["load_events"]["events"]))
            handles = []
            try:
                project = obj("getProject"); handles.append(project)
                if fixture["placement"] == "main":
                    track = obj("getTrack", project, [1]); handles.append(track)
                    ref = obj("getGroupReference", track, [1]); handles.append(ref)
                    group = obj("getTarget", ref); handles.append(group)
                else:
                    group = obj("getNoteGroup", project, [1]); handles.append(group)
                row["official_note_count"] = call("getNumNotes", group)
                row["official_group_uuid"] = call("getUUID", group)
                check(fixture["label"] + " target UUID", row["official_group_uuid"] == fixture["group_uuid"])
                row["file_notes_materialized"] = row["official_note_count"] == fixture["notes"]
                curve = obj("getParameter", group, [fixture["kind"]]); handles.append(curve)
                script.exports_sync.arm(fixture["label"])
                row["official_type"] = call("getType", curve)
                row["captures"] = script.exports_sync.capture()
                check("unique GUI cast", len(row["captures"]) == 1 and row["captures"][0]["tid"] in gui)
                row["official_points"] = call("getAllPoints", curve)
                # Observational comparison: do not assume the file input survived
                # deserialization. Preserve that difference separately.
                row["sdk"] = script.exports_sync.read(fixture["label"], row["captures"][0]["source"], len(row["official_points"]))
                row["native_events"] = script.exports_sync.events()
                row["file_point_count"] = len(fixture["file_points"]) // 2
                row["file_input_materialized"] = len(row["official_points"]) == row["file_point_count"]
                check("SDK official count", row["sdk"]["count"] == len(row["official_points"]))
                check("SDK official type", row["sdk"]["type"] == row["official_type"] == fixture["kind"])
                check("no native event errors", row["native_events"]["dropped"] == 0 and
                      all("error" not in e and e["tid"] in gui for e in row["native_events"]["events"]))
                for i, point in enumerate(row["sdk"]["points"]):
                    expected = row["official_points"][i]
                    check("SDK official point", point["rc"] == 0 and int(point["blick"]) == expected[0] and
                          abs(point["value"] - expected[1]) <= 1e-6)
                if row["file_input_materialized"]:
                    check("materialized file points", all(p[0] == fixture["file_points"][2*i] and
                          abs(p[1] - fixture["file_points"][2*i+1]) <= 1e-6 for i, p in enumerate(row["official_points"])))
                if args.trace_load:
                    row["loaded_groups"] = []
                    row["library_group_count"] = call("getNumNoteGroupsInLibrary", project)
                    th = obj("getTrack", project, [1]); handles.append(th)
                    row["track_group_count"] = call("getNumGroups", th)
                    for index in range(row["library_group_count"]):
                        gh = obj("getNoteGroup", project, [index+1]); handles.append(gh)
                        label = fixture["label"] + ":library:" + str(index)
                        observation = {"uuid": call("getUUID", gh), "notes": call("getNumNotes", gh)}
                        row["loaded_groups"].append(observation)
                        ah = obj("getParameter", gh, [fixture["kind"]]); handles.append(ah)
                        script.exports_sync.arm(label)
                        observation["type"] = call("getType", ah)
                        observation["captures"] = script.exports_sync.capture()
                        check("inspect unique GUI cast", len(observation["captures"]) == 1 and observation["captures"][0]["tid"] in gui)
                        observation["sdk_count"] = script.exports_sync.count(label, observation["captures"][0]["source"])
                        if observation["sdk_count"] <= 16:
                            observation["points"] = call("getAllPoints", ah)
                    row["inspect_native_events"] = script.exports_sync.events()
                print(json.dumps({"case": fixture["label"], "file": row["file_point_count"],
                                  "official": len(row["official_points"]), "sdk": row["sdk"]["count"],
                                  "storage": row["captures"][0]["storage"]}), flush=True)
            finally:
                for handle in reversed(handles):
                    rpc("bridge.free", {"handle": handle})
                save()
        check("no Frida errors", messages == [])
        report["status"] = "observations_complete_restore_pending"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        if script:
            script.unload()
        if session:
            session.detach()
        if need_restore:
            try:
                check("identity before restore", snapshot() == report["before"] and process.state()[0])
                loaded = Path(rpc("sv_get_project_info")["fileName"]).resolve()
                check("expected state before restore", loaded in {Path(f["path"]) for f in report["fixtures"]} | {restore})
                stale = obj("getProject")
                rpc("ui.open_project", {"path": restore.as_posix()})
                rpc("bridge.call", {"handle": stale, "method": "getNumTracks", "args": []}, error=-32004)
                info = rpc("sv_get_project_info")
                check("restore project", Path(info["fileName"]).resolve() == restore and info["trackCount"] == 11)
                alive, code = process.state(10000)
                check("restore survival 10s", alive and code is None and snapshot() == report["before"])
                report["restored_info"] = info
                if report["status"] == "observations_complete_restore_pending":
                    report["status"] = "observations_and_restore_passed"
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        report["source_after_sha256"] = sha(FIXTURE)
        report["messages"] = messages
        if report["source_after_sha256"] != report["source_sha256"] or (restore and sha(restore) != report["source_sha256"]):
            report["status"] = "source_or_restore_bytes_changed"
        for fixture in report.get("fixtures", []):
            if sha(Path(fixture["path"])) != fixture["sha256"]:
                report["status"] = "fixture_bytes_changed"
        if process:
            process.close()
        save()
        print(json.dumps({"status": report["status"], "cases": len(report["cases"])}), flush=True)
    return 0 if report["status"] == "observations_and_restore_passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
