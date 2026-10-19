"""Capture actual Note resize callers before choosing any native live call."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-selection-resize-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'uiPrepareA':0x140D08860,'uiPrepareB':0x140D17CD0,'uiPrepareC':0x140D18400,
             'preferenceObject':0x140703A40,'preferenceBool':0x140707410,'move':0x140BFA7F0,
             'prepare':0x140BFAE90,'commit':0x140BFAD20,'resizeController':0x140BF7150,
             'resize':0x140BFA2C0,'snap':0x140C8D830,'automaticGrid':0x140C8CE90,
             'uiResize':0x140D17BB0}
    capture_functions(db,out/'functions',targets,{})
    raw=image.read_bytes();descriptors=[]
    for va in (0x141365FF8,0x141366010):
        b=ida_bytes.get_bytes(va,24);assert b==raw[va-0x140000000:va-0x140000000+24];strings=[]
        for offset in (0,8):
            at=int.from_bytes(b[offset:offset+8],'little');text=ida_bytes.get_strlit_contents(at,-1,0);assert text and len(text)<256;assert raw[at-0x140000000:at-0x140000000+len(text)+1]==text+b'\0';strings.append({'va':hex(at),'bytes_hex':(text+b'\0').hex(),'text':text.decode('utf-8')})
        descriptors.append({'va':hex(va),'bytes_hex':b.hex(),'strings':strings,'default_bool':b[16]})
    (out/'descriptors.json').write_text(json.dumps(descriptors,indent=2)+'\n',encoding='utf-8')
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Discovery evidence only; no live call admission from inherited names or pseudocode.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
