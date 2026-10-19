"""Capture scale setter, parsers, closure and notification routing."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[],'data':[]}
    for label,va in (('setter',0x140BB1460),('getter',0x140BB1A60),('closure',0x140B8CB70),('typeParser',0x140C54DD0),
                     ('rootParser',0x140C54C40),('typeNormalizer',0x140F39110),('route',0x140D9B120),('dispatch',0x140D99CE0)):
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        p=out/(label+'.json');p.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        r['functions'].append({'label':label,'path':str(p),'sha256':sha(p)})
    for va,size in ((0x141599628,24),(0x14159DC40,24)):
        code=db.bytes.get_bytes_at(va,size);assert code==raw[va-0x140000000:va-0x140000000+size];r['data'].append({'va':hex(va),'bytes_hex':code.hex()})
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(r['functions']),'data':len(r['data'])}
