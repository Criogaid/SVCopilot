"""Capture eight Var String slots and scale coercion/normalization consumers."""
import json
import struct
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/scale-coercions-v1'
TAGS=(('STRING',0x1415C3A50),('NUMBER',0x1415C0F80),('INT64',0x1415C39B0),('DOUBLE',0x1415C1000),
      ('BOOL',0x1415C3930),('VOID',0x1415C0CC0),('OBJECT',0x1415C38B0),('ARRAY',0x1415C0E50))
def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[],'tags':[]}
    functions=[('setter',0x140BB1460),('typeParser',0x140C54DD0),('rootParser',0x140C54C40),('normalizer',0x140F39110),('rootCompare',0x1407E7090)]
    for label,va in TAGS:
        code=db.bytes.get_bytes_at(va,112);assert code==raw[va-0x140000000:va-0x140000000+112]
        slot=struct.unpack_from('<Q',code,40)[0];r['tags'].append({'label':label,'va':hex(va),'bytes_hex':code.hex(),'string_slot':hex(slot)})
        functions.append((label+'String',slot))
    for label,va in functions:
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        p=out/(label+'.json');p.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        r['functions'].append({'label':label,'path':str(p),'sha256':sha(p)})
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(functions),'tags':len(TAGS)}
