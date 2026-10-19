"""Bounded read-only RPCs with native Var retain/release observations.

Frida hooks observe the verified fixed-base host functions. No native calls
are made by Frida, no model writes, input simulation or process restarts.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot


def window_threads(pid):
    """Read top-level window ownership without interacting with any window."""
    user = ctypes.WinDLL("user32", use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.EnumWindows.restype = wintypes.BOOL
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowThreadProcessId.restype = wintypes.DWORD
    threads = set()

    @callback_type
    def collect(window, unused):
        owner = wintypes.DWORD()
        tid = user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            threads.add(tid)
        return True

    if not user.EnumWindows(collect, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    if not threads:
        raise RuntimeError("Target has no top-level window thread")
    return sorted(threads)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    reads.FIXTURE = args.fixture.resolve()
    out = (reads.ROOT / args.out).resolve()
    if out.exists() or not out.is_relative_to(reads.ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    reads.GETTERS |= {"getParameter", "getType", "getAllPoints", "getSelection", "getCurrentTrack"}
    reads.RPC_READS |= {"bridge.root"}
    audit = reads.Audit(out)
    audit.require_adapter_match = True
    audit.report["tool_sha256"] = reads.sha(Path(__file__))
    audit.report["client_sha256"] = reads.sha(Path(reads.__file__))
    audit.report["limits"].append("Selected native value lifetimes only; not a process-wide leak, handle-generation or mutation proof.")
    session = script = None
    handles = []
    messages = []
    trace = []
    failures = []
    try:
        audit.run(False)
        if snapshot()["pid"] != args.pid:
            raise RuntimeError("Listener differs from explicit PID")
        gui_threads = window_threads(args.pid)
        audit.report["window_thread_ids"] = gui_threads
        root = reads.ROOT / "captures/revalidation-20261018/curve-sdk-v1"
        evidence = {
            "copy": root / "var-lifetime-static/copy_ref.json",
            "release": root / "var-lifetime-static/cleanup_ref.json",
            "stringRelease": root / "ownership-v1/static-confirmation-v2/string_cleanup.json",
            "arrayDelete": root / "ownership-v1/destructors/array_delete.json",
            "wrapperDelete": root / "ownership-v1/destructors/wrapper_delete.json",
        }
        targets = {}
        for label, path in evidence.items():
            item = json.loads(path.read_text(encoding="utf-8"))
            if not item["bytes_equal_flat_rva"]:
                raise RuntimeError("Static input mismatch")
            targets[label] = {"va": item["va"], "hex": item["bytes_hex"]}
        javascript = r"""
