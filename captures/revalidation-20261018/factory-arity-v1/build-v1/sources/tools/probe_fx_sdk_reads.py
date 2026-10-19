"""Verify actual exported C FX snapshots against independent sample file values.

Captures raw Mixer/Track pointers only from successful official casts while
bridge owners remain alive. C exports run from the Frida worker and must do
their own synchronous GUI dispatch. No direct host NativeFunction, Lua, setters
or input automation. --matrix loads an FX-only sample derivative into an
ownership-proven test host, then internally restores the byte-exact sample.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import subprocess
import sys

import frida
import probe_structured_reads as structured
from probe_structured_boundaries import fixtures, differences
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(reads.ROOT / "sdk/tests"))
from test_bridge_live import Process


SDK_JS = r"""
const cLayout=CLAYOUT;
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTERPATH.toLowerCase());
if(!adapter) throw Error('Wrong loaded adapter');
const exported=new NativeFunction(adapter.getExportByName('sv_mixer_get_fx_params_v2'),'int',['pointer','pointer'],options);
const endSession=new NativeFunction(adapter.getExportByName('sv_session_end'),'int',[],options);
let sdkPhase=null,sdkLabel=null,sdkEvents=[],sdkCasts=[],sdkDropped=0;
function sdkEvent(row) {
  if(sdkEvents.length<8192) sdkEvents.push({...row,label:sdkLabel,phase:sdkPhase,tid:Process.getCurrentThreadId()});
  else sdkDropped++;
}
function inside(p,e) {return p.compare(ptr(e.va))>=0 && p.compare(ptr(e.end))<0;}
Interceptor.attach(ptr(evidence.cast.va), {
  onEnter(args) {
    this.official=pending && ((pending.kind==='fx' && inside(this.returnAddress,evidence.fx) && args[3].equals(ptr('0x1418b6660'))) ||
      (pending.kind==='track' && inside(this.returnAddress,evidence.trackName) && args[3].equals(ptr('0x1418af0d8')))) ? {...pending} : null;
    this.sdk=sdkPhase && args[2].equals(ptr('0x1418ae200')) && args[3].equals(ptr('0x1418b6660'));
    if(this.official || this.sdk) this.raw=args[0];
  },
  onLeave(result) {
    if(this.official) sdkCasts.push({...this.official,raw:this.raw.toString(),typed:result.toString(),tid:Process.getCurrentThreadId()});
    if(this.sdk) sdkEvent({kind:'type',raw:this.raw.toString(),typed:result.toString()});
  }
});
Interceptor.attach(ptr(evidence.fx.va), {
  onEnter(args) {this.active=sdkPhase;this.out=args[1];if(this.active) sdkEvent({kind:'getterEnter',argc:args[2].add(16).readS32()});},
  onLeave() {
    if(!this.active) return;
    sdkEvent({kind:'getterResult',object:this.out.add(8).readPointer().toString(),
      value:decode(this.out,{remaining:4096,path:new Set()},0)});
  }
});
Interceptor.attach(ptr(evidence.cleanup.va), {
  onEnter(args) {
    if(sdkPhase) sdkEvent({kind:'cleanup',object:args[0].readPointer().toString()});
  }
});
for(const name of ['sv_session_begin','sv_session_wire','sv_session_finish','sv_session_end'])
  Interceptor.attach(adapter.getExportByName(name),{onEnter(){if(sdkPhase) sdkEvent({kind:name});}});
Interceptor.attach(ptr(evidence.finish.va),{onEnter(){if(sdkPhase) sdkEvent({kind:'nativeFinish'});}});

