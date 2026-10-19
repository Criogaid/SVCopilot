"""Capture selected arithmetic capsules and owning functions via IDA MCP."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    index={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[],'capsules':[],'data':[]}
    for label,va in (('setAttributes',0x140BBA3B0),('attributeBuilder',0x140BCCCE0)):
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        path=out/(label+'.json');path.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        index['functions'].append({'label':label,'path':str(path),'sha256':sha(path)})
    for label,va,end in (('position',0x140BBB44F,0x140BBB460),('activity',0x140BBB591,0x140BBB5A2),('strength',0x140BBB6D9,0x140BBB6EC)):
        code=db.bytes.get_bytes_at(va,end-va);assert code==raw[va-0x140000000:end-0x140000000]
        index['capsules'].append({'label':label,'va':hex(va),'end_va':hex(end),'bytes_hex':code.hex()})
    for va,size in ((0x1415EC6B0,16),(0x1415EB1B8,4),(0x1415EC0E8,4)):
        code=db.bytes.get_bytes_at(va,size);assert code==raw[va-0x140000000:va-0x140000000+size]
        index['data'].append({'va':hex(va),'bytes_hex':code.hex()})
    (out/'index.json').write_text(json.dumps(index,indent=2)+'\n',encoding='utf-8');return {'functions':2,'capsules':3,'data':3}
