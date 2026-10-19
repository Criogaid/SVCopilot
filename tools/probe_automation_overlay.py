"""Exercise native curve staging and read it through actual public C getters.

Own test host + byte-exact sample only. Select existing file keys through the
byte-checked native stage, shift by16 blick through the native shift method,
and commit through the native point-action/undo/notification path, all inside
one synchronous GUI dispatch after a successful official getType cast. Never write host fields or call
the known-bad public setters. Public history roundtrips then internal reload
restore the sample. This is a core curve edit, not the full UI drag controller.
"""
import argparse
import ctypes
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
import revalidate_sample_reads as reads
import revalidate_sdk_curves as sdk
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(reads.ROOT / "sdk/tests"))
from test_bridge_live import Process


class BlickArray(ctypes.Structure):
    _fields_ = [("data", ctypes.c_void_p), ("capacity", ctypes.c_int32), ("count", ctypes.c_int32)]


JS = r"""
const layout=LAYOUT, headerLayout=HEADER;
const stage=new NativeFunction(ptr(layout.stage),'void',['pointer','pointer'],nativeOptions);
const shift=new NativeFunction(ptr(layout.shift),'void',['pointer','int64','float'],nativeOptions);
const commit=new NativeFunction(ptr(layout.commit),'void',['pointer'],nativeOptions);
const projectApi=new NativeFunction(adapter.getExportByName('sv_get_current_project'),'pointer',[],nativeOptions);
const boundaryApi=new NativeFunction(adapter.getExportByName('sv_project_new_undo_record'),'int',['pointer'],nativeOptions);
const undoApi=new NativeFunction(adapter.getExportByName('sv_project_undo'),'bool',['pointer'],nativeOptions);
const redoApi=new NativeFunction(adapter.getExportByName('sv_project_redo'),'bool',['pointer'],nativeOptions);
const dispatchApi=new NativeFunction(adapter.getExportByName('sv_run_on_main_thread'),'bool',['pointer','pointer'],nativeOptions);
let stagedRequest=null, stagedResult=null, lastCurve=null;
function tree(curve,offset) {
  const head=curve.add(offset).readPointer(), count=curve.add(offset+8).readU64().toNumber(), result=[];
  if(count>1024) throw Error('Diagnostic tree budget exceeded');
  let node=head.add(layout.left).readPointer();
  while(!node.equals(head)) {
    if(result.length>=count || node.add(layout.nil).readU8()!==0) throw Error('Malformed native point tree');
    result.push([node.add(layout.blick).readS64().toString(),node.add(layout.value).readFloat()]);
    const right=node.add(layout.right).readPointer();
    if(right.add(layout.nil).readU8()===0) {
      node=right;
      while(node.add(layout.left).readPointer().add(layout.nil).readU8()===0) node=node.add(layout.left).readPointer();
    } else {
      let parent=node.add(layout.parent).readPointer();
      while(parent.add(layout.nil).readU8()===0 && node.equals(parent.add(layout.right).readPointer())) {
        node=parent;parent=parent.add(layout.parent).readPointer();
      }
      node=parent;
    }
  }
  if(result.length!==count) throw Error('Tree count/iteration disagreement');
  return result;
}
function trees(curve) {
  return {base:tree(curve,layout.base),selected:tree(curve,layout.selected),
    original:tree(curve,layout.original),working:tree(curve,layout.working)};
}
function curveSnapshot(curve,stageName) {
  phase=stageName;
  const count=getCount(curve), out=Memory.alloc(16), points=[];
  if(count<0 || count>1024) throw Error('SDK point count exceeds diagnostic budget');
  for(let i=0;i<count;i++) {
    const rc=getPoint(curve,i,out);
    if(rc!==0) throw Error('SDK point failed '+rc);
    points.push([out.readS64().toString(),out.add(8).readDouble()]);
  }
  out.writeByteArray(Array(16).fill(0xa5));
  const onePast=getPoint(curve,count,out), untouched=Array.from(new Uint8Array(out.readByteArray(16))).every(v=>v===0xa5);
  return {stage:stageName,tid:Process.getCurrentThreadId(),count,points,
    trees:guiThreads.includes(Process.getCurrentThreadId())?trees(curve):null,onePast,untouched};
}
function points(out) {
  if(out.readPointer().toString()!==layout.arrayTag) throw Error('Wrong owned point result tag');
  const outer=out.add(8).readPointer(), count=outer.add(layout.arrayCount).readS32(), data=outer.add(layout.arrayElements).readPointer();
  if(count<0 || count>1024) throw Error('Native result exceeds budget');
  const result=[];
  for(let i=0;i<count;i++) {
    const item=data.add(i*16);
    if(item.readPointer().toString()!==layout.arrayTag) throw Error('Point is not a pair');
    const pair=item.add(8).readPointer(), fields=pair.add(layout.arrayElements).readPointer();
    if(pair.add(layout.arrayCount).readS32()!==2 || fields.readPointer().toString()!==layout.int64Tag || fields.add(16).readPointer().toString()!==layout.doubleTag)
      throw Error('Malformed point pair');
    result.push([fields.add(8).readS64().toString(),fields.add(24).readDouble()]);
  }
  return {owner:outer.toString(),points:result};
}
Interceptor.attach(ptr(evidence.points.va),{
  onEnter(args){this.active=phase;this.out=args[1];},
  onLeave(){if(this.active) append({kind:'ownedPoints',phase:this.active,label:current,tid:Process.getCurrentThreadId(),...points(this.out)});}
});
Interceptor.attach(ptr(evidence.arrayRelease.va),{
  onEnter(args){if(phase) append({kind:'ownedRelease',phase,label:current,tid:Process.getCurrentThreadId(),owner:args[0].readPointer().toString()});}
});
Interceptor.attach(ptr(evidence.notify.va),{
  onEnter(args){if(phase) append({kind:'notify',phase,label:current,tid:Process.getCurrentThreadId(),
    source:args[0].toString(),operation:args[1].toString(),async:args[2].toInt32()&255});}
});
for(const kind of ['stage','shift','commit']) Interceptor.attach(ptr(layout[kind]),{
  onEnter(args){if(phase) append({kind:'native.'+kind,phase,label:current,tid:Process.getCurrentThreadId(),curve:args[0].toString()});}
});
const stagedCallback=new NativeCallback(function(_param){
    if(!stagedRequest) return;
    const request=stagedRequest;stagedRequest=null;
    current=request.label;events=[];dropped=0;
    const result={request,callerTid:Process.getCurrentThreadId(),snapshots:[]};
    let prepared=false,committed=false;
    try {
      if(!guiThreads.includes(result.callerTid)) throw Error('Staging outside GUI');
      const found=captures.filter(c=>c.label===request.label && c.typed!=='0x0');
      if(found.length!==1) throw Error('No unique successful official Automation cast');
      const curve=ptr(found[0].typed);lastCurve=curve;
      result.curve=curve.toString();result.captures=found;
      result.snapshots.push(curveSnapshot(curve,'before'));
      // Prove that observers work in this callback BEFORE any model mutation.
      // Interceptor listeners suppress same-thread nested listeners, even with
      // traps:'all'; this callback instead enters through the SDK dispatcher.
      if(events.filter(e=>e.kind==='ownedPoints').length!==result.snapshots[0].count+2)
        throw Error('Preflight missing owned getter observations; no mutation attempted');
      const canonical=result.snapshots[0].points;
      if(canonical.length!==request.expected.length || canonical.some((p,i)=>p[0]!==request.expected[i][0] || Math.abs(p[1]-request.expected[i][1])>1e-6) || result.snapshots[0].trees.selected.length!==0)
        throw Error('Preflight file/native/SDK mismatch or pre-existing staged edit');
      const keyBuffer=Memory.alloc(request.keys.length*8), header=Memory.alloc(headerLayout.size);
      request.keys.forEach((key,i)=>keyBuffer.add(i*8).writeS64(new Int64(key)));
      header.add(headerLayout.data).writePointer(keyBuffer);
      header.add(headerLayout.capacity).writeS32(request.keys.length);header.add(headerLayout.count).writeS32(request.keys.length);
      result.keyStorage=keyBuffer.toString();result.headerStorage=header.toString();
      phase='boundary';result.boundary=boundaryApi(projectApi());
      if(result.boundary!==0) throw Error('Cannot start native history boundary');
      phase='stageNative';prepared=true;stage(curve,header);
      result.snapshots.push(curveSnapshot(curve,'staged'));
      phase='shiftNative';shift(curve,new Int64(request.delta),0);
      result.snapshots.push(curveSnapshot(curve,'shifted'));
      phase='commitNative';commit(curve);committed=true;
      result.snapshots.push(curveSnapshot(curve,'committed'));
      result.headerStillOwned=header.add(headerLayout.data).readPointer().equals(keyBuffer);
    } catch(error) {result.failure=String(error);}
    finally {
      if(prepared && !committed && lastCurve) {
        phase='cleanupCommit';commit(lastCurve);result.cleanupCommit=true;
      }
      result.events=events;result.dropped=dropped;phase=null;current=null;stagedResult=result;
    }
},'void',['pointer']);
Object.assign(rpc.exports,{
  stageCurve(request){if(stagedRequest) throw Error('Pending stage');stagedRequest=request;stagedResult=null;},
  staged(){
    if(!stagedRequest) throw Error('No stage request');
    const workerTid=Process.getCurrentThreadId();
    if(!dispatchApi(stagedCallback,ptr(0)) || stagedRequest || !stagedResult)
      throw Error('Synchronous GUI callback did not complete');
    return {...stagedResult,workerTid,dispatchCompleted:true};
  },
  readSnapshot(label){
    if(!lastCurve) throw Error('No live borrowed curve');current=label;events=[];dropped=0;
    try{return {snapshot:curveSnapshot(lastCurve,'workerRead'),events,dropped,callerTid:Process.getCurrentThreadId()};}
    finally{phase=null;current=null;}
  },
  history(kind){
    if(!['undo','redo'].includes(kind)) throw Error('History operation not permitted');
    return {kind,value:(kind==='undo'?undoApi:redoApi)(projectApi()),callerTid:Process.getCurrentThreadId()};
  }
});
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT / "captures"):
        raise SystemExit("Use a new captures directory")
    out.mkdir(parents=True)
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "checks": [], "calls": [], "cases": [],
              "source_sha256": reads.sha(reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"),
              "tool_sha256": reads.sha(Path(__file__)), "limits": [
                  "Low-level native curve staging/shift/commit only; not full GUI drag/selection controller or parent unfinished counters.",
                  "Official getAllPoints early guard can hide all-selected points; record this limitation instead of claiming full transient coverage.",
                  "GUI callback is synchronous; raw tree diagnostics run only on GUI. No concurrent graph lifetime proof."]}
    (out / "tool.py").write_bytes(Path(__file__).read_bytes())
    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    def check(label, condition):
        report["checks"].append({"path": label, "passed": bool(condition)})
        if not condition:
            raise RuntimeError(label)
    def compare(actual, expected):
        return len(actual)==len(expected) and all(a[0]==b[0] and abs(a[1]-b[1])<1e-6 for a,b in zip(actual,expected))
    def rpc(method, params=None):
        if method not in {"sv_get_project_info", "ui.open_project"}:
            raise ValueError("Lifecycle method not permitted")
        row = {"request": {"jsonrpc": "2.0", "id": len(report["calls"])+1, "method": method, "params": params or {}}}
        report["calls"].append(row)
        connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method=="ui.open_project" else 8)
        try:
            connection.request("POST", "/", json.dumps(row["request"]).encode(), {"Content-Type":"application/json"})
            response = connection.getresponse();raw=response.read(65537)
            row.update(http_status=response.status,response=raw.decode("utf-8"));frame=json.loads(raw)
            if response.status!=200 or len(raw)>65536 or frame.get("id")!=row["request"]["id"] or "error" in frame:
                raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            row["failure"]=repr(exc);raise
        finally:
            connection.close();save()
    process=session=script=audit=None
    restore=None;need_restore=False;messages=[]
    try:
        report["before"]=snapshot()
        owned_path=args.owned_report.resolve()
        check("ownership path",owned_path.is_relative_to(reads.ROOT/"captures"))
        owned=json.loads(owned_path.read_text(encoding="utf-8"))
        check("owned exact process",report["before"]==owned["after"] and args.pid==owned["new_pid"] and owned["status"]=="deployed_and_open_readback_passed" and owned["creation_flags"]=="DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        process=Process(args.pid)
        check("adapter hashes",reads.sha(process.path.with_name("dwmapi.dll"))==reads.sha(reads.ROOT/"adapter/dwmapi.dll")==owned["installed_after_sha256"])
        restore=Path(owned["fixture"]["copy"]).resolve()
        check("exact sample copy",restore.is_relative_to(reads.ROOT/"captures") and reads.sha(restore)==report["source_sha256"])
        check("current sample path",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
        report.update(ownership={"path":str(owned_path),"sha256":reads.sha(owned_path)},restore=str(restore),adapter_sha256=owned["installed_after_sha256"])
        fixture=json.loads(restore.read_bytes().rstrip(b"\0"))
        gi,group=next((i,g) for i,g in enumerate(fixture["library"]) if len(g["parameters"]["mouthOpening"]["points"])>=8)
        flat=group["parameters"]["mouthOpening"]["points"]
        expected=[[str(flat[i]),flat[i+1]] for i in range(0,len(flat),2)]
        check("positive noncolliding times",all(int(a[0])+16<int(b[0]) for a,b in zip(expected,expected[1:])))
        report.update(group_uuid=group["uuid"],parameter="mouthOpening",expected=expected)
        batch=reads.ROOT/"captures/revalidation-20261018/automation-overlay-v1"
        paths={"type":reads.ROOT/"captures/revalidation-20261018/curve-sdk-v2/static/getType_body.json",
               "points":batch/"paths-static-v1/get_all_points.json",
               "cast":reads.ROOT/"captures/revalidation-20261018/curve-sdk-v2/type-guard/dynamic_cast.json",
               "arrayRelease":reads.ROOT/"captures/revalidation-20261018/curve-sdk-v1/var-lifetime-static/cleanup_ref.json",
               "stringRelease":reads.ROOT/"captures/revalidation-20261018/curve-sdk-v1/ownership-v1/static-confirmation-v2/string_cleanup.json",
               "notify":reads.ROOT/"captures/revalidation-20261018/notification-chain-v1/static-v1/nestedNotify.json",
               "stage":batch/"tree-users-static-v1/tree_stage.json","shift":batch/"tree-users-static-v1/tree_restore.json",
               "commit":batch/"tree-users-static-v1/tree_move.json","copy":batch/"static-v1/copy_points.json"}
        evidence={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding="utf-8"));check("static bytes "+key,row["bytes_equal_flat_rva"])
            evidence[key]={"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]}
        report["static_evidence"]={key:{"path":str(path),"sha256":reads.sha(path)} for key,path in paths.items()}
        header=(reads.ROOT/"sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names={"stage":"SV_VA_AUTO_STAGE_SELECTED","shift":"SV_VA_AUTO_SHIFT_SELECTED","commit":"SV_VA_AUTO_COMMIT_SELECTED",
               "base":"SV_AUTO_FIELD_BASE_TREE","selected":"SV_AUTO_FIELD_OVERLAY_TREE","original":"SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE",
               "working":"SV_AUTO_FIELD_WORKING_TREE","left":"SV_AUTO_NODE_LEFT","parent":"SV_AUTO_NODE_PARENT","right":"SV_AUTO_NODE_RIGHT",
               "nil":"SV_AUTO_NODE_NIL","blick":"SV_AUTO_NODE_BLICK","value":"SV_AUTO_NODE_VALUE",
               "arrayElements":"SV_ARRAY_FIELD_ELEMENTS","arrayCount":"SV_ARRAY_FIELD_COUNT",
               "arrayTag":"SV_THUNK_TAG_ARRAY","int64Tag":"SV_THUNK_TAG_INT64","doubleTag":"SV_THUNK_TAG_DOUBLE"}
        layout={key:int(re.search(r"^#define[ \t]+"+macro+r"[ \t]+(0x[0-9a-fA-F]+)",header,re.M)[1],16) for key,macro in names.items()}
        for key in ("stage","shift","commit","arrayTag","int64Tag","doubleTag"):layout[key]=hex(layout[key])
        header_layout={"size":ctypes.sizeof(BlickArray),**{name:getattr(BlickArray,name).offset for name,_ in BlickArray._fields_}}
        report.update(layout=layout,borrowed_array=header_layout,gui=window_threads(args.pid))
        javascript=sdk.JAVASCRIPT.replace("EVIDENCE",json.dumps(evidence)).replace("GUITHREADS",json.dumps(report["gui"])).replace("ADAPTERPATH",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        # Execute through the synchronous SDK dispatcher, outside an
        # Interceptor listener. A read-only preflight requires real observations
        # before invoking stage/shift/commit (v1/v2 lacked nested events).
        javascript+=JS.replace("LAYOUT",json.dumps(layout)).replace("HEADER",json.dumps(header_layout))
        (out/"probe.js").write_text(javascript,encoding="utf-8");(out/"sdk-probe-owner.py").write_bytes(Path(sdk.__file__).read_bytes())
        session=frida.attach(args.pid);script=session.create_script(javascript);script.on("message",lambda message,data:messages.append(message));script.load()
        report["module_identity"]=script.exports_sync.identity()
        reads.FIXTURE=restore;reads.GETTERS|={"getParameter","getType","getAllPoints"}
        sub=out/"reads";sub.mkdir();audit=reads.Audit(sub);audit.require_adapter_match=True;audit.run(False)
        project=audit.obj("getProject");gh=curve=None
        try:
            gh=audit.obj("getNoteGroup",project,[gi+1]);check("file group UUID",audit.call("getUUID",gh)==group["uuid"])
            curve=audit.obj("getParameter",gh,["mouthOpening"])
            for label,keys in (("partial",[point[0] for point in expected[1:3]]),("all",[point[0] for point in expected])):
                request={"label":label,"keys":keys,"delta":"16","expected":expected}
                case={"label":label,"request":request};report["cases"].append(case);need_restore=True
                script.exports_sync.arm(label);script.exports_sync.stage_curve(request)
                check(label+" official type",audit.call("getType",curve)=="mouthOpening")
                result=script.exports_sync.staged();case["response"]=result;save()
                check(label+" native stage result",result is not None and "failure" not in result and result["dropped"]==0)
                for operation in ("stage","shift","commit"):
                    check(label+" observed native "+operation,any(event["kind"]=="native."+operation and event["curve"]==result["curve"] for event in result["events"]))
                check(label+" observed owned getter results",sum(event["kind"]=="ownedPoints" for event in result["events"])==sum(snap["count"]+2 for snap in result["snapshots"]))
                for native_phase in ("shiftNative","commitNative"):
                    check(label+" notify "+native_phase,any(event["kind"]=="notify" and event["phase"]==native_phase and event["source"]==result["curve"] and event["async"]==0 for event in result["events"]))
                shifted=sorted([[str(int(t)+16) if t in keys else t,v] for t,v in expected],key=lambda point:int(point[0]))
                case["shifted_expected"]=shifted
                for snap in result["snapshots"]:
                    state=snap["stage"];logical=shifted if state in {"shifted","committed"} else expected
                    check(label+" "+state+" GUI",snap["tid"] in report["gui"])
                    union=sorted(snap["trees"]["base"]+snap["trees"]["selected"],key=lambda point:int(point[0]))
                    check(label+" "+state+" logical trees",compare(union,logical))
                    hidden=state in {"staged","shifted"} and label=="all"
                    if hidden:
                        report.setdefault("official_read_limits",[]).append({"case":label,"stage":state,"logical":logical,"returned":snap["points"],"base_count":len(snap["trees"]["base"]),"selected_count":len(snap["trees"]["selected"])})
                    check(label+" "+state+" SDK official result",compare(snap["points"],[] if hidden else logical))
                    check(label+" "+state+" boundary",snap["onePast"]==-7 and snap["untouched"])
                check(label+" official committed",compare([[str(t),v] for t,v in audit.call("getAllPoints",curve)],shifted))
                case["history"]=[]
                for operation,reference in (("undo",expected),("redo",shifted),("undo",expected)):
                    history=script.exports_sync.history(operation);case["history"].append(history)
                    check(label+" history "+operation,history["value"])
                    value=script.exports_sync.read_snapshot(label+"."+operation);history["read"]=value;save()
                    check(label+" history SDK "+operation,compare(value["snapshot"]["points"],reference))
                    check(label+" history official "+operation,compare([[str(t),v] for t,v in audit.call("getAllPoints",curve)],reference))
                check(label+" native events GUI",all(event["tid"] in report["gui"] for event in result["events"]))
                save();print(json.dumps({"case":label,"snapshots":len(result["snapshots"]),"history":len(case["history"])}),flush=True)
        finally:
            for handle in (curve,gh,project):
                if handle is not None:audit.free(handle)
        check("Frida messages",messages==[])
        report["status"]="passed_with_official_read_limit"
    except Exception as exc:
        report.update(status="failed",failure=repr(exc));raise
    finally:
        if audit:
            audit.report["status"]="passed" if all(c["passed"] for c in audit.report["checks"]) else "failed"
            audit.save();audit.log.close()
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check("identity before restore",snapshot()==report["before"] and process.state()[0])
                check("owned project before restore",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
                rpc("ui.open_project",{"path":restore.as_posix()})
                check("restored project",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
            except Exception as exc:report.update(status="restore_failed",restore_failure=repr(exc))
        if process:
            alive,code=process.state(10000);check("exact survival 10s",alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages)
        check("identity unchanged",report.get("before")==report["after"])
        check("source unchanged",report["source_sha256"]==reads.sha(reads.ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp"))
        if restore:check("copy unchanged",reads.sha(restore)==report["source_sha256"])
        save()
    return 0 if report["status"]=="passed_with_official_read_limit" else 1


if __name__=="__main__":raise SystemExit(main())
