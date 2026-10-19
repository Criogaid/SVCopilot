"""Compare public Track/NoteGroup text with official getters and sample file.

Baseline/default are read-only; --retention performs official name setters and
undo/redo/undo, then internally reloads the ownership-proven test copy.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

ROOT, sha = reads.ROOT, reads.sha
sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE, fields=FIELDS, gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host || host.base.toString()!=='0x140000000' || !adapter)throw Error('Wrong module identity');
for(const e of Object.values(evidence)) {
  const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
  if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const missing=[], baseline=BASELINE;
const sdk=Object.fromEntries(Object.entries({trackName:'sv_track_get_name',groupName:'sv_note_group_get_name',groupUUID:'sv_note_group_get_uuid'}).flatMap(([key,name])=>{
 const address=adapter.findExportByName(name);
 if(!address){missing.push(name);if(!baseline)throw Error('Missing public export '+name);return [];}
 return [[key,new NativeFunction(address,'pointer',['pointer'],{exceptions:'propagate',scheduling:'cooperative'})]];
}));
let armed=null, raw=null, phase=null, events=[], observations=[];
const held={};
function inside(p,e){return p.compare(ptr(e.va))>=0 && p.compare(ptr(e.end))<0;}
function inAdapter(p){return p.compare(adapter.base)>=0 && p.compare(adapter.base.add(adapter.size))<0;}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
 onEnter(args){
  this.capture=armed && inside(this.returnAddress,evidence[armed]) && args[2].equals(ptr(fields.sourceTD)) && args[3].equals(ptr(armed==='trackName'?fields.trackTD:fields.groupTD));
  this.event=null;
  if(phase && inAdapter(this.returnAddress)){
    this.event={phase,tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString()};events.push(this.event);
  }
 },
 onLeave(result){if(this.capture && !result.isNull())raw=ptr(result.toString());if(this.event)this.event.typed=result.toString();}
});
function readSDK(key,object){
 const keys=(key==='trackName'?['trackName']:['groupName','groupUUID']).filter(k=>sdk[k]);
 const pointers=Object.fromEntries(keys.map(k=>[k,sdk[k](object)]));
 return {tid:Process.getCurrentThreadId(),raw:object.toString(),pointers:Object.fromEntries(Object.entries(pointers).map(([k,p])=>[k,p.toString()])),values:Object.fromEntries(Object.entries(pointers).map(([k,p])=>[k,p.readUtf8String()]))};
}
for(const key of ['trackName','groupName','groupUUID'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=armed===key;if(this.active)this.out=ptr(args[1].toString());},
 onLeave(){
  if(!this.active)return;if(!raw)throw Error('No typed object');
  held[key==='trackName'?'track':'group']=raw;
  const native=raw.add(fields[key]).readPointer(),result=this.out.add(8).readPointer();
  const row={key,tid:Process.getCurrentThreadId(),raw:raw.toString(),native:native.toString(),result:result.toString(),tag:this.out.readPointer().toString(),text:result.readUtf8String()};
  if(key!=='groupUUID'){
   phase='gui';try{row.sdk=readSDK(key,raw);}finally{phase=null;}
   row.nativePointers=Object.fromEntries(Object.keys(row.sdk.values).map(k=>[k,raw.add(fields[k]).readPointer().toString()]));
  }
  observations.push(row);
 }
});
rpc.exports={
 arm(key){armed=key;raw=null;events=[];observations=[];},
 take(){armed=null;return {observations,events};},
 worker(key){if(!held[key==='trackName'?'track':'group'])throw Error('No held receiver');events=[];phase='worker';try{return {...readSDK(key,held[key==='trackName'?'track':'group']),events};}finally{phase=null;}},
 rejected(){events=[];phase='wrongType';try{return {values:{trackName:sdk.trackName(held.group).readUtf8String(),groupName:sdk.groupName(held.track).readUtf8String(),groupUUID:sdk.groupUUID(held.track).readUtf8String()},events};}finally{phase=null;}},
 retained(pointers){return {tid:Process.getCurrentThreadId(),values:Object.fromEntries(Object.entries(pointers).map(([k,p])=>[k,ptr(p).readUtf8String()]))};},
 identity(){return {host:host.path,adapter:adapter.path,gui,missing};}
};
"""


