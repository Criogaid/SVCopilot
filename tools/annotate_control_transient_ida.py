"""Append scoped divergent-read evidence; never replace prior IDA comments."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_control_transient_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v2/report.json','passed_control_transient_static'),('replay-v1/report.json','passed_raw_control_transient_and_history')]:
        path=BATCH/rel;r=json.loads(path.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(path),'sha256':sha(path)})
    paths=[BATCH/'static-v1/functions'/(n+'.json') for n in ('pointTransform','curveTransform','uiTransform')]
    previous=ROOT/'captures/revalidation-20261018/pending-edit-v1/static-v2/functions'
    paths.extend(previous/(n+'.json') for n in ('controlPrepare','controlCommit','PitchControlPoint_getPosition','PitchControlPoint_getPitch','PitchControlCurve_getPosition','PitchControlCurve_getPitch'))
    raw=image.read_bytes();rows=[]
    for path in paths:
        r=json.loads(path.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        n=r['label']
        if n in ('pointTransform','curveTransform'):fact='Effective ignored-return(complete Control*,const float[6]); complete vtable slot12/byte60, not Nested secondary receiver. Snapshot+58 required. pos=truncate(m0*savedPos+m1*savedPitch+m2),pitch=float32(m3*savedPos+m4*savedPitch+m5). Curve rebuilds relative points from clone absolute coordinates minus new origin; host D9B120 notification. LIVE in two valid child brackets matrices[1,0,16,0,1,1] then[1,0,32,0,1,2] give saved+16/+1 then saved+32/+2 (not48/+3), same immutable snapshot. All208 Curve relative points preserved, commit1action each;4undo/2redo restore full captured sample/history. Finite translations only; no arbitrary transform/failed allocation or full UI controller admission.'
        elif n=='uiTransform':fact='STATIC caller establishes complete Control virtual slot byte60 and borrowed matrix pointer inRDX after snapshot preparation. This UI controller itself NOT live-invoked. Scoped diagnostic invokes only typed verified Point/Curve target within Group child prepare/commit; do not promote controller prerequisites or inherited decompiler signature to verified.'
        elif n in ('controlPrepare','controlCommit'):fact='Additional scoped LIVE nonempty child brackets:2prepare/2commit,4native transforms;Group2C4=0/1/1/1/0,2C0/deferred0,2C9 sampled0. Immutable real typed clone+58 while canonical values differ; actual official scalar getters follow canonical. Commit one actual action,4undo/2redo/clean reopen restore model and history. Valid attached indices/small translations only; no reorder/nesting/nonempty deferred collection proof.'
        else:fact='Additional scoped LIVE: official scalar getter reads typed canonical field40/48 while owned Control clone58 retains original file value. Both pending transforms exposed saved+16/+1 then saved+32/+2, snapshot getters original. Contrasts prior equal-value-only evidence; no Note getter semantics inference. Returned native owner cleanup and complete model/history restoration pass.'
        note=textwrap.fill('RV20261019 build131585 control-transient-v1: '+fact+' Evidence static-v1/static-replay-v2(58),live-v1(10native terminal/53RPC),replay-v1(331/16getter records). PID64984 FILETIME134368819959163195; no raw writes/hooks/public C writer. Observer/audio/per-free remain unproved.',width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'label':n,'before':before,'after':after,'evidence':str(path),'sha256':sha(path)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();notes=out/'annotations.json';rows=json.loads(notes.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(notes),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
