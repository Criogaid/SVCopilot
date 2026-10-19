"""Append independently verified native transient Automation read facts."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_transient_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v1/report.json','passed_automation_transient_static'),('replay-v1/report.json','passed_raw_automation_transient_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    manifest=json.loads((BATCH/'static-v1/functions/index.json').read_bytes());raw=image.read_bytes();rows=[]
    for item in manifest['functions']:
        name=item['label'];p=BATCH/'static-v1/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        facts={
            'stage':'Effective ignored-return(curve*,borrowed16B{int64* data,int32 capacity,count}*). Caller retains buffer. Saves full working80 from base50, moves selected keys into60, clones original70. New native positive2/4 key header/data stay byte-identical. Existing keys only, not indices.',
            'shift':'Effective ignored-return(curve* RCX,int64 delta RDX,float delta XMM2). Rebuilds full working80 from base50 plus original70+delta and selected60. Two shifts+16/+0.125 then+32/+0.25 are relative to original, not accumulated. Native definition bounds exist; clamp/collision inputs not tested.',
            'commit':'Effective ignored-return(curve*). Constructs owning104B point action viaC17830, forwards virtual+38 perform; assigns working80->base50, clears60/70/80 and sends host descriptor D9B120. New actual history commit/undo/redo/undo passes count/cursor/stamp values, no direct action ctor/destructor call or per-free trace.',
            'evaluateCore':'float32(curve*,int64,int32 mode). Working80 preferred when count88>0. New 1792actual scalar get/getLinear values across16stages exactly match file-derived full working state and captured precision, including all-selected/base58zero. Do not infer list getter semantics from scalar working preference.',
            'copyAll':'Official getAllPoints helper: base58==0 early return hides all-selected points even with selected and working4. New native actual C readers returnempty in3all-selected phases; partial returnsmerged4. No invented include-overlay flag or synthetic fallback.',
            'rangeCore':'Official getPoints includes selected when base nonempty, but base-count early guard yields empty when all selected.48owned result arrays in16phases match independently filtered visible list. Working scalar can remainnonempty. No direct diagnostic core call.',
            'getAll':'Maintained official closure and actual exported C count/point path agree on visible map. New no-hook native diagnostic16phases proves partial merged4/all-selected empty3phases, then committed4 and actual history restoration. Owned output cleanup checked, no individual-free trace.',
            'getPoints':'BODY(env-cell,Var*out,CallContext*) arity2 returnsowned ARRAY of [INT64,DOUBLE]. New48range results include original/shifted key neighborhoods and reverse endpoints across16transient states. All-selected base0 returnsempty consistently with core guard. No bridge calls while GUI bracket is active.'}
        fact=facts.get(name,'STATIC original full function/caller captured and byte-replayed. Supports staging owner/caller/tree assignment/node/point action semantics. This function is not independently diagnostic-called; end-to-end tree/history effects alone are not standalone ABI proof. Full GUI selection controller and allocator/individual owner lifecycle remain unproved.')
        note=textwrap.fill('RV20261019 build131585 automation-transient-v1: '+fact+' SCOPED LIVE2partial/all scenarios on unchanged sample4point curve.16GUI phase records,1792scalar values/48ranges exact from original SVP.2stage/4shift/2commit/4undo/2redo; second shift original-relative. Source/copy/products preserved; native sample reload restores complete model/current/history. Evidence static-v1(14functions),static-replay-v1(43),live-v1(6terminal/39RPC),replay-v1(4098). No hooks/Frida/input simulation/raw model writes. No full GUI drag/parent pending/malformed/collision/clamp/working vector/per-free/observer/audio proof. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'label':name,'before':before,'after':after,'evidence':str(p),'sha256':sha(p)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
