"""Capture official Automation range closure, core, numeric input and arrays."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-ranges-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'getPoints':0x140BB8110,'rangeCore':0x140BE48C0,'getAllPoints':0x140BB7C80,
             'rangeClosure':ida_bytes.get_qword(0x14159B258+16),'allClosure':ida_bytes.get_qword(0x14159A7E8+16),
             'int64Convert':ida_bytes.get_qword(0x1415C39B0+24)}
    capture_functions(db,out/'functions',targets,{0x14159B258:3,0x14159A7E8:3,0x1415C39B0:4})
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),
       'limits':['Static only; normal finite INT64 range queries, typed attached Automation. No arbitrary Var or overlay admission.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
