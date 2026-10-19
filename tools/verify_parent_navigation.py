"""Replay actual parent-navigation C/official/file evidence and checkpoints."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads

ROOT,sha=reads.ROOT,reads.sha
def read(path):return json.loads(path.read_bytes().rstrip(b"\0"))


def pointer_owner_tokens(path):
    """The six fixed model receivers cannot enter the appended Editor arm."""
    from verify_track_removal_native import function_tokens
    from verify_model_scalars import drop_guard_tokens
    tokens = function_tokens(path, 'nav_pointer_main')
    drop_guard_tokens(tokens, 'else if (read->operation == NAV_EDITOR_TRACK || read->operation == NAV_EDITOR_REF)')
    return tokens


def compare_current_consumers(check):
    from verify_model_scalars import compare_scalar_consumers, compare_scalar_abi
    from verify_track_removal_native import function_tokens
    from audit_c_abi_ida import without_comments
    frozen = ROOT/'captures/revalidation-20261018/parent-navigation-v1/verification-v3'
    for row in read(frozen/'report.json')['sources']:
        check('retained navigation source '+row['path'], sha(frozen/'sources'/row['path']), row['sha256'])
    selected = {'sdk/backend/live/sv_access.c': (
        'nav_typed', 'nav_array_entry', 'nav_track_ref', 'nav_pointer_read',
        'sv_project_get_track', 'sv_track_get_group_ref', 'sv_group_ref_get_target',
        'sv_track_get_main_group', 'sv_track_get_mixer', 'sv_project_get_time_axis')}
    compare_scalar_consumers(frozen/'sources', selected, check)
    relative = 'sdk/backend/live/sv_access.c'
    old, current = frozen/'sources'/relative, ROOT/relative
    check('unchanged reachable navigation callback', pointer_owner_tokens(current), pointer_owner_tokens(old))
    compare_scalar_abi(frozen/'sources', set(function_tokens(old, 'nav_pointer_main')), check)
    def aggregate(path, name):
        code = without_comments(path.read_text(encoding='utf-8-sig'))
        return re.search(r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;', code).group().split()
    check('navigation callback struct', aggregate(current, 'NavPointerRead'), aggregate(old, 'NavPointerRead'))
    def enum_members(path):
        declaration = ' '.join(aggregate(path, 'NavPointerOp'))
        return re.findall(r'\bNAV_\w+\b', declaration)
    check('original navigation enum values preserved', enum_members(current), enum_members(old)+['NAV_EDITOR_TRACK', 'NAV_EDITOR_REF'])
    for name in ('sv_memory_readable', 'sv_is_host_object'):
        relative = 'sdk/backend/live/sv_layout.h'
        check('navigation common guard '+name, function_tokens(ROOT/relative, name), function_tokens(frozen/'sources'/relative, name))
    catalogue = read(ROOT/'captures/thunk-tables.json')
    arities = read(ROOT/'captures/thunk-arities.json')
    generated = (ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
    methods = read(ROOT/'captures/revalidation-20261018/navigation-v1/static-v2/methods.json')
    classes = {'track':'Track', 'ref':'NoteGroupReference', 'target':'NoteGroup',
               'mixer':'TrackMixer', 'axis':'TimeAxis'}
    returns = read(ROOT/'captures/thunk-returns.json')
    for label in ('track', 'ref', 'target', 'mixer', 'axis', 'trackCount', 'refCount', 'trackIndex'):
        method = methods[label]; name = method['name']; count = 1 if label in ('track', 'ref') else 0
        result = classes.get(label)
        check('navigation returned class '+name, returns.get(name), result)
        encoded_result = json.dumps(result) if result else 'NULL'
        check('navigation catalogue '+name, catalogue[name], method['table'])
        check('navigation fixed arity '+name, arities[name], count)
        check('navigation generated entry '+name,
              re.search(r'\{ "'+name+'", '+method['table']+r'ULL, '+str(count)+', '+str(count)+', '+encoded_result+r' \}', generated) is not None, True)


def main():
    from probe_scalar_boundaries import tempo_marks
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--live",action="store_true");p.add_argument("--checkpoint",action="store_true")
    p.add_argument('--historical',action='store_true',help='Reuse raw C evidence after checking current fixed navigation consumers')
    args=p.parse_args();out=args.out.resolve()
    if args.historical and (not args.live or args.checkpoint):p.error('--historical requires --live and excludes --checkpoint')
    if out.exists() or not out.is_relative_to(ROOT/"captures"):raise SystemExit("Use NEW output below captures")
    out.mkdir(parents=True);batch=ROOT/"captures/revalidation-20261018/parent-navigation-v1"
    source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp";fixture=read(source);library={g["uuid"]:g for g in fixture["library"]}
    image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes();checks=[];runs=[];snapshots=[]
    def check(label,actual,expected):checks.append({"path":label,"actual":actual,"expected":expected,"passed":actual==expected})
    if args.historical:compare_current_consumers(check)
    def group_at(ti,ri):
        t=fixture["tracks"][ti];return t["mainGroup"] if ri==0 else library[t["groups"][ri-1]["groupID"]]
    def expected_label(label):
        if label=="project":return len(fixture["tracks"])
        if label=="axis":return tempo_marks(fixture["time"])
        ti=int(re.search(r"tracks\[(\d+)\]",label)[1]);t=fixture["tracks"][ti]
        if label.endswith(".mixer"):return t["mixer"].get("gainDecibel",0)
        m=re.search(r"refs\[(\d+)\]",label)
        if not m:return len(t["groups"])+1
        ri=int(m[1])
        if label.endswith((".target",".mainGroup")):return len(group_at(ti,ri)["notes"])
        return ([t["mainRef"],*t["groups"]][ri]).get("blickOffset",0)
    td={"project":"0x1418c6a80","track":"0x1418af0d8","ref":"0x1418ae180","group":"0x1418afdf0","mixer":"0x1418b6660","axis":"0x1418b6280"}
    op_types={"track":["project","track"],"ref":["track","ref"],"target":["ref","group"],"mainGroup":["track","ref","group"],"mixer":["track","mixer"],"axis":["project","axis"]}
    for row in read(batch/"before-v1/manifest.json"):check("before "+row["path"],sha(batch/"before-v1"/row["path"]),row["sha256"])
    for name,baseline in [("baseline-v2",True)]+([] if not args.live else [("sdk-live-v1",False)]):
        directory=batch/name;flow=read(directory/"report.json");prefix=name+":"
        check(prefix+"status",flow["status"],"parent_navigation_baseline" if baseline else "parent_navigation_passed")
        check(prefix+"checks",all(c["passed"] for c in flow["checks"]),True)
        check(prefix+"identity",flow["after"],flow["before"])
        check(prefix+"source",flow["source_after_sha256"],sha(source));check(prefix+"copy",sha(Path(flow["fixture"]["path"])),sha(source))
        check(prefix+"tool",sha(directory/"tool.py"),flow["tool_sha256"])
        owned_path=Path(flow["ownership"]["path"]);owned=read(owned_path)
        check(prefix+"ownership hash",sha(owned_path),flow["ownership"]["sha256"]);check(prefix+"owned identity",flow["before"],owned["after"])
        check(prefix+"DLL evidence",[d["sha256"] for d in flow["disk_files"]],[owned["installed_after_sha256"]]*2)
        check(prefix+"messages",flow["instrumentation_messages"],[])
        guard=json.JSONDecoder().raw_decode((directory/"probe.js").read_text(encoding="utf-8").split("const evidence=",1)[1])[0]
        check(prefix+"guard coverage",sorted(guard),sorted(["project","track","ref","group","mixer","axis","dynamicCast"]))
        for key,row in guard.items():
            start,end=int(row["va"],16)-0x140000000,int(row["end"],16)-0x140000000
            check(prefix+key+".loaded byte guard",row["hex"],image[start:end].hex())
        # Pointer navigation BODY evidence, distinct from the leaf getter guards.
        static=ROOT/"captures/revalidation-20261018/navigation-v1/static-v2"
        for key in ("track","ref","target","mixer","axis"):
            row=read(static/(key+".json"));start,end=int(row["va"],16)-0x140000000,int(row["end_va"],16)-0x140000000
            check(prefix+key+".navigation complete bytes",row["bytes_hex"],image[start:end].hex())
        captures={r["label"]:r for r in flow["captures"]}
        check(prefix+"project capture",captures["project"]["value"],len(fixture["tracks"]))
        project_raw=captures["project"]["capture"]["rows"][0]["raw"]
        track_raw={i:captures[f"tracks[{i}]"]["capture"]["rows"][0]["raw"] for i in range(len(fixture["tracks"]))}
        refs_raw={(ti,ri):captures[f"tracks[{ti}].refs[{ri}]"]["capture"]["rows"][0]["raw"] for ti,t in enumerate(fixture["tracks"]) for ri in range(1+len(t["groups"]))}
        expected_ops=Counter(axis=1,track=len(fixture["tracks"]),mixer=len(fixture["tracks"]),ref=len(refs_raw),target=len(refs_raw),mainGroup=len(fixture["tracks"]))
        check(prefix+"operation coverage",Counter(r["request"]["op"] for r in flow["reads"]),expected_ops)
        for capture in flow["captures"]:
            check(prefix+capture["label"]+".independent file",capture["value"],expected_label(capture["label"]))
        for item in flow["reads"]:
            label=prefix+item["label"];req=item["request"];op=req["op"];row=item["official"];worker=item["worker"]
            check(label+".file",item["value"],expected_label(item["label"]))
            check(label+".GUI C",row["C"],row["raw"]);check(label+".worker C",worker["C"],row["raw"])
            check(label+".request",worker["request"],req);check(label+".caller",worker["tid"] not in flow["identity"]["gui"],True)
            check(label+".GUI",row["tid"] in flow["identity"]["gui"],True);check(label+".drops",worker["dropped"],0)
            if op in ("track","axis"):parent=project_raw;chain=[parent,row["raw"]]
            else:
                ti=int(re.search(r"tracks\[(\d+)\]",item["label"])[1]);parent=track_raw[ti]
                if op=="target":
                    ri=int(re.search(r"refs\[(\d+)\]",item["label"])[1]);parent=refs_raw[ti,ri]
                chain=[parent,refs_raw[ti,0],row["raw"]] if op=="mainGroup" else [parent,row["raw"]]
            check(label+".held receiver",req["receiver"],parent)
            if op=="track":check(label+".C index",req["index"],int(re.search(r"tracks\[(\d+)\]",item["label"])[1]))
            if op=="ref":
                ri=int(re.search(r"refs\[(\d+)\]",item["label"])[1]);check(label+".C index",req["index"],ri)
                if ri==0:check(label+".embedded main",int(row["raw"],16),int(parent,16)+0x3f0)
            if op=="mixer":check(label+".embedded mixer",int(row["raw"],16),int(parent,16)+0x50)
            if op=="axis":check(label+".embedded axis",int(row["raw"],16),int(parent,16)+0x48)
            if baseline:
                target_types=["project"] if op=="track" else ["track"] if op in ("ref","mainGroup") else []
                check(label+".old count-only casts",[e["target"] for e in worker["events"]],[td[t] for t in target_types])
            else:
                check(label+".whole typed chain",[(e["raw"],e["target"],e["typed"]) for e in worker["events"]],[(raw,td[t],raw) for raw,t in zip(chain,op_types[op])])
            check(label+".all casts GUI",all(e["tid"] in flow["identity"]["gui"] for e in worker["events"]),True)
        if not baseline:
            check(prefix+"bound case coverage",Counter(e["reason"] for e in flow["bounds"]),Counter({"project index":3,"reference index":3*len(fixture["tracks"]),"NULL":6,"Track wrong receiver":3,"Project wrong receiver":3}))
            for edge in flow["bounds"]:
                req=edge["request"];reason=edge["reason"];label=prefix+reason+str(req)
                check(label+".NULL",edge["C"],"0x0");check(label+".drops",edge["dropped"],0)
                check(label+".outside GUI",edge["tid"] not in flow["identity"]["gui"],True);check(label+".casts GUI",all(e["tid"] in flow["identity"]["gui"] for e in edge["events"]),True)
                if reason=="NULL":check(label+".early NULL",[req["receiver"],edge["events"]],["0x0",[]])
                elif reason in ("project index","reference index"):
                    count=len(fixture["tracks"]) if reason=="project index" else len(fixture["tracks"][next(i for i,r in track_raw.items() if r==req["receiver"])]["groups"])+1
                    check(label+".invalid index",req["index"] in (-1,count,2147483647),True)
                    wanted=[] if req["index"]<0 else [(req["receiver"],td[op_types[req["op"]][0]],req["receiver"])]
                    check(label+".only receiver check",[(e["raw"],e["target"],e["typed"]) for e in edge["events"]],wanted)
                else:
                    check(label+".known wrong object",req["receiver"],track_raw[0] if reason=="Track wrong receiver" else project_raw)
                    check(label+".guard or RTTI",len(edge["events"]) in (0,1) and all(e["typed"]=="0x0" for e in edge["events"]),True)
        rows=[json.loads(line) for line in (directory/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(prefix+"RPC count",len(rows),flow["calls"]);models={}
        for i,r in enumerate(rows,1):
            label=prefix+"RPC"+str(i);q,response=r["request"],json.loads(r["response"])
            check(label+".transport",[r["http_status"],response.get("id"),response.get("error"),r.get("failure")],[200,q["id"],None,None])
            method,params,value=q["method"],q["params"],response["result"]
            if method=="bridge.call":
                method,token,argv=params["method"],params.get("handle"),params["args"]
                if token is not None:check(label+".live receiver",token in models,True)
                if method=="getProject":models[value["__handle__"]]=("project",)
                elif method=="getTimeAxis":models[value["__handle__"]]=("axis",)
                elif method=="getTrack":models[value["__handle__"]]=("track",argv[0]-1)
                elif method=="getMixer":models[value["__handle__"]]=("mixer",models[token][1])
                elif method=="getGroupReference":models[value["__handle__"]]=("ref",models[token][1],argv[0]-1)
                elif method=="getTarget":models[value["__handle__"]]=("group",*models[token][1:])
                else:
                    model=models[token];kind=model[0]
                    if method=="getNumTracks":wanted=len(fixture["tracks"])
                    elif method=="getAllTempoMarks":wanted=tempo_marks(fixture["time"])
                    elif method=="getNumGroups":wanted=len(fixture["tracks"][model[1]]["groups"])+1
                    elif method=="getGainDecibel":wanted=fixture["tracks"][model[1]]["mixer"].get("gainDecibel",0)
                    elif method=="getTimeOffset":wanted=([fixture["tracks"][model[1]]["mainRef"],*fixture["tracks"][model[1]]["groups"]][model[2]]).get("blickOffset",0)
                    elif method=="getNumNotes":wanted=len(group_at(*model[1:])["notes"])
                    elif method=="getUUID":wanted=group_at(*model[1:])["uuid"]
                    elif method=="getName":wanted=fixture["tracks"][model[1]]["name"] if kind=="track" else group_at(*model[1:])["name"]
                    else:raise ValueError("Unexpected method: "+method)
                    check(label+".file",value,wanted)
            elif method=="bridge.free":check(label+".owned free",params["handle"] in models,True);models.pop(params["handle"],None);check(label+".freed",value,{"freed":True})
            elif method=="sv_get_project_info":check(label+".copy",str(Path(value["fileName"]).resolve()),str(Path(flow["fixture"]["path"]).resolve()));check(label+".tracks",value["trackCount"],len(fixture["tracks"]))
            elif method not in ("session.status","bridge.ping"):raise ValueError("Unexpected RPC: "+method)
        check(prefix+"handles released",models,{})
        runs.append({"name":name,"RPC":len(rows),"C_calls":len(flow["reads"])*2+len(flow["bounds"]),"contexts":len(flow["reads"])})
    initial=read(batch/"baseline-v1/report.json")
    check("initial export-scope failure preserved",[initial["status"],initial["calls"],len(initial["reads"])],["failed",3,0])
    check("internal alias not public",bool(re.search(r"\bsv_track_get_main_ref\s*\(",(ROOT/"sdk/include/sv_sdk.h").read_text(encoding="utf-8"))),False)
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        check("current identity",snapshot(),owned["after"])
        for path in (ROOT/"adapter/dwmapi.dll",Path(owned["after"]["path"]).with_name("dwmapi.dll")):check(str(path)+".current DLL",sha(path),owned["installed_after_sha256"])
        check("exports unchanged",exports(ROOT/"adapter/dwmapi.dll"),exports(batch/"deployment-v1/installed-before.dll"))
        def macros(path):
            text=re.sub(r"/\*.*?\*/","",path.read_text(encoding="utf-8"),flags=re.S)
            return {k:v.strip() for k,v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)",text,re.M)}
        check("all269 layout macros unchanged",macros(ROOT/"sdk/backend/live/sv_layout.h"),macros(batch/"before-v1/sdk/backend/live/sv_layout.h"))
        checkpoint=read(batch/"ida-checkpoint-v1.json")
        check("IDA saved",checkpoint["status"],"saved_and_readback_passed");check("IDA disk",sha(Path(checkpoint["idb_path"])),checkpoint["idb_sha256"]);check("IDA notes",sha(batch/"ida-notes-v1.json"),checkpoint["notes_sha256"])
        for name in ("sdk-build-v1.log","adapter-build-v1.log"):check(name+".success",("SDK Build SUCCESS:" if name.startswith("sdk") else "Build SUCCESS:") in (batch/name).read_text(encoding="utf-8"),True)
        check("pointer boundary tests","Parent navigation pointer boundaries: 0 failures so far" in (batch/"sdk-build-v1.log").read_text(encoding="utf-8"),True)
        note=read(batch/"note-verification-v2/report.json")
        check("Note regression replay",note["status"],"passed")
        check("Note regression tool",sha(ROOT/"tools/verify_note_collection_evidence.py"),note["tool_sha256"])
        check("Note regression live input",note["live_report"],{"path":str(batch/"note-navigation-live-v1/report.json"),"sha256":sha(batch/"note-navigation-live-v1/report.json")})
        checks.extend({**c,"path":"noteRegression."+c["path"]} for c in note["checks"])
        check("Note regression C calls",note["fixed_C_calls"],1998)
        note_flow=read(batch/"note-navigation-live-v1/report.json")
        check("Note current identity",[note_flow["before"],note_flow["after"]],[owned["after"]]*2)
        content=read(batch/"content-live-v1/report.json");content_rows=[json.loads(line) for line in (batch/"content-live-v1/rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check("content status",[content["status"],content["calls"],len(content["checks"])],["passed",4907,3770]);check("content identity",[content["before"],content["after"]],[owned["after"]]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={"checks":[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=content_rows[self.index];self.index+=1;q,response=row["request"],json.loads(row["response"])
                check("contentRPC"+str(self.index)+".request",[q["method"],q["params"]],[method,params or {}]);check("contentRPC"+str(self.index)+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,q["id"],None,None]);return response["result"]
        old_fixture,old_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content["fixture"]["path"]);reads.snapshot=lambda:content["before"]
            replay=Replay();replay.run(True);checks.extend({**c,"path":"content."+c["path"]} for c in replay.report["checks"]);check("content replay coverage",replay.index,len(content_rows));check("content file comparisons",len(replay.report["checks"]),3770)
        finally:reads.FIXTURE,reads.snapshot=old_fixture,old_snapshot
        files=["sdk/backend/live/sv_access.c","sdk/backend/live/sv_cores.c","sdk/backend/live/sv_live.c","sdk/backend/live/sv_layout.h","sdk/include/sv_sdk.h","sdk/tests/test_layout_semantics.c","tools/probe_parent_navigation.py","tools/verify_parent_navigation.py","tools/probe_note_collection_reads.py","tools/verify_note_collection_evidence.py","docs/C_ABI_REVALIDATION.md","docs/REVALIDATION.md","docs/SESSION_STATE.md"]
        for name in files:
            src,copy=ROOT/name,out/"sources"/name;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,copy);check(name+".snapshot",sha(copy),sha(src));snapshots.append({"path":name,"sha256":sha(src)})
    result={"status":"passed" if all(c["passed"] for c in checks) else "failed","checks":checks,"runs":runs,"sources":snapshots,"tool_sha256":sha(Path(__file__)),"limits":["Normal fixture/read-only navigation; no retention, deletion, arbitrary stale-pointer or concurrent graph mutation guarantee.","Large arrays, protected pages and adjusted receiver are isolated test fixtures, not live huge projects."]}
    if args.historical:
        result['limits'].append('Current fixed model consumers match; only the appended, unreachable Editor arm is excluded. Original GUI/worker/child RTTI/refusal records are reused, with their own historical process/build identity.')
    (out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"checks":len(checks),"failures":[c["path"] for c in checks if not c["passed"]]}))
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__":raise SystemExit(main())