function snapshotValue(p) {
  const result={};
  for(const field of cLayout.fields) {
    const source=p.add(field.offset);
    let value=field.kind==='bool'?source.readU8()!==0:field.kind==='double'?source.readDouble():source.readS32();
    if(field.kind==='type') {
      const match=Object.entries(cLayout.types).find(([name,id])=>id===value);
      if(!match) throw Error('Unexpected public reverb enum '+value);
      value=match[0];
    }
    const path=field.path.replace(/\[(\d+)\]/g,'.$1').split('.');
    let node=result;
    for(let i=0;i<path.length-1;i++) {
      if(node[path[i]]===undefined) node[path[i]]=/^\d+$/.test(path[i+1])?[]:{};
      node=node[path[i]];
    }
    node[path[path.length-1]]=value;
  }
  return result;
}
function bytes(p,n) {return Array.from(new Uint8Array(p.readByteArray(n)));}
function readC(phase,raw,nullOut=false) {
  sdkPhase=phase;
  const storage=Memory.alloc(cLayout.size+32);storage.writeByteArray(Array(cLayout.size+32).fill(0xa5));
  const out=storage.add(16), rc=exported(raw,nullOut?ptr(0):out);
  const data=bytes(out,cLayout.size), result={phase,raw:raw.toString(),rc,bytes:data,
    storage:storage.toString(),output:out.toString(),
    guards:[...bytes(storage,16),...bytes(out.add(cLayout.size),16)].every(v=>v===0xa5),
    callerTid:Process.getCurrentThreadId()};
  if(rc===0) result.value=snapshotValue(out);
  else result.unchanged=data.every(v=>v===0xa5);
  // NativePointer.add() is a borrowed interior pointer. Keep the Memory.alloc
  // base object alive while testing output retention across later allocations.
  return {result,out,storage};
}
Object.assign(rpc.exports,{
  sdkRead(label,cold) {
    const one=kind=>{
      const rows=sdkCasts.filter(row=>row.kind===kind && row.label===label && row.typed!=='0x0');
      if(rows.length!==1 || !gui.includes(rows[0].tid)) throw Error('Missing unique official '+kind+' raw cast');
      return rows[0];
    };
    const mixer=one('fx'), track=one('track'), calls=[];
    sdkLabel=label;sdkEvents=[];sdkDropped=0;
    try {
      const first=readC('normal',ptr(mixer.raw));calls.push(first.result);
      calls.push(readC('repeat',ptr(mixer.raw)).result);
      calls.push(readC('nullMixer',ptr(0)).result);
      calls.push(readC('nullOutput',ptr(mixer.raw),true).result);
      calls.push(readC('wrongTrack',ptr(track.raw)).result);
      let ended=null;
      if(cold) {
        sdkPhase='coldEnd';ended=endSession();
        calls.push(readC('coldRead',ptr(mixer.raw)).result);
      }
      if(typeof gc==='function') gc();
      return {captures:[mixer,track],calls,ended,retained:bytes(first.out,cLayout.size),
        retainedBase:first.storage.toString(),
        retainedGuards:[...bytes(first.storage,16),...bytes(first.out.add(cLayout.size),16)].every(v=>v===0xa5),
        events:sdkEvents,dropped:sdkDropped};
    } finally {sdkPhase=null;sdkLabel=null;sdkCasts=[];}
  },
  sdkIdentity() {return {adapter:adapter.path,export:adapter.getExportByName('sv_mixer_get_fx_params_v2').toString()};}
});
"""


class FxAudit(structured.Structured):
    def __init__(self, out, script, gui):
        super().__init__(out, script, gui)
        self.bridge_json, self.fx_only = True, True
        self.sdk_log = (out / "sdk.jsonl").open("x", encoding="utf-8")
        self.sdk_calls = 0

    def contents(self):
        fixture = json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
        project = self.obj("getProject")
        try:
            if self.call("getNumTracks", project) != len(fixture["tracks"]):
                raise RuntimeError("Uncertain track count")
            for index, track in enumerate(fixture["tracks"]):
                th = self.obj("getTrack", project, [index+1])
                mixer = None
                label = "track/"+str(index)
                try:
                    self.script.exports_sync.arm("track", label)
                    self.check(label+".name", self.call("getName", th), track["name"])
                    self.script.exports_sync.take()
                    mixer = self.obj("getMixer", th)
                    self.script.exports_sync.arm("fx", label)
                    wire = self.call("getFxParams", mixer)
                    native = self.observation("fx", label)
                    expected = track["mixer"]["fxParams"]
                    self.compare(label+".official", wire, expected)
                    self.compare(label+".native", native, expected)
                    request = {"label": label, "cold": index == 0}
                    observation = {"utc": datetime.now(timezone.utc).isoformat(), "request": request}
                    try:
                        result = self.script.exports_sync.sdk_read(label, index == 0)
                        observation["response"] = result
                    except Exception as exc:
                        observation["failure"] = repr(exc)
                        raise
                    finally:
                        self.sdk_log.write(json.dumps(observation, ensure_ascii=False)+"\n")
                        self.sdk_log.flush()
                    self.sdk_calls += len(result["calls"])
                    self.check(label+".dropped", result["dropped"], 0)
                    events = result["events"]
                    self.check(label+".eventsGUI", all(row["tid"] in self.gui for row in events if row["phase"] != "coldEnd"), True)
                    self.check(label+".noFinishDuringRead", any(row["kind"] in {"sv_session_finish", "nativeFinish"} and row["phase"] != "coldEnd" for row in events), False)
                    self.check(label+".retained", result["retained"], result["calls"][0]["bytes"])
                    self.check(label+".retainedOwner", result["retainedBase"], result["calls"][0]["storage"])
                    self.check(label+".retainedGuards", result["retainedGuards"], True)
                    for call in result["calls"]:
                        path = label+".sdk."+call["phase"]
                        valid = call["phase"] in {"normal", "repeat", "coldRead"}
                        code = 0 if valid else -3 if call["phase"] == "wrongTrack" else -2
                        self.check(path+".status", call["rc"], code)
                        self.check(path+".worker", call["callerTid"] not in self.gui, True)
                        self.check(path+".guards", call["guards"], True)
                        trace = [row for row in events if row["phase"] == call["phase"]]
                        bodies = [row for row in trace if row["kind"] == "getterResult"]
                        self.check(path+".nativeCalls", len(bodies), 1 if valid else 0)
                        if valid and call["rc"] == 0 and len(bodies) == 1:
                            self.check(path+".zeroArity", [row["argc"] for row in trace if row["kind"] == "getterEnter"], [0])
                            self.compare(path+".value", call["value"], expected)
                            self.compare(path+".nativeValue", bodies[0]["value"], expected)
                            self.check(path+".cleanup", sum(row["kind"] == "cleanup" and row["object"] == bodies[0]["object"] for row in trace), 1)
                            casts = [row for row in trace if row["kind"] == "type"]
                            self.check(path+".SDKcast", any(row["raw"] == result["captures"][0]["raw"] and row["typed"] != "0x0" for row in casts), True)
                        elif not valid:
                            self.check(path+".unchanged", call["unchanged"], True)
                    if index == 0:
                        self.check(label+".coldEnd", result["ended"], 0)
                        cold = [row["kind"] for row in events if row["phase"] == "coldRead"]
                        self.check(label+".coldBegin", cold.count("sv_session_begin"), 1)
                        self.check(label+".coldWire", cold.count("sv_session_wire"), 1)
                finally:
                    if mixer is not None:
                        self.free(mixer)
                    self.free(th)
                self.save()
        finally:
            self.free(project)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--owned-report", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--matrix", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    out.mkdir(parents=True)
    source = reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "calls": [], "checks": [], "cases": [],
              "source_sha256": reads.sha(source), "tool_sha256": reads.sha(Path(__file__)),
              "tool_versions": {"python": sys.version, "frida": frida.__version__},
              "limits": ["Saved normal state and FX-only file-load variations; not setters/undo/audio/edit overlays.",
                         "Raw pointers remain borrowed under live bridge owners; no model deletion/generation proof."]}
    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    def check(label, condition):
        report["checks"].append({"path": label, "passed": bool(condition)})
        save()
        if not condition:
            raise RuntimeError(label)
    def rpc(method, params=None):
        if method not in {"sv_get_project_info", "ui.open_project"}:
            raise ValueError("Lifecycle method not permitted")
        row = {"utc": datetime.now(timezone.utc).isoformat(), "request": {
            "jsonrpc": "2.0", "id": len(report["calls"])+1, "method": method, "params": params or {}}}
        report["calls"].append(row)
        connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            connection.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = connection.getresponse()
            body = response.read(65537)
            row.update(http_status=response.status, response=body.decode("utf-8"))
            frame = json.loads(body)
            if len(body)>65536 or response.status!=200 or frame.get("id")!=row["request"]["id"] or "error" in frame:
                raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            connection.close(); save()
    process = session = script = None
    restore = None
    need_restore = False
    messages = []
    try:
        before = report["before"] = snapshot()
        owned_path = args.owned_report.resolve()
        check("ownership report location", owned_path.is_relative_to(reads.ROOT / "captures"))
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("owned exact process", before == owned["after"] and args.pid == owned["new_pid"] and
              owned["status"] == "deployed_and_open_readback_passed" and owned["creation_flags"] == "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        process = Process(args.pid)
        check("adapter hashes", reads.sha(process.path.with_name("dwmapi.dll")) == reads.sha(reads.ROOT / "adapter/dwmapi.dll") == owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("restore exact source copy", restore.is_relative_to(reads.ROOT / "captures") and reads.sha(restore) == report["source_sha256"])
        check("currently loaded sample", Path(rpc("sv_get_project_info")["fileName"]).resolve() == restore)
        report.update(ownership={"path": str(owned_path), "sha256": reads.sha(owned_path)},
                      restore={"path": str(restore), "sha256": reads.sha(restore)}, adapter_sha256=owned["installed_after_sha256"])
        (out / "source-copy.svp").write_bytes(source.read_bytes())
        layout_source = reads.ROOT / "sdk/tests/fx_snapshot_layout.c"
        build = subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(reads.ROOT / "sdk/include"),
                                str(layout_source), "-o", str(out / "public-layout.exe")], capture_output=True, text=True)
        report["layout_build"] = {"args": build.args, "returncode": build.returncode, "stdout": build.stdout, "stderr": build.stderr,
                                  "source_sha256": reads.sha(layout_source), "header_sha256": reads.sha(reads.ROOT / "sdk/include/sv_sdk.h")}
        save(); build.check_returncode()
        layout = json.loads(subprocess.check_output([str(out / "public-layout.exe")], text=True))
        report["public_layout"] = layout
        evidence, evidence_paths = {}, {}
        batch = reads.ROOT / "captures/revalidation-20261018/fx-sdk-v1"
        paths = {"fx": batch / "static-v1/fx_body.json", "fxInvoker": batch / "static-v1/fx_trampoline.json",
                 "attributes": reads.ROOT / "captures/revalidation-20261018/curve-load-v1/properties-static-v1/0x140bbe350.json",
                 "fxBuilder": batch / "static-v1/fx_builder.json", "fxFilter": batch / "static-v2/fx_filter.json",
                 "cast": batch / "static-v3/cast.json", "trackName": batch / "static-v3/track_name.json",
                 "dictionary": reads.ROOT / "captures/revalidation-20261018/curve-load-v1/properties-static-v1/dynamic-object-vtable.json",
                 "cleanup": reads.ROOT / "captures/revalidation-20261018/curve-sdk-v1/var-lifetime-static/cleanup_ref.json",
                 "finish": reads.ROOT / "captures/revalidation-20261018/session-foundation-v1/static-v1/finish.json"}
        for name, path in paths.items():
            row = json.loads(path.read_text(encoding="utf-8"))
            check("static bytes "+name, row["bytes_equal_flat_rva"])
            evidence[name] = {"va": row["va"], "hex": row["bytes_hex"], "end": row.get("end_va")}
            evidence_paths[name] = {"path": str(path), "sha256": reads.sha(path)}
        table = json.loads((batch / "static-v1/index.json").read_text(encoding="utf-8"))["tables"][0]
        evidence["fxTable"] = {"va": table["va"], "hex": table["bytes_hex"]}
        report["static_evidence"] = evidence_paths
        gui = window_threads(args.pid)
        javascript = structured.JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("GUITHREADS", json.dumps(gui)).replace("BRIDGEJSON", "true")
        javascript += SDK_JS.replace("CLAYOUT", json.dumps(layout)).replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        for path in (Path(__file__), Path(structured.__file__), layout_source):
            (out / path.name).write_bytes(path.read_bytes())
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report.update(module_identity=script.exports_sync.identity(), sdk_identity=script.exports_sync.sdk_identity(), gui_threads=gui)
        cases = [("sample", restore)]
        if args.matrix:
            sample_data = json.loads(source.read_bytes().rstrip(b"\0"))
            name, data, settings = next(fixtures(sample_data))
            path = out / (name+".svp")
            path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            report["derived_fixture"] = {"path": str(path), "sha256": reads.sha(path), "settings": settings,
                                         "changes": differences(sample_data, data)}
            cases.append((name, path))
        reads.GETTERS |= {"getFxParams"}
        for name, path in cases:
            if path != restore:
                check("identity before load", snapshot() == before and process.state()[0])
                need_restore = True
                rpc("ui.open_project", {"path": path.as_posix()})
                check("loaded fixture", Path(rpc("sv_get_project_info")["fileName"]).resolve() == path)
            reads.FIXTURE = path
            sub = out / name
            sub.mkdir()
            audit = FxAudit(sub, script, gui)
            case = {"name": name, "path": str(sub), "fixture": str(path), "fixture_sha256": reads.sha(path)}
            report["cases"].append(case)
            try:
                audit.report.update(module_identity=report["module_identity"], public_layout=layout, limits=report["limits"])
                audit.run(False)
                audit.contents()
                audit.check("Frida messages", messages, [])
                audit.report["status"] = "passed" if all(c["passed"] for c in audit.report["checks"]) else "mismatches"
            except Exception as exc:
                audit.report.update(status="failed", failure=repr(exc)); raise
            finally:
                audit.report.update(after=snapshot(), fixture_after_sha256=reads.sha(path), sdk_calls=audit.sdk_calls, counts=audit.counts)
                audit.save(); audit.log.close(); audit.native_log.close(); audit.sdk_log.close()
                case.update(status=audit.report["status"], rpc_calls=audit.report["calls"], sdk_calls=audit.sdk_calls, checks=len(audit.report["checks"]))
                save()
            check(name+" comparisons", case["status"] == "passed")
            print(json.dumps(case), flush=True)
        report["status"] = "reads_passed_restore_pending"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc)); raise
    finally:
        if script:
            script.unload()
        if session:
            session.detach()
        if need_restore:
            try:
                check("identity before restore", snapshot() == before and process.state()[0])
                check("current test fixture", Path(rpc("sv_get_project_info")["fileName"]).resolve() in {restore, out / "fx-varied.svp"})
                rpc("ui.open_project", {"path": restore.as_posix()})
                check("restore path", Path(rpc("sv_get_project_info")["fileName"]).resolve() == restore)
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        if process:
            alive, code = process.state(10000)
            check("exact survival 10s", alive and code is None)
            process.close()
        report.update(after=snapshot(), source_after_sha256=reads.sha(source), messages=messages)
        check("identity unchanged", report.get("before") == report["after"])
        check("source unchanged", report["source_sha256"] == report["source_after_sha256"])
        if restore:
            check("restore bytes unchanged", reads.sha(restore) == report["source_sha256"])
        if report["status"] == "reads_passed_restore_pending":
            report["status"] = "passed"
        save()
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
