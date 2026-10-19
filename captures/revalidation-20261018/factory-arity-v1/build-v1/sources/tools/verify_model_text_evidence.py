"""Replay raw model-text evidence against the independent sample file."""
import argparse
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_sample_reads import ROOT, sha


def read(path):
    return json.loads(path.read_bytes().rstrip(b"\0"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--checkpoint", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    batch = ROOT / "captures/revalidation-20261018/model-text-v1"
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    fixture = read(source)
    checks, runs, sources = [], [], []

    def check(label, actual, expected):
        checks.append({"path":label,"actual":actual,"expected":expected,"passed":actual==expected})

    for row in json.loads((batch/"before/manifest.json").read_text(encoding="utf-8-sig")):
        check("before "+row["path"],sha(batch/"before"/row["path"]),row["sha256"])

    def expected(location):
        if location.startswith("library["):
            model = fixture["library"][int(location[8:-1])]
        else:
            index = int(re.search(r"tracks\[(\d+)\]",location)[1])
            model = fixture["tracks"][index]
            if location.endswith(".mainGroup"):
                model = model["mainGroup"]
            else:
                return {"trackName":model["name"]}
        return {"groupName":model["name"],"groupUUID":model["uuid"]}

    for name, baseline, retention in (("baseline-v3",True,False),("sdk-live-v1",False,False),("retention-v1",False,True),("retention-v2",False,True)):
        directory = batch / name
        flow = read(directory / "report.json")
        check(name+".status",flow["status"],"baseline_native_alias_no_dispatch_confirmed" if baseline else "model_text_retention_passed" if retention else "model_text_reads_passed")
        check(name+".checks",all(c["passed"] for c in flow["checks"]),True)
        check(name+".tool",sha(directory/"tool.py"),flow["tool_sha256"])
        check(name+".identity",flow["after"],flow["before"])
        check(name+".source after",flow["source_after_sha256"],sha(source))
        check(name+".copy",sha(Path(flow["fixture"]["path"])),sha(source))
        check(name+".missing exports",flow["identity"]["missing"],["sv_note_group_get_uuid"] if baseline else [])
        owned_path = Path(flow["ownership"]["path"])
        check(name+".ownership hash",sha(owned_path),flow["ownership"]["sha256"])
        owned = read(owned_path)
        check(name+".owned process",flow["before"],owned["after"])
        check(name+".owned DLL",{f["sha256"] for f in flow["disk_files"]}=={owned["installed_after_sha256"]},True)
        rows = [json.loads(line) for line in (directory/"rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        check(name+".calls",len(rows),flow["calls"])
        models, names = {}, {}
        target = None
        for index,row in enumerate(rows,1):
            label=name+".rpc"+str(index)
            request,response=row["request"],json.loads(row["response"])
            check(label+".transport",[row["http_status"],response.get("id"),response.get("error"),row.get("failure")],[200,request["id"],None,None])
            method,params,value=request["method"],request["params"],response["result"]
            if method=="bridge.call":
                method,token,arguments=params["method"],params.get("handle"),params["args"]
                if token is not None:
                    check(label+".live receiver",token in models,True)
                if method=="getProject":
                    models[value["__handle__"]]="project"
                elif method=="getTrack":
                    models[value["__handle__"]]=f"tracks[{arguments[0]-1}]"
                elif method=="getNoteGroup":
                    models[value["__handle__"]]=f"library[{arguments[0]-1}]"
                elif method=="getGroupReference":
                    check(label+".main ref index",arguments,[1])
                    models[value["__handle__"]]=models[token]+".ref"
                elif method=="getTarget":
                    models[value["__handle__"]]=models[token].removesuffix(".ref")+".mainGroup"
                elif method=="getNumTracks":
                    check(label+".file tracks",value,len(fixture["tracks"]))
                elif method=="getNumNoteGroupsInLibrary":
                    check(label+".file library",value,len(fixture["library"]))
                elif method in ("getName","getUUID"):
                    location=models[token]
                    fields=expected(location)
                    field="groupUUID" if method=="getUUID" else "trackName" if "trackName" in fields else "groupName"
                    check(label+".file or controlled edit",value,names.get(location,fields[field]) if method=="getName" else fields[field])
                elif retention and method=="newUndoRecord":
                    check(label+".project bracket",models[token],"project")
                elif retention and method=="setName":
                    target=models[token]
                    old=next(iter(expected(target).values()))
                    check(label+".controlled name",arguments,[old+" RV 验证 🎵"])
                    names[target]=arguments[0]
                else:
                    check(label+".unexpected method",method,"allowlisted call")
            elif method=="bridge.free":
                check(label+".owned free",params["handle"] in models,True)
                models.pop(params["handle"],None)
                check(label+".freed",value,{"freed":True})
            elif retention and method in ("sv_undo","sv_redo"):
                check(label+".history",value["redone" if method=="sv_redo" else "undone"],True)
                names[target]=next(iter(expected(target).values()))+(" RV 验证 🎵" if method=="sv_redo" else "")
            elif method=="sv_get_project_info":
                check(label+".loaded path",str(Path(value["fileName"]).resolve()),str(Path(flow["fixture"]["path"]).resolve()))
                check(label+".tracks",value["trackCount"],len(fixture["tracks"]))
            elif retention and method=="ui.open_project":
                check(label+".released before reload",models,{})
                check(label+".reload input",params["path"],flow["fixture"]["path"])
                check(label+".reload result",str(Path(value["fileName"]).resolve()),flow["fixture"]["path"])
            elif method=="bridge.ping":
                check(label+".pong",value,{"pong":True})
            elif method!="session.status":
                check(label+".unexpected RPC",method,"allowlisted RPC")
        check(name+".all handles freed",models,{})
        required=["tracks[0]","library[0]"] if baseline or retention else [f"tracks[{i}]" for i in range(len(fixture["tracks"]))]+[f"tracks[{i}].mainGroup" for i in range(len(fixture["tracks"]))]+[f"library[{i}]" for i in range(len(fixture["library"]))]
        check(name+".coverage",sorted(item["location"] for item in flow["reads"]),sorted(required))
        c_calls=0
        for item in flow["reads"]:
            label=name+item["location"]
            wanted=expected(item["location"])
            available={k:v for k,v in wanted.items() if not (baseline and k=="groupUUID")}
            check(label+".independent expected",item["expected"],wanted)
            check(label+".official",item["official"],wanted)
            for capture in item["observations"]:
                check(label+".single body",len(capture["observations"]),1)
                obs=capture["observations"][0]
                check(label+obs["key"]+".file",obs["text"],wanted[obs["key"]])
                check(label+obs["key"]+".native result",obs["result"],obs["native"])
                check(label+obs["key"]+".STRING",obs["tag"],"0x1415c3a50")
                check(label+obs["key"]+".GUI",obs["tid"] in flow["identity"]["gui"],True)
                if "sdk" in obs:
                    c_calls+=len(obs["sdk"]["values"])
                    check(label+".C file",obs["sdk"]["values"],available)
                    for key in available:
                        check(label+key+".C native alias",obs["sdk"]["pointers"][key]==obs["nativePointers"][key],baseline)
            if "worker" in item:
                worker=item["worker"]
                c_calls+=len(worker["values"])
                check(label+".worker file",worker["values"],available)
                check(label+".worker outsideGUI",worker["tid"] not in flow["identity"]["gui"],True)
                check(label+".worker casts",len(worker["events"]),0 if baseline else len(available))
                target="0x1418af0d8" if "trackName" in wanted else "0x1418afdf0"
                check(label+".worker RTTI/GUI",all(e["raw"]==worker["raw"]==e["typed"] and e["target"]==target and e["tid"] in flow["identity"]["gui"] for e in worker["events"]),True)
            if retention:
                first=next(iter(wanted))
                check(label+".history phases",[h["phase"] for h in item["history"]],["edited","undo","redo","undo-final"])
                for phase in item["history"]:
                    check(label+phase["phase"]+".official",phase["official"],wanted[first]+(" RV 验证 🎵" if phase["phase"] in ("edited","redo") else ""))
                    check(label+phase["phase"]+".retained",phase["retained"]["values"],wanted)
                    check(label+phase["phase"]+".caller",phase["retained"]["tid"],item["worker"]["tid"])
                    if name=="retention-v2":
                        obs=phase["capture"]["observations"][0]
                        changed=wanted[first]+(" RV 验证 🎵" if phase["phase"] in ("edited","redo") else "")
                        check(label+phase["phase"]+".fresh C",obs["sdk"]["values"],{**wanted,first:changed})
                        check(label+phase["phase"]+".fresh GUI",obs["tid"] in flow["identity"]["gui"],True)
                        c_calls+=len(obs["sdk"]["values"])
        if not baseline:
            rejected=flow["rejected"]
            c_calls+=3
            check(name+".wrong type results",rejected["values"],dict.fromkeys(("trackName","groupName","groupUUID"),""))
            check(name+".wrong type casts",len(rejected["events"]),3)
            check(name+".wrong type GUI/RTTI",all(e["typed"]=="0x0" and e["tid"] in flow["identity"]["gui"] for e in rejected["events"]),True)
        runs.append({"name":name,"RPC":len(rows),"objects":len(flow["reads"]),"C_calls":c_calls})

    image=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
    index=read(batch/"static-v1/index.json")
    for entry in index["functions"]:
        row=read(batch/"static-v1"/(entry["label"]+".json"))
        start,end=int(row["va"],16)-0x140000000,int(row["end_va"],16)-0x140000000
        check(entry["label"]+".complete bytes",row["bytes_hex"],image[start:end].hex())
    for table in index["tables"]:
        start=int(table["va"],16)-0x140000000
        check(table["va"]+".closure bytes",table["bytes_hex"],image[start:start+24].hex())
    for label,operands in read(batch/"cast-operands-v1.json").items():
        check(label+".raw RTTI operands",[(r["register"],r["target"]) for r in operands[-2:]],[("r9","0x1418af0d8" if label=="trackName" else "0x1418afdf0"),("r8","0x1418ae200")])
        for row in operands:
            site=int(row["site"],16)
            code=image[site-0x140000000:site-0x140000000+7]
            check(row["site"]+".lea opcode",code[:3].hex(),"4c8d0d" if row["register"]=="r9" else "4c8d05")
            check(row["site"]+".RIP target",hex(site+7+int.from_bytes(code[3:],"little",signed=True)),row["target"])
    for name in ("baseline-v3","sdk-live-v1","retention-v1","retention-v2"):
        text=(batch/name/"probe.js").read_text(encoding="utf-8")
        literal=json.loads(re.search(r"const evidence=(.*?), fields=",text)[1])
        for label,value in literal.items():
            row=read(batch/"static-v1"/(label+".json"))
            check(name+label+".loaded byte guard",value,{"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]})
    for name,marker in (("sdk-build-v1.log","SDK Build SUCCESS:"),("adapter-build-v1.log","Build SUCCESS:"),("text-test-v1.log","0 failures, 49/49 copies freed; 73 GUI casts")):
        check(name,marker in (batch/name).read_text(encoding="utf-8"),True)
    if args.checkpoint:
        from revalidate_live_readonly import snapshot
        from verify_structured_boundary_evidence import exports
        deployment=read(batch/"deployment-v1/report.json")
        check("current process",snapshot(),deployment["after"])
        for path in (ROOT/"adapter/dwmapi.dll",Path(deployment["after"]["path"]).with_name("dwmapi.dll")):
            check(str(path),sha(path),deployment["installed_after_sha256"])
        before,after=set(exports(batch/"deployment-v1/installed-before.dll")),set(exports(ROOT/"adapter/dwmapi.dll"))
        check("only public UUID export added",sorted(after-before),["sv_note_group_get_uuid"])
        check("no export removed",sorted(before-after),[])
        check("mock UUID export", "sv_note_group_get_uuid" in exports(ROOT/"sdk/lib/sv_mock.dll"),True)
        from audit_c_abi_ida import without_comments
        declared=set(re.findall(r"\b(sv_\w+)\s*\(",without_comments((ROOT/"sdk/include/sv_sdk.h").read_text(encoding="utf-8"))))
        remaining=sorted(declared-after)
        check("remaining public exports",remaining,["sv_note_set_duration_in_group","sv_note_set_lyrics_in_group","sv_note_set_onset_in_group","sv_note_set_phonemes_in_group","sv_note_set_pitch_in_group","sv_timeaxis_remove_meter_mark","sv_track_add_main_group_ref","sv_track_create"])
        def macros(path):
            text=re.sub(r"/\*.*?\*/","",path.read_text(encoding="utf-8"),flags=re.S)
            return dict(re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\r\n]+)",text,re.M))
        check("all layout values unchanged",macros(ROOT/"sdk/backend/live/sv_layout.h"),macros(batch/"before/sdk/backend/live/sv_layout.h"))
        checkpoint=read(batch/"ida-checkpoint-v1.json")
        check("IDA saved",checkpoint["status"],"saved_and_readback_passed")
        check("IDA disk",sha(Path(checkpoint["idb_path"])),checkpoint["idb_sha256"])
        check("IDA notes",sha(batch/"ida-notes-v1.json"),checkpoint["notes_sha256"])
        check("IDA readback count",checkpoint["readback_count"],3)
        for name in ("content-live-v2","note-text-live-v1"):
            flow=read(batch/name/"report.json")
            check(name+".status",flow["status"],"passed" if name=="content-live-v2" else "note_text_reads_passed")
            check(name+".identity",flow["before"],deployment["after"])
            check(name+".identity after",flow["after"],deployment["after"])
            check(name+".comparisons",all(c["passed"] for c in flow["checks"]),True)
        # Replay the existing inspected projection using recorded responses;
        # all network and process observation methods are replaced locally.
        content=read(batch/"content-live-v2/report.json")
        rows=[json.loads(line) for line in (batch/"content-live-v2/rpc.jsonl").read_text(encoding="utf-8").splitlines()]
        class Replay(reads.Audit):
            def __init__(self):
                self.report={"checks":[]};self.require_adapter_match=True;self.index=0
            def save(self):
                pass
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
        finally:
            reads.FIXTURE,reads.snapshot=old_fixture,old_snapshot
        note_flow=read(batch/"note-text-live-v1/report.json")
        library={g["uuid"]:g for g in fixture["library"]}
        note_keys=[]
        for item in note_flow["reads"]:
            key=(item["uuid"],item["index"]);saved=library[key[0]]["notes"][key[1]]
            wanted={"lyrics":saved.get("lyrics",""),"phonemes":saved.get("phonemes",""),"language":saved.get("attributes",{}).get("languageOverride","")}
            note_keys.append(key)
            check(str(key)+".Note official",item["official"],wanted)
            for capture in item["observations"]:
                obs=capture["observations"][0]
                check(str(key)+obs["key"]+".Note native",obs["text"],wanted[obs["key"]])
                if "sdk" in obs:
                    check(str(key)+".Note C",obs["sdk"]["values"],wanted)
        check("Note C regression coverage",sorted(note_keys),sorted((u,i) for u,g in library.items() for i in range(len(g["notes"]))))
        files=["sdk/backend/live/sv_access.c","sdk/backend/live/sv_caller_text.h","sdk/backend/live/sv_layout.h","sdk/include/sv_sdk.h",
               "adapter/dwmapi.def","adapter/version.def","sdk/tests/test_native_names.c","sdk/tests/test_note_text_reads.c",
               "tools/probe_model_text_reads.py","tools/extract_model_text_reads_ida.py","tools/verify_model_text_evidence.py",
               "tools/revalidate_sample_reads.py","tools/probe_note_text_reads.py","docs/C_ABI_REVALIDATION.md","docs/REVALIDATION.md","docs/SESSION_STATE.md"]
        for name in files:
            path,copy=ROOT/name,out/"sources"/name
            copy.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,copy)
            check(name+".snapshot",sha(copy),sha(path))
            sources.append({"path":name,"sha256":sha(copy)})
    result={"status":"passed" if all(c["passed"] for c in checks) else "failed","checks":checks,"runs":runs,"sources":sources,"tool_sha256":sha(Path(__file__)),
            "limits":["Saved evidence replay; not new ABI execution or complete goal proof.","Model lifetime during calls still required; navigation/deletion/notification semantics are separate."]}
    (out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"checks":len(checks),"failures":[c["path"] for c in checks if not c["passed"]]}))
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__":
    raise SystemExit(main())
