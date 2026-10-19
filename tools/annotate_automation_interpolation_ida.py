"""Append effective mode ABI and scoped bit-exact interpolation evidence."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_interpolation_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v2/report.json','passed_automation_interpolation_static'),('replay-v1/report.json','passed_raw_automation_interpolation_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    manifest=json.loads((BATCH/'static-v4/functions/index.json').read_bytes());raw=image.read_bytes();rows=[]
    for item in manifest['functions']:
        name=item['label'];p=BATCH/'static-v4/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        if name=='evaluateCore':fact='Effective float32(typedAutomation*,int64 blick,int32 mode inR8D). Inherited decompiler signature omits actual third input: movR11D,R8D. Working80/count88 preferred when nonzero, else base50/count58. Empty path uses keyed definition default34; endpoints extend first/last value. mode2 withcount>2 computes host-specific cubic with float32 t/t2/t3, float32 tangent arithmetic/weight and float64 basis/slope blend thenfloat32 return; linear uses float32 lerp. Source-only oracle reconstructs captured operations, not generic spline. SCOPED LIVE7 saved cubic curves/84points plus empty pitchDelta:501scalar positions,2004native scalar results and1002bridge results exact to promotedfloat32;216positions distinguish cubic fromlinear. Working count0 throughout. Cosine mode1,vector inputs/working edits/huge queries unproved; core not directly diagnostic-called.'
        elif name=='Automation_get':fact='BODY(env-cell,Var*out,CallContext*)->out,arity1; scalar arg via tag18 signed int64. Actual mode38 loaded intoR8D for BE4CD0; float32 return promoted into DOUBLE Var. ARRAY path exists statically but not admitted by this live diagnostic.1002native scalar get records across16snapshots and501bridge calls match captured-precision file oracle for501positions, including endpoints/singleton/empty/gap interiors.216positions differ fromforcedlinear. Normal cubic field2 only, no cosine/vector/error or allocation failure proof.'
        elif name=='Automation_getLinear':fact='BODY same env/result/context/arity1, scalar path passes R8D0 to BE4CD0 even when actual modelmode38 is2. Float32 time fraction,1-t/multiplications/sum, returned promotedDOUBLE.1002native and501bridge values match independent source linear formula at501positions, full saved curves/84points unchanged. ARRAY path static only; no mode mutation, vector/huge/error proof.'
        elif name=='Automation_getInterpolationMethod':fact='BODY env/result/context arity0, int32 actualmode38 maps0linear/1cosine/2cubic to owned native String. Scoped LIVE16native owned String reads/releases and8bridge reads returncubic exactly matching source and rawenum2; fields0/1 text mapping static only. Current diagnostic does not infer getter semantics from unused names or alter mode.'
        elif name.endswith('_closure'):fact='Maintained catalogue slot2 closure addsRCX8 to env-cell, calls corresponding BODY and returns original Var*out. Existing tables get14159A768/getLinear141599D08/method14159A088 retained; no parallel handwritten dispatch. Scoped normal scalar calls and result cleanup pass. A method-closure table is not a direct function pointer or proof for invalid context/arity.'
        else:fact='STATIC keyed56B parameter-definition constructor/destructor path; copies defaultfloat34 from global11records14191D7F0, String owners remain native. Indirect scoped LIVE empty pitchDelta ID0 matches original record default0 and actual keyed runtime default0 for all16native scalar calls plus8bridge values. No standalone ctor/dtor call or individual free/refcount tracing. Global records contain runtime heapString pointers: never gate their entire bytes against static dump; only code/immutable numeric constants are admitted as loaded-byte ranges.'
        note=textwrap.fill('RV20261019 build131585 automation-interpolation-v1: '+fact+' Evidence static-v4/static-replay-v2(53),live-v2,replay-v1. Original failed live-v1 blocked before GUI/business by mutable-data byte mismatch; driver terminal/unloaded. No raw writes/hooks/input simulation/public scalar API. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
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
