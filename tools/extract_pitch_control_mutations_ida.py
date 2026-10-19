"""Capture pitch-control factory/ownership/CRUD ABIs through IDA MCP."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions
from annotate_lock_imports_ida import identity, sha

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-mutations-v1'
METHODS={
    'SV.create':(0x14159A9A8,0x140BCA680),
    'NoteGroup.addPitchControl':(0x14159BA48,0x140BB0000),
    'NoteGroup.removePitchControl':(0x141599708,0x140BAFD60),
    'PitchControlPoint.setPitch':(0x14159ADB8,0x140BB60A0),
    'PitchControlPoint.setPosition':(0x14159B3E0,0x140BB63E0),
    'PitchControlCurve.setPitch':(0x14159A1A0,0x140BB4BC0),
    'PitchControlCurve.setPosition':(0x141599180,0x140BB4F00),
    'PitchControlCurve.setPoints':(0x14159A618,0x140BB4180),
}
CORES={'factoryDispatch':0x140BCA890,'curveCtor':0x140BEC860,'envWrap':0x140BCE860,
       'handleCtor':0x14075F380,'handleRelease':0x14075F5A0,'handleDtor':0x14075F4D0,
       'handleControl':0x14075F8E0,'memoryManaged':0x140D9B110,
       'addCore':0x140C124E0,'removeCore':0x140C0E240,'prepare':0x140C0E180,'commit':0x140C0DE30}

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);targets={k.replace('.','_'):b for k,(_,b) in METHODS.items()}
    for k,(t,_) in METHODS.items():targets[k.replace('.','_')+'_closure']=ida_bytes.get_qword(t+16)
    targets.update(CORES)
    tables={t:3 for t,_ in METHODS.values()};tables.update({0x1415974A0:3,0x14159CDF0:4,0x14159CE40:4})
    capture_functions(db,out/'functions',targets,tables)
    r={'tool_sha256':sha(Path(__file__)),'input_sha256':sha(image),'idb_path':str(idb),
       'methods':{k:{'table':hex(t),'body':hex(b)} for k,(t,b) in METHODS.items()},
       'cores':{k:hex(v) for k,v in CORES.items()},'limits':['Static capture is not live ownership, undo, validation or observer proof.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'out':str(out),'functions':len(targets),'tables':len(tables)}
