"""Read sample-derived time/reference/mixer values on an ownership-proven host.

Only generated time, pitch-offset, reference-mute and mixer-scalar fields change.
No source/singer/recovery edits, setters, model writes, playback, input or restart.
Restore the byte-exact sample using internal project open, including on failure.
"""


import argparse
import copy
from datetime import datetime, timezone
from fractions import Fraction
import http.client
import json
from pathlib import Path
import re
import sys

import frida
from probe_structured_boundaries import differences
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, sha

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process

BLICK = 705600000


def tempo_marks(time):
    result, seconds, previous = [], Fraction(str(time.get("startTimeSeconds", 0))), None
    for mark in time["tempo"]:
        if previous:
            seconds += Fraction((mark["position"] - previous["position"]) * 60, BLICK) / Fraction(str(previous["bpm"]))
        result.append({**mark, "positionSeconds": float(seconds)})
        previous = mark
    return result


def meter_marks(time):
    result, position, previous = [], Fraction(0), None
    for mark in time["meter"]:
        if previous:
            position += Fraction((mark["index"] - previous["index"]) * previous["numerator"] * 4 * BLICK, previous["denominator"])
        if position.denominator != 1:
            raise ValueError("Fixture has fractional-blick measures")
        result.append({**mark, "positionBlick": int(position)})
        previous = mark
    return result


def seconds_at(time, blick):
    marks = tempo_marks(time)
    mark = next((m for m in reversed(marks) if m["position"] <= blick), marks[0])
    return mark["positionSeconds"] + float(Fraction((blick - mark["position"]) * 60, BLICK) / Fraction(str(mark["bpm"])))


def meter_wire(mark):
    # BCE160 publishes native measure at key "position"; SVP calls it "index".
    return {"position": mark["index"], **{k: mark[k] for k in ("positionBlick", "numerator", "denominator")}}


def fixtures(source):
    timing = copy.deepcopy(source)
    timing["time"]["tempo"] = [{"position": p, "bpm": bpm} for p, bpm in
        ((0, 120.0), (BLICK, 90.0), (3 * BLICK + 12345, 137.5), (12 * BLICK, 180.0), (31 * BLICK, 60.0))]
    timing["time"]["meter"] = [{"index": i, "numerator": n, "denominator": d} for i, n, d in
        ((0, 4, 4), (1, 3, 4), (4, 5, 8), (7, 7, 8), (11, 6, 8))]
    origin = copy.deepcopy(timing)
    origin["time"]["startTimeSeconds"] = 17.25
    scalars = copy.deepcopy(source)
    pitches, ref_index = (-24, -12, -7, -1, 0, 1, 7, 12, 24), 0
    for i, track in enumerate(scalars["tracks"]):
        track["mixer"].update(gainDecibel=(-24.0, -12.0, -0.5, 0.0, 0.25, 6.0, 24.0)[i % 7],
            pan=(-1.0, -0.75, -0.125, 0.0, 0.25, 0.875, 1.0)[i % 7], mute=bool(i & 1), solo=bool(i & 2))
        for ref in [track["mainRef"], *track["groups"]]:
            ref.update(pitchOffset=pitches[ref_index % len(pitches)], mute=bool(ref_index & 1))
            ref_index += 1
    return [("timing-markers", timing), ("time-origin", origin), ("reference-mixer", scalars)]


