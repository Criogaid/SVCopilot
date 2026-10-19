"""Append scoped vector input/copy/cleanup and native/Lua parity evidence."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_vectors_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v2/report.json','passed_automation_vectors_static'),('replay-v1/report.json','passed_raw_automation_vectors_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    manifest=json.loads((BATCH/'static-v1/functions/index.json').read_bytes());raw=image.read_bytes();rows=[]
    for item in manifest['functions']:
        name=item['label'];p=BATCH/'static-v1/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        facts={
            'get':'BODY(env-cell,Var*out,CallContext*)->out arity1. ARRAY metadata8 selects tag40 header;733020 copies child via tag60, temporary released via tag58. Actual mode38 remains2/cubic.',
            'getLinear':'Same BODY contract; vector path forces mode0 and returns owned ARRAY of promoted float32 DOUBLE results.',
            'arrayElementCopy':'(ArrayHeader*,Var*out,uint32 index)->out; unsigned bound vs header count0C, data stride16; copies value via element tag60. No owned-child stack borrowing inferred.',
            'arrayAccess':'tag40(value-slot*) -> typed array object+10 header/null; dereferences slot and uses native RTTI. Borrowed header never independently released.',
            'arrayCleanup':'tag58(value-slot*); refcount decrement destroys only when oldrefs1. True returned owner cleanup only; no borrowed outer cleanup.',
            'integerCopy':'tag60(dst-value-slot*,src-value-slot*): exactly qword load/store/ret, no owner operation. Allows scoped borrowed INT64 vector children for synchronous reads.',
            'integerCleanup':'tag58(value-slot*) is ret, no child ownership operation. Does not generalize to String/OBJECT/ARRAY.'}
        fact=facts[name]
        note=textwrap.fill('RV20261019 build131585 automation-vectors-v1: '+fact+' SCOPED LIVE8 saved curves/84sourcepoints,6 batch shapes empty/one/all/reverse/duplicates/513.192native vector results/20648values,192official Lua table results/20648values exact against independent file oracle and retained scalar results.96real RTTI admissions; borrowed storage byte-identical after invocation and true result cleanup; distinct result owners/storage.32bridge ARRAY args rejected-32602 at wire parse_args, not ABI failure. No mutation/reopen; model/history/source-copy/product unchanged. Evidence static-v1/static-replay-v2(37),live-v1,replay-v1. No mixed owned children/escape/working/cosine/per-free/observer/audio proof. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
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
