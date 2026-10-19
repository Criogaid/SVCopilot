"""Capture Control/Note pending bracket contracts and canonical getters."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
from extract_pitch_control_mutations_ida import METHODS
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/pending-edit-v1'
def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'controlPrepare':0x140C0E180,'controlCommit':0x140C0DE30,'controlBegin':0x140C09650,
             'pointClone':ida_bytes.get_qword(0x14159CD30+0x58),'curveClone':ida_bytes.get_qword(0x14159CF00+0x58),
             'curveCtor':0x140BEC860,'pointCopyCtor':0x140BEC610,
             'notePrepare':0x140C109B0,'noteCommit':0x140C104F0}
    tables={0x14159CD30:12,0x14159CF00:12,0x14159CE40:4}
    names=['NoteGroup.getPitchControl','PitchControlPoint.getPosition','PitchControlPoint.getPitch','PitchControlCurve.getPosition','PitchControlCurve.getPitch','PitchControlCurve.getPoints']
    catalogue=json.loads((ROOT/'captures/thunk-tables.json').read_bytes())
    for name in names:
        table=int(catalogue[name],16);entry=ida_bytes.get_qword(table+16);tables[table]=3
        # Bodies are independently captured in the preceding read milestone;
        # retain exact body VAs here instead of relying on inherited IDA names.
        old=ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-v2/functions'/(name.replace('.','_')+'.json')
        targets[name.replace('.','_')]=int(json.loads(old.read_bytes())['va'],16)
        targets[name.replace('.','_')+'_closure']=entry
    for name,(table,body) in METHODS.items():
        if '.set' in name:targets[name.replace('.','_')]=body;tables[table]=3
    capture_functions(db,out/'functions',targets,tables)
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),
       'limits':['Static only; existing normal getter evidence does not prove pending states.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'tables':len(tables)}
