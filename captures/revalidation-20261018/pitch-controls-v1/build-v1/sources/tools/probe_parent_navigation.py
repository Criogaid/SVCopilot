"""Compare six actual C navigation exports with typed official/file reads.

Read-only on an exact ownership-proven copy host. No native host calls from
Frida, mutation, reload, input simulation or process lifecycle operation.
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
from probe_scalar_boundaries import tempo_marks
from revalidate_live_readonly import snapshot

ROOT,sha=reads.ROOT,reads.sha
sys.path.insert(0,str(ROOT/"sdk/tests"))
from test_bridge_live import Process

JS=r"""
const evidence=EVIDENCE,fields=FIELDS,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong identity');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const defs={track:['sv_project_get_track',true],ref:['sv_track_get_group_ref',true],mainGroup:['sv_track_get_main_group',false],target:['sv_group_ref_get_target',false],mixer:['sv_track_get_mixer',false],axis:['sv_project_get_time_axis',false]};
const sdk=Object.fromEntries(Object.entries(defs).map(([key,[name,indexed]])=>[key,{indexed,fn:new NativeFunction(adapter.getExportByName(name),'pointer',indexed?['pointer','int']:['pointer'],{exceptions:'propagate',scheduling:'cooperative'})}]));
let armed=null,raw=null,phase=null,events=[],rows=[],dropped=0;
function inside(p,e){return p.compare(ptr(e.va))>=0&&p.compare(ptr(e.end))<0;}
function inAdapter(p){return p.compare(adapter.base)>=0&&p.compare(adapter.base.add(adapter.size))<0;}
function invoke(req){const api=sdk[req.op];return (api.indexed?api.fn(ptr(req.receiver),req.index):api.fn(ptr(req.receiver))).toString();}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){this.capture=armed&&inside(this.returnAddress,evidence[armed.leaf])&&args[2].equals(ptr(fields.sourceTD))&&args[3].equals(ptr(fields[armed.leaf+'TD']));this.event=null;
 if(phase&&inAdapter(this.returnAddress)){this.event={tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString()};if(events.length<128)events.push(this.event);else dropped++;}},
 onLeave(result){if(this.capture&&!result.isNull())raw=result.toString();if(this.event)this.event.typed=result.toString();}
});
for(const leaf of ['project','track','ref','group','mixer','axis'])Interceptor.attach(ptr(evidence[leaf].va),{
 onEnter(){this.active=armed&&armed.leaf===leaf;},
 onLeave(){if(!this.active)return;const row={leaf,raw,tid:Process.getCurrentThreadId()};if(armed.request){phase='gui';try{row.C=invoke(armed.request);}finally{phase=null;}}rows.push(row);}
});
rpc.exports={identity(){return {gui,host:host.path,adapter:adapter.path};},arm(leaf,request){armed={leaf,request};raw=null;rows=[];events=[];dropped=0;},take(){armed=null;return {rows,events,dropped};},
 worker(request){events=[];dropped=0;phase='worker';try{return {request,tid:Process.getCurrentThreadId(),C:invoke(request),events,dropped};}finally{phase=null;}}
};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pid",required=True,type=int);p.add_argument("--owned-report",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--baseline",action="store_true")
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/"captures"):raise SystemExit("Use NEW output below captures")
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp"
    report.update(tool_sha256=sha(Path(__file__)),baseline=args.baseline,python=sys.version,frida=frida.__version__,reads=[],bounds=[],captures=[])
    (out/"tool.py").write_bytes(Path(__file__).read_bytes())
    process=session=script=None;messages=[]
    reads.GETTERS|={"getAllTempoMarks"}
    try:
        before=snapshot();owned_path=args.owned_report.resolve();must("ownership path",owned_path.is_relative_to(ROOT/"captures"),True)
        owned=json.loads(owned_path.read_text(encoding="utf-8"));copy=Path(owned["fixture"]["copy"])
        must("owned identity",[before,args.pid,owned["status"],owned["creation_flags"]],[owned["after"],owned["new_pid"],"deployed_and_open_readback_passed","DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        must("fixture",copy.is_relative_to(ROOT/"captures") and sha(copy)==sha(source)==owned["fixture"]["sha256"],True)
        process=Process(args.pid);must("DLLs",[sha(ROOT/"adapter/dwmapi.dll"),sha(process.path.with_name("dwmapi.dll"))],[owned["installed_after_sha256"]]*2)
        report["ownership"]={"path":str(owned_path),"sha256":sha(owned_path)}
        reads.FIXTURE=copy;audit.run(False);must("setup identity",report["before"],before)
        base=ROOT/"captures/revalidation-20261018";nav=base/"navigation-v1/static-v2";scalar=base/"scalar-boundary-v1/static-v1"
        files={"project":nav/"trackCount.json","track":nav/"refCount.json","group":nav/"noteCount.json","ref":scalar/"refTime.json","mixer":scalar/"mixerGain.json","axis":scalar/"allTempos.json","dynamicCast":nav/"dynamicCast.json"}
        image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes();evidence={}
        for key,path in files.items():
            row=json.loads(path.read_text(encoding="utf-8"));start,end=int(row["va"],16)-0x140000000,int(row["end_va"],16)-0x140000000
            must(key+".complete bytes",row["bytes_hex"],image[start:end].hex());evidence[key]={"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]}
        layout=(ROOT/"sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names={"source":"NESTED_OBJECT","project":"PROJECT","track":"TRACK","ref":"GROUP_REF","group":"NOTE_GROUP","mixer":"MIXER","axis":"TIMEAXIS"}
        fields={k+"TD":hex(int(re.search(r"^#define[ \t]+SV_TD_"+v+r"[ \t]+(0x[0-9a-fA-F]+)",layout,re.M)[1],16)) for k,v in names.items()}
        js=JS.replace("EVIDENCE",json.dumps(evidence)).replace("FIELDS",json.dumps(fields)).replace("GUI",json.dumps(window_threads(args.pid))).replace("ADAPTER",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out/"probe.js").write_text(js,encoding="utf-8")
        session=frida.attach(args.pid);script=session.create_script(js);script.on("message",lambda m,d:messages.append(m));script.load();report["identity"]=script.exports_sync.identity()
        fixture=json.loads(copy.read_bytes().rstrip(b"\0"));library={g["uuid"]:g for g in fixture["library"]}

        def typed(leaf,method,handle,wanted,label,request=None):
            script.exports_sync.arm(leaf,request);value=audit.call(method,handle);capture=script.exports_sync.take()
            report["captures"].append({"label":label,"value":value,"capture":capture})
            must(label+".file",value,wanted);must(label+".one typed event",len(capture["rows"]),1)
            row=capture["rows"][0];must(label+".raw",bool(row["raw"]),True);must(label+".GUI",row["tid"] in report["identity"]["gui"],True);must(label+".drops",capture["dropped"],0)
            if request:
                worker=script.exports_sync.worker(request);entry={"label":label,"leaf":leaf,"value":value,"request":request,"official":row,"worker":worker};report["reads"].append(entry)
                must(label+".GUI C",row["C"],row["raw"]);must(label+".worker C",worker["C"],row["raw"]);must(label+".caller",worker["tid"] not in report["identity"]["gui"],True);must(label+".worker drops",worker["dropped"],0)
                targets={"track":[fields["projectTD"],fields["trackTD"]],"ref":[fields["trackTD"],fields["refTD"]],"target":[fields["refTD"],fields["groupTD"]],"mainGroup":[fields["trackTD"],fields["refTD"],fields["groupTD"]],"mixer":[fields["trackTD"],fields["mixerTD"]],"axis":[fields["projectTD"],fields["axisTD"]]}
                expected=([fields["projectTD"]] if request["op"]=="track" else [fields["trackTD"]] if request["op"] in ("ref","mainGroup") else []) if args.baseline else targets[request["op"]]
                must(label+".worker RTTI",[e["target"] for e in worker["events"]],expected)
                must(label+".worker GUI",all(e["tid"] in report["identity"]["gui"] for e in worker["events"]),True)
                if not args.baseline:must(label+".typed return",worker["events"][-1]["typed"],row["raw"])
            return row["raw"]

        def request(op,receiver,index=0):return {"op":op,"receiver":receiver,"index":index}
        def reject(req,reason):
            row=script.exports_sync.worker(req);row["reason"]=reason;report["bounds"].append(row)
            must(reason+str(req)+".NULL",row["C"],"0x0");must(reason+str(req)+".GUI",all(e["tid"] in report["identity"]["gui"] for e in row["events"]),True);must(reason+str(req)+".drops",row["dropped"],0)

        project=audit.obj("getProject");pr=typed("project","getNumTracks",project,len(fixture["tracks"]),"project")
        axis=audit.obj("getTimeAxis",project);typed("axis","getAllTempoMarks",axis,tempo_marks(fixture["time"]),"axis",request("axis",pr));audit.free(axis)
        if not args.baseline:
            for index in (-1,len(fixture["tracks"]),2147483647):reject(request("track",pr,index),"project index")
            for op in ("track","axis","ref","mainGroup","mixer","target"):reject(request(op,"0x0"),"NULL")
        for ti,track in enumerate(fixture["tracks"]):
            th=audit.obj("getTrack",project,[ti+1]);tr=typed("track","getNumGroups",th,len(track["groups"])+1,f"tracks[{ti}]",request("track",pr,ti))
            must(f"tracks[{ti}].name",audit.call("getName",th),track["name"])
            mh=audit.obj("getMixer",th);typed("mixer","getGainDecibel",mh,track["mixer"].get("gainDecibel",0),f"tracks[{ti}].mixer",request("mixer",tr));audit.free(mh)
            if not args.baseline:
                for index in (-1,len(track["groups"])+1,2147483647):reject(request("ref",tr,index),"reference index")
                if ti==0:
                    for op in ("track","axis","target"):reject(request(op,tr),"Track wrong receiver")
                    for op in ("ref","mainGroup","mixer"):reject(request(op,pr),"Project wrong receiver")
            for ri,ref in enumerate([track["mainRef"],*track["groups"]]):
                label=f"tracks[{ti}].refs[{ri}]";rh=audit.obj("getGroupReference",th,[ri+1])
                rr=typed("ref","getTimeOffset",rh,ref.get("blickOffset",0),label,request("ref",tr,ri))
                gh=audit.obj("getTarget",rh);group=track["mainGroup"] if ri==0 else library[ref["groupID"]]
                gr=typed("group","getNumNotes",gh,len(group["notes"]),label+".target",request("target",rr))
                must(label+".UUID",audit.call("getUUID",gh),group["uuid"]);must(label+".name",audit.call("getName",gh),group["name"])
                if ri==0:typed("group","getNumNotes",gh,len(group["notes"]),label+".mainGroup",request("mainGroup",tr))
                audit.free(gh);audit.free(rh);audit.save()
            audit.free(th)
        audit.free(project);must("messages",messages,[]);report["status"]="parent_navigation_baseline" if args.baseline else "parent_navigation_passed"
    except Exception as exc:report.update(status="failed",failure=repr(exc));raise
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
        if "fixture" in report and (sha(source)!=report["fixture"]["sha256"] or sha(Path(report["fixture"]["path"]))!=sha(source)):report["status"]="fixture_changed"
        audit.save();audit.log.close();print(json.dumps({"status":report["status"],"calls":report["calls"],"checks":len(report["checks"]),"reads":len(report["reads"])}),flush=True)
    return 0 if report["status"] in {"parent_navigation_baseline","parent_navigation_passed"} else 1


if __name__=="__main__":raise SystemExit(main())
