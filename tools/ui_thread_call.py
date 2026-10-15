#!/usr/bin/env python3
"""Decisive experiment: build a CallContext by hand and invoke the Note.setPitch
C business entry (0x140bbc310) ON THE HOST UI THREAD via the adapter RPC main-thread
dispatch (session.eval-free), using a Frida injected trampoline.

Steps:
  1. adapter RPC sv_add_notes ensures a real note exists
  2. Frida: hook the UI thread entry (adapter's main-thread dispatch) - we instead
     drive via SetTimer/PostMessage to run our code on UI thread:
     allocate a code stub? Too heavy. Instead: use the adapter's sv_run_on_main_thread
     through a NEW RPC? Simplest zero-code-change: Frida Interceptor on the adapter's
     dispatched callback... even simpler: run our call inside a windows hook via
     SetWindowsHookEx? Simplest reliable: attach and use Process.enumerateThreads +
     Interceptor to hijack a benign UI-thread function momentarily.

Actually simplest: the host itself pumps timer callbacks. We inject a one-shot call
by attaching to DwmFlush (called by UI thread of DWM windows) — no.

PRAGMATIC: the adapter already owns a UI-thread dispatcher. We add the call as an
RPC method (sv_call_method) in the adapter source — but the goal here is only to
validate the calling convention BEFORE writing adapter code. So: use Frida to call
the entry from a Windows APC queued to the UI thread (QueueUserAPC targets threads
in alertable wait - the UI thread IS alertable during MsgWaitForObjects).
"""
import frida
import json
import sys
import time
import socket


def rpc(method, params=None, timeout=15):
    s = socket.create_connection(("127.0.0.1", 28765), timeout=timeout)
    s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode())
    buf = b""
    s.settimeout(timeout)
    try:
        while True:
            b = s.recv(65536)
            if not b:
                break
            buf += b
            if b"}" in buf:
                break
    except Exception:
        pass
    s.close()
    return json.loads(buf.decode(errors="replace").split("\r\n\r\n")[-1])


JS = r"""
function rp(p){try{return p.readPointer();}catch(e){return null;}}
// UI thread id: from the main JUCE window
const FindW = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('FindWindowW'), 'pointer', ['pointer','pointer']);
const GetTid = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetWindowThreadProcessId'), 'uint32', ['pointer','pointer']);
let uiTid = null;

function findUIThread() {
  // enumerate top windows, pick JUCE class containing the app
  const Enum = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('EnumWindows'), 'int', ['pointer','pointer']);
  const cb = new NativeCallback(function (hwnd, l) {
    const cls = Memory.alloc(64);
    const GetCls = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetClassNameW'), 'int', ['pointer','pointer','int']);
    GetCls(hwnd, cls, 32);
    const name = cls.readUtf16String();
    if (name && name.indexOf('JUCE') >= 0 && uiTid === null) {
      uiTid = GetTid(hwnd, ptr(0));
    }
    return 1;
  }, 'int', ['pointer','pointer']);
  Enum(cb, ptr(0));
  return uiTid;
}

rpc.exports = {
  probe: function () {
    const tid = findUIThread();
    return { uiTid: tid };
  },
  callOnUI: function (fnPtrJson) {
    // queue an APC that calls fn(ptr) on the UI thread; wait for completion via sentinel
    const fn = ptr(fnPtrJson);
    const done = Memory.alloc(4); done.writeS32(0);
    const result = Memory.alloc(8);
    const APC = new NativeFunction(Process.getModuleByName('kernel32.dll').getExportByName('QueueUserAPC'), 'uint32', ['pointer','uint32','pointer']);
    const ctx = {fn: fn, done: done, result: result};
    const ctxBox = Memory.alloc(24);
    ctxBox.writePointer(fn); ctxBox.add(8).writePointer(done); ctxBox.add(16).writePointer(result);
    const apcFn = new NativeCallback(function (param) {
      const box = ptr(param);
      const f = new NativeFunction(box.readPointer(), 'pointer', ['pointer']);
      box.add(16).readPointer().writePointer(f(ptr(0)));
      box.add(8).readS32? null : null;
      // mark done
      box.add(8).writeS32(1);
    }, 'void', ['pointer']);
    globalThis.keepApcFn = apcFn;
    const r = APC(apcFn, uiTid, ctxBox);
    // wait for done (UI thread must enter alertable wait; it does during message pump idle)
    const t0 = Date.now();
    while (done.readS32() === 0 && Date.now() - t0 < 5000) {
      Thread.sleep(0.02);
    }
    return {queued: r, done: done.readS32(), result: result.readPointer().toString()};
  }
};
"""


