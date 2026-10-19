"""Recompute scalar navigation evidence from native records and raw RPC."""
import argparse
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_sample_reads import ROOT,sha


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True);parser.add_argument("--checkpoint",action="store_true")
    parser.add_argument('--historical',action='store_true',help='Require current count/index consumer and ABI applicability')
    args=parser.parse_args();out=args.out.resolve()
    if args.historical and args.checkpoint:parser.error('--historical excludes --checkpoint')
    if out.exists() or not out.is_relative_to(ROOT/"captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True);batch=ROOT/"captures/revalidation-20261018/navigation-v1"
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp";fixture=read(source)
    checks,runs,sources=[],[],[]
    def check(label,actual,expected):
        checks.append({"path":label,"actual":actual,"expected":expected,"passed":actual==expected})
    if args.historical:
        from verify_model_scalars import compare_scalar_consumers
        from audit_c_abi_ida import without_comments
        frozen=batch/'verification-v2'
        for row in read(frozen/'report.json')['sources']:
            check('retained count/index source '+row['path'],sha(frozen/'sources'/row['path']),row['sha256'])
        compare_scalar_consumers(frozen/'sources', {'sdk/backend/live/sv_access.c': (
            'nav_scalar_main','nav_scalar_read','sv_project_get_track_count',
            'sv_track_get_index','sv_track_get_num_groups','sv_track_get_num_group_refs',
            'sv_note_group_get_num_notes','sv_note_group_get_num_notes_direct')},check)
        for name in ('NavScalarOp','NavScalarRead'):
            def aggregate(path):
                return re.search(r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;',
                                 without_comments(path.read_text(encoding='utf-8-sig'))).group().split()
            relative='sdk/backend/live/sv_access.c'
            check('count/index callback layout '+name,aggregate(ROOT/relative),aggregate(frozen/'sources'/relative))
    def count(location):
        if location=="project":return len(fixture["tracks"])
        if location.startswith("library["):return len(fixture["library"][int(location[8:-1])]["notes"])
        index=int(re.search(r"tracks\[(\d+)\]",location)[1]);track=fixture["tracks"][index]
        return len(track["mainGroup"]["notes"]) if location.endswith(".mainGroup") else len(track["groups"])+1
    for row in json.loads((batch/"before/manifest.json").read_text(encoding="utf-8-sig")):
        check("before "+row["path"],sha(batch/"before"/row["path"]),row["sha256"])
    for name,baseline in (("baseline-v1",True),("sdk-live-v1",False)):
        directory=batch/name;flow=read(directory/"report.json")
        check(name+".status",flow["status"],"baseline_index_mismatch_confirmed" if baseline else "navigation_scalars_passed")
        check(name+".recorded checks",all(c["passed"] for c in flow["checks"]),True)
        check(name+".source",flow["source_after_sha256"],sha(source))
        check(name+".copy",sha(Path(flow["fixture"]["path"])),sha(source))
        check(name+".identity",flow["after"],flow["before"])
        check(name+".tool",sha(directory/"tool.py"),flow["tool_sha256"])
        probe=(directory/"probe.js").read_text(encoding="utf-8")
        guard=json.JSONDecoder().raw_decode(probe.split("const evidence=",1)[1])[0]
        for key,entry in guard.items():
            image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
            start=int(entry["va"],16)-0x140000000
            check(name+key+".loaded byte guard",entry["hex"],image[start:start+len(entry["hex"])//2].hex())
        check(name+".guard coverage",sorted(guard),sorted(["project","track","group","trackIndex","dynamicCast"]+([] if baseline else ["provider"])))
        owned_path=Path(flow["ownership"]["path"]);owned=read(owned_path)
        check(name+".ownership hash",sha(owned_path),flow["ownership"]["sha256"])
        check(name+".owned process",flow["before"],owned["after"])
        check(name+".owned DLL",[v["sha256"] for v in flow["disk_files"]],[owned["installed_after_sha256"]]*2)
        rows=[json.loads(line) for line in (directory/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(name+".calls",len(rows),flow["calls"])
        models={}
        for i,row in enumerate(rows,1):
            label=name+".rpc"+str(i);request,response=row["request"],json.loads(row["response"])
            check(label+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
            method,params,value=request["method"],request["params"],response["result"]
            if method=="bridge.call":
                method,token,arguments=params["method"],params.get("handle"),params["args"]
                if token is not None:check(label+".live receiver",token in models,True)
                if method=="getProject":models[value["__handle__"]]="project"
                elif method=="getTrack":models[value["__handle__"]]=f"tracks[{arguments[0]-1}]"
                elif method=="getNoteGroup":models[value["__handle__"]]=f"library[{arguments[0]-1}]"
                elif method=="getGroupReference":
                    check(label+".main ref",arguments,[1]);models[value["__handle__"]]=models[token]+".ref"
                elif method=="getTarget":models[value["__handle__"]]=models[token].removesuffix(".ref")+".mainGroup"
                elif method in ("getNumTracks","getNumGroups","getNumNotes"):check(label+".file count",value,count(models[token]))
                elif method=="getIndexInParent":check(label+".file index",value,int(re.search(r"tracks\[(\d+)\]",models[token])[1])+1)
                elif method=="getUUID":check(label+".file UUID",value,fixture["library"][int(models[token][8:-1])]["uuid"])
                else:check(label+".unexpected method",method,"allowlisted read")
            elif method=="bridge.free":
                check(label+".owned free",params["handle"] in models,True);models.pop(params["handle"],None)
                check(label+".freed",value,{"freed":True})
            elif method=="sv_get_project_info":
                check(label+".loaded copy",str(Path(value["fileName"]).resolve()),flow["fixture"]["path"])
                check(label+".file tracks",value["trackCount"],len(fixture["tracks"]))
            elif method not in ("session.status","bridge.ping"):check(label+".unexpected RPC",method,"allowlisted read")
        check(name+".handles released",models,{})
        required=["project"]+[f"tracks[{i}]" for i in range(len(fixture["tracks"]))]+[f"tracks[{i}].mainGroup" for i in range(len(fixture["tracks"]))]+[f"library[{i}]" for i in range(len(fixture["library"]))]
        check(name+".coverage",sorted(r["location"] for r in flow["reads"]),sorted(required))
        c_calls=0;tracks=[];providers=[]
        for item in flow["reads"]:
            label=name+item["location"];wanted=count(item["location"])
            check(label+".independent expected",item["expected"],wanted)
            check(label+".one event",len(item["capture"]["observations"]),1)
            row=item["capture"]["observations"][0];values=row["sdk"]["values"]
            c_calls+=len(values)
            check(label+".official count",row["official"],wanted)
            check(label+".C count",values["count"],wanted)
            check(label+".GUI",row["tid"] in flow["identity"]["gui"],True)
            if "alias" in values:check(label+".C alias",values["alias"],wanted)
            if item["kind"]=="track":
                index=int(re.search(r"tracks\[(\d+)\]",item["location"])[1]);native=item["index_capture"]["observations"][0]
                check(label+".official index",[item["official_index"],native["official"]],[index+1]*2)
                check(label+".typed Parent base",native["raw"],row["raw"])
                check(label+".provider entry",native["providerFunction"],"0x140bf0530")
                providers.append(native["provider"])
                check(label+".C index",values["index"],row["rawIndexField"] if baseline else index)
                check(label+".old mismatch" if baseline else label+".fixed index",values["index"]!=index if baseline else values["index"]==index,True)
                tracks.append((item["location"],values["index"],index))
        for worker in flow["workers"]:
            label=name+worker["kind"]+".worker";c_calls+=len(worker["values"])
            check(label+".outside GUI",worker["tid"] not in flow["identity"]["gui"],True)
            check(label+".count",worker["values"]["count"],worker["expected"])
            context=next(item for item in flow["reads"] if item["kind"]==worker["kind"])
            check(label+".file count",worker["expected"],count(context["location"]))
            check(label+".held object",worker["raw"],context["capture"]["observations"][0]["raw"])
            if "alias" in worker["values"]:check(label+".alias",worker["values"]["alias"],count(context["location"]))
            events=worker["events"];casts=[e for e in events if e.get("kind")=="cast"]
            expected_casts=0 if baseline else 4 if worker["kind"]=="track" else len(worker["values"])
            check(label+".cast count",len(casts),expected_casts)
            check(label+".all GUI",all(e["tid"] in flow["identity"]["gui"] for e in events),True)
            if not baseline and worker["kind"]=="track":
                queries=[e for e in events if e["kind"]=="provider"]
                check(label+".one provider query",len(queries),1)
                parent=context["index_capture"]["observations"][0]
                check(label+".provider args/return",[queries[0]["provider"],queries[0]["object"],queries[0]["result"]],[parent["provider"],parent["raw"],0])
                check(label+".index",worker["values"]["index"],0)
            if not baseline:
                targets={"project":["0x1418c6a80"],"track":["0x1418af0d8"]*3+["0x1418ae1d8"],"group":["0x1418afdf0"]*2}
                check(label+".RTTI targets",[e["target"] for e in casts],targets[worker["kind"]])
                check(label+".successful typed casts",all(e["typed"]!="0x0" for e in casts),True)
        if baseline:check(name+".all index mismatches",len(flow["index_mismatches"]),len(fixture["tracks"]))
        else:
            check(name+".no index mismatches",flow["index_mismatches"],[])
            check(name+".wrong type values",flow["rejected"]["values"],dict.fromkeys(("project","track","group","index"),0));c_calls+=4
            rejected=flow["rejected"]["events"]
            check(name+".wrong type casts",[(e["kind"],e["target"],e["typed"]) for e in rejected],[("cast",t,"0x0") for t in ("0x1418c6a80","0x1418af0d8","0x1418afdf0","0x1418af0d8")])
            check(name+".wrong type GUI",all(e["tid"] in flow["identity"]["gui"] for e in rejected),True)
        runs.append({"name":name,"calls":len(rows),"C_calls":c_calls,"objects":len(flow["reads"]),"indices":tracks})
    image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
    for sub in ("static-v2","provider-static-v1"):
        index=read(batch/sub/"index.json")
        for entry in index["functions"]:
            row=read(batch/sub/(entry["label"]+".json"));start,end=int(row["va"],16)-0x140000000,int(row["end_va"],16)-0x140000000
            check(sub+entry["label"]+".complete bytes",row["bytes_hex"],image[start:end].hex())
        for table in index["tables"]:
            start=int(table["va"],16)-0x140000000;check(table["va"]+".bytes",table["bytes_hex"],image[start:start+24].hex())
    for name,marker in (("sdk-build-v1.log","SDK Build SUCCESS:"),("sdk-build-v1.log","Navigation scalar boundaries: provider calls 1; 0 failures so far"),("adapter-build-v1.log","Build SUCCESS:")):
        check(name+marker,marker in (batch/name).read_text(encoding="utf-8"),True)
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        deployment=read(batch/"deployment-v1/report.json")
        check("current identity",snapshot(),deployment["after"])
        for path in (ROOT/"adapter/dwmapi.dll",Path(deployment["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path),sha(path),deployment["installed_after_sha256"])
        check("PE exports unchanged",exports(ROOT/"adapter/dwmapi.dll"),exports(batch/"deployment-v1/installed-before.dll"))
        def macros(path):
            text=re.sub(r"/\*.*?\*/","",path.read_text(encoding="utf-8"),flags=re.S)
            return {k:v.strip() for k,v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)",text,re.M)}
        old,current=macros(batch/"before/sdk/backend/live/sv_layout.h"),macros(ROOT/"sdk/backend/live/sv_layout.h")
        check("previous layout values",{k:current.get(k) for k in old},old)
        check("only slot macro added",{k:current[k] for k in current.keys()-old.keys()},{"SV_INDEX_PROVIDER_SLOT_INDEX":"4"})
        checkpoint=read(batch/"ida-checkpoint-v1.json")
        check("IDA saved",checkpoint["status"],"saved_and_readback_passed")
        check("IDA hash",sha(Path(checkpoint["idb_path"])),checkpoint["idb_sha256"])
        check("IDA notes",sha(batch/"ida-notes-v1.json"),checkpoint["notes_sha256"])
        content=read(batch/"content-live-v1/report.json")
        check("content regression",[content["status"],content["calls"],len(content["checks"]),all(c["passed"] for c in content["checks"])],["passed",4907,3770,True])
        check("content identity",content["after"],deployment["after"])
        rows=[json.loads(line) for line in (batch/"content-live-v1/rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        class Replay(reads.Audit):
            def __init__(self):
                self.report={"checks":[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=rows[self.index];self.index+=1
                request,response=row["request"],json.loads(row["response"])
                check("content RPC"+str(self.index)+".request",[request["method"],request["params"]],[method,params or {}])
                check("content RPC"+str(self.index)+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
                return response["result"]
        old_fixture,old_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content["fixture"]["path"]);reads.snapshot=lambda:content["before"]
            replay=Replay();replay.run(True)
            checks.extend({**row,"path":"content."+row["path"]} for row in replay.report["checks"])
            check("content response coverage",replay.index,len(rows))
            check("content file comparisons",len(replay.report["checks"]),3770)
        finally:reads.FIXTURE,reads.snapshot=old_fixture,old_snapshot
        files=["sdk/backend/live/sv_access.c","sdk/backend/live/sv_cores.c","sdk/backend/live/sv_layout.h","sdk/include/sv_sdk.h",
               "sdk/tests/test_layout_semantics.c","tools/audit_c_abi_ida.py","tools/extract_navigation_reads_ida.py",
               "tools/probe_navigation_scalars.py","tools/verify_navigation_scalars.py","docs/C_ABI_REVALIDATION.md","docs/REVALIDATION.md","docs/SESSION_STATE.md"]
        for name in files:
            path,copy=ROOT/name,out/"sources"/name;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,copy)
            check(name+".snapshot",sha(copy),sha(path));sources.append({"path":name,"sha256":sha(copy)})
    result={"status":"passed" if all(c["passed"] for c in checks) else "failed","checks":checks,"runs":runs,"sources":sources,"tool_sha256":sha(Path(__file__)),
            "limits":["Count/index scalar batch only; pointer navigation/returned child lifetime remains open.","Large counts/detached/provider receiver adjustment are isolated fixtures, not live large projects or detached Tracks."]}
    (out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"checks":len(checks),"failures":[c["path"] for c in checks if not c["passed"]]}))
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__":raise SystemExit(main())
