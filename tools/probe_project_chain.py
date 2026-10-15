#!/usr/bin/env python3
"""Live-probe the running host: locate our self-made script env, the document object
and the real project pointer (document+0x2718), and compare with the legacy
0x14192F2B0 chain used by sv_get_current_project."""
import sys

import frida

JS = r"""
const ENV_VT = ptr('0x1415974a0');
const LEGACY = ptr('0x14192F2B0');

function readable(p, n) {
  try { p.readByteArray(n || 8); return true; } catch (e) { return false; }
}

function scanForEnv() {
  // scan committed rw regions for the lua env vtable pointer
  const ranges = Process.enumerateRanges('rw-');
  const hits = [];
  for (const r of ranges) {
    if (r.size > 0x8000000) continue;
    try {
      const res = Memory.scanSync(r.base, r.size, ENV_VT.toMatchPattern());
      for (const m of res) {
        const env = m.address;
        const doc = env.add(8).readPointer();
        hits.push({ env: env, doc: doc });
      }
    } catch (e) { /* region gone */ }
    if (hits.length > 8) break;
  }
  return hits;
}

const out = { envs: [], legacy: null };

const envs = scanForEnv();
for (const e of envs) {
  const rec = { env: e.env.toString(), doc: e.doc.toString(), docValid: readable(e.doc, 0x2800) ? 'yes' : 'no' };
  if (rec.docValid === 'yes') {
    try {
      const proj = e.doc.add(0x2718).readPointer();
      rec.project_2718 = proj.toString();
      rec.projectValid = readable(proj, 0x40) ? 'yes' : 'no';
      if (rec.projectValid === 'yes') {
        rec.projectVt = proj.readPointer().toString();
      }
    } catch (err) { rec.project_2718 = 'unreadable'; }
  }
  out.envs.push(rec);
}

try {
  const a = LEGACY.readPointer();
  const rec = { p0: a.toString(), p0Valid: readable(a, 0x200) ? 'yes' : 'no' };
  if (rec.p0Valid === 'yes') {
    const b = a.add(0xA0).readPointer();
    rec.pA0 = b.toString(); rec.pA0Valid = readable(b, 0x200) ? 'yes' : 'no';
    if (rec.pA0Valid === 'yes') {
      const c = b.add(0x170).readPointer();
      rec.p170 = c.toString(); rec.p170Valid = readable(c, 0x40) ? 'yes' : 'no';
      if (rec.p170Valid === 'yes') rec.p170Vt = c.readPointer().toString();
    }
  }
  out.legacy = rec;
} catch (e) { out.legacy = { error: '' + e }; }

send(out);
"""

def main():
    pid = None
    for proc in frida.enumerate_devices()[0].enumerate_processes():
        if proc.name == "synthv-studio.exe":
            pid = proc.pid
            break
    if not pid:
        print("synthv-studio.exe not running")
        sys.exit(1)
    print("attaching to pid", pid)
    session = frida.attach(pid)
    script = session.create_script(JS)
    result = {}
    script.on("message", lambda m, d: result.update(m.get("payload") or {}))
    script.load()
    import time
    time.sleep(8)
    print("envs found:")
    for e in result.get("envs", []):
        print("  ", e)
    print("legacy chain:", result.get("legacy"))
    session.detach()


if __name__ == "__main__":
    main()
