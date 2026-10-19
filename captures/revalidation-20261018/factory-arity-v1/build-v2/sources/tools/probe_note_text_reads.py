"""Note C text provenance/dispatch vs official getters and sample.

No model mutation or lifetime violation: held wrappers keep the Note alive.
Default/baseline are read-only. Explicit --retention uses one official lyrics
edit, undo/redo/undo and internal reload of the owned copy, never raw writes.
Baseline proves native aliasing and absent RTTI/dispatch, not a reproduced UAF.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
from revalidate_sample_reads import ROOT, sha
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE, fields=FIELDS, gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host || host.base.toString()!=='0x140000000' || !adapter) throw Error('Wrong modules');
for(const e of Object.values(evidence)) {
  const bytes=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
  if(bytes!==e.hex) throw Error('Loaded bytes differ '+e.va);
}
const sdk=Object.fromEntries(['lyrics','phonemes','language'].map(k=>[k,new NativeFunction(
  adapter.getExportByName('sv_note_get_'+({language:'language_override'}[k]||k)),
  'pointer',['pointer'],{exceptions:'propagate',scheduling:'cooperative'})]));
let armed=null, raw=null, phase=null, events=[], observations=[];
function inside(p,e) {return p.compare(ptr(e.va))>=0 && p.compare(ptr(e.end))<0;}
function inAdapter(p) {return p.compare(adapter.base)>=0 && p.compare(adapter.base.add(adapter.size))<0;}
Interceptor.attach(ptr(evidence.dynamicCast.va),{
  onEnter(args) {
    this.capture=armed && inside(this.returnAddress,evidence[armed]) &&
      args[2].equals(ptr(fields.sourceTD)) && args[3].equals(ptr(fields.noteTD));
    if(phase && inAdapter(this.returnAddress)) events.push({kind:'sdkCast',phase,tid:Process.getCurrentThreadId(),raw:args[0].toString(),target:args[3].toString()});
  },
  onLeave(result) {if(this.capture && !result.isNull()) raw=ptr(result.toString());}
});
function sdkRead() {
  const pointers=Object.fromEntries(Object.entries(sdk).map(([k,fn])=>[k,fn(raw)]));
  // Consume only after all three calls, exercising independent return slots.
  return {tid:Process.getCurrentThreadId(),raw:raw.toString(),pointers:Object.fromEntries(Object.entries(pointers).map(([k,v])=>[k,v.toString()])),
    values:Object.fromEntries(Object.entries(pointers).map(([k,v])=>[k,v.readUtf8String()]))};
}
for(const key of ['lyrics','phonemes','language']) Interceptor.attach(ptr(evidence[key].va),{
  onEnter(args) {this.active=armed===key; if(this.active) this.out=ptr(args[1].toString());},
  onLeave() {
    if(!this.active) return;
    if(!raw) throw Error('No typed Note');
    const native=raw.add(fields[key]).readPointer(), result=this.out.add(8).readPointer();
    const observation={key,tid:Process.getCurrentThreadId(),raw:raw.toString(),native:native.toString(),result:result.toString(),
      tag:this.out.readPointer().toString(),text:result.readUtf8String()};
    if(key==='lyrics') {
      phase='gui';
      try {observation.sdk=sdkRead();} finally {phase=null;}
      observation.nativePointers=Object.fromEntries(['lyrics','phonemes','language'].map(k=>[k,raw.add(fields[k]).readPointer().toString()]));
    }
    observations.push(observation);
  }
});
rpc.exports={
  arm(key) {armed=key; observations=[];events=[];if(key==='lyrics')raw=null;},
  take() {armed=null;return {observations,events};},
  worker() {if(!raw)throw Error('No held Note');events=[];phase='worker';try{return {...sdkRead(),events};}finally{phase=null;}},
  retained(pointers) {return {tid:Process.getCurrentThreadId(),values:Object.fromEntries(Object.entries(pointers).map(([key,p])=>[key,ptr(p).readUtf8String()]))};},
  identity() {return {host:host.path,adapter:adapter.path,gui};}
};
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--retention", action="store_true")
    args = parser.parse_args()
    if args.baseline and args.retention:
        raise SystemExit("Baseline and retention are separate modes")
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    (out / "tool.py").write_bytes(Path(__file__).read_bytes())
    source = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "baseline": args.baseline,
              "retention": args.retention, "checks": [], "reads": [], "calls": 0, "tool_sha256": sha(Path(__file__)),
              "limits": ["No reproduced UAF claim or freed-pointer dereference. Only --retention mutates through an official setter.",
                         "Saved sample only; long strings/failure/fiber cases require isolated production-code tests."]}
    handles, messages = set(), []
    process = session = script = None
    restore = None
    needs_restore = False
    log = (out / "rpc.jsonl").open("x", encoding="utf-8")

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, actual, expected):
        ok = actual == expected
        report["checks"].append({"path": label, "actual": actual, "expected": expected, "passed": ok})
        if not ok:
            raise RuntimeError(label)

    def rpc(method, params=None):
        report["calls"] += 1
        row = {"request": {"jsonrpc": "2.0", "id": report["calls"], "method": method, "params": params or {}}}
        connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=10)
        try:
            connection.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get("id") != row["request"]["id"] or "error" in frame:
                raise RuntimeError(frame)
            if method == "bridge.free":
                handles.discard(params["handle"])
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            connection.close()
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()

    def call(method, handle=None, values=None):
        return rpc("bridge.call", {"method": method, "args": values or [], **({"handle": handle} if handle is not None else {})})

    def obj(method, handle=None, values=None):
        token = call(method, handle, values)["__handle__"]
        handles.add(token)
        return token

    def free(token):
        rpc("bridge.free", {"handle": token})

    try:
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        report["before"] = snapshot()
        check("owned process", [report["before"], args.pid, owned["status"], owned["creation_flags"]],
              [owned["after"], owned["new_pid"], "deployed_and_open_readback_passed", "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        process = Process(args.pid)
        report["adapter_sha256"] = sha(ROOT / "adapter/dwmapi.dll")
        check("built DLL", report["adapter_sha256"], owned["installed_after_sha256"])
        check("installed DLL", sha(process.path.with_name("dwmapi.dll")), report["adapter_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        report["fixture"] = {"path": str(restore), "sha256": sha(restore)}
        check("source/copy", [sha(source), sha(restore)], [owned["fixture"]["sha256"]] * 2)
        check("loaded project", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
        report["ownership"] = {"path": str(owned_path), "sha256": sha(owned_path)}
        static = ROOT / "captures/revalidation-20261018/note-text-v1/static-v1"
        evidence = {}
        image = ROOT / "captures/synthv-unpacked-fixed.exe"
        report["input_sha256"] = sha(image)
        check("fixed input", report["input_sha256"], "a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3")
        image_bytes = image.read_bytes()
        for key in ("lyrics", "phonemes", "language", "dynamicCast"):
            row = json.loads((static / (key + ".json")).read_text(encoding="utf-8"))
            check(key + ".static bytes", row["bytes_equal_flat_rva"], True)
            start, end = int(row["va"], 16)-0x140000000, int(row["end_va"], 16)-0x140000000
            check(key + ".independent input bytes", image_bytes[start:end].hex(), row["bytes_hex"])
            evidence[key] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        names = {"lyrics": "SV_NOTE_FIELD_LYRICS", "phonemes": "SV_NOTE_FIELD_PHONEMES", "language": "SV_NOTE_FIELD_LANGUAGE",
                 "sourceTD": "SV_TD_NESTED_OBJECT", "noteTD": "SV_TD_NOTE"}
        fields = {key: int(re.search(r"^#define[ \t]+" + name + r"[ \t]+(0x[0-9a-fA-F]+)", layout, re.M)[1], 16) for key, name in names.items()}
        for key in ("sourceTD", "noteTD"):
            fields[key] = hex(fields[key])
        javascript = JS.replace("EVIDENCE", json.dumps(evidence)).replace("FIELDS", json.dumps(fields)).replace("GUI", json.dumps(window_threads(args.pid))).replace("ADAPTER", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report["identity"] = script.exports_sync.identity()
        fixture = json.loads(source.read_bytes().rstrip(b"\0"))
        library = {g["uuid"]: g for g in fixture["library"]}
        project = obj("getProject")
        check("library count", call("getNumNoteGroupsInLibrary", project), len(library))
        count = 0
        for group_index in range(1 if args.baseline or args.retention else len(library)):
            group = obj("getNoteGroup", project, [group_index + 1])
            uuid = call("getUUID", group)
            saved_group = library[uuid]
            check(uuid + ".count", call("getNumNotes", group), len(saved_group["notes"]))
            for note_index, saved in enumerate(saved_group["notes"][:1] if args.baseline or args.retention else saved_group["notes"]):
                note = obj("getNote", group, [note_index + 1])
                expected = {"lyrics": saved.get("lyrics", ""), "phonemes": saved.get("phonemes", ""),
                            "language": saved.get("attributes", {}).get("languageOverride", "")}
                item = {"uuid": uuid, "index": note_index, "expected": expected, "official": {}, "observations": []}
                report["reads"].append(item)
                for key, getter in (("lyrics", "getLyrics"), ("phonemes", "getPhonemes"), ("language", "getLanguageOverride")):
                    script.exports_sync.arm(key)
                    item["official"][key] = call(getter, note)
                    capture = script.exports_sync.take()
                    item["observations"].append(capture)
                    check(uuid + f"/{note_index}/{key}.one body", len(capture["observations"]), 1)
                    obs = capture["observations"][0]
                    check(key + ".official file", [item["official"][key], obs["text"]], [expected[key]] * 2)
                    check(key + ".result source", obs["result"], obs["native"])
                    check(key + ".owned STRING tag", obs["tag"], "0x1415c3a50")
                    check(key + ".GUI", obs["tid"] in report["identity"]["gui"], True)
                    if key == "lyrics":
                        check("GUI C values", obs["sdk"]["values"], expected)
                        for k in expected:
                            check(k + ".C native aliasing", obs["sdk"]["pointers"][k] == obs["nativePointers"][k], args.baseline)
                        # Calls inside an Interceptor onLeave can suppress nested
                        # hooks on that thread. Worker calls below provide the
                        # dispatch/RTTI positive control; do not infer absence
                        # of a production cast from missing nested hook events.
                        check("GUI C cast identities", all(e["raw"] == obs["raw"] and e["target"] == fields["noteTD"] and e["tid"] in report["identity"]["gui"] for e in capture["events"]), True)
                if count == 0:
                    item["worker"] = script.exports_sync.worker()
                    worker = item["worker"]
                    check("worker caller", worker["tid"] not in report["identity"]["gui"], True)
                    check("worker C values", worker["values"], expected)
                    check("worker C casts", len(worker["events"]), 0 if args.baseline else 3)
                    check("worker casts on GUI", all(e["tid"] in report["identity"]["gui"] for e in worker["events"]), True)
                    if args.retention:
                        # No intervening same-getter call on the worker: these
                        # pointers remain its SDK-owned cache, not native text.
                        needs_restore = True
                        call("newUndoRecord", project)
                        changed = expected["lyrics"] + " RV 验证 🎵"
                        call("setLyrics", note, [changed])
                        item["history"] = []
                        for phase, method, value in (("edited", None, changed), ("undo", "sv_undo", expected["lyrics"]),
                                                     ("redo", "sv_redo", changed), ("undo-final", "sv_undo", expected["lyrics"])):
                            if method:
                                check(phase + ".history result", rpc(method)["redone" if method == "sv_redo" else "undone"], True)
                            actual = call("getLyrics", note)
                            retained = script.exports_sync.retained(worker["pointers"])
                            item["history"].append({"phase": phase, "official": actual, "retained": retained})
                            save()
                            check(phase + ".official", actual, value)
                            check(phase + ".retained caller", retained["tid"], worker["tid"])
                            check(phase + ".retained values", retained["values"], expected)
                free(note)
                count += 1
            free(group)
            save()
            print(f"Checked {count} Notes", flush=True)
        report["note_count"] = count
        check("coverage", count, 1 if args.baseline or args.retention else sum(len(g["notes"]) for g in library.values()))
        free(project)
        check("instrumentation messages", messages, [])
        report["status"] = "baseline_aliasing_no_dispatch_confirmed" if args.baseline else "note_text_retention_passed" if args.retention else "note_text_reads_passed"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        for token in list(handles):
            try:
                free(token)
            except Exception as exc:
                report.update(status="cleanup_failed", cleanup_failure=repr(exc))
        if script:
            script.unload()
        if session:
            session.detach()
        if needs_restore:
            try:
                check("identity before restore", snapshot(), report["before"])
                rpc("ui.open_project", {"path": str(restore)})
                check("restored path", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        if process:
            try:
                check("survival10s", list(process.state(10000)), [True, None])
            finally:
                process.close()
        report["after"] = snapshot()
        if report["after"] != report.get("before"):
            report["status"] = "identity_changed"
        if "fixture" in report and (sha(source) != report["fixture"]["sha256"] or sha(Path(report["fixture"]["path"])) != report["fixture"]["sha256"]):
            report["status"] = "fixture_changed"
        save()
        log.close()
        print(json.dumps({"status": report["status"], "calls": report["calls"], "checks": len(report["checks"])}), flush=True)
    return 0 if report["status"] in {"baseline_aliasing_no_dispatch_confirmed", "note_text_reads_passed", "note_text_retention_passed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
