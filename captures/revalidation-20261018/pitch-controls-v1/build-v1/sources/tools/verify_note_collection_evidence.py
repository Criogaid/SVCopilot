"""Offline replay of note navigation baseline; never contact the host."""
import argparse
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_sample_reads import ROOT,sha


def read(path):return json.loads(path.read_bytes().rstrip(b"\0"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--checkpoint",action="store_true")
    p.add_argument("--live",help="Also replay a fixed SDK run; relative to this batch and constrained below captures")
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/"captures"):raise SystemExit("Use NEW output below captures")
    out.mkdir(parents=True);batch=ROOT/"captures/revalidation-20261018/navigation-pointers-v1"
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp";fixture=read(source)
    directory=batch/"note-baseline-v2";flow=read(directory/"report.json")
    checks=[]
    def check(label,actual,expected):checks.append({"path":label,"actual":actual,"expected":expected,"passed":actual==expected})
    check("status",flow["status"],"baseline_note_collection_observed")
    check("recorded checks",all(c["passed"] for c in flow["checks"]),True)
    check("identity",flow["after"],flow["before"])
    check("source",flow["source_after_sha256"],sha(source))
    copy=Path(flow["fixture"]["path"]);check("copy",sha(copy),sha(source))
    check("tool snapshot",sha(directory/"tool.py"),flow["tool_sha256"])
    owned_path=Path(flow["ownership"]["path"]);owned=read(owned_path)
    check("ownership hash",sha(owned_path),flow["ownership"]["sha256"])
    check("ownership identity",flow["before"],owned["after"])
    check("DLL evidence",[r["sha256"] for r in flow["disk_files"]],[owned["installed_after_sha256"]]*2)
    check("JS messages",flow["instrumentation_messages"],[])
    imports=flow["identity"]["imports"]
    check("import slots",[i["slot"] for i in imports],["0x1411fb4b0","0x1411fb4f8"])
    check("runtime lock identity",[i["names"] for i in imports],[["RtlEnterCriticalSection"],["RtlLeaveCriticalSection"]])
    check("runtime lock module",all(Path(i["module"]).name.lower()=="ntdll.dll" for i in imports),True)
    probe=(directory/"probe.js").read_text(encoding="utf-8")
    guard=json.JSONDecoder().raw_decode(probe.split("const evidence=",1)[1])[0]
    image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
    check("byte guard coverage",sorted(guard),sorted(["group","getNote","note","dynamicCast","helper"]))
    for key,row in guard.items():
        start,end=int(row["va"],16)-0x140000000,int(row["end"],16)-0x140000000
        check(key+".complete byte guard",row["hex"],image[start:end].hex())
    helper=read(batch/"helper-static-v1/noteIndexedHelper.json")
    check("helper extraction",helper["bytes_hex"],guard["helper"]["hex"])
    expected={(g["uuid"],i):n for g in fixture["library"] for i,n in enumerate(g["notes"])}
    groups={g["uuid"]:g for g in fixture["library"]}
    check("groups covered",sorted(g["uuid"] for g in flow["groups"]),sorted(groups))
    raw_groups={g["uuid"]:g["raw"] for g in flow["groups"]}
    for g in flow["groups"]:check(g["uuid"]+".count",g["count"],len(groups[g["uuid"]]["notes"]))
    check("note coverage",sorted((n["uuid"],n["index"]) for n in flow["notes"]),sorted(expected))
    check("capture persistence",len(flow["captures"]),len(flow["notes"]))
    for item,saved_capture in zip(flow["notes"],flow["captures"]):
        key=(item["uuid"],item["index"]);label=str(key);note=expected[key];capture=item["capture"]
        check(label+".saved capture",saved_capture,{"uuid":key[0],"index":key[1],"capture":capture})
        check(label+".dropped",capture["dropped"],0)
        check(label+".one helper",len(capture["observations"]),1);row=capture["observations"][0]
        check(label+".collection/index",[int(row["collection"],16),row["index"]],[int(raw_groups[key[0]],16)+0x58,key[1]])
        check(label+".C actual pointers",row["C"],[row["result"]]*2)
        check(label+".official Note typed",item["typed"],row["result"])
        check(label+".ordered locks",[(e["kind"],e["collection"],e["tid"]) for e in capture["events"]],[(k,row["collection"],row["tid"]) for k in ("lock","unlock")])
        check(label+".GUI",row["tid"] in flow["identity"]["gui"],True)
        values={k:note.get(k,"") for k in ("pitch","onset","duration","lyrics","phonemes")}
        check(label+".file values",item["values"],values)
    worker=flow["worker"];first=flow["notes"][0];first_row=first["capture"]["observations"][0]
    check("worker held args",[worker["group"],worker["index"]],[raw_groups[first["uuid"]],first["index"]])
    check("worker C pointers",worker["C"],[first_row["result"]]*2)
    check("worker caller",worker["tid"] not in flow["identity"]["gui"],True)
    check("worker events",[(e["kind"],e["target"],e["typed"]) for e in worker["events"]],[("cast","0x1418afdf0",worker["group"])]*2)
    check("worker GUI casts",all(e["tid"] in flow["identity"]["gui"] for e in worker["events"]),True)
    check("worker dropped",worker["dropped"],0)
    rows=[json.loads(line) for line in (directory/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
    check("RPC count",len(rows),flow["calls"]);models={};rpc_notes=set()
    for i,row in enumerate(rows,1):
        label="RPC"+str(i);request,response=row["request"],json.loads(row["response"])
        check(label+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
        method,params,value=request["method"],request["params"],response["result"]
        if method=="bridge.call":
            method,token,arguments=params["method"],params.get("handle"),params["args"]
            if token is not None:check(label+".live receiver",token in models,True)
            if method=="getProject":models[value["__handle__"]]="project"
            elif method=="getNoteGroup":models[value["__handle__"]]=(fixture["library"][arguments[0]-1]["uuid"],)
            elif method=="getUUID":check(label+".UUID",value,models[token][0])
            elif method=="getNumNotes":check(label+".count",value,len(groups[models[token][0]]["notes"]))
            elif method=="getNote":
                key=(models[token][0],arguments[0]-1);check(label+".file note",key in expected,True)
                models[value["__handle__"]]=key;rpc_notes.add(key)
            elif method in ("getPitch","getOnset","getDuration","getLyrics","getPhonemes"):
                field={"getPitch":"pitch","getOnset":"onset","getDuration":"duration","getLyrics":"lyrics","getPhonemes":"phonemes"}[method]
                check(label+".file "+field,value,expected[models[token]].get(field,""))
            else:check(label+".unexpected method",method,"allowlisted read")
        elif method=="bridge.free":
            check(label+".owned free",params["handle"] in models,True);models.pop(params["handle"],None)
            check(label+".freed",value,{"freed":True})
        elif method=="sv_get_project_info":
            check(label+".copy",str(Path(value["fileName"]).resolve()),str(copy.resolve()))
            check(label+".tracks",value["trackCount"],len(fixture["tracks"]))
        elif method not in ("session.status","bridge.ping"):check(label+".unexpected RPC",method,"allowlisted read")
    check("raw RPC note coverage",sorted(rpc_notes),sorted(expected));check("handles released",models,{})
    failed=read(batch/"note-baseline-v1/report.json")
    check("initial failure preserved",[failed["status"],failed["failure"]],["failed","RuntimeError('library[0].notes[0].lock/unlock')"])
    fixed_calls=0
    if args.live:
        live=(batch/args.live).resolve()
        if not live.is_relative_to(ROOT/"captures"):raise ValueError("Live evidence must be below captures")
        current=read(live/"report.json")
        check("fixed status",current["status"],"note_navigation_passed")
        check("fixed checks",all(c["passed"] for c in current["checks"]),True)
        check("fixed identity",current["after"],current["before"])
        check("fixed source",current["source_after_sha256"],sha(source))
        check("fixed copy",sha(Path(current["fixture"]["path"])),sha(source))
        check("fixed probe tool",sha(live/"tool.py"),current["tool_sha256"])
        owned_path=Path(current["ownership"]["path"]);owned=read(owned_path)
        check("fixed ownership hash",sha(owned_path),current["ownership"]["sha256"])
        check("fixed ownership identity",current["before"],owned["after"])
        check("fixed DLL evidence",[r["sha256"] for r in current["disk_files"]],[owned["installed_after_sha256"]]*2)
        check("fixed messages",current["instrumentation_messages"],[])
        fixed_guard=json.JSONDecoder().raw_decode((live/"probe.js").read_text(encoding="utf-8").split("const evidence=",1)[1])[0]
        check("fixed loaded byte guards",fixed_guard,guard)
        check("fixed runtime locks",[i["names"] for i in current["identity"]["imports"]],[["RtlEnterCriticalSection"],["RtlLeaveCriticalSection"]])
        check("fixed group coverage",sorted(g["uuid"] for g in current["groups"]),sorted(groups))
        raw_groups={g["uuid"]:g["raw"] for g in current["groups"]}
        check("fixed Note coverage",sorted((n["uuid"],n["index"]) for n in current["notes"]),sorted(expected))
        check("fixed capture coverage",len(current["captures"]),len(expected))
        fixed_notes={}
        for item,capture_record in zip(current["notes"],current["captures"]):
            key=(item["uuid"],item["index"]);label="fixed"+str(key);note=expected[key];capture=item["capture"]
            check(label+".saved capture",capture_record,{"uuid":key[0],"index":key[1],"capture":capture})
            check(label+".one helper",len(capture["observations"]),1);row=capture["observations"][0]
            fixed_notes[key]=row
            check(label+".collection/index",[int(row["collection"],16),row["index"]],[int(raw_groups[key[0]],16)+0x58,key[1]])
            check(label+".GUI C pointers",row["C"],[row["result"]]*2);fixed_calls+=2
            check(label+".typed Note",item["typed"],row["result"])
            check(label+".official locks",[(e["kind"],e["collection"],e["tid"]) for e in capture["events"]],[(k,row["collection"],row["tid"]) for k in ("lock","unlock")])
            check(label+".GUI",row["tid"] in current["identity"]["gui"],True)
            check(label+".no drops",capture["dropped"],0)
            check(label+".file values",item["values"],{k:note.get(k,"") for k in ("pitch","onset","duration","lyrics","phonemes")})
        check("fixed worker coverage",sorted((w["uuid"],w["index"]) for w in current["workers"]),sorted(expected))
        for w in current["workers"]:
            key=(w["uuid"],w["index"]);label="worker"+str(key);native=fixed_notes[key];events=w["events"];fixed_calls+=2
            check(label+".args",w["group"],raw_groups[key[0]])
            check(label+".C pointers",w["C"],[native["result"]]*2)
            check(label+".caller",w["tid"] not in current["identity"]["gui"],True)
            check(label+".order",[e["kind"] for e in events],["cast","helper","lock","unlock","cast"]*2)
            check(label+".GUI",all(e["tid"] in current["identity"]["gui"] for e in events),True)
            check(label+".dropped",w["dropped"],0)
            for k in (0,5):
                ev=events[k:k+5]
                check(label+str(k)+".RTTI",[(e["raw"],e["target"],e["typed"]) for e in (ev[0],ev[4])],[(w["group"],"0x1418afdf0",w["group"]),(native["result"],"0x1418b0878",native["result"])])
                check(label+str(k)+".helper ABI",[ev[1]["collection"],ev[1]["index"],ev[1]["result"]],[native["collection"],key[1],native["result"]])
                check(label+str(k)+".locks",[e["collection"] for e in ev[2:4]],[native["collection"]]*2)
        boundary_keys=[]
        for edge in current["bounds"]:
            label="edge"+str((edge["reason"],edge["uuid"],edge["index"]));fixed_calls+=2
            check(label+".C",edge["C"],["0x0"]*2)
            check(label+".worker",edge["tid"] not in current["identity"]["gui"],True)
            if edge["reason"]=="index":
                count=len(groups[edge["uuid"]]["notes"]);boundary_keys.append((edge["uuid"],edge["index"]))
                check(label+".file count",edge["count"],count)
                check(label+".receiver",edge["group"],raw_groups[edge["uuid"]])
                wanted=[] if edge["index"]<0 else [("cast","0x1418afdf0",edge["group"])]*2
            elif edge["reason"]=="null":wanted=[];check(label+".null receiver",edge["group"],"0x0")
            elif edge["reason"]=="wrong_type":
                first=next(iter(fixed_notes.values()));check(label+".known Note receiver",edge["group"],first["result"])
                check(label+".guard or RTTI rejection",len(edge["events"]) in (0,2),True)
                wanted=[("cast","0x1418afdf0","0x0")]*len(edge["events"])
            else:raise ValueError("Unknown boundary reason")
            check(label+".rejection events",[(e["kind"],e["target"],e["typed"]) for e in edge["events"]],wanted)
            check(label+".GUI",all(e["tid"] in current["identity"]["gui"] for e in edge["events"]),True)
            check(label+".drops",edge["dropped"],0)
        check("fixed library boundaries",sorted(boundary_keys),sorted((g["uuid"],i) for g in fixture["library"] for i in (-1,len(g["notes"]),2147483647)))
        check("fixed wrong type/null covered",sorted(e["reason"] for e in current["bounds"] if e["reason"]!="index"),["null","wrong_type"])
        check("empty group coverage",sorted(e["track"] for e in current["empty_groups"]),list(range(len(fixture["tracks"]))))
        for e in current["empty_groups"]:
            label="main"+str(e["track"]);fixed_calls+=2
            check(label+".file count",[e["count"],len(fixture["tracks"][e["track"]]["mainGroup"]["notes"])],[0,0])
            check(label+".C",e["C"],["0x0"]*2)
            check(label+".types",[(v["kind"],v["target"],v["typed"]) for v in e["events"]],[("cast","0x1418afdf0",e["group"])]*2)
            check(label+".GUI",all(v["tid"] in current["identity"]["gui"] for v in e["events"]),True)
        # Replay every fixed raw response, including navigation to empty main groups.
        rpc_rows=[json.loads(line) for line in (live/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check("fixed RPC count",len(rpc_rows),current["calls"]);models={};seen_notes=set()
        all_groups={**groups,**{t["mainGroup"]["uuid"]:t["mainGroup"] for t in fixture["tracks"]}}
        for i,row in enumerate(rpc_rows,1):
            label="fixedRPC"+str(i);request,response=row["request"],json.loads(row["response"])
            check(label+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
            method,params,value=request["method"],request["params"],response["result"]
            if method=="bridge.call":
                method,token,arguments=params["method"],params.get("handle"),params["args"]
                if token is not None:check(label+".live receiver",token in models,True)
                if method=="getProject":models[value["__handle__"]]="project"
                elif method=="getNoteGroup":models[value["__handle__"]]=(fixture["library"][arguments[0]-1]["uuid"],)
                elif method=="getTrack":models[value["__handle__"]]=("track",arguments[0]-1)
                elif method=="getGroupReference":
                    check(label+".main index",arguments,[1]);models[value["__handle__"]]=("ref",models[token][1])
                elif method=="getTarget":models[value["__handle__"]]=(fixture["tracks"][models[token][1]]["mainGroup"]["uuid"],)
                elif method=="getUUID":check(label+".UUID",value,models[token][0])
                elif method=="getNumNotes":check(label+".count",value,len(all_groups[models[token][0]]["notes"]))
                elif method=="getNote":
                    key=(models[token][0],arguments[0]-1);check(label+".file Note",key in expected,True);models[value["__handle__"]]=key;seen_notes.add(key)
                elif method in ("getPitch","getOnset","getDuration","getLyrics","getPhonemes"):
                    field={"getPitch":"pitch","getOnset":"onset","getDuration":"duration","getLyrics":"lyrics","getPhonemes":"phonemes"}[method]
                    check(label+".file field",value,expected[models[token]].get(field,""))
                else:raise ValueError("Unexpected fixed method: "+method)
            elif method=="bridge.free":
                check(label+".owned handle",params["handle"] in models,True);models.pop(params["handle"],None);check(label+".freed",value,{"freed":True})
            elif method=="sv_get_project_info":check(label+".copy",str(Path(value["fileName"]).resolve()),str(Path(current["fixture"]["path"]).resolve()))
            elif method not in ("session.status","bridge.ping"):raise ValueError("Unexpected fixed RPC: "+method)
        check("fixed raw note coverage",sorted(seen_notes),sorted(expected));check("fixed handles released",models,{})
        for name,marker in (("sdk-build-v1.log","SDK Build SUCCESS:"),("sdk-build-v1.log","Note navigation: 9 locked lookups; 0 failures so far"),("adapter-build-v1.log","Build SUCCESS:")):
            check(name+marker,marker in (batch/name).read_text(encoding="utf-8"),True)
        text=(ROOT/"sdk/tests/test_layout_semantics.c").read_text(encoding="utf-8")
        code=re.search(r"note_collection_code\[\] = \{(.*?)\};",text,re.S)[1]
        check("isolated native helper bytes",bytes(int(h,16) for h in re.findall(r"0x([0-9a-fA-F]+)",code)).hex(),helper["bytes_hex"])
        def macros(path):
            code=re.sub(r"/\*.*?\*/","",path.read_text(encoding="utf-8"),flags=re.S)
            return {k:v.strip() for k,v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)",code,re.M)}
        old,now=macros(batch/"before-fix-v1/sdk/backend/live/sv_layout.h"),macros(ROOT/"sdk/backend/live/sv_layout.h")
        check("previous267 macros",{k:now.get(k) for k in old},old)
        check("only helper VA/collection added",{k:now[k] for k in now.keys()-old.keys()},{"SV_VA_NOTE_COLLECTION_GET":"0x14070EB40ULL","SV_GROUP_FIELD_NOTE_COLLECTION":"0x58"})
        check("layout macro counts",[len(old),len(now)],[267,269])
        for row in read(batch/"before-fix-v1/manifest.json"):
            check("before snapshot "+row["path"],sha(batch/"before-fix-v1"/row["path"]),row["sha256"])
        scalars=read(batch/"scalars-live-v1/report.json")
        check("scalar regression",[scalars["status"],scalars["calls"],len(scalars["checks"]),all(c["passed"] for c in scalars["checks"])],["navigation_scalars_passed",217,287,True])
        scalar_owned_path=Path(scalars["ownership"]["path"]);scalar_owned=read(scalar_owned_path)
        check("scalar ownership hash",sha(scalar_owned_path),scalars["ownership"]["sha256"])
        check("scalar identity",[scalars["before"],scalars["after"]],[scalar_owned["after"]]*2)
        check("scalar tool",sha(batch/"scalars-live-v1/tool.py"),scalars["tool_sha256"])
        check("scalar contexts",len(scalars["reads"]),1+len(fixture["tracks"])*2+len(fixture["library"]))
        for item in scalars["reads"]:
            loc=item["location"];values=item["capture"]["observations"][0]["sdk"]["values"]
            if loc=="project":wanted=len(fixture["tracks"])
            elif loc.startswith("library["):wanted=len(fixture["library"][int(loc[8:-1])]["notes"])
            else:
                ti=int(re.search(r"tracks\[(\d+)\]",loc)[1]);t=fixture["tracks"][ti]
                wanted=len(t["mainGroup"]["notes"]) if loc.endswith(".mainGroup") else len(t["groups"])+1
            check("scalar"+loc+".C count",values["count"],wanted)
            if "alias" in values:check("scalar"+loc+".alias",values["alias"],wanted)
            if "index" in values:check("scalar"+loc+".index",values["index"],ti)
    snapshots=[]
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        check("current live identity",snapshot(),owned["after"])
        for path in (ROOT/"adapter/dwmapi.dll",Path(owned["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path)+".current DLL",sha(path),owned["installed_after_sha256"])
        checkpoint=read(batch/("ida-checkpoint-v2.json" if args.live else "ida-checkpoint-v1.json"))
        check("IDA saved",checkpoint["status"],"saved_and_readback_passed")
        check("IDA disk",sha(Path(checkpoint["idb_path"])),checkpoint["idb_sha256"])
        check("IDA notes",sha(batch/("ida-notes-v2.json" if args.live else "ida-notes-v1.json")),checkpoint["notes_sha256"])
        check("IDA notes readback",checkpoint["readback_count"],2)
        if args.live:
            from verify_structured_boundary_evidence import exports
            check("PE exports unchanged",exports(ROOT/"adapter/dwmapi.dll"),exports(owned_path.parent/"installed-before.dll"))
            content=read(batch/"content-live-v1/report.json")
            check("content status",[content["status"],content["calls"],len(content["checks"])],["passed",4907,3770])
            check("content identity",[content["before"],content["after"]],[owned["after"]]*2)
            content_rows=[json.loads(line) for line in (batch/"content-live-v1/rpc.jsonl").read_text(encoding="utf-8").splitlines()]
            class Replay(reads.Audit):
                def __init__(self):self.report={"checks":[]};self.require_adapter_match=True;self.index=0
                def save(self):pass
                def request(self,method,params=None):
                    row=content_rows[self.index];self.index+=1
                    request,response=row["request"],json.loads(row["response"])
                    check("contentRPC"+str(self.index)+".request",[request["method"],request["params"]],[method,params or {}])
                    check("contentRPC"+str(self.index)+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
                    return response["result"]
            old_fixture,old_snapshot=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE=Path(content["fixture"]["path"]);reads.snapshot=lambda:content["before"]
                replay=Replay();replay.run(True)
                checks.extend({**row,"path":"content."+row["path"]} for row in replay.report["checks"])
                check("content raw coverage",replay.index,len(content_rows))
                check("content file comparisons",len(replay.report["checks"]),3770)
            finally:reads.FIXTURE,reads.snapshot=old_fixture,old_snapshot
        for name in ["sdk/backend/live/sv_layout.h","sdk/backend/live/sv_access.c","sdk/backend/live/sv_cores.c","sdk/include/sv_sdk.h","sdk/tests/test_layout_semantics.c","tools/probe_note_collection_reads.py","tools/verify_note_collection_evidence.py","docs/C_ABI_REVALIDATION.md","docs/REVALIDATION.md","docs/SESSION_STATE.md"]:
            src,copy=ROOT/name,out/"sources"/name;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,copy)
            check(name+".snapshot",sha(copy),sha(src));snapshots.append({"path":name,"sha256":sha(src)})
    result={"status":"passed" if all(c["passed"] for c in checks) else "failed","checks":checks,"snapshots":snapshots,"tool_sha256":sha(Path(__file__)),
            "C_calls":2*len(expected)+2,"fixed_C_calls":fixed_calls,"live_report":{"path":str(live/"report.json"),"sha256":sha(live/"report.json")} if args.live else None,
            "limits":["Read-only saved evidence replay; no concurrent deletion or lifetime extension guarantee.","Baseline normal values matched despite unlocked SDK source. Fixed mode records actual C/GUI/helper locks and boundaries; other pointer getters remain open.","Baseline/build/scalar artifacts belong to navigation-pointers-v1; a supplied live run can be a later regression and retains its own ownership identity."]}
    (out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"checks":len(checks),"failures":[c["path"] for c in checks if not c["passed"]]}))
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__":raise SystemExit(main())
