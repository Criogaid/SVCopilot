"""Capture actual editor grid construction and both RTTI identities through IDA."""
import json,struct
from pathlib import Path
from extract_note_resize_ida import ROOT,BATCH
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    capture_functions(db,out/'functions',{'editorGridOwner':0x140AA2680,'derivedGridCtor':0x140C8E290},{})
    ranges={}
    def take(va,n):
        b=ida_bytes.get_bytes(va,n);assert b==raw[va-0x140000000:va-0x140000000+n]
        ranges[hex(va)]={'va':hex(va),'bytes_hex':b.hex()};return b
    types=[]
    for vt in (0x14158DD58,0x1415A23C0):
        v=take(vt-8,48);col=int.from_bytes(v[:8],'little');cv=struct.unpack('<6I',take(col,24));assert cv[0]==1 and cv[5]+0x140000000==col
        td=0x140000000+cv[3];name=ida_bytes.get_strlit_contents(td+16,-1,0);take(td,16+len(name)+1)
        chd=0x140000000+cv[4];ch=struct.unpack('<4I',take(chd,16));ba=0x140000000+ch[3];bv=take(ba,4*ch[2]);bases=[]
        for i in range(ch[2]):
            at=0x140000000+int.from_bytes(bv[4*i:4*i+4],'little');b=take(at,28);bases.append({'va':hex(at),'type_descriptor':hex(0x140000000+int.from_bytes(b[:4],'little')),'mdisp':int.from_bytes(b[8:12],'little',signed=True)})
        types.append({'vtable':hex(vt),'col':hex(col),'type_descriptor':hex(td),'name':name.decode(),'bases':bases})
    r={'status':'captured_grid_identities','image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'types':types,'ranges':list(ranges.values())}
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'types':len(types),'ranges':len(ranges),'out':str(out)}
