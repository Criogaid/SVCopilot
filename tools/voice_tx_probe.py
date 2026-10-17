#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Trace the official per-track voice-database change chain in Synthesizer V.

Attaches Frida to synthv-studio.exe and hooks the host transaction chain:
  - host_ref_set_database_desc  0x140C0F490  (ref, strings[7], undoFlag)
  - host_ref_resolve_database   0x140C13070  (ref, out[7])   [counted, not logged]
  - NoteGroupReference_setVoice 0x140bab510  (full implementation, __rust)
  - its only static caller       0x140b8db40
  - NoteGroup_prepareUndo        0x140c109b0
  - NoteGroup_commitUndo         0x140c104f0
  - Project_newUndoRecord_native 0x140d9a9f0

Events buffer in-process (no filesystem writes from the injected script, so no
host-cwd path traps) and are pulled via rpc.exports when the stop flag appears.

Usage:
  python -X utf8 tools/voice_tx_probe.py --pid 38852 --out captures/voice-tx-probe.json
  # then: touch captures/voice-tx-probe.stop ; python reads it and writes --out
"""
import argparse
import json
import os
import sys
import time

import frida

JS = r"""
'use strict';
const log = [];
const counter = {};
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }
function readStr(p, max){
  // Slot may be: raw char* | pointer-to-char* | JUCE String({refcount,text*} at +8).
  const tryS = function(b){ try {
    if (!b || b.isNull() || b.compare(ptr('0x10000')) <= 0) return null;
    const bytes = new Uint8Array(b.readByteArray(max || 64));
    let out = '';
    for (let k = 0; k < bytes.length; k++) {
      if (bytes[k] === 0) break;             // C-string terminator
      if (bytes[k] < 0x20 || bytes[k] > 0x7e) return null;  // printable ASCII only
      out += String.fromCharCode(bytes[k]);
    }
    return out.length >= 1 ? out : null;
    return null;
  } catch(e){ return null; } };
  try {
    let s = tryS(p);
    if (s) return s;
    s = tryS(rp(p));
    if (s) return s;
    // JUCE StringValue: [std::atomic<int> refCount][CharType text[] inline].
    const sv = rp(p);
    if (sv) {
      s = tryS(sv.add(8));
      if (s) return s;
      s = tryS(sv.add(4));
      if (s) return s;
    }
    return null;
  } catch(e){ return null; }
}
function bump(name){ counter[name] = (counter[name]||0)+1; }
function push(ev){ if (log.length < %(cap)d) log.push(ev); }
function hook(va, name, strn){
  Interceptor.attach(ptr(va), {
    onEnter(a){
      bump(name);
      if (log.length >= %(cap)d) return;
      const ev = {name:name, rcx:a[0].toString(), rdx:a[1].toString(), r8:a[2].toString(),
                  tid: Process.getCurrentThreadId()};
      if (strn > 0){
        try {
          ev.slots = [];
          ev.strings = [];
          for (let i=0;i<strn;i++){
            const slot=a[1].add(i*8);
            try { ev.slots.push('0x'+slot.readU64().toString(16)); } catch(e){ ev.slots.push(null); }
            ev.strings.push(readStr(slot));
          }
        } catch(e){}
        try { ev.undoFlag = a[2].toInt32(); } catch(e){}
      }
      push(ev);
    }
  });
}
// The getter fires continuously from UI background repaints; count only.
Interceptor.attach(ptr('0x140C13070'), {
  onEnter(a){ bump('ref_resolve_database'); }
});
hook('0x140C0F490',  'ref_set_database_desc', 7);
hook('0x140bab510',  'setVoice', 0);
hook('0x140b8db40',  'setVoice_caller', 0);
hook('0x140c109b0',  'prepareUndo', 0);
hook('0x140c104f0',  'commitUndo', 0);
hook('0x140d9a9f0',  'newUndoRecord', 0);
rpc.exports = { pull: function(){ const l = log.slice(); log.length = 0; return l; },
                counts: function(){ return counter; } };
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stop", default="captures/voice-tx-probe.stop")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--cap", type=int, default=2000)
    args = ap.parse_args()

    session = frida.attach(args.pid)
    script = session.create_script(JS % {"cap": args.cap})
    script.load()
    print("[*] hooks armed; stop flag:", args.stop, flush=True)

    deadline = time.time() + args.timeout
    while True:
        if os.path.exists(args.stop):
            break
        if time.time() > deadline:
            break
        time.sleep(0.4)

    try:
        os.remove(args.stop)
    except OSError:
        pass
    events = script.exports_sync.pull()
    counts = script.exports_sync.counts()
    try:
        session.detach()
    except Exception:
        pass
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"pid": args.pid, "event_count": len(events),
                   "counts": counts, "events": events}, f,
                  ensure_ascii=False, indent=1)
    print(f"[*] done: {len(events)} events, counts={counts} -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())