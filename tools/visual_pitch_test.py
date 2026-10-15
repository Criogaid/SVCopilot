#!/usr/bin/env python3
"""Visual refresh test: shift Singing Lead note[0] pitch +12 via a direct field
write (note+0x64, verified offset), report before/after. Refresh bracketing is
done via RPC (sv_new_undo_record + session finish) by the caller."""
import frida
import json
import time

JS = r"""
function p(a){try{return a.readPointer();}catch(e){return null;}}
function u32(a){try{return a.readU32();}catch(e){return null;}}
function h(x){return x&&!x.isNull()&&x.compare(ptr('0x10000'))>0&&x.compare(ptr('0x140000000'))<0;}
const hdr=p(ptr('0x14191CB80'));
const proj=p(p(hdr.add(8)).add(0x28)).add(0x2718).readPointer();
const tr=p(p(proj.add(0xC0)).add(8));      /* track[1] = Singing Lead */
const ref=p(tr.add(0x608));                 /* refArray */
const ref0=p(ref);                          /* ref[0] */
const g=p(ref0.add(0x200));                 /* group */
const cnt=u32(g.add(0x94));
const arr=p(g.add(0x88));
const n0=p(arr);
const before=u32(n0.add(0x64));
n0.add(0x64).writeU32(before+12);
const after=u32(n0.add(0x64));
send({track:'Singing Lead', note0:n0.toString(), count:cnt, before:before, after:after});
"""


def main():
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    s = frida.attach(pid)
    r = []
    sc = s.create_script(JS)
    sc.on("message", lambda m, d: r.append(m.get("payload")) if m.get("type") == "send"
          else print("ERR:", m.get("description")))
    sc.load()
    for _ in range(20):
        if r:
            break
        time.sleep(1)
    s.detach()
    print(json.dumps(r[0], indent=1) if r else "no result")


if __name__ == "__main__":
    main()
