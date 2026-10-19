"""Capture actual Note transaction bracket and attribute pending guard."""
from pathlib import Path
import json
from annotate_lock_imports_ida import identity,sha

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[]}
    for label,va in (('prepare',0x140C109B0),('commit',0x140C104F0),('setter',0x140BBA3B0),('getter',0x140BBE350),
                     ('noteCtor',0x140BEACD0),('noteAssign',0x140BE9440),('timeChanged',0x140BE9180)):
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        p=out/(label+'.json');p.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),
               'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        r['functions'].append({'label':label,'path':str(p),'sha256':sha(p)})
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    return {'functions':len(r['functions']),'out':str(out)}
