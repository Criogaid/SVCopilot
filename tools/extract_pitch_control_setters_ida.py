"""Capture setter bodies and actual Var-array input ownership through IDA."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions
from annotate_lock_imports_ida import identity, sha
from extract_pitch_control_mutations_ida import METHODS
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-setters-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    targets={name.replace('.','_'):body for name,(_,body) in METHODS.items() if '_set' in name.replace('.','_')}
    tables={table:3 for name,(table,_) in METHODS.items() if '.set' in name}
    for table in tables:targets['closure'+hex(table)]=ida_bytes.get_qword(table+16)
    targets.update({'arrayGetElement':0x140733020,'arrayAccess':ida_bytes.get_qword(0x1415C0E50+0x40),
                    'arrayCopy':ida_bytes.get_qword(0x1415C0E50+0x60),'arrayCleanup':ida_bytes.get_qword(0x1415C0E50+0x58),
                    'prepare':0x140C0E180,'commit':0x140C0DE30})
    tables.update({0x1415C0E50:13,0x1415C6048:3})
    capture_functions(db,out/'functions',targets,tables)
    report={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),
            'targets':{k:hex(v) for k,v in targets.items()},'limits':['Static only; no live setter/ownership/undo proof.']}
    (out/'index.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return {'functions':len(targets),'tables':len(tables)}
