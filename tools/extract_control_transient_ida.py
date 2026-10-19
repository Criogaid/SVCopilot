"""Capture complete Control affine-transform implementations and real UI caller."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/control-transient-v1'

def capture(db,output):
    image,idb=identity(db);out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'pointTransform':0x140BEC420,'curveTransform':0x140BEBB80,'uiTransform':0x140D25290}
    capture_functions(db,out/'functions',targets,{0x14159CD30:13,0x14159CF00:13})
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),
       'limits':['Static only. Complete model receiver and six float32 coefficients; return ignored. No arbitrary matrix or controller admission.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    return {'functions':3,'tables':2,'out':str(out)}
