#!/usr/bin/env python3
"""Trace ALL engine calls on the host UI thread while the user performs one edit.

Usage:
  python -X utf8 tools/trace_engine.py <seconds>       # default 12s

Stalker follows the UI thread for the window; every CALL whose target lands in
the engine image range (0x140700000-0x141200000) is recorded (from -> to).
Output: captures/engine-trace-<ts>.json with sequence + histogram, so the real
write path (setter / undo / dirty-mark / notify chain) reveals itself."""
import json
import sys
import time

import frida

JS = r"""
const ENGINE_LO = ptr('0x140700000'), ENGINE_HI = ptr('0x141200000');
const calls = [];
let stalkedTid = null;

function inEngine(p) { return p.compare(ENGINE_LO) >= 0 && p.compare(ENGINE_HI) < 0; }

// find the UI thread: the one that owns the main window

// simpler: stalk ALL threads? too heavy. Use the thread of a known UI function:
// hooking GetWindowTextW etc. is intrusive; instead stalk the thread that calls
// the note-setter region. Fallback: stalk every thread except this one is heavy --
// so hook a common UI pump function once to learn the UI tid.
const GetMessageW = Process.getModuleByName('user32.dll').getExportByName('GetMessageW');
Interceptor.attach(GetMessageW, {
  onEnter: function (args) {
    if (stalkedTid === null) {
      stalkedTid = Process.getCurrentThreadId();
      send({uiThread: stalkedTid});
      Stalker.follow(Process.getCurrentThreadId(), {
        events: { call: true, ret: false, exec: false },
        onReceive: function (events) {
          const parsed = Stalker.parse(events, {annotate: false, stringify: false});
          for (let i = 0; i < parsed.length; i++) {
            const ev = parsed[i];
            if (ev[0] === 'call') {
              const to = ev[2];
              if (to.compare(ENGINE_LO) >= 0 && to.compare(ENGINE_HI) < 0) {
                if (calls.length < 200000) calls.push([ev[1].toString(), to.toString()]);
              }
            }
          }
        }
      });
    }
  }
});

rpc.exports = {
  stop: function () {
    if (stalkedTid !== null) Stalker.unfollow(stalkedTid);
    Stalker.flush();
    const hist = {};
    for (let i = 0; i < calls.length; i++) {
      const k = calls[i][1];
      hist[k] = (hist[k] || 0) + 1;
    }
    const seq = calls.slice(0, 4000);
    return { uiThread: stalkedTid, total: calls.length, seq: seq, hist: hist };
  }
};
"""


def main():
    secs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    script = session.create_script(JS)
    script.on("message", lambda m, d: print("[*]", m.get("payload")))
    script.load()
    print(f"tracing UI thread for {secs}s — DO THE EDIT NOW (drag one note)")
    time.sleep(secs)
    result = script.exports_sync.stop()
    out = f"captures/engine-trace-{int(time.time())}.json"
    json.dump(result, open(out, "w"))
    print(f"total engine calls captured: {result['total']}")
    print(f"wrote {out} (first 4000 in sequence + full histogram)")
    hist = sorted(result["hist"].items(), key=lambda kv: -kv[1])[:30]
    print("top targets:")
    for va, n in hist:
        print(f"  {va} x{n}")
    session.detach()


if __name__ == "__main__":
    main()
