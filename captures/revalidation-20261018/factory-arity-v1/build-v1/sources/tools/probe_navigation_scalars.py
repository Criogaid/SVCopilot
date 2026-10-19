"""Read-only count/index C audit with official/file and worker comparisons."""
import argparse
import json
from pathlib import Path
import re
import sys
import frida
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot

ROOT,sha=reads.ROOT,reads.sha
sys.path.insert(0,str(ROOT/"sdk/tests"))
from test_bridge_live import Process

JS=r"""
const evidence=EVIDENCE,fields=FIELDS,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong module');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const methods={project:{count:'sv_project_get_track_count'},track:{count:'sv_track_get_num_groups',alias:'sv_track_get_num_group_refs',index:'sv_track_get_index'},group:{count:'sv_note_group_get_num_notes',alias:'sv_note_group_get_num_notes_direct'}};
const sdk=Object.fromEntries(Object.entries(methods).map(([kind,names])=>[kind,Object.fromEntries(Object.entries(names).map(([k,name])=>[k,new NativeFunction(adapter.getExportByName(name),'int',['pointer'],{exceptions:'propagate',scheduling:'cooperative'})]))]));
const types={project:fields.projectTD,track:fields.trackTD,group:fields.groupTD,trackIndex:fields.parentTD};
let armed=null,raw=null,phase=null,events=[],observations=[];
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
function inAdapter(p){return p.compare(adapter.base)>=0&&p.compare(adapter.base.add(adapter.size))<0;}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&inside(this.returnAddress,evidence[armed])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(types[armed]));this.event=null;
 if(phase&&inAdapter(this.returnAddress)){this.event={kind:'cast',phase,tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString()};events.push(this.event);}},
 onLeave(result){if(this.capture&&!result.isNull())raw=ptr(result.toString());if(this.event)this.event.typed=result.toString();}
});
Interceptor.attach(ptr(evidence.provider.va),{
 onEnter(args){this.event=null;if(phase&&inAdapter(this.returnAddress)){this.event={kind:'provider',phase,tid:Process.getCurrentThreadId(),provider:args[0].toString(),object:args[1].toString()};events.push(this.event);}},
 onLeave(result){if(this.event)this.event.result=result.toInt32();}
});
function values(kind,object){return {tid:Process.getCurrentThreadId(),raw:object.toString(),values:Object.fromEntries(Object.entries(sdk[kind]).map(([k,fn])=>[k,fn(object)]))};}
for(const key of ['project','track','group','trackIndex'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=armed===key;if(this.active)this.out=ptr(args[1].toString());},
 onLeave(){if(!this.active)return;if(!raw)throw Error('No typed receiver');
 const row={key,raw:raw.toString(),tid:Process.getCurrentThreadId(),tag:this.out.readPointer().toString(),official:this.out.add(8).readS32()};
 if(key==='trackIndex'){
  const provider=raw.add(fields.provider).readPointer();row.provider=provider.toString();
  if(!provider.isNull()){const vt=provider.readPointer();row.providerTable=vt.toString();row.providerFunction=vt.add(32).readPointer().toString();}
 }else{
  if(key==='track')row.rawIndexField=raw.add(fields.oldIndex).readS32();
  phase='gui';try{row.sdk=values(key,raw);}finally{phase=null;}
 }
 observations.push(row);
 }
});
rpc.exports={arm(key){armed=key;raw=null;events=[];observations=[];},take(){armed=null;return {observations,events};},
 worker(kind,object){events=[];phase='worker';try{return {...values(kind,ptr(object)),events};}finally{phase=null;}},
 rejected(project,track,group){events=[];phase='wrongType';try{return {values:{project:sdk.project.count(ptr(track)),track:sdk.track.count(ptr(group)),group:sdk.group.count(ptr(track)),index:sdk.track.index(ptr(group))},events};}finally{phase=null;}},
 identity(){return {host:host.path,adapter:adapter.path,gui};}
};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pid",type=int,required=True);p.add_argument("--owned-report",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--baseline",action="store_true")
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/"captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    report.update(baseline=args.baseline,tool_sha256=sha(Path(__file__)),reads=[],workers=[])
    (out/"tool.py").write_bytes(Path(__file__).read_bytes())
    process=session=script=None;messages=[]
    reads.GETTERS|={"getIndexInParent"}
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp"
    try:
        before=snapshot();owned_path=args.owned_report.resolve()
        must("owned report path",owned_path.is_relative_to(ROOT/"captures"),True)
        owned=json.loads(owned_path.read_text(encoding="utf-8"))
        must("owned identity",[before,args.pid,owned["status"],owned["creation_flags"]],[owned["after"],owned["new_pid"],"deployed_and_open_readback_passed","DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        copy=Path(owned["fixture"]["copy"]).resolve()
        must("copy",copy.is_relative_to(ROOT/"captures") and sha(copy)==sha(source)==owned["fixture"]["sha256"],True)
        process=Process(args.pid)
        must("DLLs",[sha(ROOT/"adapter/dwmapi.dll"),sha(process.path.with_name("dwmapi.dll"))],[owned["installed_after_sha256"]]*2)
        report["ownership"]={"path":str(owned_path),"sha256":sha(owned_path)}
        reads.FIXTURE=copy;audit.run(False);must("setup identity",report["before"],before)
        static=ROOT/"captures/revalidation-20261018/navigation-v1/static-v2"
        image=ROOT/"captures/synthv-unpacked-fixed.exe";raw_image=image.read_bytes();evidence={}
        must("fixed input",sha(image),"a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3")
        for key,label in {"project":"trackCount","track":"refCount","group":"noteCount","trackIndex":"trackIndex","dynamicCast":"dynamicCast","provider":"trackProviderIndex"}.items():
            row=json.loads(((static if key!="provider" else static.parent/"provider-static-v1")/(label+".json")).read_text(encoding="utf-8"))
            must(label+".bytes",row["bytes_hex"],raw_image[int(row["va"],16)-0x140000000:int(row["end_va"],16)-0x140000000].hex())
            evidence[key]={"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]}
        layout=(ROOT/"sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names={"projectTD":"SV_TD_PROJECT","trackTD":"SV_TD_TRACK","groupTD":"SV_TD_NOTE_GROUP","parentTD":"SV_TD_PARENT_OBJECT","sourceTD":"SV_TD_NESTED_OBJECT","provider":"SV_NESTED_FIELD_INDEX_PROVIDER","oldIndex":"SV_TRACK_FIELD_INDEX"}
        fields={k:int(re.search(r"^#define[ \t]+"+v+r"[ \t]+(0x[0-9a-fA-F]+)",layout,re.M)[1],16) for k,v in names.items()}
        fields={k:hex(v) if k.endswith("TD") else v for k,v in fields.items()}
        js=JS.replace("EVIDENCE",json.dumps(evidence)).replace("FIELDS",json.dumps(fields)).replace("GUI",json.dumps(window_threads(args.pid))).replace("ADAPTER",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out/"probe.js").write_text(js,encoding="utf-8")
        session=frida.attach(args.pid);script=session.create_script(js)
        def message(m,d):
            messages.append(m);report["instrumentation_messages"]=messages;audit.save()
        script.on("message",message);script.load()
        if messages:raise RuntimeError(messages)
        report["identity"]=script.exports_sync.identity();fixture=json.loads(source.read_bytes().rstrip(b"\0"))
        held={};mismatches=[]
        def read_count(kind,handle,wanted,location,index=None):
            script.exports_sync.arm(kind)
            value=audit.call({"project":"getNumTracks","track":"getNumGroups","group":"getNumNotes"}[kind],handle)
            capture=script.exports_sync.take();item={"kind":kind,"location":location,"expected":wanted,"index":index,"capture":capture}
            report["reads"].append(item);must(location+".one event",len(capture["observations"]),1)
            row=capture["observations"][0];held[kind]=row["raw"]
            must(location+".official file",[value,row["official"]],[wanted]*2)
            must(location+".C count",row["sdk"]["values"]["count"],wanted)
            if kind!="project":must(location+".alias count",row["sdk"]["values"]["alias"],wanted)
            if kind=="track":
                script.exports_sync.arm("trackIndex")
                official=audit.call("getIndexInParent",handle)
                item["index_capture"]=script.exports_sync.take();item["official_index"]=official
                must(location+".official index",official,index+1)
                if args.baseline:
                    must(location+".old raw C field",row["sdk"]["values"]["index"],row["rawIndexField"])
                    if row["sdk"]["values"]["index"]!=index:mismatches.append({"location":location,"SDK":row["sdk"]["values"]["index"],"expected":index,"official":official})
                else:must(location+".C index",row["sdk"]["values"]["index"],index)
            if not any(w["kind"]==kind for w in report["workers"]):
                worker={"kind":kind,"expected":wanted,"index":index,**script.exports_sync.worker(kind,row["raw"])}
                report["workers"].append(worker)
                must(kind+".worker caller",worker["tid"] not in report["identity"]["gui"],True)
                must(kind+".worker count",worker["values"]["count"],wanted)
                must(kind+".worker casts",len([e for e in worker["events"] if e["kind"]=="cast"]),0 if args.baseline else (4 if kind=="track" else len(worker["values"])))
                must(kind+".worker providers",len([e for e in worker["events"] if e["kind"]=="provider"]),1 if not args.baseline and kind=="track" else 0)
                if not args.baseline and kind=="track":
                    must("worker index",worker["values"]["index"],index)
                    provider=[e for e in worker["events"] if e["kind"]=="provider"][0]
                    native=item["index_capture"]["observations"][0]
                    must("worker provider ABI",[provider["provider"],provider["object"],provider["result"]],[native["provider"],native["raw"],index])
                must(kind+".worker GUI",all(e["tid"] in report["identity"]["gui"] for e in worker["events"]),True)
            audit.save()
        project=audit.obj("getProject");read_count("project",project,len(fixture["tracks"]),"project")
        track0=None
        for i,track in enumerate(fixture["tracks"]):
            th=audit.obj("getTrack",project,[i+1]);read_count("track",th,1+len(track["groups"]),f"tracks[{i}]",i)
            rh=audit.obj("getGroupReference",th,[1]);gh=audit.obj("getTarget",rh)
            read_count("group",gh,len(track["mainGroup"]["notes"]),f"tracks[{i}].mainGroup")
            audit.free(gh);audit.free(rh)
            if i==0:track0=th
            else:audit.free(th)
        for i,group in enumerate(fixture["library"]):
            gh=audit.obj("getNoteGroup",project,[i+1]);must(f"library[{i}].UUID",audit.call("getUUID",gh),group["uuid"])
            read_count("group",gh,len(group["notes"]),f"library[{i}]")
            if i==0 and not args.baseline:
                report["rejected"]=script.exports_sync.rejected(held["project"],held["track"],held["group"])
                must("wrong types",report["rejected"]["values"],dict.fromkeys(("project","track","group","index"),0))
            audit.free(gh)
        audit.free(track0);audit.free(project);report["index_mismatches"]=mismatches
        if args.baseline:must("old index mismatch reproduced",len(mismatches)>0,True)
        must("messages",messages,[])
        report["status"]="baseline_index_mismatch_confirmed" if args.baseline else "navigation_scalars_passed"
    except Exception as exc:
        report.update(status="failed",failure=repr(exc));raise
    finally:
        for h in list(audit.handles):
            try:audit.free(h)
            except Exception as exc:report.update(status="cleanup_failed",cleanup_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must("survival10s",list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report.get("before")!=report["after"]:report["status"]="identity_changed"
        audit.save();audit.log.close();print(json.dumps({"status":report["status"],"calls":report["calls"],"checks":len(report["checks"])}),flush=True)
    return 0 if report["status"] in {"baseline_index_mismatch_confirmed","navigation_scalars_passed"} else 1


if __name__=="__main__":
    raise SystemExit(main())
