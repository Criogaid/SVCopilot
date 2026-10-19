"""Capture vector dispatch, integer element copy and real ARRAY tag access."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-vectors-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'get':0x140BB89A0,'getLinear':0x140BB85F0,'arrayElementCopy':0x140733020,
             'arrayAccess':ida_bytes.get_qword(0x1415C0E50+0x40),'arrayCleanup':ida_bytes.get_qword(0x1415C0E50+0x58),
             'integerCopy':ida_bytes.get_qword(0x1415C39B0+0x60),'integerCleanup':ida_bytes.get_qword(0x1415C39B0+0x58)}
    capture_functions(db,out/'functions',targets,{0x1415C0E50:13,0x1415C39B0:13})
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Static-only vector INT64 elements. Borrowed outer/input elements are never passed to cleanup as owners.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
