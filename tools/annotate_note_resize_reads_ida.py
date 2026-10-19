"""Append scoped grid/snap evidence and explicitly separate untested resize calls."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_note_resize_ida import ROOT,BATCH

FACTS={
0x140BFA2C0:'STATIC ONLY effective ignored-return(NoteSelection*,uint8 left DL,int32 pixels R8D,real grid R9,actual Ref fifth). Converts pixels/scale48 to int64, uses quarter/division5C/2 minimum, snapC8D830 and optional adjacent prepare/trim/notify. No resize invocation or duration/adjacent/undo proof in this batch.',
0x140BF7150:'STATIC ONLY actual controller passes NoteSelection=selection+38, int32 pixels, real grid and actual resolved Ref fifth. Return ignored. Not called in this batch.',
0x140D08860:'STATIC ONLY alternate UI path uses prepare flag1 then real editor+B8 grid. Flag1 clears canonical duration before copying originals; not synonymous with normal edge resize. No UI input simulated.',
0x140D17CD0:'STATIC ONLY normal edge setup stores edge byte770 then prepares NoteSelection with flag0. Distinct from alternate flag1 branch. No UI event invocation.',
0x140D17BB0:'STATIC ONLY normal UI resize constructs call-local BASE grid primary vptr14158DD58, same fields48/5C/61, then BFA2C0. Actual editor+B8 instead points to derived grid1415A23C0; base-vptr admission on that pointer was DISPROVED.',
0x140C8D830:'SCOPED LIVE int64(grid*,int64 value,int64 minimum,int64 base,uint8 left fifth).42 exact native results vs independent divmod nearest-grid oracle:6negative inputs,18left/15right minimum adjustments,24nonidentity results. Actual derived editor grid mode8/snap1 only. Disabled/FF01/odd-unit modes static only.',
0x140C8CE90:'SCOPED LIVE effective int32 division(grid*). Actual fixed8/positive double scale1.3307823129251702e-7 gives8, independent threshold5px arithmetic agrees. AutomaticFF01 uses10px and initial256; zero starts1 (distinct resize minimum fallback32), both static only.',
0x140703A40:'SCOPED LIVE noarg singleton getter returns same borrowed pointer as already-nonNULL slot14191CBF8. Diagnostic refuses missing slot; no initialization/persistence/lifetime proof.',
0x140707410:'SCOPED LIVE uint8 AL(preferences*,real24B descriptor*). Only original Editor placement/resizing descriptors yield1. Owns internal temporary String/Var cleanup. Observed values not behavioral corroboration; no setters/config/license enumeration.',
0x140AA2680:'STATIC actual editor owner constructs derived grid vptr1415A23C0 then stores grid into self+B8. Fields scale48/mode5C/snap61 share offset-zero base. Constructor not invoked by diagnostic.',
0x140C8E290:'STATIC derived grid constructor writes vptr1415A23C0 and scale48, mode5C via qword58, snap61. RTTI base at offset0 supports actual editor receiver, without casting synthetic objects.',
}
DATA={0x14158DD58:'STATIC local/base grid type DuF9UEUj0qsZMER; genuine primary COL; not actual editor primary vptr.',0x1415A23C0:'STATIC RTTI derived xsJQbpTtY3uUuGNq contains base DuF9UEUj0qsZMER at nonvirtual offset0. SCOPED LIVE actual editor+B8 primary vptr. read-live-v1/v2 reject base-only expectation before any snap.',0x141365FF8:'STATIC original24B descriptor: narrow Editor/overlaplessPlacementMode, byte default1 at16. SCOPED LIVE only query returnsAL1; no setter/persistence or placement behavior proof.',0x141366010:'STATIC original24B descriptor: narrow Editor/overlaplessResizingMode, byte default1 at16. SCOPED LIVE only query returnsAL1; no setter/persistence or resizing behavior proof.'}

def annotate(db,output):
    import ida_bytes
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v2/report.json','passed_note_resize_static'),('grid-static-replay-v1/report.json','passed_note_resize_grid_identity'),('read-replay-v1/report.json','passed_raw_note_resize_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    rows=[];raw=image.read_bytes()
    for kind,items in [('function',FACTS),('data',DATA)]:
        for va,fact in items.items():
            b=ida_bytes.get_bytes(va,8);assert b==raw[va-0x140000000:va-0x140000000+8]
            note='RV20261019 build131585 note-selection-resize-v1: '+fact+' Evidence static-v1(13functions/2targeted descriptors),grid-static-v1(2constructors/14RTTI ranges),static-replay-v2(85),grid-static-replay-v1(48),read-live-v3(4terminal/23RPC/405),read-replay-v1(213). PID64984/FILETIME134368819959163195 GUI10580. Whole sample/current/history0/0/session inactive commits62 preserved; no model mutation, Frida/hooks/input simulation/raw field writes. Full goal active.'
            before=(db.functions.get_comment(db.functions.get_at(va),repeatable=True) if kind=='function' else ida_bytes.get_cmt(va,True)) or '';after=before if note in before else (before+'\n'+note).strip();rows.append({'kind':kind,'va':hex(va),'before':before,'after':after,'bytes_hex':b.hex()})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        va=int(row['va'],16)
        if row['kind']=='function':assert db.functions.set_comment(db.functions.get_at(va),row['after'],repeatable=True)
        else:assert ida_bytes.set_cmt(va,row['after'],True)
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:
        va=int(row['va'],16);actual=db.functions.get_comment(db.functions.get_at(va),repeatable=True) if row['kind']=='function' else ida_bytes.get_cmt(va,True);assert actual==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
