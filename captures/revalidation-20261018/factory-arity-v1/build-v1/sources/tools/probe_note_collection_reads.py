"""Read-only official note collection lock/return and actual C navigation audit.

No direct host NativeFunction calls, mutation, reload or process control.
Hooks observe verified official calls; NativeFunctions call adapter C exports.
"""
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
const evidence=EVIDENCE,gui=GUI,fields=FIELDS;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong identity');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
function inAdapter(p){return p.compare(adapter.base)>=0&&p.compare(adapter.base.add(adapter.size))<0;}
const sdk=['sv_note_group_get_note','sv_note_group_get_note_direct'].map(name=>new NativeFunction(adapter.getExportByName(name),'pointer',['pointer','int'],{exceptions:'propagate',scheduling:'cooperative'}));
let armed=null,phase=null,raw=null,events=[],observations=[],dropped=0;
const activeHelpers=new Map();
function emit(event){if(events.length<256)events.push(event);else dropped++;}
const imports=Object.entries({lock:fields.lock,unlock:fields.unlock}).map(([key,slot])=>{
 const address=ptr(slot).readPointer(),module=Process.findModuleByAddress(address);
 if(!module)throw Error('No module for import');
 return {key,slot,address:address.toString(),module:module.path,names:module.enumerateExports().filter(e=>e.address.equals(address)).map(e=>e.name)};
});
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&(armed==='group'||armed==='note')&&inside(this.returnAddress,evidence[armed])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(armed==='group'?fields.groupTD:fields.noteTD));this.event=null;
 if(phase&&inAdapter(this.returnAddress)){this.event={kind:'cast',phase,tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString()};emit(this.event);}},
 onLeave(result){if(this.capture&&!result.isNull())raw=result.toString();if(this.event)this.event.typed=result.toString();}
});
for(const item of imports)Interceptor.attach(ptr(item.address),{
 onEnter(args){const tid=Process.getCurrentThreadId();if(inside(this.returnAddress,evidence.helper)&&activeHelpers.has(tid))emit({kind:item.key,tid,collection:args[0].toString()});}
});
function cvalues(group,index){return sdk.map(fn=>fn(ptr(group),index).toString());}
Interceptor.attach(ptr(evidence.helper.va),{
 onEnter(args){this.row=null;this.query=null;const tid=Process.getCurrentThreadId();
 if(armed==='getNote'&&inside(this.returnAddress,evidence.getNote)){this.row={collection:args[0].toString(),index:args[1].toInt32(),tid};activeHelpers.set(tid,true);}
 else if(phase==='worker'&&inAdapter(this.returnAddress)){this.query={kind:'helper',collection:args[0].toString(),index:args[1].toInt32(),tid};activeHelpers.set(tid,true);emit(this.query);}},
 onLeave(result){if(this.query){activeHelpers.delete(this.query.tid);this.query.result=result.toString();}if(!this.row)return;activeHelpers.delete(this.row.tid);this.row.result=result.toString();phase='gui';try{this.row.C=cvalues(ptr(this.row.collection).sub(fields.collection).toString(),this.row.index);}finally{phase=null;}observations.push(this.row);}
});
rpc.exports={identity(){return {gui,imports};},arm(key){armed=key;raw=null;events=[];observations=[];dropped=0;},take(){armed=null;return {raw,events,observations,dropped};},
 worker(group,index){events=[];dropped=0;phase='worker';try{return {tid:Process.getCurrentThreadId(),group,index,C:cvalues(group,index),events,dropped};}finally{phase=null;}}
};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pid",type=int,required=True);p.add_argument("--owned-report",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--baseline",action="store_true")
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/"captures"):raise SystemExit("Use NEW output below captures")
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp"
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,baseline=args.baseline,groups=[],notes=[],captures=[],workers=[],bounds=[],empty_groups=[])
    (out/"tool.py").write_bytes(Path(__file__).read_bytes())
    process=session=script=None;messages=[]
    try:
        before=snapshot();owned_path=args.owned_report.resolve()
        must("ownership path",owned_path.is_relative_to(ROOT/"captures"),True)
        owned=json.loads(owned_path.read_text(encoding="utf-8"));copy=Path(owned["fixture"]["copy"])
        must("owned identity",[before,args.pid,owned["status"],owned["creation_flags"]],[owned["after"],owned["new_pid"],"deployed_and_open_readback_passed","DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        must("fixture",copy.is_relative_to(ROOT/"captures") and sha(copy)==sha(source)==owned["fixture"]["sha256"],True)
        process=Process(args.pid)
        must("DLLs",[sha(ROOT/"adapter/dwmapi.dll"),sha(process.path.with_name("dwmapi.dll"))],[owned["installed_after_sha256"]]*2)
        report["ownership"]={"path":str(owned_path),"sha256":sha(owned_path)}
        reads.FIXTURE=copy;audit.run(False);must("setup identity",report["before"],before)
        base=ROOT/"captures/revalidation-20261018";static=base/"navigation-v1/static-v2"
        files={"group":static/"noteCount.json","getNote":static/"note.json","note":base/"note-read-boundary-v1/static-v2/pitch.json","dynamicCast":static/"dynamicCast.json","helper":base/"navigation-pointers-v1/helper-static-v1/noteIndexedHelper.json"}
        image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes();evidence={}
        for key,path in files.items():
            row=json.loads(path.read_text(encoding="utf-8"));start,end=int(row["va"],16)-0x140000000,int(row["end_va"],16)-0x140000000
            must(key+".static bytes",row["bytes_hex"],image[start:end].hex())
            evidence[key]={"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]}
        # Diagnostic operands from complete BB21B0/70EB40 instructions, not SDK definitions.
        layout=(ROOT/"sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names={"sourceTD":"SV_TD_NESTED_OBJECT","groupTD":"SV_TD_NOTE_GROUP","noteTD":"SV_TD_NOTE","lock":"SV_IAT_POOL_LOCK","unlock":"SV_IAT_POOL_UNLOCK"}
        fields={key:hex(int(re.search(r"^#define[ \t]+"+name+r"[ \t]+(0x[0-9a-fA-F]+)",layout,re.M)[1],16)) for key,name in names.items()}
        fields["collection"]=0x58
        js=JS.replace("EVIDENCE",json.dumps(evidence)).replace("GUI",json.dumps(window_threads(args.pid))).replace("FIELDS",json.dumps(fields)).replace("ADAPTER",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out/"probe.js").write_text(js,encoding="utf-8")
        session=frida.attach(args.pid);script=session.create_script(js)
        script.on("message",lambda msg,data:messages.append(msg));script.load();report["identity"]=script.exports_sync.identity()
        must("lock import",any(n in report["identity"]["imports"][0]["names"] for n in ("RtlEnterCriticalSection","EnterCriticalSection")),True)
        must("unlock import",any(n in report["identity"]["imports"][1]["names"] for n in ("RtlLeaveCriticalSection","LeaveCriticalSection")),True)
        fixture=json.loads(copy.read_bytes().rstrip(b"\0"));project=audit.obj("getProject")
        for gi,group in enumerate(fixture["library"]):
            gh=audit.obj("getNoteGroup",project,[gi+1]);must(f"group{gi}.uuid",audit.call("getUUID",gh),group["uuid"])
            script.exports_sync.arm("group");total=audit.call("getNumNotes",gh);capture=script.exports_sync.take()
            must(f"group{gi}.count",total,len(group["notes"]));must(f"group{gi}.raw captured",bool(capture["raw"]),True)
            raw=capture["raw"];report["groups"].append({"uuid":group["uuid"],"raw":raw,"count":total})
            for ni,note in enumerate(group["notes"]):
                label=f"library[{gi}].notes[{ni}]";script.exports_sync.arm("getNote")
                nh=audit.obj("getNote",gh,[ni+1]);capture=script.exports_sync.take()
                report["captures"].append({"uuid":group["uuid"],"index":ni,"capture":capture})
                must(label+".no dropped events",capture["dropped"],0)
                must(label+".one helper",len(capture["observations"]),1);row=capture["observations"][0]
                must(label+".helper args",[int(row["collection"],16),row["index"]],[int(raw,16)+0x58,ni])
                must(label+".C pointers",row["C"],[row["result"]]*2)
                must(label+".lock/unlock",[(e["kind"],e["collection"]) for e in capture["events"]],[(k,row["collection"]) for k in ("lock","unlock")])
                must(label+".GUI",all(t in report["identity"]["gui"] for t in [row["tid"],*[e["tid"] for e in capture["events"]]]),True)
                script.exports_sync.arm("note");pitch=audit.call("getPitch",nh);native=script.exports_sync.take()
                must(label+".returned Note",native["raw"],row["result"]);must(label+".file pitch",pitch,note["pitch"])
                values={"pitch":pitch}
                for field,method,default in (("onset","getOnset",None),("duration","getDuration",None),("lyrics","getLyrics",""),("phonemes","getPhonemes","")):
                    values[field]=audit.call(method,nh);must(label+".file "+field,values[field],note.get(field,default))
                report["notes"].append({"uuid":group["uuid"],"index":ni,"capture":capture,"typed":native["raw"],"values":values})
                if not args.baseline or "worker" not in report:
                    worker=script.exports_sync.worker(raw,ni);report["worker"]=worker
                    worker.update(uuid=group["uuid"]);report["workers"].append(worker)
                    must("worker no dropped events",worker["dropped"],0)
                    must("worker C pointers",worker["C"],[row["result"]]*2)
                    must("worker caller",worker["tid"] not in report["identity"]["gui"],True)
                    if args.baseline:
                        must("baseline worker count casts",len(worker["events"]),2)
                        must("baseline worker only count RTTI",[(e["kind"],e["target"]) for e in worker["events"]],[("cast",fields["groupTD"])]*2)
                    else:
                        must(label+".worker event order",[e["kind"] for e in worker["events"]],["cast","helper","lock","unlock","cast"]*2)
                        for k in (0,5):
                            ev=worker["events"][k:k+5]
                            must(label+str(k)+".worker RTTI",[(e["raw"],e["target"],e["typed"]) for e in (ev[0],ev[4])],[(raw,fields["groupTD"],raw),(row["result"],fields["noteTD"],row["result"])])
                            must(label+str(k)+".worker helper ABI",[ev[1]["collection"],ev[1]["index"],ev[1]["result"]],[row["collection"],ni,row["result"]])
                            must(label+str(k)+".worker locks",[e["collection"] for e in ev[2:4]],[row["collection"]]*2)
                    must("worker count casts GUI",all(e["tid"] in report["identity"]["gui"] for e in worker["events"]),True)
                    if not args.baseline and len(report["workers"])==1:
                        for bad_group,bad_index,casts in ((row["result"],0,2),("0x0",0,0)):
                            edge=script.exports_sync.worker(bad_group,bad_index);edge.update(reason="wrong_type" if casts else "null",uuid=group["uuid"]);report["bounds"].append(edge)
                            must(edge["reason"]+".C",edge["C"],["0x0"]*2)
                            must(edge["reason"]+".cast count",len(edge["events"]) in ((0,2) if casts else (0,)),True)
                            must(edge["reason"]+".cast rejection",all(e["kind"]=="cast" and e["typed"]=="0x0" and e["tid"] in report["identity"]["gui"] for e in edge["events"]),True)
                audit.free(nh);audit.save()
            if not args.baseline:
                for index in (-1,total,2147483647):
                    edge=script.exports_sync.worker(raw,index);edge.update(reason="index",uuid=group["uuid"],count=total);report["bounds"].append(edge)
                    must(f"group{gi}.index{index}.C",edge["C"],["0x0"]*2)
                    must(f"group{gi}.index{index}.events",[(e["kind"],e["target"],e["typed"]) for e in edge["events"]],[] if index<0 else [("cast",fields["groupTD"],raw)]*2)
                    must(f"group{gi}.index{index}.GUI",all(e["tid"] in report["identity"]["gui"] for e in edge["events"]),True)
            audit.free(gh)
        if not args.baseline:
            for ti,track in enumerate(fixture["tracks"]):
                th=audit.obj("getTrack",project,[ti+1]);rh=audit.obj("getGroupReference",th,[1]);gh=audit.obj("getTarget",rh)
                script.exports_sync.arm("group");total=audit.call("getNumNotes",gh);capture=script.exports_sync.take()
                must(f"main{ti}.count",total,len(track["mainGroup"]["notes"]));must(f"main{ti}.empty sample",total,0)
                raw=capture["raw"];edge=script.exports_sync.worker(raw,0);edge.update(track=ti,count=total);report["empty_groups"].append(edge)
                must(f"main{ti}.C",edge["C"],["0x0"]*2)
                must(f"main{ti}.RTTI only",[(e["kind"],e["target"],e["typed"]) for e in edge["events"]],[("cast",fields["groupTD"],raw)]*2)
                must(f"main{ti}.GUI",all(e["tid"] in report["identity"]["gui"] for e in edge["events"]),True)
                audit.free(gh);audit.free(rh);audit.free(th)
        audit.free(project);must("instrumentation messages",messages,[])
        report["status"]="baseline_note_collection_observed" if args.baseline else "note_navigation_passed"
    except Exception as exc:
        report.update(status="failed",failure=repr(exc));raise
    finally:
        for handle in list(audit.handles):
            try:audit.free(handle)
            except Exception as exc:report.update(status="cleanup_failed",cleanup_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must("survival10s",list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report.get("before")!=report["after"]:report["status"]="identity_changed"
        if "fixture" in report and (sha(source)!=report["fixture"]["sha256"] or sha(Path(report["fixture"]["path"]))!=sha(source)):report["status"]="fixture_changed"
        audit.save();audit.log.close()
        print(json.dumps({"status":report["status"],"calls":report["calls"],"checks":len(report["checks"]),"notes":len(report["notes"])}),flush=True)
    return 0 if report["status"] in {"baseline_note_collection_observed","note_navigation_passed"} else 1


if __name__=="__main__":raise SystemExit(main())
