"""Append independently verified factory/collection facts; save via MCP."""
import json
import textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_pitch_control_mutations_ida import ROOT,BATCH,METHODS,CORES

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    evidence=[]
    for rel,status in (('static-replay-v2/report.json','passed_pitch_control_factory_and_mutation_static'),
                       ('reads-replay-v3/report.json','passed_raw_pitch_control_factory_reads'),
                       ('replay-v1/report.json','passed_raw_pitch_control_collections_and_history')):
        path=BATCH/rel;r=json.loads(path.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(path),'sha256':sha(path)})
    selected={name.replace('.','_'):va for name,(_,va) in METHODS.items()}
    selected.update({k:CORES[k] for k in ('factoryDispatch','curveCtor','envWrap','handleDtor','memoryManaged','addCore','removeCore','prepare','commit')})
    rows=[];raw=image.read_bytes()
    for label,va in selected.items():
        path=BATCH/'static-v1/functions'/(label+'.json');r=json.loads(path.read_bytes());b=bytes.fromhex(r['bytes_hex'])
        assert db.bytes.get_bytes_at(va,len(b))==b==raw[va-0x140000000:va-0x140000000+len(b)]
        if '_set' in label or label in ('prepare','commit'):
            fact='STATIC ONLY. Point/Curve setter validates typed parent Group+2C0, preparesC0E180/commitsC0DE30 using child counter2C4/flag2C9 and clone+58. Not Note C109B0/C104F0. Position converts int64; pitch float32; setPoints clears tree BEFORE per-pair validation, so malformed errors may leave partial mutation. No setter/pending live proof.'
        else:
            fact='STATIC+SCOPED INDIRECT LIVE Point/Curve factories and collection operations. SV.create BODY accepts argc1..2; inherited bridge catalogue arity2 wrongly rejects1 (arity-gap-v1), unresolved. Point alloc96 inline ctor, Curve112/BEC860, pos/pitch0, flag4C0, id50 monotonic, clone580, NestedObject+8/provider0. Native wrapper handle dtor conditionally deletes still-managed target using strong/weak ownership; no direct destructor or raw-model write in diagnostic. Add C124E0 consumes detached complete pointer, returns index+env base; remove C0E240 deletes original after recording action. GUI owned wrapper release after add preserves parent target/provider nonzero; reacquire after undo/removal, never read stale child. LIVE2 factory-read plus2add/2remove,4undo/4redo,4 native transactions, source/copy and full captured model/history restored. Cleanup calls/10s survival, not per-free tracing.'
        note=('RV20261019 build131585 pitch-control-mutations-v1: '+fact+' Evidence static-v1/static-replay-v2(89),reads-live-v2/reads-replay-v3(266),live-v1/replay-v1(402). PID64904/FILETIME134368799652264756. No complete validation, observer/audio, arbitrary lifetime or full CRUD proof.')
        note=textwrap.fill(note,width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip()
        rows.append({'va':hex(va),'before':before,'after':after,'evidence':str(path),'sha256':sha(path)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    path=out/'annotations.json';rows=json.loads(path.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(path),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
