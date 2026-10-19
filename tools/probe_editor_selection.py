"""Verify actual C editor selection against an owned, byte-exact sample.

No mouse events or input simulation. Only fixed SDK setters and official
getters; checks native closure receivers, independent wrappers and GUI calls.
Restores the owned copy with the verified internal loader on every edit path.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys
import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads
sys.path.insert(0, str(reads.ROOT / "sdk/tests"))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE, gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Module mismatch');
for(const e of Object.values(evidence)) {
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const signatures={project:['sv_get_current_project','pointer',[]],editor:['sv_get_main_editor','pointer',[]],
 track:['sv_project_get_track','pointer',['pointer','int']],ref:['sv_track_get_group_ref','pointer',['pointer','int']],
 currentTrack:['sv_editor_get_current_track','pointer',['pointer']],currentRef:['sv_editor_get_current_group','pointer',['pointer']],
 target:['sv_group_ref_get_target','pointer',['pointer']],uuid:['sv_note_group_get_uuid','pointer',['pointer']],name:['sv_track_get_name','pointer',['pointer']],
 offset:['sv_group_ref_get_time_offset','int64',['pointer']],document:['sv_session_document','pointer',[]],
 setTrack:['sv_editor_set_current_track','int',['pointer','pointer']],setGroup:['sv_editor_set_current_group','int',['pointer','pointer']],
 end:['sv_session_end','int',[]]};
const api=Object.fromEntries(Object.entries(signatures).map(([k,[n,r,a]])=>[k,new NativeFunction(adapter.getExportByName(n),r,a,{exceptions:'propagate',scheduling:'cooperative'})]));
let phase=null,events=[],dropped=0;
function emit(e){if(events.length<2048)events.push({...e,phase,tid:Process.getCurrentThreadId()});else dropped++;}
function borrowed(v){
 if(v.readPointer().toString()!=='0x1415c38b0')throw Error('Not OBJECT');
 const w=v.add(8).readPointer(), count=w.add(28).readS32(), entries=w.add(16).readPointer();
 if(count!==1)throw Error('Expected one synthetic binding');
 const h=entries.add(16).readPointer(),cell=h.add(16).readPointer();
 return {wrapper:w.toString(),raw:cell.readPointer().toString(),cell:cell.toString()};
}
for(const kind of ['track','group'])Interceptor.attach(ptr(evidence[kind].va),{
 onEnter(args){if(!phase)return;const c=args[2];emit({kind:'body.'+kind,argc:c.add(16).readS32(),
  self:borrowed(c.readPointer()),target:borrowed(c.add(8).readPointer())});}
});
Interceptor.attach(ptr(evidence.doc.va),{onEnter(a){if(phase)emit({kind:'docSelect',document:a[0].toString(),track:a[1].toString(),flag:a[2].toInt32()&255,ref:a[3].toString()});}});
Interceptor.attach(ptr(evidence.select.va),{onEnter(a){if(phase)emit({kind:'editorSelect',editor:a[0].toString(),track:a[1].toString(),flag:a[2].toInt32()&255,ref:a[3].toString()});}});
Interceptor.attach(ptr(evidence.focus.va),{onEnter(a){if(phase)emit({kind:'focusGroup',editor:a[0].toString(),index:a[1].toInt32(),flag:a[2].toInt32()&255});}});
Interceptor.attach(ptr(evidence.notify.va),{onEnter(a){if(phase)emit({kind:'notify',source:a[0].toString(),async:a[2].toInt32()&255});}});
function state(editor){
 const track=api.currentTrack(editor),ref=api.currentRef(editor),group=ref.isNull()?ptr(0):api.target(ref);
 return {track:track.toString(),ref:ref.toString(),name:track.isNull()?null:api.name(track).readUtf8String(),
  uuid:group.isNull()?null:api.uuid(group).readUtf8String(),offset:ref.isNull()?null:api.offset(ref).toString()};
}
rpc.exports={
 identity(){return {host:host.path,base:host.base.toString(),adapter:adapter.path,gui};},
 roots(){const p=api.project(),e=api.editor();return {project:p.toString(),editor:e.toString(),before:state(e)};},
 end(){return api.end();},
 step(request){
  const project=api.project(),editor=api.editor(),track=api.track(project,request.ti),ref=api.ref(track,request.ri||0);
  const target=request.reject==='null'?ptr(0):request.reject==='project'?project:request.kind==='track'?track:ref;
  const receiver=request.reject==='editor'?track:request.defaultEditor?ptr(0):editor;
  const before=state(editor),document=api.document().toString();events=[];dropped=0;phase=request.label;
  try{
   const rc=(request.kind==='track'?api.setTrack:api.setGroup)(receiver,target);
   return {request,rc,before,after:state(editor),document,editor:editor.toString(),target:target.toString(),track:track.toString(),
    ref:ref.toString(),receiver:receiver.toString(),events,dropped,workerTid:Process.getCurrentThreadId()};
  }finally{phase=null;}
 }
};
"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid",type=int,required=True)
    parser.add_argument("--owned-report",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();root=reads.ROOT
    if out.exists() or not out.is_relative_to(root/"captures"):raise SystemExit("Use a new captures directory")
    out.mkdir(parents=True)
    report={"utc":datetime.now(timezone.utc).isoformat(),"status":"incomplete","checks":[],"cases":[],"calls":[],
            "tool_sha256":reads.sha(Path(__file__)),"limits":["View navigation, not curve controller prepare/finish or model CRUD/undo/audio proof.","Detached/out-of-project target rejection only isolated; no dangling-pointer safety claim."]}
    (out/"tool.py").write_bytes(Path(__file__).read_bytes())
    def save():(out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    def check(label,condition):
        report["checks"].append({"path":label,"passed":bool(condition)});save()
        if not condition:raise RuntimeError(label)
    def rpc(method,params=None):
        if method not in {"sv_get_project_info","ui.open_project"}:raise ValueError(method)
        row={"request":{"jsonrpc":"2.0","id":len(report["calls"])+1,"method":method,"params":params or {}}};report["calls"].append(row)
        conn=http.client.HTTPConnection("127.0.0.1",28765,timeout=60 if method=="ui.open_project" else 8)
        try:
            conn.request("POST","/",json.dumps(row["request"]).encode(),{"Content-Type":"application/json"});response=conn.getresponse();body=response.read(65537)
            row.update(http_status=response.status,response=body.decode());frame=json.loads(body)
            if response.status!=200 or len(body)>65536 or frame.get("id")!=row["request"]["id"] or "error" in frame:raise RuntimeError(frame)
            return frame["result"]
        finally:conn.close();save()
    process=session=script=audit=None;restore=None;need_restore=False;messages=[]
    try:
        report["before"]=snapshot();owned_path=args.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding="utf-8"))
        check("owned process",owned_path.is_relative_to(root/"captures") and report["before"]==owned["after"] and args.pid==owned["new_pid"] and owned["status"]=="deployed_and_open_readback_passed" and owned["creation_flags"]=="DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        process=Process(args.pid);restore=Path(owned["fixture"]["copy"]).resolve();source=root/"Synthesizer V Studio 2 Pro - Sample Project.svp"
        check("owned copy",restore.is_relative_to(root/"captures") and reads.sha(restore)==reads.sha(source)==owned["fixture"]["sha256"])
        check("loaded path",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
        check("adapter hashes",reads.sha(root/"adapter/dwmapi.dll")==reads.sha(process.path.with_name("dwmapi.dll"))==owned["installed_after_sha256"])
        report.update(ownership={"path":str(owned_path),"sha256":reads.sha(owned_path)},restore=str(restore),source_sha256=reads.sha(source),adapter_sha256=owned["installed_after_sha256"],gui=window_threads(args.pid))
        batch=root/"captures/revalidation-20261018/selection-controller-v1"
        paths={"track":batch/"navigation-static-v2/official_track_setter.json","group":batch/"navigation-static-v2/official_group_setter.json",
               "doc":batch/"navigation-static-v2/document_select.json","select":batch/"navigation-static-v2/editor_select.json","focus":batch/"focus-static-v1/focus_group.json",
               "notify":root/"captures/revalidation-20261018/notification-chain-v1/static-v1/nestedNotify.json"}
        evidence={};report["static_evidence"]={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding="utf-8"));check(key+" flat bytes",row["bytes_equal_flat_rva"])
            evidence[key]={"va":row["va"],"hex":row["bytes_hex"]};report["static_evidence"][key]={"path":str(path),"sha256":reads.sha(path)}
        javascript=JS.replace("EVIDENCE",json.dumps(evidence)).replace("GUI",json.dumps(report["gui"])).replace("ADAPTER",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out/"probe.js").write_text(javascript,encoding="utf-8")
        session=frida.attach(args.pid);script=session.create_script(javascript);script.on("message",lambda m,d:messages.append(m));script.load()
        report["module_identity"]=script.exports_sync.identity();report["roots"]=script.exports_sync.roots()
        reads.FIXTURE=restore;reads.GETTERS|={"getMainEditor","getCurrentTrack","getCurrentGroup"}
        (out/"reads").mkdir();audit=reads.Audit(out/"reads");audit.require_adapter_match=True;audit.run(False)
        project_handle=audit.obj("getProject");editor_handle=audit.obj("getMainEditor")
        fixture=json.loads(restore.read_bytes().rstrip(b"\0"));library={g["uuid"]:g for g in fixture["library"]}
        before_file=reads.sha(source)
        try:
            # Every vocal reference is exercised in reverse track order first,
            # ensuring cross-track group selection is independent of setTrack.
            requests=[{"kind":"group","ti":ti,"ri":ri,"defaultEditor":ri%2==0} for ti in reversed(range(len(fixture["tracks"])-1)) for ri in range(len(fixture["tracks"][ti]["groups"])+1)]
            requests += [{"kind":"track","ti":ti,"ri":0,"defaultEditor":ti%2==0} for ti in range(len(fixture["tracks"]))]
            requests += [{"kind":"group","ti":len(fixture["tracks"])-1,"ri":0,"defaultEditor":False}]
            # Instrumental activation is ignored by the official guard. Still
            # test track and group behavior instead of omitting that scenario.
            for n,request in enumerate(requests):
                request["label"]=f"{n}.{request['kind']}/{request['ti']}/{request['ri']}"
                if n in (0,len(requests)-1):check("cold env end "+str(n),script.exports_sync.end()==0)
                need_restore=True;row=script.exports_sync.step(request);report["cases"].append(row);save()
                check(request["label"]+" C return",row["rc"]==0 and row["dropped"]==0 and row["workerTid"] not in report["gui"])
                native=[e for e in row["events"] if e["kind"]=="body."+request["kind"]]
                check(request["label"]+" official entry",len(native)==1 and native[0]["argc"]==1 and native[0]["self"]["raw"]==row["editor"] and native[0]["target"]["raw"]==row["target"] and native[0]["self"]["wrapper"]!=native[0]["target"]["wrapper"] and native[0]["self"]["cell"]!=native[0]["target"]["cell"])
                check(request["label"]+" events GUI",bool(row["events"]) and all(e["tid"] in report["gui"] and e["phase"]==request["label"] for e in row["events"]))
                track=fixture["tracks"][request["ti"]]
                if track["mainRef"]["isInstrumental"]:
                    if request["kind"]=="track":
                        check(request["label"]+" official instrumental no-op",row["after"]==row["before"])
                    else:
                        previous=next(t for t in fixture["tracks"] if t["name"]==row["before"]["name"])
                        check(request["label"]+" official instrumental group limit",row["after"]["track"]==row["before"]["track"] and row["after"]["uuid"]==previous["mainGroup"]["uuid"] and int(row["after"]["offset"])==previous["mainRef"]["blickOffset"])
                    report.setdefault("official_navigation_limits",[]).append({"label":request["label"],"reason":"Official activation ignores instrumental track; group setter still focuses index0 of the current vocal track.","target":row["target"]})
                else:
                    check(request["label"]+" track state",row["after"]["track"]==row["track"] and row["after"]["name"]==track["name"])
                    if request["kind"]=="group":
                        ref=([track["mainRef"]]+track["groups"])[request["ri"]];group=track["mainGroup"] if request["ri"]==0 else library[ref["groupID"]]
                        check(request["label"]+" ref/file state",row["after"]["ref"]==row["ref"] and row["after"]["uuid"]==group["uuid"] and int(row["after"]["offset"])==ref["blickOffset"])
                        focus=[e for e in row["events"] if e["kind"]=="focusGroup"]
                        check(request["label"]+" focus signature",len(focus)==1 and focus[0]["editor"]==row["editor"] and focus[0]["index"]==request["ri"] and focus[0]["flag"]==0)
                if request["kind"]=="track":
                    doc=[e for e in row["events"] if e["kind"]=="docSelect"]
                    check(request["label"]+" doc signature",len(doc)==1 and doc[0]["document"]==row["document"] and doc[0]["track"]==row["target"] and doc[0]["flag"]==0 and doc[0]["ref"]=="0x0")
                th=audit.obj("getCurrentTrack",editor_handle);rh=audit.obj("getCurrentGroup",editor_handle)
                try:
                    check(request["label"]+" official current track",audit.call("getName",th)==row["after"]["name"])
                    gh=audit.obj("getTarget",rh)
                    try:
                        check(request["label"]+" official current group",audit.call("getUUID",gh)==row["after"]["uuid"] and int(audit.call("getTimeOffset",rh))==int(row["after"]["offset"]))
                    finally:audit.free(gh)
                finally:audit.free(th);audit.free(rh)
            for kind in ("track","group"):
                for reject,expected in (("null",-2),("project",-3),("editor",-3)):
                    request={"label":kind+".reject."+reject,"kind":kind,"ti":0,"ri":0,"reject":reject}
                    row=script.exports_sync.step(request);report["cases"].append(row);save()
                    check(request["label"],row["rc"]==expected and row["before"]==row["after"] and row["events"]==[])
            check("source after navigation",reads.sha(source)==before_file)
        finally:audit.free(editor_handle);audit.free(project_handle)
        check("Frida messages",messages==[]);report["status"]="passed_with_official_navigation_limit"
    except Exception as exc:report.update(status="failed",failure=repr(exc));raise
    finally:
        if audit:audit.report["status"]="passed" if all(c["passed"] for c in audit.report["checks"]) else "failed";audit.save();audit.log.close()
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check("identity before restore",snapshot()==report["before"] and process.state()[0]);check("owned project before restore",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
                rpc("ui.open_project",{"path":restore.as_posix()});check("restored project",Path(rpc("sv_get_project_info")["fileName"]).resolve()==restore)
            except Exception as exc:report.update(status="restore_failed",restore_failure=repr(exc))
        if process:alive,code=process.state(10000);check("exact survival 10s",alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages);check("identity stable",report.get("before")==report["after"])
        if restore:check("source/copy unchanged",reads.sha(restore)==reads.sha(root/"Synthesizer V Studio 2 Pro - Sample Project.svp")==report["source_sha256"])
        save()
    print(json.dumps({"status":report["status"],"cases":len(report["cases"]),"checks":len(report["checks"])}))
    return report["status"]!="passed_with_official_navigation_limit"


if __name__=="__main__":raise SystemExit(main())
