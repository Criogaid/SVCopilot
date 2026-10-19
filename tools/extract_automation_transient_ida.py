"""Capture Automation staging, shifted working reads and official result paths."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-transient-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'stage':0x140BE1220,'shift':0x140BE0E70,'commit':0x140BE09F0,
             'stageCaller':0x140BF89A0,'shiftCaller':0x140BF5920,'commitCaller':0x140BF8410,
             'treeAssign':0x14076A290,'curveCtor':0x140BE39D0,'copyAll':0x140BE55B0,
             'rangeCore':0x140BE48C0,'evaluateCore':0x140BE4CD0,'getAll':0x140BB7C80,
             'getPoints':0x140BB8110,'pointAction':0x140C17830}
    capture_functions(db,out/'functions',targets,{})
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Static input/ownership/transaction and four-tree reads; inherited names are not proof. No host calls in extraction.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
