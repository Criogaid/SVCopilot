"""Append scoped setter/array ownership evidence; save via MCP before checkpoint."""
import json
from pathlib import Path
import textwrap
from annotate_lock_imports_ida import identity,sha
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-setters-v1'

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    evidence=[]
    for rel,status in (('static-replay-v1/report.json','passed_pitch_control_setters_static'),('reads-replay-v1/report.json','passed_raw_pitch_control_setter_reads'),('replay-v1/report.json','passed_raw_pitch_control_setters_and_history')):
        path=BATCH/rel;r=json.loads(path.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(path),'sha256':sha(path)})
    raw=image.read_bytes();manifest=json.loads((BATCH/'static-v1/functions/index.json').read_bytes());rows=[]
    for item in manifest['functions']:
        label=item['label']
        if label.startswith('closure'):continue
        path=BATCH/'static-v1/functions'/(label+'.json');r=json.loads(path.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex'])
        assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        if label.endswith('setPoints'):
            fact='BODY(env-cell,Var*out,CallContext*)->out,arity1/VOID; ARRAY slot40 -> header. Clears current tree BEFORE per-pair shape validation; native malformed exception/partial mutation untested. Live selected4 native-owned getPoints pairs (indices207,0,5,0) through borrowed call-local outer ARRAY reduce to3 sorted unique time keys; empty outer clears208. Source native outer owns child pairs through synchronous setter; release only that native owner and actual results, never borrowed shell. Actual host copies/cleans child Vars. Undo/redo/undo restores208/3/208 and208/0/208. No arbitrary borrowed child or malformed input claim.'
        elif label.endswith('setPosition') or label.endswith('setPitch'):
            fact='BODY(env-cell,Var*out,CallContext*)->out,arity1/VOID. Typed Point/Curve and actual Group parent; pending2C0 guard, prepareC0E180, postD9B120, commitC0DE30 use child2C4/flag2C9. Position converts int64 ->field40 and reorders; pitch converts double tofloat32 ->48. Scoped finite pitch -3.125 Point and137.123456789 Curve accepted, not Note pitch0..127 semantics. Setter before/after same model/id/provider; parent reindex confirmed. Every write followed native undo/redo/undo with full raw/official getters, other captured fields preserved.'
        elif label=='arrayGetElement':
            fact='Array header (data,cap,count), bounded element16B. Copies element through tag+60 to owned output; setPoints uses for outer pair and each scalar. Therefore a borrowed pair shell cannot be treated as native-owned child. Diagnostic uses pairs from retained native getPoints owner; only outer view is borrowed and read via tag40. Scoped selected4/empty input and6 setter/history cases pass; no arbitrary owner/free trace.'
        elif label=='arrayCopy':
            fact='Effective copy(destination value-slot,source value-slot): copy object pointer and LOCK INC refs+8 ifnonnull. ArrayCleanup oldrefs1 destroys pointee. Native-owned child pairs retained by source getPoints owner remain valid across setter temporary copies/releases; do not supply borrowed stack children. Live proves scoped completed calls and cleanup/survival, not per-atomic tracing.'
        elif label=='arrayCleanup':
            fact='Effective cleanup(value-slot): LOCK XADD refs+8,-1; if OLD count1 tail-call pointee vtable dtor withDL1. This is not permission to cleanup a borrowed array shell. Setter diagnostic releases native getter source/results only, with native-owned child pairs; completed calls/history/restore pass, no per-free tracing.'
        elif label=='arrayAccess':
            fact='Effective array access(value-slot): RTTI pointee JEFUHNTJ->VarArray, return object+10 orNULL. Scoped getter-owned child arrays and borrowed outer4/0 headers admitted unchanged; actual setPoints uses only header access for top argument. Native child ownership is retained by source getPoints outer until synchronous setter returns.'
        else:
            fact='Distinct Control child transaction, not Note C109B0/C104F0. Prepare increments2C4, commit decrements and may reorder pointer collection; clone58/flag2C9 ownership. Live6 setter calls with12undo/6redo form one transaction per independent write at cursor0; raw/official data and dirty/cursor verified; final native reopen restores clean0 history. Only completed counters0 observed; active pending window, observer events/audio and arbitrary reentrancy unproved.'
        note=textwrap.fill('RV20261019 build131585 pitch-control-setters-v1: '+fact+' Evidence static-v1/static-replay-v1(59),reads-live-v1/reads-replay-v1,live-v1/replay-v1. PID64984/FILETIME134368819959163195. Scope excludes public typed C setters, arbitrary validation/pending/observer/audio and full ABI goal.',width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip()
        rows.append({'va':hex(va),'label':label,'before':before,'after':after,'evidence':str(path),'sha256':sha(path)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists()
    path=out/'annotations.json';rows=json.loads(path.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(path),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
