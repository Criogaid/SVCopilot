#!/usr/bin/env python3
"""One-shot live discovery of the Project object and its stable global anchor.

With a project open in the host:
  1. locate the track-name string and its holder field (inside the track object)
  2. probe holder-deltas to find the track base (recognised by a .rdata vtable)
  3. find the project's track-vector slot pointing at the track base
  4. find the object holding that vector (the Project), dump its head
  5. scan host .data/.bss globals for pointers to the Project / its holder chain
"""
import json
import sys
import time

import frida

JS = r"""
const TRACK_NAME_HEX = '41564552204149203220e4b8bbe594b1e8bda8';  // 'AVER AI 2 主唱轨' UTF-8
const GLOBAL_LO = ptr('0x1418a0000'), GLOBAL_HI = ptr('0x141a00000');

function ranges(kind) { return Process.enumerateRanges(kind || 'rw-'); }
function scan(pat, cap) {
  const hits = [];
  for (const r of ranges()) {
    if (r.size > 0x10000000) continue;
    try {
      for (const m of Memory.scanSync(r.base, r.size, pat)) {
        hits.push(m.address);
        if (hits.length >= (cap || 24)) return hits;
      }
    } catch (e) {}
  }
  return hits;
}
function scanPtr(val, cap) { return scan(val.toMatchPattern(), cap); }
function heapish(p) { return p.compare(ptr('0x10000')) > 0 && p.compare(ptr('0x140000000')) < 0; }
function imageRdata(p) { return p.compare(ptr('0x141000000')) >= 0 && p.compare(ptr('0x141c00000')) < 0; }
function q(p) { try { return p.readPointer(); } catch (e) { return null; } }

setTimeout(function () {
  const out = {};
  // 1. string + holder
  const strs = scan(TRACK_NAME_HEX, 16);
  out.strings = strs.map(p => p.toString());
  const holders = [];
  for (const sh of strs.slice(0, 4)) {
    // juce-style strings: the owning field points at the buffer HEADER (chars at +0x10)
    for (const delta of [0x10, 8, 0]) {
      for (const p of scanPtr(sh.sub(delta), 12)) {
        if (heapish(p) && p.compare(sh) !== 0) holders.push(p);
      }
    }
  }
  out.nameHolders = holders.map(p => p.toString());
  if (!holders.length) { send(out); return; }

  // 2. track base: holder-delta with a .rdata vtable right above
  const nameField = holders[0];
  let trackBase = null, trackVt = null;
  const trackCandidates = [];
  for (let d = 0; d <= 0x100; d += 8) {
    const cand = nameField.sub(d);
    const v = q(cand);
    if (v && imageRdata(v)) {
      trackCandidates.push({ base: cand.toString(), vt: v.toString(), nameOff: d });
      if (!trackBase) { trackBase = cand; trackVt = v; }
    }
  }
  out.trackCandidates = trackCandidates;
  if (!trackBase) { send(out); return; }

  // 3. vector slot pointing at the track base
  const vecSlots = scanPtr(trackBase, 12).filter(heapish);
  out.vecSlots = vecSlots.map(p => p.toString());
  if (!vecSlots.length) { send(out); return; }

  // 4. object holding the vector: scan pointers to slot-anchored buffer starts
  const projFields = [];
  for (const slot of vecSlots.slice(0, 3)) {
    const page = slot.and(ptr('0xffffffffffffff80'));
    for (let back = 0; back <= 0x400; back += 8) {
      const vstart = slot.sub(back);
      for (const p of scanPtr(vstart, 6)) {
        if (heapish(p)) projFields.push({ field: p.toString(), vecStart: vstart.toString(), back: back });
      }
    }
  }
  out.projFields = projFields;
  if (!projFields.length) { send(out); return; }

  // 5. project object dump + globals pointing to the project region
  const projField = ptr(projFields[0].field);
  const projBase = projField;  // conservative: the field lives inside the project
  out.projHead = [];
  for (let off = -0x40; off < 0x120; off += 8) {
    let raw = null;
    try { raw = a.readU64(); } catch (e) {}
    const v = q(a);
    let isPtr = false, isVt = null;
    if (v && (heapish(v) || imageRdata(v))) isPtr = true;
    if (v && imageRdata(v)) {
      const vv = q(v);
      if (vv && vv.compare(ptr('0x141000000')) >= 0 && vv.compare(ptr('0x142000000')) < 0) isVt = vv.toString();
    }
    out.projHead.push({
      off: off,
      raw: raw === null ? null : raw.toString(16),
      ptr: isPtr ? v.toString() : null,
      vt: isVt
    });
  }
  // globals scan: .data/.bss qwords pointing into the project's page neighborhood
  const globalsHit = [];
  for (const gr of ranges('rw-')) {
    if (gr.base.compare(GLOBAL_LO) < 0 || gr.base.compare(GLOBAL_HI) >= 0) continue;
    try {
      for (let off = 0; off < gr.size; off += 8) {
        const a = gr.base.add(off);
        const v = q(a);
        if (v && heapish(v) && v.compare(projBase.and(ptr('0xfffffffffffff000'))) >= 0 &&
            v.compare(projBase.and(ptr('0xfffffffffffff000')).add(0x2000)) < 0) {
          globalsHit.push({ global: a.toString(), pointsTo: v.toString() });
          if (globalsHit.length > 30) break;
        }
      }
    } catch (e) {}
    if (globalsHit.length > 30) break;
  }
  out.globalsNearProject = globalsHit;
  send(out);
}, 0);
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
    script.on("message", lambda m, d: result.update(m.get("payload") or {}) if m.get("type") == "send" else print("ERR:", m.get("description")))
    script.load()
    for _ in range(90):
        if result:
            break
        time.sleep(2)
    session.detach()
    json.dump(result, open("captures/live-project-discovery.json", "w"), indent=1)
    print(json.dumps(result, indent=1)[:4000])

if __name__ == "__main__":
    main()
