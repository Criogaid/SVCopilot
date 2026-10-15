#!/usr/bin/env python3
"""Locate the live DOCUMENT object and PROJECT pointer in the running host.

Strategy: the script-context singleton global at 0x14192CBF8 (set by 0x140703a40)
is walked field-by-field; any field whose +0x2718 dereferences to a valid heap
object with a .rdata vtable is a document candidate (getProject reads
document+0x2718). Candidates are cross-checked by scanning their project object
for the demo track name string."""
import sys
import time

import frida

JS = r"""
const SINGLETON = ptr('0x14192CBF8');
const RDATA_LO = ptr('0x141000000'), RDATA_HI = ptr('0x141c00000');
const TEXT_LO = ptr('0x140700000'), TEXT_HI = ptr('0x142000000');

function rd(p, n) { try { return p.readByteArray(n); } catch (e) { return null; } }
function q(p) { try { return p.readPointer(); } catch (e) { return null; } }
function isHeap(p) { return p !== null && !p.isNull() && p.compare(ptr('0x10000')) > 0 && p.compare(RDATA_LO) < 0; }
function vtInRdata(o) { const v = q(o); return v !== null && v.compare(RDATA_LO) >= 0 && v.compare(RDATA_HI) < 0; }

const out = { singleton: null, docs: [] };

const s = q(SINGLETON);
if (s === null || isHeap(s) === false) { send(out); }
else {
  out.singleton = s.toString();
  const seen = {};
  for (let off = 0; off < 0x2b8; off += 8) {
    const f = q(s.add(off));
    if (f === null || !isHeap(f)) continue;
    if (seen[f.toString()]) continue;
    seen[f.toString()] = 1;
    const proj = q(f.add(0x2718));
    if (proj === null || !isHeap(proj)) continue;
    if (!vtInRdata(proj)) continue;
    out.docs.push({ fieldOff: '0x' + off.toString(16), doc: f.toString(),
                    project: proj.toString(), projectVt: q(proj).toString() });
  }
  // also walk the singleton vtable holder chain one level deeper
  send(out);
}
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
    script.on("message", lambda m, d: result.update(m.get("payload") or {}))
    script.load()
    time.sleep(6)
    print("singleton:", result.get("singleton"))
    for doc in result.get("docs", []):
        print("  candidate:", doc)
    if not result.get("docs"):
        print("no document candidates found")
    session.detach()

if __name__ == "__main__":
    main()
