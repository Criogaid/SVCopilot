"""Decode official attribute/FX results while owned on the GUI thread.

Attributes use bridge's official getter; its opaque handle is released normally.
FX's catalogue-missing official closure is invoked during an armed, valid mixer
getter callback, with that callback's env/self/context, then released on the same
GUI thread. No Lua eval, setters, model writes, lifecycle or input automation.
With --bridge-json, both getters run through bridge.call; Frida only observes
their owned results and cleanup. File-only alt:0 differences remain explicit.
This probe does not establish public SDK structured getter support.
"""
import argparse
import copy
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
const evidence=EVIDENCE, gui=GUITHREADS, bridgeJson=BRIDGEJSON;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
if(!host || host.base.toString()!=='0x140000000') throw Error('Wrong host image');
for(const e of Object.values(evidence)) {
  const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
  if(hex!==e.hex) throw Error('Loaded bytes differ at '+e.va);
}
const options={exceptions:'propagate',scheduling:'cooperative'};
const invokeFx=bridgeJson?null:new NativeFunction(ptr(evidence.fxTable.va).add(16).readPointer(),'pointer',['pointer','pointer','pointer'],options);
const cleanup=bridgeJson?null:new NativeFunction(ptr(evidence.cleanup.va),'void',['pointer'],options);
let pending=null,captures=[];
function text(p,limit) {
  for(let n=0;n<=limit;n++) if(p.add(n).readU8()===0) return n?p.readUtf8String(n):'';
  throw Error('String exceeds diagnostic budget');
}
function decode(p,state,depth) {
  if(depth>8 || --state.remaining<0) throw Error('Structured result exceeds diagnostic budget');
  const tag=p.readPointer().toString(), value=p.add(8);
  if(tag==='0x1415c0cc0') return null;
  if(tag==='0x1415c3930') return value.readU8()!==0;
  if(tag==='0x1415c0f80') return value.readS32();
  if(tag==='0x1415c1000') return value.readDouble();
  if(tag==='0x1415c39b0') {
    const raw=value.readS64().toString(), number=Number(raw);
    return Number.isSafeInteger(number)?number:{__int64__:raw};
  }
  if(tag==='0x1415c3a50') return text(value.readPointer(),4096);
  if(tag!=='0x1415c38b0' && tag!=='0x1415c0e50') throw Error('Unknown native Var tag '+tag);
  const object=value.readPointer(), address=object.toString();
  if(state.path.has(address)) throw Error('Cyclic native structured result');
  state.path.add(address);
  try {
    const data=object.add(0x10).readPointer(), count=object.add(0x1c).readS32();
    if(count<0 || count>state.remaining) throw Error('Invalid structured count '+count);
    if(tag==='0x1415c0e50') {
      const result=[];
      for(let i=0;i<count;i++) result.push(decode(data.add(16*i),state,depth+1));
      return result;
    }
    if(!object.readPointer().equals(ptr(evidence.dictionary.va))) throw Error('OBJECT is not verified DynamicObject');
    const result=Object.create(null);
    for(let i=0;i<count;i++) {
      const entry=data.add(24*i), key=text(entry.readPointer(),128);
      if(Object.prototype.hasOwnProperty.call(result,key)) throw Error('Duplicate native property key');
      result[key]=decode(entry.add(8),state,depth+1);
    }
    return result;
  } finally {state.path.delete(address);}
}
function observe(out,kind,label) {
  const row={kind,label,tid:Process.getCurrentThreadId(),tag:out.readPointer().toString()};
  try {
    if(!gui.includes(row.tid)) throw Error('Structured read is not on known GUI thread');
    row.object=out.add(8).readPointer().toString();
    row.vtable=out.add(8).readPointer().readPointer().toString();
    row.refcount=out.add(8).readPointer().add(8).readS32();
    row.value=decode(out,{remaining:4096,path:new Set()},0);
  } catch(error) {row.error=String(error);}
  captures.push(row);
}
Interceptor.attach(ptr(evidence.attributes.va), {
  onEnter(args) {this.label=pending && pending.kind==='attributes'?pending.label:null;this.out=args[1];},
  onLeave() {if(this.label) observe(this.out,'attributes',this.label);}
});
if(bridgeJson) {
  Interceptor.attach(ptr(evidence.fx.va), {
    onEnter(args) {this.label=pending && pending.kind==='fx'?pending.label:null;this.out=args[1];},
    onLeave() {if(this.label) observe(this.out,'fx',this.label);}
  });
  Interceptor.attach(ptr(evidence.cleanup.va), {
    onEnter(args) {
      if(!pending) return;
      const object=args[0].readPointer().toString();
      const result=captures.find(row=>row.kind===pending.kind && row.object===object);
      if(result) captures.push({kind:'ownedCleanup',label:pending.label,object,
                               tid:Process.getCurrentThreadId()});
    }
  });
} else {
Interceptor.attach(ptr(evidence.gain.va), {
  onEnter(args) {
    this.label=pending && pending.kind==='fx'?pending.label:null;
    if(this.label) {this.env=args[0].readPointer();this.callContext=args[2];}
  },
  onLeave() {
    if(!this.label) return;
    const closure=Memory.alloc(16), out=Memory.alloc(16);
    closure.writePointer(ptr(evidence.fxTable.va));closure.add(8).writePointer(this.env);
    out.writeByteArray(Array(16).fill(0));
    const row={kind:'fxInvocation',label:this.label,tid:Process.getCurrentThreadId(),cleanup:false};
    try {
      if(!gui.includes(row.tid) || this.callContext.add(16).readS32()!==0) throw Error('Invalid GUI/zero-arg context');
      row.returned=invokeFx(closure,out,this.callContext).toString();
      observe(out,'fx',this.label);
    } catch(error) {row.error=String(error);}
    finally {
      if(out.readPointer().equals(ptr('0x1415c38b0'))) {
        // Ownership ABI independently verified: cleanup receives &Var.value.
        cleanup(out.add(8));row.cleanup=true;
      } else row.cleanup_error='FX did not return expected native owned OBJECT';
      captures.push(row);
    }
  }
});
}
rpc.exports={
  arm(kind,label) {if(pending) throw Error('Unconsumed observation');pending={kind,label};captures=[];},
  take() {pending=null;const result=captures;captures=[];return result;},
  identity() {return {host:host.path,base:host.base.toString(),guiThreads:gui};}
};
"""


class Structured(reads.Audit):
    def __init__(self, out, script, gui):
        super().__init__(out)
        self.script, self.gui = script, gui
        self.require_adapter_match = True
        self.native_log = (out / "native.jsonl").open("x", encoding="utf-8")
        self.counts = {"attributes": 0, "fx": 0}
        self.fx_only = False
        self.bridge_json = False

    def compare(self, label, actual, expected):
        if isinstance(actual, dict) and isinstance(expected, dict):
            self.check(label + ".keys", sorted(actual), sorted(expected))
            for key in sorted(actual.keys() & expected.keys()):
                self.compare(label + "." + key, actual[key], expected[key])
        elif isinstance(actual, list) and isinstance(expected, list):
            self.check(label + ".length", len(actual), len(expected))
            for i, (a, e) in enumerate(zip(actual, expected)):
                self.compare(f"{label}[{i}]", a, e)
        else:
            self.check(label, actual, expected, 1e-6 if type(actual) in (float, int) and type(expected) in (float, int) else None)

    def observation(self, kind, label):
        rows = self.script.exports_sync.take()
        self.native_log.write(json.dumps({"label": label, "events": rows}, ensure_ascii=False) + "\n")
        self.native_log.flush()
        if any("error" in row or "cleanup_error" in row for row in rows):
            raise RuntimeError("Native observation failed: " + repr(rows))
        matches = [row for row in rows if row["kind"] == kind and row["label"] == label]
        if len(matches) != 1 or any(row["tid"] not in self.gui for row in rows):
            raise RuntimeError("Missing unique GUI structured result")
        if self.bridge_json:
            cleanup = [row for row in rows if row["kind"] == "ownedCleanup" and row["object"] == matches[0]["object"]]
            if len(cleanup) != 1:
                raise RuntimeError("Missing unique bridge-owned result cleanup")
        elif kind == "fx" and not any(row["kind"] == "fxInvocation" and row["cleanup"] for row in rows):
            raise RuntimeError("Missing FX result cleanup")
        self.counts[kind] += 1
        return matches[0]["value"]

    def contents(self):
        fixture = json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
        library = {g["uuid"]: g for g in fixture["library"]}
        project = self.obj("getProject")
        try:
            if self.call("getNumNoteGroupsInLibrary", project) != len(library):
                raise RuntimeError("Uncertain library size")
            seen = set()
            for index in range(0 if self.fx_only else len(library)):
                group = self.obj("getNoteGroup", project, [index + 1])
                try:
                    uuid = self.call("getUUID", group)
                    if uuid not in library or uuid in seen:
                        raise RuntimeError("Unknown or duplicate library UUID")
                    seen.add(uuid)
                    notes = library[uuid]["notes"]
                    if self.call("getNumNotes", group) != len(notes):
                        raise RuntimeError("Uncertain note count")
                    for i, note in enumerate(notes):
                        nh = self.obj("getNote", group, [i + 1])
                        result = None
                        try:
                            label = uuid + "/" + str(i)
                            self.script.exports_sync.arm("attributes", label)
                            wire = self.call("getAttributes", nh) if self.bridge_json else None
                            if not self.bridge_json:
                                result = self.obj("getAttributes", nh)
                            actual = self.observation("attributes", label)
                            if self.bridge_json:
                                self.compare("wire/attributes/" + label, wire, actual)
                            expected = copy.deepcopy(note.get("attributes", {}))
                            # Builder always emits these; file omits empty arrays/overrides.
                            expected.setdefault("phonemes", [])
                            expected.setdefault("languageOverride", "")
                            expected.setdefault("phonesetOverride", "")
                            if self.bridge_json:
                                for pi, phone in enumerate(expected["phonemes"]):
                                    if phone.get("alt") == 0 and pi < len(actual.get("phonemes", [])) and "alt" not in actual["phonemes"][pi]:
                                        # BCCCE0 does not emit saved alt. Record each
                                        # raw-file difference before comparing its
                                        # established official getter projection.
                                        self.report.setdefault("file_only_differences", []).append({
                                            "path": f"attributes/{label}.phonemes[{pi}].alt",
                                            "file": 0, "native_present": False,
                                            "wire_present": "alt" in wire["phonemes"][pi],
                                            "reason": "Official builder omits saved alt; no SDK synthesis."})
                                        del phone["alt"]
                            self.compare("attributes/" + label, actual, expected)
                        finally:
                            if result is not None:
                                self.free(result)
                            self.free(nh)
                finally:
                    self.free(group)
                self.save()
                print(f"attribute groups {index+1}/{len(library)}", flush=True)
            for index, track in enumerate(fixture["tracks"]):
                th = self.obj("getTrack", project, [index + 1])
                mixer = None
                try:
                    mixer = self.obj("getMixer", th)
                    label = "track/" + str(index)
                    self.script.exports_sync.arm("fx", label)
                    wire = self.call("getFxParams", mixer) if self.bridge_json else None
                    if not self.bridge_json:
                        self.call("getGainDecibel", mixer)
                    actual = self.observation("fx", label)
                    if self.bridge_json:
                        self.compare("wire/fx/" + label, wire, actual)
                    self.compare("fx/" + label, actual, track["mixer"]["fxParams"])
                finally:
                    if mixer is not None:
                        self.free(mixer)
                    self.free(th)
        finally:
            self.free(project)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fx-only", action="store_true", help="Target the FX probe without repeating captured attributes")
    parser.add_argument("--bridge-json", action="store_true", help="Verify actual bridge dictionaries and owned-result cleanup; no native probe calls")
    args = parser.parse_args()
    reads.FIXTURE = args.fixture.resolve()
    reads.GETTERS |= {"getAttributes"}
    if args.bridge_json:
        reads.GETTERS |= {"getFxParams"}
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    static = reads.ROOT / "captures/revalidation-20261018/curve-load-v1/properties-static-v1"
    files = {"attributes": static / "0x140bbe350.json", "gain": static / "0x140ba7bb0.json",
             "fx": static / "0x140ba7750.json", "attributeBuilder": static / "0x140bccce0.json",
             "fxInvoker": static / "0x140b8e850.json",
             "fxBuilder": static / "0x140c56aa0.json", "dictionary": static / "dynamic-object-vtable.json",
             "cleanup": reads.ROOT / "captures/revalidation-20261018/curve-sdk-v1/var-lifetime-static/cleanup_ref.json"}
    evidence = {}
    for name, path in files.items():
        row = json.loads(path.read_text(encoding="utf-8"))
        if not row["bytes_equal_flat_rva"]:
            raise RuntimeError("Static bytes mismatch")
        evidence[name] = {"va": row["va"], "hex": row["bytes_hex"]}
    tables = json.loads((static / "literal-invoker-pointers.json").read_text())
    fx_table = next(row for row in tables if row["invoker"] == "0x140b8e850")["positions"]
    if len(fx_table) != 1:
        raise RuntimeError("Ambiguous FX method table")
    evidence["fxTable"] = {"va": fx_table[0]["candidate_table"], "hex": fx_table[0]["bytes"]}
    process = session = script = audit = None
    messages = []
    try:
        before = snapshot()
        if before["pid"] != args.pid:
            raise RuntimeError("Listener PID mismatch")
        process = Process(args.pid)
        gui = window_threads(args.pid)
        javascript = JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("GUITHREADS", json.dumps(gui)).replace("BRIDGEJSON", json.dumps(args.bridge_json))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        audit = Structured(out, script, gui)
        audit.fx_only = args.fx_only
        audit.bridge_json = args.bridge_json
        audit.report.update(tool_sha256=reads.sha(Path(__file__)), client_sha256=reads.sha(Path(reads.__file__)),
                            source_before_sha256=reads.sha(reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"),
                            static_evidence={k: {"path": str(p), "sha256": reads.sha(p)} for k, p in files.items()},
                            module_identity=script.exports_sync.identity(),
                            selected_domain="fx" if args.fx_only else "attributes_and_fx", bridge_json=args.bridge_json,
                            limits=["Public SDK structured getters are not covered by bridge/native evidence.",
                                    "Bridge JSON mode only observes getters/cleanup; native mode invokes FX in a borrowed GUI getter context.",
                                    "Sample normal saved state; no arbitrary boundary/undo/temporary state proof."])
        (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        audit.run(False)
        if before != audit.report["before"]:
            raise RuntimeError("Host identity changed")
        if args.bridge_json and audit.report["fixture"]["sha256"] != audit.report["source_before_sha256"]:
            raise RuntimeError("Bridge sample audit requires a byte-exact source copy")
        audit.contents()
        source = reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
        audit.check("source sample unchanged", reads.sha(source), audit.report["source_before_sha256"])
        audit.check("frida.messages", messages, [])
        alive, code = process.state(10000)
        audit.check("exact host survival 10s", [alive, code], [True, None])
        audit.report["status"] = "passed" if all(c["passed"] for c in audit.report["checks"]) else "mismatches"
    except Exception as exc:
        if audit:
            audit.report.update(status="failed", failure=repr(exc))
        else:
            (out / "setup-failure.json").write_text(json.dumps({"failure": repr(exc), "messages": messages}, indent=2), encoding="utf-8")
        raise
    finally:
        if script:
            script.unload()
        if session:
            session.detach()
        if process:
            process.close()
        if audit:
            audit.report.update(after=snapshot(), fixture_after_sha256=reads.sha(reads.FIXTURE), counts=audit.counts, messages=messages,
                                source_after_sha256=reads.sha(reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"))
            if audit.report["before"] != audit.report["after"] or audit.report["fixture"]["sha256"] != reads.sha(reads.FIXTURE):
                audit.report["status"] = "identity_or_fixture_changed"
            if audit.report["source_before_sha256"] != audit.report["source_after_sha256"]:
                audit.report["status"] = "source_fixture_changed"
            audit.save()
            audit.log.close()
            audit.native_log.close()
            print(json.dumps({"status": audit.report["status"], "counts": audit.counts, "calls": audit.report["calls"]}), flush=True)
    return 0 if audit.report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