class Audit(reads.Audit):
    def __init__(self, out):
        super().__init__(out)
        self.require_adapter_match = True
        self.handles = set()

    def obj(self, *args):
        handle = super().obj(*args)
        self.handles.add(handle)
        return handle

    def free(self, handle):
        super().free(handle)
        self.handles.discard(handle)

    def must(self, path, actual, expected):
        if not self.check(path, actual, expected):
            raise RuntimeError(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--baseline", action="store_true")
    modes.add_argument("--retention", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    audit = Audit(out)
    report, must = audit.report, audit.must
    report.update(tool_sha256=sha(Path(__file__)), baseline=args.baseline, retention=args.retention, reads=[])
    (out / "tool.py").write_bytes(Path(__file__).read_bytes())
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    reads.GETTERS |= {"getNumTracks", "getTrack", "getGroupReference", "getTarget"}
    if args.retention:
        reads.GETTERS |= {"newUndoRecord", "setName"}
        reads.RPC_READS |= {"sv_undo", "sv_redo", "ui.open_project"}
    process = session = script = None
    messages, worker_done = [], set()
    needs_restore = False
    copy = None
    try:
        before = snapshot()
        owned_path = args.owned_report.resolve()
        must("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        must("ownership identity", [before, args.pid, owned["status"], owned["creation_flags"]], [owned["after"], owned["new_pid"], "deployed_and_open_readback_passed", "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        process = Process(args.pid)
        copy = Path(owned["fixture"]["copy"]).resolve()
        must("copy identity", copy.is_relative_to(ROOT / "captures") and sha(copy) == sha(source) == owned["fixture"]["sha256"], True)
        must("adapter identity", [sha(ROOT / "adapter/dwmapi.dll"), sha(process.path.with_name("dwmapi.dll"))], [owned["installed_after_sha256"]]*2)
        report["ownership"] = {"path": str(owned_path), "sha256": sha(owned_path)}
        reads.FIXTURE = copy
        audit.run(False)
        must("identity after setup", report["before"], before)
        static = ROOT / "captures/revalidation-20261018/model-text-v1/static-v1"
        image = ROOT / "captures/synthv-unpacked-fixed.exe"
        must("fixed input", sha(image), "a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3")
        raw_image, evidence = image.read_bytes(), {}
        for key in ("trackName", "groupName", "groupUUID", "trackSetName", "groupSetName", "dynamicCast"):
            row = json.loads((static / (key + ".json")).read_text(encoding="utf-8"))
            must(key + ".input bytes", row["bytes_hex"], raw_image[int(row["va"],16)-0x140000000:int(row["end_va"],16)-0x140000000].hex())
            evidence[key] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names = {"trackName":"SV_TRACK_FIELD_NAME", "groupName":"SV_GROUP_FIELD_NAME", "groupUUID":"SV_GROUP_FIELD_UUID",
                 "sourceTD":"SV_TD_NESTED_OBJECT", "trackTD":"SV_TD_TRACK", "groupTD":"SV_TD_NOTE_GROUP"}
        fields = {k:int(re.search(r"^#define[ \t]+"+v+r"[ \t]+(0x[0-9a-fA-F]+)",layout,re.M)[1],16) for k,v in names.items()}
        for key in ("sourceTD", "trackTD", "groupTD"):
            fields[key] = hex(fields[key])
        javascript = JS.replace("EVIDENCE",json.dumps(evidence)).replace("FIELDS",json.dumps(fields)).replace("GUI",json.dumps(window_threads(args.pid))).replace("ADAPTER",json.dumps(str(process.path.with_name("dwmapi.dll")))).replace("BASELINE",json.dumps(args.baseline))
        (out / "probe.js").write_text(javascript,encoding="utf-8")
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        def record_message(message, data):
            messages.append(message)
            report["instrumentation_messages"] = messages
            audit.save()
        script.on("message",record_message)
        script.load()
        if messages:
            raise RuntimeError("Script setup failed: " + repr(messages))
        report["identity"] = script.exports_sync.identity()
        must("public exports",report["identity"]["missing"],["sv_note_group_get_uuid"] if args.baseline else [])
        fixture = json.loads(source.read_bytes().rstrip(b"\0"))
        project = audit.obj("getProject")
        must("track count",audit.call("getNumTracks",project),len(fixture["tracks"]))
        must("library count",audit.call("getNumNoteGroupsInLibrary",project),len(fixture["library"]))

        def read_object(handle, expected, location):
            nonlocal needs_restore
            first = "trackName" if "trackName" in expected else "groupName"
            item = {"location":location,"expected":expected,"observations":[],"official":{}}
            report["reads"].append(item)
            for key in expected:
                script.exports_sync.arm(key)
                item["official"][key] = audit.call("getUUID" if key=="groupUUID" else "getName",handle)
                capture = script.exports_sync.take()
                item["observations"].append(capture)
                must(location+key+".one body",len(capture["observations"]),1)
                row = capture["observations"][0]
                must(location+key+".file",[item["official"][key],row["text"]],[expected[key]]*2)
                must(location+key+".native source",row["result"],row["native"])
                must(location+key+".STRING",row["tag"],"0x1415c3a50")
                must(location+key+".GUI",row["tid"] in report["identity"]["gui"],True)
                if "sdk" in row:
                    available = {k:v for k,v in expected.items() if not (args.baseline and k=="groupUUID")}
                    must(location+".C values",row["sdk"]["values"],available)
                    for field in available:
                        must(location+field+".C aliases native",row["sdk"]["pointers"][field]==row["nativePointers"][field],args.baseline)
            if first not in worker_done:
                item["worker"] = script.exports_sync.worker(first)
                worker = item["worker"]
                available = {k:v for k,v in expected.items() if not (args.baseline and k=="groupUUID")}
                must(first+".worker values",worker["values"],available)
                must(first+".worker caller",worker["tid"] not in report["identity"]["gui"],True)
                must(first+".worker casts",len(worker["events"]),0 if args.baseline else len(available))
                must(first+".worker GUI",all(e["tid"] in report["identity"]["gui"] and e["raw"]==worker["raw"] and e["typed"]==worker["raw"] for e in worker["events"]),True)
                worker_done.add(first)
                if args.retention:
                    needs_restore = True
                    audit.call("newUndoRecord",project)
                    changed = expected[first]+" RV 验证 🎵"
                    audit.call("setName",handle,[changed])
                    item["history"] = []
                    for phase,method,value in (("edited",None,changed),("undo","sv_undo",expected[first]),("redo","sv_redo",changed),("undo-final","sv_undo",expected[first])):
                        if method:
                            must(location+phase+".history",audit.request(method)["redone" if method=="sv_redo" else "undone"],True)
                        # Fresh C reads on GUI must see the edited/history value,
                        # while the worker's independent cache retains old text.
                        script.exports_sync.arm(first)
                        actual = audit.call("getName",handle)
                        fresh = script.exports_sync.take()
                        retained = script.exports_sync.retained(worker["pointers"])
                        item["history"].append({"phase":phase,"official":actual,"retained":retained,"capture":fresh})
                        audit.save()
                        must(location+phase+".official",actual,value)
                        must(location+phase+".fresh C",fresh["observations"][0]["sdk"]["values"],{**expected,first:value})
                        must(location+phase+".retained",retained["values"],expected)
                        must(location+phase+".caller",retained["tid"],worker["tid"])
            audit.save()

        short = args.baseline or args.retention
        track0 = None
        for index, track in enumerate(fixture["tracks"][:1] if short else fixture["tracks"]):
            handle = audit.obj("getTrack",project,[index+1])
            read_object(handle,{"trackName":track["name"]},f"tracks[{index}]")
            if not short:
                ref = audit.obj("getGroupReference",handle,[1])
                group = audit.obj("getTarget",ref)
                read_object(group,{"groupName":track["mainGroup"]["name"],"groupUUID":track["mainGroup"]["uuid"]},f"tracks[{index}].mainGroup")
                audit.free(group); audit.free(ref)
            if index==0:
                track0 = handle  # keep held while testing cross-type rejection
            else:
                audit.free(handle)
        for index, group in enumerate(fixture["library"][:1] if short else fixture["library"]):
            handle = audit.obj("getNoteGroup",project,[index+1])
            read_object(handle,{"groupName":group["name"],"groupUUID":group["uuid"]},f"library[{index}]")
            if index==0 and not args.baseline:
                report["rejected"] = script.exports_sync.rejected()
                must("wrong type values",report["rejected"]["values"],{k:"" for k in ("trackName","groupName","groupUUID")})
                must("wrong type casts",len(report["rejected"]["events"]),3)
                must("wrong type GUI/RTTI",all(e["tid"] in report["identity"]["gui"] and e["typed"]=="0x0" for e in report["rejected"]["events"]),True)
            audit.free(handle)
        audit.free(track0); audit.free(project)
        must("object coverage",len(report["reads"]),2 if short else len(fixture["tracks"])*2+len(fixture["library"]))
        must("messages",messages,[])
        report["status"] = "baseline_native_alias_no_dispatch_confirmed" if args.baseline else "model_text_retention_passed" if args.retention else "model_text_reads_passed"
    except Exception as exc:
        report.update(status="failed",failure=repr(exc))
        raise
    finally:
        for handle in list(audit.handles):
            try:
                audit.free(handle)
            except Exception as exc:
                report.update(status="cleanup_failed",cleanup_failure=repr(exc))
        if script:
            script.unload()
        if session:
            session.detach()
        if needs_restore:
            try:
                must("identity before restore",snapshot(),report["before"])
                audit.request("ui.open_project",{"path":str(copy)})
                must("restored path",str(Path(audit.request("sv_get_project_info")["fileName"]).resolve()),str(copy))
            except Exception as exc:
                report.update(status="restore_failed",restore_failure=repr(exc))
        if process:
            try:
                must("exact host survival10s",list(process.state(10000)),[True,None])
            finally:
                process.close()
        report.update(after=snapshot(),source_after_sha256=sha(source),instrumentation_messages=messages)
        if report["after"]!=report.get("before") or (copy and sha(copy)!=sha(source)):
            report["status"] = "identity_or_fixture_changed"
        audit.save(); audit.log.close()
        print(json.dumps({"status":report["status"],"calls":report["calls"],"checks":len(report["checks"])}),flush=True)
    return 0 if report["status"] in {"baseline_native_alias_no_dispatch_confirmed","model_text_retention_passed","model_text_reads_passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
