"""Capture cosine dispatch, normal curve loader and exact mode text parser."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-modes-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'evaluateCore':0x140BE4CD0,'cosineKernel':0x140A2C280,'parseMode':0x140BE2D80,'curveLoad':0x140C39440,'modeGetter':0x140BB8D50}
    capture_functions(db,out/'functions',targets,{})
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Static mode parse/load, evaluator cosine, no direct kernel call. Loaded byte gates exclude mutable CPU dispatch DATA.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
