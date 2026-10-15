#!/usr/bin/env python3
"""Locate the live Project object by content and dump its layout.

Chain: track-name string -> pointers to it (track object) -> pointers to the
track (project's track-vector storage) -> pointer pairs around it (the vector
inside the Project) -> dump the owning object."""
import sys
import time

import frida

JS = r"""
const HEAP_LO = ptr('0x10000'), IMAGE_LO = ptr('0x140000000');
const TRACK_NAME = 'AVER AI 2 主唱轨';

function ranges() { return Process.enumerateRanges('rw-'); }

function scanPattern(pat) {
  const hits = [];
  for (const r of ranges()) {
    if (r.size > 0x10000000) continue;
    try {
      for (const m of Memory.scanSync(r.base, r.size, pat)) {
        hits.push(m.address);
        if (hits.length > 40) return hits;
      }
    } catch (e) {}
  }
  return hits;
}

function scanQword(val) {
  const hits = [];
  for (const r of ranges()) {
    if (r.size > 0x10000000) continue;
    try {
      for (const m of Memory.scanSync(r.base, r.size, val.toMatchPattern())) {
        hits.push(m.address);
        if (hits.length > 40) return hits;
      }
    } catch (e) {}
  }
  return hits;
}

function heapish(p) { return p.compare(HEAP_LO) > 0 && p.compare(IMAGE_LO) < 0; }
function q(p) { try { return p.readPointer(); } catch (e) { return null; } }

const out = { steps: {} };

// 1. find the track name string (UTF-8 bytes, precomputed: Frida JS has no TextEncoder)
const hex = '41564552204149203220e4b8bbe594b1e8bda8';
const strHits = scanPattern(hex);
out.steps.strHits = strHits.map(p => p.toString());

// 2. find qwords pointing at the string
const owners = [];
for (const sh of strHits.slice(0, 6)) {
  for (const p of scanQword(sh)) {
    if (heapish(p)) owners.push({ at: p.toString(), strAddr: sh.toString() });
  }
}
out.steps.owners = owners.slice(0, 20);

// 3. owners likely = &track.nameField; take owner addresses minus small offsets as track bases,
//    then find qwords equal to each track base (vector slots elsewhere)
const trackPtrs = [];
for (const o of owners.slice(0, 8)) {
  const base = ptr(o.at);  // conservative: the pointer location itself is inside the track
  for (const p of scanQword(base)) {
    if (heapish(p)) trackPtrs.push({ vectorSlot: p.toString(), trackField: base.toString() });
  }
}
out.steps.trackPtrs = trackPtrs.slice(0, 20);

// 4. each vectorSlot lives in a heap vector buffer; find the object that POINTS to the
//    vector buffer's page start neighborhood: scan qwords equal to (slot & ~0xF) alignments
const projCandidates = [];
const seen = {};
for (const t of trackPtrs.slice(0, 8)) {
  for (let back = 0; back <= 0x40; back += 8) {
    const vecStart = ptr(t.vectorSlot).sub(back);
    for (const p of scanQword(vecStart)) {
      // p = address of a qword holding vecStart → likely project+off (vector begin field)
      if (heapish(p) && !seen[p.toString()]) {
        seen[p.toString()] = 1;
        projCandidates.push({ holderField: p.toString(), vecStart: vecStart.toString(), backOff: back });
      }
    }
  }
}
out.steps.projCandidates = projCandidates.slice(0, 30);
send(out);
"""

def main():
    pid = None
    for proc in frida.enumerate_devices()[0].enumerate_processes():
        if proc.name == "synthv-studio.exe":
            pid = proc.pid
            break
    if not pid:
        print("host not running"); sys.exit(1)
    session = frida.attach(pid)
    result = {}
    script = session.create_script(JS)
    script.on("message", lambda m, d: result.update(m.get("payload") or {}) if m.get("type") == "send" else print("SCRIPT ERROR:", m.get("description")))
    script.load()
    time.sleep(25)
    session.detach()
    st = result.get("steps", {})
    print("string hits:", st.get("strHits"))
    print("owners (ptr->string):", st.get("owners"))
    print("track ptrs (ptr->owner):", st.get("trackPtrs"))
    print("project candidates (ptr->vecStart):", st.get("projCandidates"))

if __name__ == "__main__":
    main()
