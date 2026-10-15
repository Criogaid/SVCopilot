#!/usr/bin/env python3
"""Pin the group->notes array offset: verify [group+0x88] slots are note objects
(pitch@+0x64 sane, count matches [group+0x94]), and identify onset/duration fields."""
import frida
import json
import time

JS = r"""
function p(a){try{return a.readPointer();}catch(e){return null;}}
function u32(a){try{return a.readU32();}catch(e){return null;}}
function u64(a){try{return a.readU64();}catch(e){return null;}}
function h(x){return x&&!x.isNull()&&x.compare(ptr('0x10000'))>0&&x.compare(ptr('0x140000000'))<0;}
const out={};
const hdr=p(ptr('0x14191CB80'));
const proj=p(p(hdr.add(8)).add(0x28)).add(0x2718).readPointer();
const tarr=p(proj.add(0xC0));
const tr=p(tarr.add(8));                 // track[1] = Singing Lead (0-based C array)
const ref=p(p(tr.add(0x608)));            // refArray=[tr+0x608], ref0=[refArray]
const g=p(ref.add(0x200));
out.trackName_unknown=true;
const cnt=u32(g.add(0x94));
out.noteCount94=cnt;
const arr=p(g.add(0x88));
if(h(arr)){
  out.arr88=arr.toString();
  out.notes=[];
  for(let i=0;i<Math.min(cnt,8);i++){
    const n=p(arr.add(i*8));
    if(!h(n)){out.notes.push({i:i,bad:true});continue;}
    const rec={i:i,note:n.toString(),pitch:u32(n.add(0x64))};
    // candidate 64-bit fields for onset/duration
    rec.f58=u64(n.add(0x58)); rec.f60=u64(n.add(0x60));
    rec.f68=u64(n.add(0x68)); rec.f70=u64(n.add(0x70));
    rec.f78=u64(n.add(0x78)); rec.f80=u64(n.add(0x80));
    out.notes.push(rec);
  }
  // sanity: scan slots beyond count - should be null or garbage
  out.slotAfterCount=p(arr.add(cnt*8))!==null?String(u64(arr.add(cnt*8))):null;
}
send(out);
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