JAVASCRIPT = r"""
const evidence=EVIDENCE, gui=GUITHREADS, fields=FIELDS;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTERPATH.toLowerCase());
if(!host || host.base.toString()!=='0x140000000' || !adapter) throw Error('Wrong modules');
for(const e of Object.values(evidence)) {
  const actual=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(b=>b.toString(16).padStart(2,'0')).join('');
  if(actual!==e.hex) throw Error('Loaded bytes differ at '+e.va);
}
const opts={exceptions:'propagate',scheduling:'cooperative'};
function sdk(name,ret,args) {return new NativeFunction(adapter.getExportByName(name),ret,args,opts);}
const api={axis:sdk('sv_project_get_time_axis','pointer',['pointer']),
  tempoCount:sdk('sv_timeaxis_get_tempo_count','int',['pointer']),tempo:sdk('sv_timeaxis_get_tempo','int',['pointer','int','pointer']),
  meterCount:sdk('sv_timeaxis_get_meter_count','int',['pointer']),meter:sdk('sv_timeaxis_get_meter','int',['pointer','int','pointer']),
  mixer:sdk('sv_track_get_mixer','pointer',['pointer']),mute:sdk('sv_track_is_muted','bool',['pointer']),solo:sdk('sv_track_is_solo','bool',['pointer']),
  gain:sdk('sv_mixer_get_gain_db','double',['pointer']),pan:sdk('sv_mixer_get_pan','double',['pointer']),
  pitch:sdk('sv_group_ref_get_pitch_offset','double',['pointer']),time:sdk('sv_group_ref_get_time_offset','int64',['pointer'])};
const nativeSeconds=new NativeFunction(ptr(evidence.secondsCore.va),'double',['pointer','int64'],opts);
const nativeBlicks=new NativeFunction(ptr(evidence.blicksCore.va),'int64',['pointer','double'],opts);
const types={projectAxis:fields.projectTD,allTempos:fields.axisTD,allMeters:fields.axisTD,
  seconds:fields.axisTD,blicks:fields.axisTD,trackMixer:fields.trackTD,refPitch:fields.refTD};
let pending=null, rows=[];
function inside(address,e) {return address.compare(ptr(e.va))>=0 && address.compare(ptr(e.end))<0;}
Interceptor.attach(ptr(evidence.dynamicCast.va), {
  onEnter(args) {
    this.phase=pending && inside(this.returnAddress,evidence[pending.body]) &&
      args[2].equals(ptr(fields.nestedTD)) && args[3].equals(ptr(types[pending.body])) ? pending : null;
  },
  onLeave(result) {
    if(!this.phase) return;
    if(this.phase.raw) throw Error('Duplicate typed cast');
    this.phase.raw=ptr(result.toString());
  }
});
function markRead(axis,kind,index,out) {
  out.writeByteArray(Array(32).fill(0xa5));
  const rc=api[kind](axis,index,out), row={index,rc};
  if(rc===0) row.value=kind==='tempo'?{position:out.readS64().toString(),bpm:out.add(8).readDouble()}:
    {positionBlick:out.readS64().toString(),index:out.add(8).readS32(),numerator:out.add(12).readS32(),denominator:out.add(16).readS32()};
  else row.unchanged=Array.from(new Uint8Array(out.readByteArray(32))).every(b=>b===0xa5);
  return row;
}
function axisRead(axis) {
  const row={tempoCount:api.tempoCount(axis),meterCount:api.meterCount(axis),origin:axis.add(fields.origin).readDouble(),tempos:[],meters:[],storage:{tempos:[],meters:[]}};
  if(row.tempoCount!==pending.tempoCount || row.meterCount!==pending.meterCount || row.tempoCount>64 || row.meterCount>64) throw Error('Uncertain mark counts');
  const out=Memory.alloc(32);
  for(const kind of ['tempo','meter']) {
    const count=row[kind+'Count'], array=axis.add(fields[kind+'Array']).readPointer();
    for(let i=0;i<count;i++) {
      row[kind+'s'].push(markRead(axis,kind,i,out));
      const p=array.add(i*8).readPointer();
      row.storage[kind+'s'].push(kind==='tempo'?{position:p.readS64().toString(),bpm:p.add(8).readDouble(),positionSeconds:p.add(16).readDouble()}:
        {index:p.readS32(),numerator:p.add(4).readS32(),denominator:p.add(8).readS32(),flags:p.add(12).readS32(),positionBlick:p.add(16).readS64().toString()});
    }
    row[kind+'Bounds']={negative:markRead(axis,kind,-1,out),onePast:markRead(axis,kind,count,out),
      nullAxis:markRead(ptr(0),kind,0,out),nullOut:api[kind](axis,0,ptr(0))};
  }
  return row;
}
for(const body of Object.keys(types)) Interceptor.attach(ptr(evidence[body].va), {
  onEnter() {this.phase=pending && pending.body===body?pending:null;},
  onLeave() {
    if(!this.phase) return;
    const row={body,label:this.phase.label,tid:Process.getCurrentThreadId()};
    try {
      if(!gui.includes(row.tid) || !this.phase.raw || this.phase.raw.isNull()) throw Error('No held GUI typed receiver');
      const raw=this.phase.raw;row.raw=raw.toString();
      if(body==='projectAxis') row.sdk={axis:api.axis(raw).toString(),expected:raw.add(fields.projectAxis).toString()};
      else if(body==='allTempos' || body==='allMeters') row.sdk=axisRead(raw);
      else if(body==='seconds') row.sdk={value:nativeSeconds(raw,new Int64(this.phase.argument))};
      else if(body==='blicks') row.sdk={value:nativeBlicks(raw,this.phase.argument).toString()};
      else if(body==='trackMixer') {
        const mixer=api.mixer(raw);row.sdk={mixer:mixer.toString(),expected:raw.add(fields.trackMixer).toString(),
          mute:api.mute(raw),solo:api.solo(raw),gainDecibel:api.gain(mixer),pan:api.pan(mixer)};
      } else row.sdk={pitchOffset:api.pitch(raw),blickOffset:api.time(raw).toString()};
    } catch(error) {row.error=String(error);}
    rows.push(row);
  }
});
rpc.exports={arm(body,label,tempoCount,meterCount,argument) {if(pending) throw Error('Unconsumed phase');pending={body,label,tempoCount,meterCount,argument};rows=[];},
  take() {pending=null;const result=rows;rows=[];return result;},
  identity() {return {host:host.path,adapter:adapter.path,guiThreads:gui};}};
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--owned-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be new below captures")
    out.mkdir(parents=True)
    source_path = ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp"
    source = json.loads(source_path.read_bytes().rstrip(b"\0"))
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "tool_sha256": sha(Path(__file__)),
              "source_sha256": sha(source_path), "checks": [], "calls": [], "phases": [], "fixtures": [],
              "limits": ["Load/read experiments only; no setters/undo/audio or arbitrary pointer/thread-safety proof.",
                         "Independent piecewise tempo integration; inverse floating conversion allows one blick rounding error."]}
    session = script = process = restore = None
    need_restore = False
    handles, messages = set(), []

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def check(label, actual, expected, tolerance=None):
        passed = abs(actual - expected) <= tolerance if tolerance is not None else actual == expected
        report["checks"].append({"path": label, "actual": actual, "expected": expected, "tolerance": tolerance, "passed": passed})
        if not passed:
            raise RuntimeError(label)

    def compare(label, actual, expected):
        if isinstance(actual, dict) and isinstance(expected, dict):
            check(label + ".keys", sorted(actual), sorted(expected))
            for key in expected: compare(label + "." + key, actual[key], expected[key])
        elif isinstance(actual, list) and isinstance(expected, list):
            check(label + ".length", len(actual), len(expected))
            for i, (a, e) in enumerate(zip(actual, expected)): compare(label + "/" + str(i), a, e)
        else:
            check(label, actual, expected, 1e-9 if type(expected) is float else None)

    getters = set("getProject getNumTracks getTrack getNumGroups getMixer getGroupReference getTimeAxis getPitchOffset getTimeOffset isMuted isSolo getGainDecibel getPan getAllTempoMarks getAllMeasureMarks getTempoMarkAt getMeasureMarkAt getMeasureMarkAtBlick getSecondsFromBlick getBlickFromSeconds".split())

    def rpc(method, params=None, error=None):
        params = params or {}
        if method not in {"ui.open_project", "sv_get_project_info", "bridge.call", "bridge.free"} or (method == "bridge.call" and params["method"] not in getters):
            raise ValueError("Request not permitted")
        row = {"request": {"jsonrpc": "2.0", "id": len(report["calls"]) + 1, "method": method, "params": params}}
        report["calls"].append(row)
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=60 if method == "ui.open_project" else 8)
        try:
            conn.request("POST", "/", json.dumps(row["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame["id"] != row["request"]["id"]:
                raise RuntimeError("Invalid transport response")
            if error is not None:
                check("expected stale handle", frame.get("error", {}).get("code"), error)
                return frame
            if "error" in frame: raise RuntimeError(frame)
            if method == "ui.open_project": handles.clear()
            if method == "bridge.free": handles.discard(params["handle"])
            return frame["result"]
        except Exception as exc:
            row["failure"] = repr(exc)
            raise
        finally:
            conn.close()
            save()

    def call(method, handle=None, args=None):
        return rpc("bridge.call", {"method": method, "args": args or [], **({"handle": handle} if handle is not None else {})})

    def obj(method, handle=None, args=None):
        result = call(method, handle, args)["__handle__"]
        handles.add(result)
        return result

    def free(handle):
        rpc("bridge.free", {"handle": handle})

    def observe(body, label, invoke, data, argument=None):
        script.exports_sync.arm(body, label, len(data["time"]["tempo"]), len(data["time"]["meter"]), argument)
        value = invoke()
        rows = script.exports_sync.take()
        report["phases"].append({"label": label, "events": rows})
        save()
        check(label + ".one observation", len(rows), 1)
        row = rows[0]
        check(label + ".no instrumentation error", row.get("error"), None)
        check(label + ".GUI", row["tid"] in report["identity"]["guiThreads"], True)
        return value, row["sdk"]

    def read_case(name, data):
        project = obj("getProject")
        check(name + ".tracks", call("getNumTracks", project), len(data["tracks"]))
        axis, pointer = observe("projectAxis", name + "/axis", lambda: obj("getTimeAxis", project), data)
        check(name + ".embedded axis", pointer["axis"], pointer["expected"])
        tempos, meters = tempo_marks(data["time"]), meter_marks(data["time"])
        for kind, body, method, expected in (("tempo", "allTempos", "getAllTempoMarks", tempos), ("meter", "allMeters", "getAllMeasureMarks", meters)):
            wire, sdk = observe(body, name + "/" + kind, lambda: call(method, axis), data)
            compare(name + ".official." + kind, wire, expected if kind == "tempo" else [meter_wire(m) for m in expected])
            check(name + ".origin", sdk["origin"], data["time"]["startTimeSeconds"], 1e-9)
            for k, marks in (("tempo", tempos), ("meter", meters)):
                position = "position" if k == "tempo" else "positionBlick"
                expected_storage = [{**m, position: str(m[position])} for m in marks]
                expected_c = copy.deepcopy(expected_storage)
                if k == "tempo":
                    for mark in expected_c: del mark["positionSeconds"]
                compare(name + ".C." + body + "." + k, [r["value"] for r in sdk[k + "s"]], expected_c)
                check(name + ".C.results", [r["rc"] for r in sdk[k + "s"]], [0] * len(expected_c))
                observed = sdk["storage"][k + "s"]
                if k == "meter": observed = [{key: value for key, value in m.items() if key != "flags"} for m in observed]
                compare(name + ".storage." + body + "." + k, observed, expected_storage)
                bounds = sdk[k + "Bounds"]
                for test, rc in (("negative", -3), ("onePast", -7), ("nullAxis", -3)):
                    compare(name + ".C.boundary." + body + k + test, bounds[test],
                        {"index": -1 if test == "negative" else (len(marks) if test == "onePast" else 0), "rc": rc, "unchanged": True})
                check(name + ".C.nullOut." + body + k, bounds["nullOut"], -3)
        for kind, marks, method, key in (("tempo", tempos, "getTempoMarkAt", "position"), ("meter", meters, "getMeasureMarkAtBlick", "positionBlick")):
            queries = sorted({-1, 0, *[m[key] + d for m in marks for d in (-1, 0, 1)], marks[-1][key] + 4 * BLICK})
            for query in queries:
                expected = next((m for m in reversed(marks) if m[key] <= query), marks[0])
                compare(name + ".at." + kind + str(query), call(method, axis, [query]), expected if kind == "tempo" else meter_wire(expected))
                seconds = seconds_at(data["time"], query)
                value, sdk = observe("seconds", name + "/seconds/" + kind + str(query), lambda: call("getSecondsFromBlick", axis, [query]), data, query)
                check(name + ".seconds." + str(query), value, seconds, 1e-9)
                check(name + ".native.seconds." + str(query), sdk["value"], seconds, 1e-9)
                value, sdk = observe("blicks", name + "/blicks/" + kind + str(query), lambda: call("getBlickFromSeconds", axis, [seconds]), data, seconds)
                check(name + ".inverse." + str(query), value, query, 1)
                check(name + ".native.inverse." + str(query), int(sdk["value"]), query, 1)
        for query in sorted({-1, *[m["index"] + d for m in meters for d in (-1, 0, 1)], meters[-1]["index"] + 3}):
            expected = next((m for m in reversed(meters) if m["index"] <= query), meters[0])
            compare(name + ".measure." + str(query), call("getMeasureMarkAt", axis, [query]), meter_wire(expected))
        for i, track_data in enumerate(data["tracks"]):
            track = obj("getTrack", project, [i + 1])
            mixer, sdk = observe("trackMixer", name + "/track/" + str(i), lambda: obj("getMixer", track), data)
            check(name + ".embedded mixer", sdk["mixer"], sdk["expected"])
            expected_mixer = track_data["mixer"]
            keys = ("mute", "solo", "gainDecibel", "pan")
            compare(name + ".C.mixer." + str(i), {k: sdk[k] for k in keys}, {k: expected_mixer[k] for k in keys})
            for key, getter in (("mute", "isMuted"), ("solo", "isSolo"), ("gainDecibel", "getGainDecibel"), ("pan", "getPan")):
                compare(name + ".official.mixer." + str(i) + key, call(getter, mixer), expected_mixer[key])
            refs = [track_data["mainRef"], *track_data["groups"]]
            check(name + ".reference count", call("getNumGroups", track), len(refs))
            for index, expected_ref in enumerate(refs):
                ref = obj("getGroupReference", track, [index + 1])
                value, sdk = observe("refPitch", name + "/track/" + str(i) + "/ref/" + str(index), lambda: call("getPitchOffset", ref), data)
                compare(name + ".official.pitch", value, expected_ref["pitchOffset"])
                compare(name + ".C.ref", sdk, {"pitchOffset": expected_ref["pitchOffset"], "blickOffset": str(expected_ref["blickOffset"])})
                compare(name + ".official.time", call("getTimeOffset", ref), expected_ref["blickOffset"])
                compare(name + ".official.refMute", call("isMuted", ref), expected_ref["mute"])
                free(ref)
            free(mixer)
            free(track)
        free(axis)
        free(project)
        print(json.dumps({"case": name, "calls": len(report["calls"]), "checks": len(report["checks"])}), flush=True)

    try:
        report["before"] = snapshot()
        owned_path = args.owned_report.resolve()
        check("ownership path", owned_path.is_relative_to(ROOT / "captures"), True)
        owned = json.loads(owned_path.read_text(encoding="utf-8"))
        check("exact owned host", [report["before"], args.pid, owned["status"], owned["creation_flags"]],
            [owned["after"], owned["new_pid"], "deployed_and_open_readback_passed", "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"])
        process = Process(args.pid)
        check("adapter hash", sha(process.path.with_name("dwmapi.dll")), sha(ROOT / "adapter/dwmapi.dll"))
        check("owned adapter", sha(process.path.with_name("dwmapi.dll")), owned["installed_after_sha256"])
        restore = Path(owned["fixture"]["copy"]).resolve()
        check("source ownership baseline", report["source_sha256"], owned["fixture"]["sha256"])
        check("restore copy", restore.is_relative_to(ROOT / "captures") and sha(restore) == report["source_sha256"], True)
        check("loaded owned sample", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), str(restore))
        report.update(ownership={"path": str(owned_path), "sha256": sha(owned_path)},
            restore={"path": str(restore), "sha256": sha(restore)}, adapter_sha256=owned["installed_after_sha256"])
        (out / "source-copy.svp").write_bytes(source_path.read_bytes())
        for name, data in fixtures(source):
            path = out / (name + ".svp")
            path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            changes = differences(source, data)
            allowed = r"/(time/(tempo|meter|startTimeSeconds)|tracks/\d+/(mixer/(gainDecibel|pan|mute|solo)|(mainRef|groups/\d+)/(pitchOffset|mute)))($|/)"
            check(name + ".only scoped changes", all(re.match(allowed, d["path"]) for d in changes), True)
            report["fixtures"].append({"name": name, "path": str(path), "sha256": sha(path), "changes": changes})
        static = ROOT / "captures/revalidation-20261018/scalar-boundary-v1/static-v1"
        evidence = {}
        for path in sorted(static.glob("*.json")):
            row = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(row, dict) or "bytes_hex" not in row: continue
            check(path.stem + ".static bytes", row["bytes_equal_flat_rva"], True)
            evidence[path.stem] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        for name in ("secondsCore", "blicksCore"):
            row = json.loads((static.parent / "conversion-v1" / (name + ".json")).read_text(encoding="utf-8"))
            check(name + ".static bytes", row["bytes_equal_flat_rva"], True)
            evidence[name] = {"va": row["va"], "end": row["end_va"], "hex": row["bytes_hex"]}
        layout = (ROOT / "sdk/backend/live/sv_layout.h").read_text(encoding="utf-8")
        macros = {"projectTD": "SV_TD_PROJECT", "origin": "SV_TA_FIELD_START_SECONDS", "axisTD": "SV_TD_TIMEAXIS", "trackTD": "SV_TD_TRACK", "refTD": "SV_TD_GROUP_REF", "nestedTD": "SV_TD_NESTED_OBJECT",
            "projectAxis": "SV_PROJECT_FIELD_TIMEAXIS", "trackMixer": "SV_TRACK_FIELD_MIXER",
            "tempoArray": "SV_TA_FIELD_TEMPO_ARRAY", "meterArray": "SV_TA_FIELD_METER_ARRAY"}
        fields = {key: int(re.search(r"^#define[ \t]+" + macro + r"[ \t]+(0x[0-9a-fA-F]+)", layout, re.M)[1], 16)
            for key, macro in macros.items()}
        fields = {k: hex(v) if k.endswith("TD") else v for k, v in fields.items()}
        javascript = JAVASCRIPT.replace("EVIDENCE", json.dumps(evidence)).replace("GUITHREADS", json.dumps(window_threads(args.pid))).replace("FIELDS", json.dumps(fields)).replace("ADAPTERPATH", json.dumps(str(process.path.with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        (out / "tool.py").write_bytes(Path(__file__).read_bytes())
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        report["identity"] = script.exports_sync.identity()
        read_case("sample", source)
        for fixture in report["fixtures"]:
            check("identity before load", snapshot(), report["before"])
            need_restore = True
            rpc("ui.open_project", {"path": Path(fixture["path"]).as_posix()})
            check("derived fixture loaded", str(Path(rpc("sv_get_project_info")["fileName"]).resolve()), fixture["path"])
            read_case(fixture["name"], json.loads(Path(fixture["path"]).read_text(encoding="utf-8")))
        check("messages", messages, [])
        report["status"] = "reads_passed_restore_pending"
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        raise
    finally:
        for label, cleanup in (("unload", script.unload if script else None), ("detach", session.detach if session else None)):
            if cleanup:
                try: cleanup()
                except Exception as exc: report.setdefault("cleanup_failures", []).append({"stage": label, "failure": repr(exc)})
        if need_restore:
            try:
                check("identity before restore", snapshot(), report["before"])
                loaded = str(Path(rpc("sv_get_project_info")["fileName"]).resolve())
                check("owned fixture before restore", loaded in {f["path"] for f in report["fixtures"]} | {str(restore)}, True)
                stale = obj("getProject")
                rpc("ui.open_project", {"path": restore.as_posix()})
                rpc("bridge.call", {"handle": stale, "method": "getNumTracks", "args": []}, error=-32004)
                info = rpc("sv_get_project_info")
                check("restored info", [str(Path(info["fileName"]).resolve()), info["trackCount"]], [str(restore), len(source["tracks"])])
                alive, code = process.state(10000)
                check("host survival10s", [alive, code], [True, None])
                report["restored_info"] = info
                if report["status"] == "reads_passed_restore_pending": report["status"] = "reads_and_restore_passed"
            except Exception as exc:
                report.update(status="restore_failed", restore_failure=repr(exc))
        if handles:
            try:
                check("identity before handle release", snapshot(), report["before"])
                for handle in list(handles): free(handle)
            except Exception as exc:
                report.setdefault("cleanup_failures", []).append({"stage": "handles", "failure": repr(exc)})
        if report.get("cleanup_failures"): report["status"] = "cleanup_failed"
        report.update(after=snapshot(), source_after_sha256=sha(source_path), messages=messages)
        if report["after"] != report.get("before"): report["status"] = "identity_changed"
        if sha(source_path) != report["source_sha256"] or (restore and sha(restore) != report["source_sha256"]): report["status"] = "fixture_bytes_changed"
        for fixture in report["fixtures"]:
            if sha(Path(fixture["path"])) != fixture["sha256"]: report["status"] = "fixture_bytes_changed"
        save()
        if process: process.close()
        print(json.dumps({"status": report["status"], "calls": len(report["calls"]), "checks": len(report["checks"])}), flush=True)
    return 0 if report["status"] == "reads_and_restore_passed" else 1




if __name__ == "__main__":
    raise SystemExit(main())
