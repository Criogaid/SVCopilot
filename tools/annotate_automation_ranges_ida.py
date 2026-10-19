"""Append range getter facts with scoped live evidence and durable readback."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_ranges_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v2/report.json','passed_automation_ranges_static'),('replay-v1/report.json','passed_raw_automation_ranges_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    raw=image.read_bytes();rows=[]
    for name in ('getPoints','rangeCore','rangeClosure','getAllPoints','allClosure','int64Convert'):
        p=BATCH/'static-v1/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex'])
        assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        if name=='getPoints':fact='BODY(env-cell,Var*out,CallContext*)->out,arity2. Two args tag+18 numeric conversion to signed int64; constructs begin unchanged/end=max(begin,end), thenBE48C0(typedAutomation,outVector,range,flag1). Owned ARRAY of owned[INT64,DOUBLE] pairs; node float32 promoted. LIVE all7 distinct saved nonempty curves/84source points and one empty main,13 endpoint cases,208native INT64 calls and104bridge calls: inclusive endpoints/exact single key/gaps/before-after/negative/zero/reversed ranges match independent source. Actual exported C full readers unchanged. Not a public C range getter; selected overlay/huge limits/arbitrary tags/errors unproved.'
        elif name=='rangeCore':fact='STATIC effective outVector*(Automation*,outVector*,const int64[2]*range,uint8 includeSelected). Tree50/count58; empty base exits with empty vector before selected merge. Lower_bound(begin)/upper_bound(end) make both endpoints inclusive; flag1 enables selected tree60/count68 merge later. Reached indirectly by scoped official getter matrix; not directly invoked, output vector cleanup belongs to host getter. Normal ranges/source subsets pass; selected overlay semantics remain only static here, no new live overlay proof.'
        elif name=='int64Convert':fact='STATIC tag1415C39B0 slot18 effective int64(const uint64* valueSlot), leaf movRAX,[RCX]/ret. Reached by208native range calls with borrowed Var INT64 values (negative/zero/nonzero positive endpoints) passed to official getter. Not an arbitrary numeric conversion or huge-bound test; no cleanup needed for borrowed integer input.'
        elif name in ('rangeClosure','allClosure'):fact='STATIC maintained closure slot2 trampoline addsRCX8 to pass env-cell; calls corresponding BODY and returns original Var*out fromRBX. LIVE used indirectly through actual diagnostic/generated catalogue. Range arity2 table14159B258 vs all arity0 table14159A7E8; neither table is a BODY/function address. Native true result owner release succeeds; arbitrary invalid call context/arity not directly probed.'
        else:fact='Existing all-points BODY distinct from getPoints; additional scoped LIVE16 actual exported C full snapshots contain168 points over84 distinct source points, all7 nonempty curves plus empty main.8 bridge getAllPoints reads also exact. Range queries preserve full points/model/history. C implementation still calls this owned-array getter, not range core. No new selected-overlay/arbitrary-input/per-free observer proof.'
        note=textwrap.fill('RV20261019 build131585 automation-ranges-v1: '+fact+' Evidence static-v1/static-replay-v2(25),live-v1(10native terminal/263RPC),replay-v1(1732). PID64984 FILETIME134368819959163195; read-only,no raw writes/hooks/input simulation. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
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