const targets = TARGETS;
const host = Process.enumerateModules().find(m => m.name.toLowerCase() === 'synthv-studio.exe');
const adapter = Process.enumerateModules().find(m => m.path.toLowerCase() === ADAPTERPATH.toLowerCase());
if (!host || host.base.toString() !== '0x140000000' || !adapter) throw Error('Wrong module identity');
let label = null, events = [], dropped = 0;
const active = new Map();
function emit(e) { if (events.length < 4096) events.push(e); else dropped++; }
function inAdapter(address) { return address.compare(adapter.base) >= 0 && address.compare(adapter.base.add(adapter.size)) < 0; }
// Compare the COMPLETE captured function before any instrumentation patch.
for (const [kind,t] of Object.entries(targets)) {
  const actual = Array.from(new Uint8Array(ptr(t.va).readByteArray(t.hex.length/2)))
    .map(v => v.toString(16).padStart(2,'0')).join('');
  if (actual !== t.hex) throw Error('Live function bytes differ: ' + kind);
}
for (const [kind,t] of Object.entries(targets)) {
  Interceptor.attach(ptr(t.va), {
    onEnter(args) {
      const tid = Process.getCurrentThreadId(), depth = active.get(tid) || 0;
      this.record = !!label && (depth > 0 || inAdapter(this.returnAddress));
      if (!this.record) return;
      this.tid = tid; active.set(tid, depth+1);
      const e = {kind, phase:'enter', label, tid, depth, caller:this.returnAddress.toString()};
      try {
        this.raw = (kind === 'copy' ? args[1] : args[0]).readPointer();
        if (kind === 'arrayDelete' || kind === 'wrapperDelete') this.raw = args[0];
        e.raw = this.raw.toString();
        this.refs = this.raw.isNull() ? null :
          (kind === 'stringRelease' ? this.raw.sub(16) : this.raw.add(8)).readS32();
        e.refs = this.refs;
        this.out = args[0];
        if (kind === 'copy' || kind === 'release' || kind === 'stringRelease')
          e.valueSlot = (kind === 'copy' ? args[1] : args[0]).toString();
      } catch(err) { e.error = String(err); }
      emit(e);
    },
    onLeave() {
      if (!this.record) return;
      const e = {kind, phase:'leave', label, tid:this.tid};
      try {
        if (kind === 'copy') { e.raw = this.out.readPointer().toString(); e.refs = this.raw.isNull() ? null : this.raw.add(8).readS32(); }
        // Never read an allocation after its last-reference destructor/free.
        if (kind === 'release' && this.refs > 1) e.refs = this.raw.add(8).readS32();
      } catch(err) { e.error = String(err); }
      emit(e); active.set(this.tid, (active.get(this.tid)||1)-1);
    }
  });
}
rpc.exports = {
  arm(value) { label = value; },
  pull() { label = null; const result = {events,dropped}; events=[]; dropped=0; return result; },
  identity() { return {host:host.path,base:host.base.toString(),adapter:adapter.path}; }
};
""".replace("TARGETS", json.dumps(targets)).replace(
            "ADAPTERPATH", json.dumps(str(Path(audit.report["before"]["path"]).with_name("dwmapi.dll"))))
        (out / "probe.js").write_text(javascript, encoding="utf-8")
        session = frida.attach(args.pid)
        script = session.create_script(javascript)
        script.on("message", lambda message, data: messages.append(message))
        script.load()
        audit.report["instrumented_modules"] = script.exports_sync.identity()
        audit.report["static_evidence"] = {k: {"path": str(p), "sha256": reads.sha(p)} for k,p in evidence.items()}

        def observed(label, function):
            script.exports_sync.arm(label)
            try:
                return function()
            finally:
                events = script.exports_sync.pull()
                trace.append({"operation": label, **events})

        project = observed("getProject", lambda: audit.obj("getProject"))
        handles.append(project)
        # Cover one saved nonempty curve independently selected from the file.
        fixture = json.loads(reads.FIXTURE.read_bytes().rstrip(b"\0"))
        group_index, group, kind, curve = next(
            (i, g, k, c) for i,g in enumerate(fixture["library"])
            for k,c in g["parameters"].items() if c["points"])
        gh = observed("getNoteGroup", lambda: audit.obj("getNoteGroup", project, [group_index+1]))
        handles.append(gh)
        ah = observed("getParameter", lambda: audit.obj("getParameter", gh, [kind]))
        handles.append(ah)
        actual = observed("getType", lambda: audit.call("getType", ah))
        audit.check("nativeLifetime.curve.type", actual, kind)
        points = curve["points"]
        for iteration in range(3):
            actual = observed(f"getAllPoints[{iteration}]", lambda: audit.call("getAllPoints", ah))
            audit.check(f"nativeLifetime.points[{iteration}].count", len(actual), len(points)//2)
            for i,p in enumerate(actual):
                audit.check(f"nativeLifetime.points[{iteration}][{i}].blick", p[0], points[2*i])
                audit.check(f"nativeLifetime.points[{iteration}][{i}].value", p[1], points[2*i+1], 1e-6)
        for h in reversed(handles.copy()):
            observed(f"free[{h}]", lambda h=h: audit.free(h))
            handles.remove(h)
        roots = observed("root", lambda: audit.request("bridge.root"))
        audit.check("root.keys", sorted(roots), ["arrangement", "mainEditor", "playback", "project"])
        # Wire class names must resolve the catalog's bare-method namespace.
        # The old root override labels omit "View"; the catalog takes precedence.
        for key, type_name in (("project", "Project"), ("arrangement", "ArrangementView"),
                               ("mainEditor", "MainEditorView"), ("playback", "PlaybackControl")):
            value = roots[key]
            audit.check("root."+key+".type", value["__type__"], type_name)
            if type(value["__handle__"]) is not int:
                raise RuntimeError("Root did not return an integer handle")
            handles.append(value["__handle__"])
        audit.check("root.project.trackCount", audit.call("getNumTracks", roots["project"]["__handle__"]), len(fixture["tracks"]))
        for key, type_name in (("arrangement", "ArrangementSelectionState"),
                               ("mainEditor", "TrackInnerSelectionState")):
            selection = observed(key+".getSelection", lambda key=key: audit.call("getSelection", roots[key]["__handle__"]))
            audit.check("root."+key+".selectionType", selection["__type__"], type_name)
            handles.append(selection["__handle__"])
        track = observed("mainEditor.getCurrentTrack", lambda: audit.call("getCurrentTrack", roots["mainEditor"]["__handle__"]))
        handles.append(track["__handle__"])
        audit.check("root.mainEditor.trackInFile", audit.call("getName", track["__handle__"]) in {t["name"] for t in fixture["tracks"]}, True)
        for h in reversed(handles.copy()):
            observed(f"free[{h}]", lambda h=h: audit.free(h))
            handles.remove(h)
        for operation in trace:
            if operation["dropped"]:
                failures.append("Trace overflow")
            failures.extend(e["error"] for e in operation["events"] if "error" in e)
            entries = [e for e in operation["events"] if e["phase"] == "enter"]
            name = operation["operation"]
            audit.check(name+".windowThread", all(e["tid"] in gui_threads for e in entries), True)
            stacks = {}
            transitions = 0
            for e in operation["events"]:
                stack = stacks.setdefault(e["tid"], [])
                if e["phase"] == "enter":
                    stack.append(e)
                    continue
                if not stack:
                    failures.append("Unpaired leave: " + name)
                    continue
                entry = stack.pop()
                if entry["kind"] != e["kind"]:
                    failures.append("Unbalanced native trace: " + name)
                if e["kind"] == "copy" and entry.get("refs") is not None:
                    audit.check(f"{name}.transition[{transitions}].retain", e.get("refs"), entry["refs"]+1)
                    transitions += 1
                if e["kind"] == "release" and entry.get("refs", 0) > 1:
                    audit.check(f"{name}.transition[{transitions}].release", e.get("refs"), entry["refs"]-1)
                    transitions += 1
            if any(stacks.values()):
                failures.append("Unpaired enter: " + name)
            if name in ("getProject", "getNoteGroup", "getParameter"):
                audit.check(name+".retainObserved", any(e["kind"] == "copy" and e["refs"] >= 1 for e in entries), True)
                audit.check(name+".ownedResultReleased", any(e["kind"] == "release" and e["depth"] == 0 and e["refs"] >= 2 for e in entries), True)
            if name.startswith("getAllPoints["):
                audit.check(name+".outerArrayDeleted", any(e["kind"] == "arrayDelete" and e["refs"] == 0 for e in entries), True)
            if name.startswith("free["):
                audit.check(name+".lastReferenceReleased", any(e["kind"] == "release" and e["refs"] == 1 for e in entries), True)
                audit.check(name+".wrapperDeleted", any(e["kind"] == "wrapperDelete" for e in entries), True)
            if name == "getType":
                audit.check(name+".stringReleased", any(e["kind"] == "stringRelease" and e["depth"] == 0 for e in entries), True)
        if messages:
            failures.append("Unexpected Frida messages/errors")
        audit.report["status"] = "passed" if not failures and all(c["passed"] for c in audit.report["checks"]) else "failed"
    except Exception as exc:
        audit.report.update(status="failed", failure=repr(exc))
        raise
    finally:
        for h in reversed(handles):
            try:
                audit.free(h)
            except Exception as exc:
                failures.append("Handle cleanup: " + repr(exc))
        if script is not None:
            script.unload()
        if session is not None:
            session.detach()
        (out / "trace.json").write_text(json.dumps({"operations":trace,"failures":failures,"messages":messages},indent=2)+"\n",encoding="utf-8")
        audit.report["after"] = snapshot()
        audit.report["fixture_after_sha256"] = reads.sha(reads.FIXTURE)
        if audit.report.get("before") != audit.report["after"] or audit.report.get("fixture",{}).get("sha256") != reads.sha(reads.FIXTURE):
            audit.report["status"] = "identity_or_fixture_changed"
        if failures:
            audit.report["status"] = "failed"
        audit.save()
        audit.log.close()
        print(json.dumps({"status":audit.report["status"],"calls":audit.report["calls"],
                          "events":sum(len(o["events"]) for o in trace)}))
    return 0 if audit.report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
