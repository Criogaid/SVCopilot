"""Compare exported SDK curve reads, official getters and an unchanged fixture.

Frida observes official raw-object casts; the native Automation handle remains
held by bridge until SDK reads finish. SDK exports do their own GUI dispatch.
No model writes, input simulation, Lua eval or lifecycle actions.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(reads.ROOT / "sdk/tests"))
from test_bridge_live import Process


JAVASCRIPT = r"""
const evidence = EVIDENCE, guiThreads = GUITHREADS;
const host = Process.enumerateModules().find(m => m.name.toLowerCase() === 'synthv-studio.exe');
const adapter = Process.enumerateModules().find(m => m.path.toLowerCase() === ADAPTERPATH.toLowerCase());
if (!host || host.base.toString() !== '0x140000000' || !adapter) throw Error('Module identity mismatch');
for (const e of Object.values(evidence)) {
  const actual = Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2)))
    .map(v => v.toString(16).padStart(2,'0')).join('');
  if (actual !== e.hex) throw Error('Live bytes differ at '+e.va);
}
const nativeOptions = {exceptions:'propagate', scheduling:'cooperative'};
const getType = new NativeFunction(adapter.getExportByName('sv_automation_get_type'),'pointer',['pointer'],nativeOptions);
const getCount = new NativeFunction(adapter.getExportByName('sv_automation_get_points_count'),'int',['pointer'],nativeOptions);
const getPoint = new NativeFunction(adapter.getExportByName('sv_automation_get_point'),'int',['pointer','int','pointer'],nativeOptions);
let pending = null, captures = [], current = null, phase = null, events = [], dropped = 0;
function append(e) { if (events.length < 16384) events.push(e); else dropped++; }
function inRange(address,e) { return address.compare(ptr(e.va)) >= 0 && address.compare(ptr(e.end)) < 0; }
function inAdapter(address) { return address.compare(adapter.base) >= 0 && address.compare(adapter.base.add(adapter.size)) < 0; }
Interceptor.attach(ptr(evidence.cast.va), {
  onEnter(args) {
    this.label = pending && inRange(this.returnAddress,evidence.type) &&
      args[2].equals(ptr('0x1418ae200')) && args[3].equals(ptr('0x1418b5630')) ? pending : null;
    if (this.label) this.source = args[0];
  },
  onLeave(result) {
    if (this.label) captures.push({label:this.label,source:this.source.toString(),typed:result.toString(),tid:Process.getCurrentThreadId()});
  }
});
for (const kind of ['type','points']) Interceptor.attach(ptr(evidence[kind].va), {
  onEnter(args) { this.phase = phase; this.out = args[1]; this.label = current; },
  onLeave() {
    if (!this.phase) return;
    const event = {kind,phase:this.phase,label:this.label,tid:Process.getCurrentThreadId()};
    try {
      event.tag = this.out.readPointer().toString();
      if (kind === 'points' && event.tag === '0x1415c0e50') event.count = this.out.add(8).readPointer().add(0x1c).readS32();
    } catch(error) { event.error = String(error); }
    append(event);
  }
});
for (const kind of ['arrayRelease','stringRelease']) Interceptor.attach(ptr(evidence[kind].va), {
  onEnter() {
    if (phase && inAdapter(this.returnAddress))
      append({kind,phase,label:current,tid:Process.getCurrentThreadId()});
  }
});
const sentinel = Array(16).fill(0xa5);
function readPoint(curve,index,out) {
  if (!out.isNull()) out.writeByteArray(sentinel);
  const rc = getPoint(curve,index,out);
  const result = {index,rc};
  if (!out.isNull()) {
    result.bytes = Array.from(new Uint8Array(out.readByteArray(16)));
    if (rc === 0) { result.blick = out.readS64().toString(); result.value = out.add(8).readDouble(); }
    else result.unchanged = result.bytes.every(b => b === 0xa5);
  }
  return result;
}
rpc.exports = {
  arm(label) { pending=label; captures=[]; },
  capture() { pending=null; return captures; },
  read(label,raw,expectedCount) {
    const match = captures.filter(c => c.label === label && c.source === raw && c.typed !== '0x0');
    if (match.length !== 1) throw Error('SDK pointer lacks a unique live official cast');
    const curve = ptr(raw), out = Memory.alloc(16);
    current=label;
    try {
      phase='sdkType'; const text = getType(curve);
      const result = {type:text.readUtf8String()};
      phase='sdkCount'; result.count=getCount(curve); result.points=[];
      if (result.count === expectedCount) for (let i=0;i<expectedCount;i++) {
        phase='sdkPoint['+i+']'; result.points.push(readPoint(curve,i,out));
      }
      phase='sdkOnePast'; result.onePast=readPoint(curve,expectedCount,out);
      phase='sdkNegative'; result.negative=readPoint(curve,-1,out);
      phase='sdkNullCurve'; result.nullCurve=readPoint(ptr(0),0,out);
      phase='sdkNullOut'; result.nullOut=readPoint(curve,0,ptr(0));
      result.retainedType=text.readUtf8String();
      return result;
    } finally { phase=null; current=null; }
  },
  events() { const result={events,dropped}; events=[]; dropped=0; return result; },
  identity() { return {host:host.path,base:host.base.toString(),adapter:adapter.path,guiThreads}; }
};
"""


class SdkCurves(reads.Audit):
    def __init__(self, out, script, gui_threads):
        super().__init__(out)
        self.script, self.gui_threads = script, gui_threads
        self.require_adapter_match = True
        self.sdk_log = (out/"sdk.jsonl").open("x",encoding="utf-8")
        self.sdk_calls = 0
        self.sdk_events = []
        self.allow_large_official_result = False

    def group_curves(self, handle, group):
        for kind, curve in group["parameters"].items():
            label = group["uuid"]+"/"+kind
            ah = self.obj("getParameter",handle,[kind])
            try:
                self.script.exports_sync.arm(label)
                self.field(label+".official.type","getType",ah,kind)
                captures = self.script.exports_sync.capture()
                self.check(label+".rawCapture.count",len(captures),1)
                if len(captures) != 1 or captures[0]["typed"] == "0x0":
                    raise RuntimeError("Missing valid Automation cast")
                self.check(label+".rawCapture.gui",captures[0]["tid"] in self.gui_threads,True)
                flat = curve["points"]
                if len(flat)%2:
                    raise RuntimeError("Odd point fixture")
                count = len(flat)//2
                expected = [flat[i:i+2] for i in range(0,len(flat),2)]
                try:
                    official = self.call("getAllPoints",ah)
                except reads.RpcError as exc:
                    if not self.allow_large_official_result or exc.frame["error"].get("code") != -32006:
                        raise
                    # Explicit boundary scenario: keep the original encoding
                    # failure, compare official scalar samples at every saved
                    # point, and verify native array count in the SDK trace.
                    self.report.setdefault("expected_encoding_limits",[]).append({"label":label,"error":exc.frame,"file_point_count":count})
                    for i,(blick,value) in enumerate(expected):
                        self.check(f"{label}.officialScalar[{i}].value",self.call("get",ah,[blick]),value,1e-6)
                else:
                    self.check(label+".official.count",len(official),count)
                    for i,point in enumerate(official):
                        self.check(f"{label}.official[{i}].blick",point[0],expected[i][0])
                        self.check(f"{label}.official[{i}].value",point[1],expected[i][1],1e-6)
                observation={"utc":datetime.now(timezone.utc).isoformat(),
                             "request":{"label":label,"raw":captures[0]["source"],"expectedCount":count},"captures":captures}
                self.sdk_calls += 1
                try:
                    value=self.script.exports_sync.read(label,captures[0]["source"],count)
                    observation["response"]=value
                except Exception as exc:
                    observation["failure"]=repr(exc)
                    raise
                finally:
                    self.sdk_log.write(json.dumps(observation,ensure_ascii=False)+"\n"); self.sdk_log.flush()
                self.check(label+".sdk.type",value["type"],kind)
                self.check(label+".sdk.retainedType",value["retainedType"],kind)
                self.check(label+".sdk.count",value["count"],count)
                self.check(label+".sdk.points.count",len(value["points"]),count)
                for i,point in enumerate(value["points"]):
                    self.check(f"{label}.sdk[{i}].rc",point["rc"],0)
                    self.check(f"{label}.sdk[{i}].blick",int(point["blick"]),expected[i][0])
                    self.check(f"{label}.sdk[{i}].value",point["value"],expected[i][1],1e-6)
                for field,code in (("onePast",-7),("negative",-3),("nullCurve",-3),("nullOut",-3)):
                    self.check(label+".sdk."+field+".rc",value[field]["rc"],code)
                    if field != "nullOut": self.check(label+".sdk."+field+".unchanged",value[field]["unchanged"],True)
                batch=self.script.exports_sync.events()
                self.sdk_events.append({"label":label,**batch})
                self.check(label+".events.dropped",batch["dropped"],0)
                self.check(label+".events.gui",all(e["tid"] in self.gui_threads for e in batch["events"]),True)
                self.check(label+".events.errors",[e for e in batch["events"] if "error" in e],[])
                counts=Counter(e["kind"] for e in batch["events"])
                for event,wanted in (("type",1),("points",count+2),("stringRelease",1),("arrayRelease",count+2)):
                    self.check(label+".events."+event,counts[event],wanted)
                self.check(label+".native.counts",[e["count"] for e in batch["events"] if e["kind"] == "points"],[count]*(count+2))
            finally:
                self.free(ah)

    def contents(self):
        fixture=json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
        project=self.obj("getProject")
        try:
            for i,group in enumerate(fixture["library"]):
                gh=self.obj("getNoteGroup",project,[i+1])
                try:
                    self.field("library.index."+str(i),"getUUID",gh,group["uuid"])
                    self.group_curves(gh,group)
                finally: self.free(gh)
                self.save(); print(f"SDK library curves {i+1}/{len(fixture['library'])}",flush=True)
            for i,track in enumerate(fixture["tracks"]):
                th=self.obj("getTrack",project,[i+1])
                rh=gh=None
                try:
                    rh=self.obj("getGroupReference",th,[1]); gh=self.obj("getTarget",rh)
                    self.field("main.index."+str(i),"getUUID",gh,track["mainGroup"]["uuid"])
                    self.group_curves(gh,track["mainGroup"])
                finally:
                    for h in (gh,rh,th):
                        if h is not None: self.free(h)
        finally: self.free(project)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid",type=int,required=True)
    parser.add_argument("--fixture",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--allow-large-official-result",action="store_true",
                        help="Record getAllPoints -32006 and compare official scalar samples in a large-curve fixture")
    args=parser.parse_args()
    reads.FIXTURE=args.fixture.resolve()
    reads.GETTERS |= {"getParameter","getType","getAllPoints","get"}
    out=args.out.resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT/"captures"): raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    session=script=process=audit=None
    messages=[]
    try:
        before=snapshot()
        if before["pid"] != args.pid: raise RuntimeError("Explicit PID differs from listener")
        process=Process(args.pid)
        gui_threads=window_threads(args.pid)
        root=reads.ROOT/"captures/revalidation-20261018"
        paths={"type":root/"curve-sdk-v2/static/getType_body.json",
               "points":root/"curve-sdk-v2/static/getAllPoints_body.json",
               "cast":root/"curve-sdk-v2/type-guard/dynamic_cast.json",
               "arrayRelease":root/"curve-sdk-v1/var-lifetime-static/cleanup_ref.json",
               "stringRelease":root/"curve-sdk-v1/ownership-v1/static-confirmation-v2/string_cleanup.json"}
        evidence={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding="utf-8"))
            if not row["bytes_equal_flat_rva"]: raise RuntimeError("Static bytes mismatch")
            evidence[key]={"va":row["va"],"end":row["end_va"],"hex":row["bytes_hex"]}
        javascript=JAVASCRIPT.replace("EVIDENCE",json.dumps(evidence)).replace("GUITHREADS",json.dumps(gui_threads)).replace(
            "ADAPTERPATH",json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out/"probe.js").write_text(javascript,encoding="utf-8")
        session=frida.attach(args.pid); script=session.create_script(javascript)
        script.on("message",lambda message,data:messages.append(message)); script.load()
        audit=SdkCurves(out,script,gui_threads)
        audit.allow_large_official_result=args.allow_large_official_result
        audit.report.update(tool_sha256=reads.sha(Path(__file__)),client_sha256=reads.sha(Path(reads.__file__)),
                            window_helper_sha256=reads.sha(reads.ROOT/"tools/probe_var_lifetimes.py"),
                            module_identity=script.exports_sync.identity(),
                            static_evidence={k:{"path":str(p),"sha256":reads.sha(p)} for k,p in paths.items()})
        audit.run(False)
        if audit.report["before"] != before: raise RuntimeError("Identity changed before fixture check")
        audit.contents()
        audit.check("frida.messages",messages,[])
        alive,code=process.state(10000)
        audit.check("exact_process_survival_10s",{"alive":alive,"code":code},{"alive":True,"code":None})
        audit.report["status"]="passed" if all(c["passed"] for c in audit.report["checks"]) else "failed"
    except Exception as exc:
        if audit: audit.report.update(status="failed",failure=repr(exc))
        else: (out/"setup-failure.json").write_text(json.dumps({"failure":repr(exc),"messages":messages},indent=2)+"\n",encoding="utf-8")
        raise
    finally:
        if script: script.unload()
        if session: session.detach()
        if process: process.close()
        if audit:
            (out/"native-events.json").write_text(json.dumps(audit.sdk_events,indent=2)+"\n",encoding="utf-8")
            audit.report.update(after=snapshot(),fixture_after_sha256=reads.sha(reads.FIXTURE),sdk_requests=audit.sdk_calls)
            if audit.report.get("before") != audit.report["after"] or audit.report.get("fixture",{}).get("sha256") != reads.sha(reads.FIXTURE):
                audit.report["status"]="identity_or_fixture_changed"
            audit.save(); audit.log.close(); audit.sdk_log.close()
            print(json.dumps({k:audit.report[k] for k in ("status","calls","sdk_requests")}))
    return 0 if audit.report["status"] == "passed" else 1


if __name__ == "__main__": raise SystemExit(main())
