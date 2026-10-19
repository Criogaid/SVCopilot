"""Capture selected tag conversions, dependencies and setter filter branches."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    index={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[],'data':[]}
    functions=(('setter',0x140BBA3B0),('numberDouble',0x1407FD570),('boolDouble',0x1407FD900),
               ('stringDouble',0x1407FD9E0),('voidDouble',0x1407880E0),('numberBool',0x1407FD5E0),
               ('stringBool',0x1407FDA20),('numberString',0x1407FD580),('voidString',0x1407FD480),
               ('nullObject',0x140709A90),('parseDouble',0x140804DE0),('formatInt',0x140F0D3F0),('stringFromSpan',0x1407FCED0),
               ('allocateThunk',0x1409E5C38))
    for label,va in functions:
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        path=out/(label+'.json');path.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        index['functions'].append({'label':label,'path':str(path),'sha256':sha(path)})
    for va,size in ((0x1415C0F80,112),(0x1415C3930,112),(0x1415C3A50,112),(0x1415C0CC0,112),
                    (0x1415EB590,8),(0x1418AD770,24),(0x141596508,5),(0x1415976E4,4)):
        code=db.bytes.get_bytes_at(va,size);assert code==raw[va-0x140000000:va-0x140000000+size]
        index['data'].append({'va':hex(va),'bytes_hex':code.hex()})
    (out/'index.json').write_text(json.dumps(index,indent=2)+'\n',encoding='utf-8');return {'functions':len(index['functions']),'data':len(index['data'])}
