"""Recheck SDK curve evidence against the fixture, bytes, symbols and current host.

Batch verification only; does not certify the remaining ABI goal as complete.
"""
from collections import Counter
from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

from audit_c_abi_ida import without_comments
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, FIXTURE, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--historical",action="store_true",help="Replay immutable old C/file evidence; current consumer applicability is separate")
    args=parser.parse_args(); batch=args.batch.resolve(); output=args.out.resolve()
    if output.exists() or not output.is_relative_to(batch) or not batch.is_relative_to(ROOT/"captures"):
        raise SystemExit("Output must be NEW below a captures batch")
    result={"utc":datetime.now(timezone.utc).isoformat(),"scope":"SDK curve batch; full ABI goal remains active/incomplete",
            "tool_sha256":sha(Path(__file__)),"checks":[],"inputs":{}}

    def read(path):
        result["inputs"][str(path.resolve())] = sha(path)
        return json.loads(path.read_bytes().rstrip(b"\0"))
    def check(name,actual,expected):
        result["checks"].append({"name":name,"actual":actual,"expected":expected,"passed":actual==expected})

    deployment=read(batch/"deployment-v1/report.json")
    check("deployment.status",deployment["status"],"deployed_and_open_readback_passed")
    if not args.historical:
        check("current.process",snapshot(),deployment["after"])
        check("current.local_adapter",sha(ROOT/"adapter/dwmapi.dll"),deployment["installed_after_sha256"])
        check("current.installed_adapter",sha(Path(deployment["after"]["path"]).with_name("dwmapi.dll")),deployment["installed_after_sha256"])
    check("source.unchanged",sha(FIXTURE),"577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098")
    check("loaded.copy.bytes",sha(Path(deployment["fixture"]["copy"])),sha(FIXTURE))
    for name in ("content-live-v1","restored-content-v1"):
        report=read(batch/name/"report.json")
        check(name+".status",report["status"],"passed")
        check(name+".calls",report["calls"],4907)
        check(name+".checks",len(report["checks"]),3770)
        check(name+".comparisons",all(c["passed"] for c in report["checks"]),True)
        check(name+".identity",report["before"]==report["after"]==deployment["after"],True)

    def sdk_evidence(directory,fixture_path,limit_expected):
        name=directory.relative_to(batch).as_posix()
        report=read(directory/"report.json")
        fixture=read(fixture_path)
        result["inputs"][str((directory/"sdk.jsonl").resolve())] = sha(directory/"sdk.jsonl")
        rows=[json.loads(line) for line in (directory/"sdk.jsonl").read_text(encoding="utf-8").splitlines()]
        events=read(directory/"native-events.json")
        groups=fixture["library"]+[t["mainGroup"] for t in fixture["tracks"]]
        expected={g["uuid"]+"/"+k:(k,c["points"]) for g in groups for k,c in g["parameters"].items()}
        check(name+".status",report["status"],"passed")
        check(name+".tool_checks",all(c["passed"] for c in report["checks"]),True)
        check(name+".curve_count",len(rows),len(expected))
        check(name+".labels",sorted(r["request"]["label"] for r in rows),sorted(expected))
        wrong=[]; points=0; c_calls=0
        for row in rows:
            label=row["request"]["label"]; kind,flat=expected[label]; value=row["response"]; count=len(flat)//2
            good=value["type"]==value["retainedType"]==kind and value["count"]==len(value["points"])==count
            for i,p in enumerate(value["points"]):
                good=good and p["rc"]==0 and int(p["blick"])==flat[2*i] and abs(p["value"]-flat[2*i+1])<=1e-6
            for field,code in (("onePast",-7),("negative",-3),("nullCurve",-3),("nullOut",-3)):
                good=good and value[field]["rc"]==code
                if field!="nullOut": good=good and value[field]["unchanged"] and value[field]["bytes"]==[165]*16
            if not good: wrong.append(label)
            points+=len(value["points"]); c_calls+=6+len(value["points"])
        check(name+".independent_file_and_errors",wrong,[])
        bad_events=[]
        check(name+".event_labels",sorted(e["label"] for e in events),sorted(expected))
        for batch_events in events:
            label=batch_events["label"]; count=len(expected[label][1])//2; entries=batch_events["events"]
            counts=Counter(e["kind"] for e in entries)
            good=not batch_events["dropped"] and counts==Counter(type=1,points=count+2,stringRelease=1,arrayRelease=count+2)
            good=good and all(e["tid"] in report["module_identity"]["guiThreads"] and "error" not in e for e in entries)
            good=good and all(e.get("tag")=="0x1415c3a50" for e in entries if e["kind"]=="type")
            good=good and all(e.get("tag")=="0x1415c0e50" and e.get("count")==count for e in entries if e["kind"]=="points")
            if not good: bad_events.append(label)
        check(name+".native_events",bad_events,[])
        limits=report.get("expected_encoding_limits",[])
        check(name+".expected_wire_limits",[(e["file_point_count"],e["error"]["error"]["code"]) for e in limits],[(600,-32006)] if limit_expected else [])
        return {"curves":len(rows),"points":points,"sdk_c_calls":c_calls,"checks":len(report["checks"]),
                "rpc":report["calls"],"native_events":sum(len(e["events"]) for e in events)}

    result["sample"]=sdk_evidence(batch/"sdk-live-v1",FIXTURE,False)
    check("sample.metrics",result["sample"],{"curves":351,"points":84,"sdk_c_calls":2190,"checks":8536,"rpc":1570,"native_events":2274})
    boundary=read(batch/"boundary-v2/report.json")
    check("boundary.restore",boundary["status"],"boundary_reads_and_restore_passed")
    result["boundary"]=sdk_evidence(batch/"boundary-v2/sdk-live",Path(boundary["fixture"]["path"]),True)
    check("boundary.metrics",result["boundary"],{"curves":18,"points":600,"sdk_c_calls":708,"checks":2819,"rpc":687,"native_events":1308})
    failed=read(batch/"boundary-v1/report.json")
    check("failed_fixture.preserved",failed["status"],"failed")
    check("failed_fixture.restored",failed["restored_info"]["fileName"],deployment["loaded_project"]["fileName"])
    result["unresolved"]=["boundary-v1: mainGroup.pitchDelta file600->official/SDK/native result0, loader/type/empty-group cause not isolated.",
                          "Saved state and existing wired session only; no edit overlays or live SDK-only environment creation.",
                          "Remaining ABI inventory, properties/FX/bounds, observer/eval/selection, exports, voices, CRUD/undo remain open."]
    raw=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
    for directory in (batch/"static",batch/"type-guard"):
        index=read(directory/"index.json")
        for f in index["functions"]:
            row=read(directory/(f["label"]+".json")); start=int(row["va"],16)-0x140000000
            check(directory.name+"."+f["label"]+".bytes",bytes.fromhex(row["bytes_hex"])==raw[start:start+len(row["bytes_hex"])//2],True)
        for t in index["tables"]:
            start=int(t["va"],16)-0x140000000
            check(directory.name+".table"+t["va"],bytes.fromhex(t["bytes_hex"])==raw[start:start+len(t["bytes_hex"])//2],True)
    if args.historical:
        # Preserve the old file/native oracle without asserting that an old
        # process, IDB hash or source snapshot is still current. The current
        # ABI and consumer comparison belongs to the calling revalidator.
        result["scope"] = "Retained raw C/file/owned cleanup evidence only; no current host observation"
        result["historical"] = True
        result["status"] = "passed" if all(c["passed"] for c in result["checks"]) else "failed"
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"status":result["status"],"historical":True}))
        return 0 if result["status"] == "passed" else 1
    checkpoint=read(batch/"checkpoint.json")
    check("ida.saved",sha(Path(checkpoint["idb"])),checkpoint["sha256"])
    check("ida.annotations",len(checkpoint["readback"]),3)
    check("ida.readback",all(c["equal"] for c in checkpoint["readback"]),True)
    def definitions(path):
        return {k:v.strip() for k,v in re.findall(r"^#define[ \t]+(\w+)[ \t]+([^\n]+)",without_comments(path.read_text(encoding="utf-8")),re.M)}
    before=definitions(batch/"before/sv_layout.h"); after=definitions(ROOT/"sdk/backend/live/sv_layout.h")
    check("layout.prior_values",{k:after.get(k) for k in before},before)
    check("layout.added",sorted(after.keys()-before.keys()),["SV_TD_AUTOMATION"])
    equivalence=read(batch/"signatures-equivalent-v2/report.json")
    check("signature_consolidation.status",equivalence["status"],"passed")
    check("signature_consolidation.layout",sha(ROOT/"sdk/backend/live/sv_layout.h"),equivalence["layout_sha256"])
    for row in equivalence["files"]:
        check("signature_consolidation."+row["name"],row["identical"],True)
        check("signature_source."+row["name"],sha(ROOT/"sdk/backend/live"/row["name"]),row["after_source_sha256"])
    nm=subprocess.run(["nm","-g","--defined-only",str(ROOT/"sdk/lib/libsv_live.a")],capture_output=True,text=True,check=True)
    (batch/(output.stem+"-static-symbols.txt")).write_text(nm.stdout,encoding="utf-8")
    for name in ("sv_automation_get_type","sv_automation_get_points_count","sv_automation_get_point"):
        check("archive."+name,len(re.findall(r"\bT "+name+r"$",nm.stdout,re.M)),1)
    sources=["sdk/backend/live/sv_automation.c","sdk/backend/live/sv_live.c","sdk/backend/live/sv_layout.h",
             "sdk/include/sv_sdk.h","sdk/backend/mock/sv_mock.c","sdk/build_sdk.bat","adapter/build.bat",
             "sdk/tests/test_automation_reads.c","sdk/tests/test_mock.c","sdk/tests/test_memory.c","sdk/tests/run_native_regressions.py",
             "tools/revalidate_sdk_curves.py","tools/verify_curve_boundary_fixture.py","tools/verify_sdk_curve_evidence.py"]
    sources += ["sdk/backend/live/sv_thunk.c","sdk/backend/live/sv_scalar_setters.cpp","sdk/backend/live/sv_rpc_legacy.c",
                "tools/verify_sdk_signature_equivalence.py"]
    saved=batch/(output.stem+"-sources"); saved.mkdir(); manifest=[]
    for relative in sources:
        path=ROOT/relative; destination=saved/relative; destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,destination); manifest.append({"path":relative,"sha256":sha(path),"copy_sha256":sha(destination)})
    (saved/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    result["source_manifest"]=str(saved/"manifest.json")
    result["status"]="passed" if all(c["passed"] for c in result["checks"]) else "failed"
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":result["status"],"checks":len(result["checks"]),"failed":[c["name"] for c in result["checks"] if not c["passed"]]}))
    return 0 if result["status"]=="passed" else 1


if __name__=="__main__": raise SystemExit(main())
