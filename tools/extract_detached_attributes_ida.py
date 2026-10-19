"""Capture factory defaults, detached notify disposal and attach/redo readers."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def capture(db,output):
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'functions':[],'data':[]}
    for label,va in (('noteCtor',0x140BEACD0),('getter',0x140BBE350),('setter',0x140BBA3B0),('notify',0x140BEA700),
                     ('route',0x140D9B120),('rootPath',0x140D9A550),('noteParent',0x140709A80),('detached',0x140D9B110),
                     ('factoryDispatch',0x140BCA890),('descriptorDelete',0x14070C290),('actionInsert',0x140C15E80),('noteAssign',0x140BE9440)):
        f=db.functions.get_at(va);assert f and f.start_ea==va and f.end_ea-va<32768
        code=db.bytes.get_bytes_at(va,f.end_ea-va);assert code==raw[va-0x140000000:f.end_ea-0x140000000]
        path=out/(label+'.json');path.write_text(json.dumps({'va':hex(va),'end_va':hex(f.end_ea),'bytes_hex':code.hex(),'disassembly':db.functions.get_disassembly(f)},indent=2)+'\n',encoding='utf-8')
        r['functions'].append({'label':label,'path':str(path),'sha256':sha(path)})
    for va,size in ((0x14159CCD0,72),(0x14159CC78,16),(0x1418AD770,24)):
        code=db.bytes.get_bytes_at(va,size);assert code==raw[va-0x140000000:va-0x140000000+size];r['data'].append({'va':hex(va),'bytes_hex':code.hex()})
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(r['functions']),'data':len(r['data'])}
