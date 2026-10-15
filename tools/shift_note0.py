#!/usr/bin/env python3
"""Shift Singing Lead note[0] pitch by DELTA (default -24) via direct field write."""
import frida
import json
import sys
import time

JS_TMPL = r"""
const p=a=>{try{return a.readPointer();}catch(e){return null;}};
function u32(a){try{return a.readU32();}catch(e){return null;}}
const proj=p(p(p(ptr('0x14191CB80')).add(8)).add(0x28)).add(0x2718).readPointer();
const tr=p(p(proj.add(0xC0)).add(8));       /* track[1] = Singing Lead */
const ref0=p(p(tr.add(0x608)));             /* refArray -> ref[0] */
const g=p(ref0.add(0x200));
const arr=p(g.add(0x88));
const n0=p(arr);
const before=u32(n0.add(0x64));
n0.add(0x64).writeU32(before + %d);
send({before: before, after: u32(n0.add(0x64))});
"""


def main():
    delta = int(sys.argv[1]) if len(sys.argv) > 1 else -24
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    r = []
    sc = s.create_script(JS_TMPL % delta)
    sc.on("message", lambda m, d: r.append(m.get("payload")) if m.get("type") == "send"
          else print("ERR:", m.get("description")))
    sc.load()
    for _ in range(15):
        if r:
            break
        time.sleep(1)
    s.detach()
    print(r[0] if r else "no result")


if __name__ == "__main__":
    main()
