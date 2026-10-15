#!/usr/bin/env python3
"""Dump the raw Project C++ object layout from the live host.

Chain: env (vtable 0x1415974a0) -> env+8 document -> document+0x2718 project.
Dumps project bytes and hunts for (a) the file-name string, (b) std::vector-like
pointer pairs whose element count matches the project's track count."""
import sys
import time

import frida

JS = r"""
const ENV_VT = ptr('0x1415974a0');

function q(p) { try { return p.readPointer(); } catch (e) { return null; } }
function heapish(p) { return p && !p.isNull() && p.compare(ptr('0x10000')) > 0 && p.compare(ptr('0x141000000')) < 0; }
function readStr(p, max) {
  try { return p.readUtf8String(max || 96); } catch (e) { return null; }
}

function findEnv() {
  const ranges = Process.enumerateRanges('rw-');
  for (const r of ranges) {
    if (r.size > 0x8000000) continue;
    try {
      const res = Memory.scanSync(r.base, r.size, ENV_VT.toMatchPattern());
      if (res.length) return res[0].address;
    } catch (e) {}
  }
  return null;
}

const out = {};
const env = findEnv();
if (!env) { out.error = 'no env'; send(out); }
else {
  out.env = env.toString();
  const doc = q(env.add(8));
  out.doc = doc ? doc.toString() : null;
  if (heapish(doc)) {
    const proj = q(doc.add(0x2718));
    out.project = proj ? proj.toString() : null;
    if (heapish(proj)) {
      const dump = [];
      for (let off = 0; off < 0x200; off += 8) {
        const v = q(proj.add(off));
        dump.push({ off: off, raw: proj.add(off).readU64().toString(16),
                    asPtr: (heapish(v) ? v.toString() : null),
                    str: (heapish(v) ? (readStr(v) || readStr(v, 64)) : null) });
      }
      out.projectDump = dump;
      out.projectVt = q(proj).toString();
    }
  }
}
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
    script.on("message", lambda m, d: result.update(m.get("payload") or {}))
    script.load()
    time.sleep(8)
    session.detach()
    if result.get("error"):
        print(result); return
    print("env=%s doc=%s project=%s vt=%s" % (result.get("env"), result.get("doc"), result.get("project"), result.get("projectVt")))
    for e in result.get("projectDump", []):
        tag = ""
        if e["asPtr"]: tag = " ptr=%s" % e["asPtr"]
        if e["str"] and len(e["str"]) > 2 and e["str"].isprintable(): tag += ' str="%s"' % e["str"][:60]
        print("+0x%03x %016s%s" % (e["off"], e["raw"], tag))

if __name__ == "__main__":
    main()
