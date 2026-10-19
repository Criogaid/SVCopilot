"""Append scoped actual mode0/1 and cosine read evidence."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_automation_modes_ida import ROOT,BATCH

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v1/report.json','passed_automation_modes_static'),('replay-v2/report.json','passed_raw_automation_modes_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    manifest=json.loads((BATCH/'static-v1/functions/index.json').read_bytes());raw=image.read_bytes();rows=[]
    for item in manifest['functions']:
        name=item['label'];p=BATCH/'static-v1/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        facts={
            'evaluateCore':'Effective float32(Automation*,int64 blick,int32 mode/R8D), actualmode1 branch uses float32 fraction then double multiply by captured3.1415926535, native cosine, double(1-cos)*0.5 then float32 weight and float32 lerp. Do not substitute full math.pi. Linear mode0 is actual model field, separately distinguished from forced getLinear.',
            'cosineKernel':'Called with double inXMM0 by evaluator mode1; native math kernel has mutable CPU dispatch DATA, excluded from fixed code gates. Entire original function captured, never diagnostic-called directly. Mathematical cos in independent oracle agrees after captured float32 boundaries for exercised positions only; no universal argument-reduction/NaN/extreme accuracy claim.',
            'parseMode':'Owned String cell inRCX consumed, int32 enum inEAX. Exact text linear->0/cosine->1/cubic->2, fallback0 statically. Native curve file loader supplies text then writes result to typed curve+38. Mode0/1 indirect loading proved; fallback/invalid text/standalone call not live-proven.',
            'curveLoad':'Native file deserialization mode key converts Var through tag28 into ownedString, calls BE2D80, stores EAX to actual curve+38. Reduced fixtures preserve original Note/ref/voice/point data; only selected mode fields and composition scope differ. Not a public runtime setter/undo contract.',
            'modeGetter':'BODY(env-cell,Var*out,CallContext*)->out,arity0, actualmode38 maps0linear/1cosine/2cubic.16 native owned String reads/releases and8 bridge reads newly prove enum0/1 on empty/single/4/25-point source curves. Existing mode2 proof preserved.'}
        note=textwrap.fill('RV20261019 build131585 automation-modes-v1: '+facts[name]+' SCOPED LIVE two reduced fixtures,43 original Notes/30 points each;4/25/1/0-point cases in each actualmode0/1.362 scalar queries,1448native values/724bridge values match independent file and captured-precision oracle including zero sign;57mode1 positions differ fromforcedlinear.40bridge handles freed.12native terminal/unload records, native project-open restores byte-exact sample copy and full model/history. Evidence static-v1/static-replay-v1(30),live-v1,replay-v2(10135). No model field writes/hooks/input simulation/new public API. No runtime mode mutation/undo, mode1 vector, working/edit/huge values/per-free/observer/audio proof. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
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
