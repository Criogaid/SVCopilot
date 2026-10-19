"""Read varied FX/attributes from sample-derived fixtures on an owned host.

Only FX, note attribute subtrees or note detune change in generated files. The
original and byte-exact restore copy are untouched. No setters, Lua, playback,
input automation, process restart or model memory writes. Uses the existing
Structured decoder/comparator; Frida only observes official getters/cleanup.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import sys

import frida
import probe_structured_reads as structured
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(reads.ROOT / "sdk/tests"))
from test_bridge_live import Process


def differences(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        result = []
        for key in sorted(a.keys() | b.keys()):
            if key not in a or key not in b:
                result.append({"path": path + "/" + key, "before_present": key in a,
                               "after_present": key in b, "before": a.get(key), "after": b.get(key)})
            else:
                result.extend(differences(a[key], b[key], path + "/" + key))
        return result
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, path + "/" + str(i))]
    return [] if type(a) is type(b) and a == b else [{"path": path, "before": a, "after": b}]


def fixtures(source, sdk_notes=False):
    fx_data = copy.deepcopy(source)
    masks = (15, 1, 2, 4, 8, 5, 10, 3, 12, 6, 9)
    for i, track in enumerate(fx_data["tracks"]):
        fx = track["mixer"]["fxParams"]
        for bit, name in enumerate(("room", "postRoomEq", "compressor", "reverb")):
            fx[name]["enabled"] = bool(masks[i % len(masks)] & (1 << bit))
        fx["room"].update(positionX=0.1 + 0.05*i, positionY=0.7 - 0.04*i,
                          size=10.0 + i, reflectionGain=0.2 + 0.03*i)
        for j, entry in enumerate(fx["postRoomEq"]["filters"]):
            entry.update(freq=125.0*(j+1)*(i+1), gain=(-1 if j % 2 else 1)*(0.5 + 0.125*i), q=0.5 + 0.0625*(i+j))
        fx["postRoomEq"]["lowShelf"].update(freq=32.0 + i, gain=-0.25*(i+1))
        fx["compressor"].update(attack=0.01 + 0.002*i, ratio=1.5 + 0.25*i, threshold=-12.0-i)
        fx["reverb"].update(type=("clean", "hall", "room")[i % 3], preDelay=0.01 + 0.002*i,
                            decay=1.0 + 0.125*i, dryWetRatio=0.05 + 0.05*i)
    restored = copy.deepcopy(fx_data)
    for a, b in zip(restored["tracks"], source["tracks"]):
        a["mixer"]["fxParams"] = copy.deepcopy(b["mixer"]["fxParams"])
    if restored != source:
        raise RuntimeError("FX fixture changes outside FX subtree")
    yield "fx-varied", fx_data, {"fx_only": True, "description": "11 varied enable masks, signed EQ gains, nonzero parameters and all3 getter-mapped reverb types; not exhaustive bounds."}

    attrs_data = copy.deepcopy(source)
    changed = []
    for gi, group in enumerate(attrs_data["library"]):
        for ni, note in enumerate(group["notes"]):
            if len(changed) >= 12:
                break
            i = len(changed)
            attrs = note.setdefault("attributes", {})
            attrs.update(rTone=0.125 + i/64, rIntonation=0.25 + i/64,
                         dF0VbrMod=0.0625 + i/128, expValueX=0.125 + i/64, expValueY=0.75-i/64,
                         cTimeDispersion=0.125, cPhraseTailDispersion=0.25, cPitchDispersion=0.375,
                         muted=i % 2 == 0, evenSyllableDuration=i % 2 != 0,
                         languageOverride="english", phonesetOverride="arpabet",
                         phonemes=[{"strength": 0.75, "leftOffset": -0.015625,
                                    "position": 0.25 + i/64, "activity": 0.625}])
            if sdk_notes:
                note["detune"] = 3*i - 18
            changed.append({"group": gi, "note": ni, "uuid": group["uuid"]})
    restored = copy.deepcopy(attrs_data)
    for row in changed:
        before = source["library"][row["group"]]["notes"][row["note"]]
        after = restored["library"][row["group"]]["notes"][row["note"]]
        if "attributes" in before:
            after["attributes"] = copy.deepcopy(before["attributes"])
        else:
            after.pop("attributes", None)
        if sdk_notes:
            if "detune" in before:
                after["detune"] = before["detune"]
            else:
                after.pop("detune", None)
    if restored != source or len(changed) != 12:
        raise RuntimeError("Attribute fixture changes outside selected attributes")
    yield "attributes-varied", attrs_data, {"fx_only": False, "changed_notes": changed,
           "description": "12 explicit numeric/boolean/phoneme/language overrides, plus signed detune in SDK mode; normal loaded state, not setters or editing overlays."}


SDK_NOTES_JS = r"""
const sdkAdapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTERPATH.toLowerCase());
if(!sdkAdapter) throw Error('Adapter identity mismatch');
const sdkLanguage=new NativeFunction(sdkAdapter.getExportByName('sv_note_get_language_override'),'pointer',['pointer'],options);
const sdkDetune=new NativeFunction(sdkAdapter.getExportByName('sv_note_get_detune'),'int',['pointer'],options);
let rawNote=null,rawCast=null,sdkEvents=[];
Interceptor.attach(ptr(evidence.attributes.va), {
  onEnter() {if(pending && pending.kind==='attributes') {rawNote=null;rawCast=null;}},
  onLeave() {
    if(!pending || pending.kind!=='attributes') return;
    const row={kind:'sdkNoteRead',label:pending.label,tid:Process.getCurrentThreadId()};
    try {
      if(!gui.includes(row.tid) || !rawNote || rawNote.isNull()) throw Error('No unique live GUI Note cast');
      row.raw=rawNote.toString();
      row.cast=rawCast;
      const fields=NOTEFIELDS;
      row.storage={detune:rawNote.add(fields.detune).readS32(),language:text(rawNote.add(fields.language).readPointer(),4096)};
      row.value={language:sdkLanguage(rawNote).readUtf8String(),detune:sdkDetune(rawNote)};
    } catch(error) {row.error=String(error);}
    sdkEvents.push(row);rawNote=null;
  }
});
Interceptor.attach(ptr(evidence.noteCast.va), {
  onEnter(args) {
    this.armed=pending && pending.kind==='attributes' &&
      this.returnAddress.compare(ptr(evidence.attributes.va))>=0 &&
      this.returnAddress.compare(ptr(evidence.attributes.end))<0 &&
      args[2].equals(ptr('0x1418ae200')) && args[3].equals(ptr('0x1418b0878'));
  },
  onLeave(result) {
    if(this.armed) {
      if(rawNote) throw Error('Duplicate Note cast');
      // InvocationReturnValue is recycled after onLeave. Keep its numeric
      // address, not the mutable callback object, until the outer body exits.
      rawCast=result.toString();rawNote=ptr(rawCast);
    }
  }
});
rpc.exports.sdkTake=function() {const result=sdkEvents;sdkEvents=[];return result;};
"""


class BoundaryAudit(structured.Structured):
    def call(self, method, handle=None, args=None):
        if method == "getAttributes":
            self.current_note_handle = handle
        return super().call(method, handle, args)

    def observation(self, kind, label):
        value = super().observation(kind, label)
        if self.sdk_notes and kind == "attributes":
            rows = self.script.exports_sync.sdk_take()
            self.native_log.write(json.dumps({"label": label, "sdk_events": rows}, ensure_ascii=False) + "\n")
            self.native_log.flush()
            if len(rows) != 1 or any("error" in r or r["tid"] not in self.gui for r in rows):
                raise RuntimeError("Invalid SDK Note read observation: " + repr(rows))
            expected = self.note_expectations[label]
            self.check("sdk/" + label + ".copied_cast", rows[0]["raw"], rows[0]["cast"])
            self.compare("sdk/" + label + ".storage", rows[0]["storage"], rows[0]["value"])
            self.compare("sdk/" + label, rows[0]["value"], {
                "language": expected.get("attributes", {}).get("languageOverride", ""),
                "detune": expected.get("detune", 0)})
            self.field("official/" + label + ".language", "getLanguageOverride", self.current_note_handle,
                       expected.get("attributes", {}).get("languageOverride", ""))
            self.field("official/" + label + ".detune", "getDetune", self.current_note_handle,
                       expected.get("detune", 0))
            self.report["sdk_note_reads"] = self.report.get("sdk_note_reads", 0) + 1
        return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", choices=("fx-varied", "attributes-varied"), action="append")
    parser.add_argument("--sdk-note-reads", action="store_true", help="Observe typed Notes and call the two exported SDK readers on the GUI thread")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    out.mkdir(parents=True)
    source_path = reads.ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "calls": [],
              "tool_sha256": reads.sha(Path(__file__)), "probe_owner_sha256": reads.sha(Path(structured.__file__)),
              "source_sha256": reads.sha(source_path), "cases": [], "checks": [],
              "limits": ["File-load/read experiment, not setters, undo or editing overlays.",
                         "Public C FX schema/getter remains unsupported; no audio correctness claim."]}
    process = session = script = None
    restore = None
    need_restore = False
    messages = []

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, condition):
        report["checks"].append({"path": label, "passed": bool(condition)})
        if not condition:
            raise RuntimeError(label)

    def rpc(method, params=None, error=None):
        if method not in {"ui.open_project", "sv_get_project_info", "bridge.call"}:
            raise ValueError("Lifecycle RPC not permitted")
        if method == "bridge.call" and params.get("method") not in {"getProject", "getNumTracks"}:
            raise ValueError("Lifecycle getter not permitted")
        row = {"utc": datetime.now(timezone.utc).isoformat(), "request": {
            "jsonrpc": "2.0", "id": len(report["calls"])+1, "method": method, "params": params or {}}}
        report["calls"].append(row)
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            conn.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get("id") != row["request"]["id"]:
                raise RuntimeError("Invalid lifecycle response")
            if error is not None:
                if frame.get("error", {}).get("code") != error:
                    raise RuntimeError(frame)
                return frame
            if "error" in frame:
                raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            conn.close()
            save()

    try:
        report["before"] = snapshot()
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(reads.ROOT / "captures"))
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("exact owned process", report["before"] == owned["after"] and args.pid == owned["new_pid"] and
              owned["status"] == "deployed_and_open_readback_passed" and owned["creation_flags"] == "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        process = Process(args.pid)
        check("adapter hash", reads.sha(process.path.with_name("dwmapi.dll")) == reads.sha(reads.ROOT / "adapter/dwmapi.dll") == owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("byte-exact restore", restore.is_relative_to(reads.ROOT / "captures") and reads.sha(restore) == report["source_sha256"])
        check("current owned sample", Path(rpc("sv_get_project_info")["fileName"]).resolve() == restore)
        report.update(ownership={"path": str(owned_path), "sha256": reads.sha(owned_path)},
                      restore={"path": str(restore), "sha256": reads.sha(restore)}, adapter_sha256=owned["installed_after_sha256"])
        (out / "source-copy.svp").write_bytes(source_path.read_bytes())
        source = json.loads(source_path.read_bytes().rstrip(b"\0"))
        generated = []
        for name, data, settings in fixtures(source, args.sdk_note_reads):
            if args.case and name not in args.case:
                continue
            path = out / (name + ".svp")
            path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            generated.append({"name": name, "path": str(path), "sha256": reads.sha(path),
                              "changes": differences(source, data), "settings": settings})
        report["fixtures"] = generated
        prior = json.loads((reads.ROOT / "captures/revalidation-20261018/structured-reads-v1/bridge-live-v1/report.json").read_text(encoding="utf-8"))
        evidence = {}
        for key, entry in prior["static_evidence"].items():
            path = Path(entry["path"])
            check("static evidence " + key, reads.sha(path) == entry["sha256"])
            row = json.loads(path.read_text(encoding="utf-8"))
            check("static byte match " + key, row["bytes_equal_flat_rva"])
            evidence[key] = {"va": row["va"], "hex": row["bytes_hex"]}
            if key == "attributes":
                evidence[key]["end"] = row["end_va"]
        if args.sdk_note_reads:
            cast_path = reads.ROOT / "captures/revalidation-20261018/curve-sdk-v2/type-guard/dynamic_cast.json"
            cast = json.loads(cast_path.read_text(encoding="utf-8"))
            check("cast static bytes", cast["bytes_equal_flat_rva"])
            evidence["noteCast"] = {"va": cast["va"], "hex": cast["bytes_hex"]}
            for name, address in (("officialLanguage", "0x140bbf090"), ("officialDetune", "0x140bbec20")):
                path = reads.ROOT / "captures/revalidation-20261018/structured-boundary-v1/static-v1" / (address + ".json")
                body = json.loads(path.read_text(encoding="utf-8"))
                check(name + " static bytes", body["bytes_equal_flat_rva"])
                evidence[name] = {"va": body["va"], "hex": body["bytes_hex"]}
        literals = json.loads((reads.ROOT / "captures/revalidation-20261018/curve-load-v1/properties-static-v1/literal-invoker-pointers.json").read_text())
        fx_table = next(r["positions"] for r in literals if r["invoker"] == "0x140b8e850")
        check("unique FX table", len(fx_table) == 1)
        evidence["fxTable"] = {"va": fx_table[0]["candidate_table"], "hex": fx_table[0]["bytes"]}
        gui = window_threads(args.pid)
        javascript = structured.JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("GUITHREADS", json.dumps(gui)).replace("BRIDGEJSON", "true")
        if args.sdk_note_reads:
            import re
            layout = (reads.ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
            fields = {name: int(re.search(r"^#define[ \t]+" + macro + r"[ \t]+(0x[0-9A-Fa-f]+)", layout, re.M)[1], 16)
                      for name, macro in (("detune", "SV_NOTE_FIELD_DETUNE"), ("language", "SV_NOTE_FIELD_LANGUAGE"))}
            javascript += SDK_NOTES_JS.replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll")))).replace("NOTEFIELDS", json.dumps(fields))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        (out / "probe-owner.py").write_bytes(Path(structured.__file__).read_bytes())
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report["module_identity"] = script.exports_sync.identity()
        reads.GETTERS |= {"getAttributes", "getFxParams"}
        for fixture in generated:
            check("identity before load", snapshot() == report["before"] and process.state()[0])
            need_restore = True
            rpc("ui.open_project", {"path": Path(fixture["path"]).as_posix()})
            check("loaded derived fixture", Path(rpc("sv_get_project_info")["fileName"]).resolve() == Path(fixture["path"]))
            sub = out / (fixture["name"] + "-reads")
            sub.mkdir()
            reads.FIXTURE = Path(fixture["path"])
            audit = BoundaryAudit(sub, script, gui)
            audit.bridge_json, audit.fx_only = True, fixture["settings"]["fx_only"]
            audit.sdk_notes = args.sdk_note_reads
            loaded_fixture = json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
            audit.note_expectations = {g["uuid"]+"/"+str(i): n for g in loaded_fixture["library"] for i, n in enumerate(g["notes"])}
            audit.report.update(bridge_json=True, derived_fixture=True, fixture_changes=fixture["changes"],
                                module_identity=report["module_identity"],
                                limits=[fixture["settings"]["description"], *report["limits"]])
            row = {"name": fixture["name"], "report": str(sub / "report.json")}
            report["cases"].append(row)
            try:
                audit.run(False)
                audit.contents()
                audit.check("instrumentation messages", messages, [])
                audit.report["status"] = "passed" if all(c["passed"] for c in audit.report["checks"]) else "mismatches"
            except Exception as exc:
                audit.report.update(status="failed", failure=repr(exc))
                raise
            finally:
                audit.report.update(after=snapshot(), fixture_after_sha256=reads.sha(reads.FIXTURE), counts=audit.counts)
                audit.save()
                audit.log.close()
                audit.native_log.close()
                row.update(status=audit.report["status"], counts=audit.counts, calls=audit.report["calls"], checks=len(audit.report["checks"]))
                save()
            check(fixture["name"] + " comparisons", audit.report["status"] == "passed")
            print(json.dumps(row), flush=True)
        check("Frida messages", messages == [])
        report["status"] = "reads_passed_restore_pending"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        if script:
            script.unload()
        if session:
            session.detach()
        if need_restore:
            try:
                check("identity before restore", snapshot() == report["before"] and process.state()[0])
                loaded = Path(rpc("sv_get_project_info")["fileName"]).resolve()
                check("owned fixture before restore", loaded in {Path(f["path"]) for f in report["fixtures"]} | {restore})
                stale = rpc("bridge.call", {"method": "getProject", "args": []})["__handle__"]
                rpc("ui.open_project", {"path": restore.as_posix()})
                rpc("bridge.call", {"handle": stale, "method": "getNumTracks", "args": []}, error=-32004)
                info = rpc("sv_get_project_info")
                check("restored sample identity", Path(info["fileName"]).resolve() == restore and info["trackCount"] == 11)
                alive, code = process.state(10000)
                check("10sec exact host survival", alive and code is None and snapshot() == report["before"])
                report["restored_info"] = info
                if report["status"] == "reads_passed_restore_pending":
                    report["status"] = "reads_and_restore_passed"
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        report.update(after=snapshot(), source_after_sha256=reads.sha(source_path), messages=messages)
        if report["source_sha256"] != report["source_after_sha256"] or (restore and reads.sha(restore) != report["source_sha256"]):
            report["status"] = "source_or_restore_changed"
        for fixture in report.get("fixtures", []):
            if reads.sha(Path(fixture["path"])) != fixture["sha256"]:
                report["status"] = "fixture_bytes_changed"
        save()
        if process:
            process.close()
        print(json.dumps({"status": report["status"], "cases": len(report["cases"])}), flush=True)
    return 0 if report["status"] == "reads_and_restore_passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