def main():
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    sc = s.create_script(JS)
    msgs = []
    sc.on("message", lambda m, d: msgs.append(m))
    sc.load()
    print("[*] UI thread:", sc.exports_sync.probe())

    # Step 1: create a note through the adapter RPC (works today)
    r = rpc("sv_add_notes", {"trackIndex": 0, "notes": [
        {"onset": 0, "duration": 352800000, "pitch": 60, "lyrics": "ta"},
    ]})
    print("[*] add note:", r)
    time.sleep(0.5)

    # Step 2: build the setPitch call ON THE UI THREAD. The 'fn' receives ptr(0);
    # it must itself resolve doc->project->track0->maingroup->note0 and call the C entry.
    FN = r"""
    (function(){
      // trampoline source: we instead register this logic via a Frida NativeCallback
      // -- see below; callOnUI's ctxBox carries a real fn pointer.
      return 0;
    })
    """
    # Actually we need a native fn pointer. Create it as NativeCallback in the script:
    js2 = r"""
    globalThis.uiCallResults = [];
    rpc.exports.makeSetPitch = function (targetPitch) {
      const trampoline = new NativeCallback(function (unused) {
        function rp(p){try{return p.readPointer();}catch(e){return null;}}
        const doc = rp(rp(rp(ptr('0x14191CB80'))).add(8)).add(0x28);
        const proj = rp(doc?doc.add(0x2718):ptr(0));
        const t0 = proj? rp(rp(proj.add(0xC0))):null;
        if (!t0) return ptr('0xDEAD0001');
        const fnGetRef = new NativeFunction(ptr('0x140c0dac0'), 'pointer', ['pointer']);
        const ref = fnGetRef(t0);
        if (!ref) return ptr('0xDEAD0002');
        const fnGetTarget = new NativeFunction(ptr('0x140bcbf20'), 'pointer', ['pointer']);
        const grp = fnGetTarget(ref);
        if (!grp) return ptr('0xDEAD0003');
        const n = grp.add(0x94).readS32();
        if (n < 1) return ptr('0xDEAD0004');
        const note0 = rp(rp(grp.add(0x88)));
        // build CallContext {wrapper, argv, nargs=1, misc}
        // wrapper: reuse the GROUP wrapper? NO - self must be the NOTE wrapper.
        // FOR THIS FIRST EXPERIMENT: read pitch directly to prove UI-thread resolution works.
        const pitch = note0.add(0x64).readS32();
        globalThis.uiCallResults.push({n:n, note0:note0.toString(), pitch:pitch});
        return note0;
      }, 'pointer', ['pointer']);
      globalThis.keepTrampoline = trampoline;
      return trampoline.toString();
    };
    rpc.exports.results = function () { return globalThis.uiCallResults; };
    """
    sc2 = s.create_script(js2)
    sc2.on("message", lambda m, d: msgs.append(m))
    sc2.load()
    fnp = sc2.exports_sync.make_set_pitch(75)
    print("[*] trampoline fn:", fnp)
    print("[*] callOnUI:", sc.exports_sync.call_on_ui(fnp))
    print("[*] results:", sc2.exports_sync.results())
    s.detach()


if __name__ == "__main__":
    main()
