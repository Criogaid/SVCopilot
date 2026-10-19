"""Exercise a generated 600-point read fixture, then restore the owned sample copy.

Retains one original track/reference and a populated library group whose
nonempty curve already loads correctly. Changes composition scope and that
curve's points in a NEW fixture; reference/voice data stay exact. Never
edits the source sample, existing copies, singer assignments or recovery files.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import subprocess
import sys

from revalidate_sample_reads import ROOT, FIXTURE, sha
from revalidate_live_readonly import snapshot

sys.path.insert(0,str(ROOT/"sdk/tests"))
from test_bridge_live import Process


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid",type=int,required=True)
    parser.add_argument("--owned-report",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/"captures"): raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    report={"utc":datetime.now(timezone.utc).isoformat(),"status":"incomplete","calls":[],
            "tool_sha256":sha(Path(__file__)),"source_sha256":sha(FIXTURE)}
    process=None
    need_restore=False
    sample_copy=None

    def save():
        (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    def rpc(method,params=None,expected_error=None):
        observation={"utc":datetime.now(timezone.utc).isoformat(),"request":{
            "jsonrpc":"2.0","id":len(report["calls"])+1,"method":method,"params":params or {}}}
        report["calls"].append(observation)
        connection=http.client.HTTPConnection("127.0.0.1",28765,timeout=60 if method=="ui.open_project" else 5)
        try:
            connection.request("POST","/",json.dumps(observation["request"]).encode("utf-8"),{"Content-Type":"application/json"})
            response=connection.getresponse(); raw=response.read(65537)
            observation.update(http_status=response.status,response=raw.decode("utf-8"))
            frame=json.loads(raw)
            if len(raw)>65536 or response.status!=200 or frame.get("id")!=observation["request"]["id"]: raise RuntimeError("Invalid RPC frame")
            if expected_error is not None:
                if frame.get("error",{}).get("code") != expected_error: raise RuntimeError(frame)
                return frame
            if "error" in frame: raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            observation["failure"]=repr(exc); raise
        finally:
            connection.close(); save()

    try:
        before=snapshot(); report["before"]=before
        prior_path=args.owned_report.resolve()
        if not prior_path.is_relative_to(ROOT/"captures"): raise RuntimeError("Ownership report must be below captures")
        prior=json.loads(prior_path.read_text(encoding="utf-8"))
        if (before["pid"]!=args.pid or prior.get("after")!=before or prior.get("new_pid")!=args.pid
                or prior.get("status")!="deployed_and_open_readback_passed"):
            raise RuntimeError("Current host does not match proven test ownership")
        process=Process(args.pid)
        if sha(process.path.with_name("dwmapi.dll")) != prior["installed_after_sha256"] or sha(ROOT/"adapter/dwmapi.dll") != prior["installed_after_sha256"]:
            raise RuntimeError("Adapter identity mismatch")
        sample_copy=Path(prior["fixture"]["copy"]).resolve()
        if not sample_copy.is_relative_to(ROOT/"captures") or sha(sample_copy)!=sha(FIXTURE): raise RuntimeError("Restore target is not a byte-exact test copy")
        info=rpc("sv_get_project_info")
        if Path(info["fileName"]).resolve()!=sample_copy: raise RuntimeError("Host no longer owns the expected sample state")
        source=json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
        boundary=copy.deepcopy(source)
        source_group,kind,original_curve=next((g,k,p) for g in source["library"] if g["notes"]
                                             for k,p in g["parameters"].items() if len(p["points"])>=4)
        source_track,source_ref=next((t,r) for t in source["tracks"] for r in t["groups"]
                                    if r["groupID"]==source_group["uuid"])
        track=copy.deepcopy(source_track); group=copy.deepcopy(source_group)
        track["groups"]=[copy.deepcopy(source_ref)]
        boundary["tracks"]=[track]; boundary["library"]=[group]
        start,end=original_curve["points"][0],original_curve["points"][-2]
        if end-start<599: raise RuntimeError("Existing curve span cannot hold 600 unique integer points")
        group["parameters"][kind]["points"]=[value for i in range(600)
                                            for value in (start+(end-start)*i//599,(i%9-4)*0.25)]
        if track["mainRef"]!=source_track["mainRef"] or track["groups"][0]!=source_ref:
            raise RuntimeError("Reference/voice data changed")
        fixture=out/"curve-600.svp"
        fixture.write_text(json.dumps(boundary,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
        report.update(ownership={"path":str(prior_path),"sha256":sha(prior_path)},
                      fixture={"path":str(fixture),"sha256":sha(fixture),"tracks":1,"library_groups":1,
                               "group":group["uuid"],"curve":kind,"points":600,
                               "mainRef_unchanged":True,"extraRef_unchanged":True,
                               "existing_point_span":[start,end],"retained_notes":len(group["notes"])},
                      restore_fixture={"path":str(sample_copy),"sha256":sha(sample_copy)},
                      limits=["Generated read boundary, not native creation/setter/undo proof.",
                              "Original byte-exact copy is restored; no singer/recovery file patches.",
                              "Stale handles checked before new allocation; no generation/ABA proof."])
        handle=rpc("bridge.call",{"method":"getProject","args":[]})["__handle__"]
        if snapshot()!=before or not process.state()[0]: raise RuntimeError("Host changed before fixture open")
        need_restore=True
        report["open"]=rpc("ui.open_project",{"path":fixture.as_posix()})
        loaded=rpc("sv_get_project_info")
        if Path(loaded["fileName"]).resolve()!=fixture or loaded["trackCount"]!=1: raise RuntimeError("Boundary did not load")
        rpc("bridge.call",{"handle":handle,"method":"getNumTracks","args":[]},expected_error=-32004)
        print("600-point fixture loaded; running public SDK reads",flush=True)
        command=[sys.executable,"-X","utf8",str(ROOT/"tools/revalidate_sdk_curves.py"),"--pid",str(args.pid),
                 "--fixture",str(fixture),"--out",str(out/"sdk-live"),"--allow-large-official-result"]
        report["sdk_command"]=command
        with (out/"sdk.log").open("w",encoding="utf-8") as log:
            child=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=300)
        report["sdk_exit_code"]=child.returncode
        result=json.loads((out/"sdk-live/report.json").read_text(encoding="utf-8"))
        expected_curves=len(group["parameters"])+len(track["mainGroup"]["parameters"])
        if child.returncode or result["status"]!="passed" or result["sdk_requests"]!=expected_curves:
            raise RuntimeError("SDK boundary read failed; retained SDK report/log")
        report["sdk_read_status"]="passed"
        report["status"]="boundary_reads_passed_restore_pending"
    except Exception as exc:
        report.update(status="failed",failure=repr(exc)); raise
    finally:
        if need_restore:
            try:
                if snapshot()!=report["before"] or not process.state()[0]: raise RuntimeError("Exact owned host not available for restore")
                state=rpc("sv_get_project_info")
                allowed={sample_copy,Path(report["fixture"]["path"])}
                if Path(state["fileName"]).resolve() not in allowed: raise RuntimeError("Host state unexpectedly changed; restore not attempted")
                stale=rpc("bridge.call",{"method":"getProject","args":[]})["__handle__"]
                report["restore"]=rpc("ui.open_project",{"path":sample_copy.as_posix()})
                rpc("bridge.call",{"handle":stale,"method":"getNumTracks","args":[]},expected_error=-32004)
                restored=rpc("sv_get_project_info")
                source=json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
                if Path(restored["fileName"]).resolve()!=sample_copy or restored["trackCount"]!=len(source["tracks"]): raise RuntimeError("Restore identity mismatch")
                alive,code=process.state(10000)
                if not alive or snapshot()!=report["before"]: raise RuntimeError("Exact host failed post-restore survival")
                report["restored_info"]=restored
                report["post_restore_survival"]={"alive":alive,"exit_code":code,"seconds":10}
                if report["status"]=="boundary_reads_passed_restore_pending": report["status"]="boundary_reads_and_restore_passed"
                print("Original sample copy restored and survival checked",flush=True)
            except Exception as exc:
                report["restore_failure"]=repr(exc); report["status"]="restore_failed"
        report["source_after_sha256"]=sha(FIXTURE)
        if report["source_after_sha256"]!=report["source_sha256"] or (sample_copy and sha(sample_copy)!=report["source_sha256"]): report["status"]="fixture_bytes_changed"
        save()
        if process: process.close()
        print(json.dumps({"status":report["status"],"rpc_calls":len(report["calls"])}))
    return 0 if report["status"]=="boundary_reads_and_restore_passed" else 1


if __name__=="__main__": raise SystemExit(main())
