"""Append independently verified pending facts, preserving prior IDA notes."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_control_pending_ida import ROOT,BATCH
def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in (('static-replay-v3/report.json','passed_control_pending_static'),('reads-replay-v1/report.json','passed_raw_control_pending_reads'),('replay-v1/report.json','passed_raw_control_pending_rejections')):
        path=BATCH/rel;r=json.loads(path.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(path),'sha256':sha(path)})
    raw=image.read_bytes();manifest=json.loads((BATCH/'static-v2/functions/index.json').read_bytes());rows=[]
    for row in manifest['functions']:
        label=row['label']
        if label.endswith('_closure'):continue
        path=BATCH/'static-v2/functions'/(label+'.json');r=json.loads(path.read_bytes());va=int(r['va'],16);body=bytes.fromhex(r['bytes_hex'])
        assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        if label=='controlPrepare':fact='Effective void/ignored return(Group*,int32 index,uint8 flushDeferred). flag1 first invokesC09650; diagnostic admits deferred count2BC==0 only. Creates complete Control clone through vt58, assigns target+58, incrementsGroup2C4. LIVE Point index0/Curve index1:0/1/0 child counter, independent typed clone with freshID/provider0/clone0, unchanged field/file getters incl208 Curve points. Does not set2C9 as a has-pending flag. Never directly call on invalid index or assume nesting support.'
        elif label=='controlCommit':fact='Effective int32(Group*,int32 index,int32 target,uint8 record), resultEAX newindex; record1/target-1 observed. Sets2C9 at entry; clears child clone58, reorders/actions/posts, decrements2C4 and clears2C9 when last. Two no-change live brackets return same index and leave actual history/count/cursor/dirty neutral; no general no-op filtering claim. All sampled2C9 values0 despite pending2C4=1, so byte is commit-interval flag, not has-pending.'
        elif label=='controlBegin':fact='STATIC deferred-Control collection flush: data2B0/cap2B8/count2BC, may release clones/decrement2C4 and remove targets, then clears header. Reached indirectly by prepare(flag1) only withcount0 in live diagnostic. Nonempty contents/deferred removal behavior NOT live-verified; do not call directly merely from this name.'
        elif label in ('pointClone','curveClone','pointCopyCtor','curveCtor'):fact='STATIC+SCOPED LIVE typed independent Point/Curve snapshot owned by parent bracket. Complete Curve vtable14159CF00; secondary Nested table14159CE40 is NOT complete clone dispatch (initial candidate disproved without native call). Shared copy ctor copiesposition40/pitch48, newglobalID50, clone580/provider0; Curve clones tree. Live snapshot differs in object/id, matches canonical saved/file scalar data and208 Curve points. This is equal-valued snapshot evidence, not divergent temporary-value or per-free proof.'
        elif label in ('notePrepare','noteCommit'):fact='Existing effective Note Group/index prepare and Group/index/-1/1 commit now exercised on two additional sample Groups. Positive2C0, Note time flag118/clone130, Control2C4 remains0. Native Control getters still match file; five official Lua Control setters return InvocationError unfinished-group via pcall, then continue. Commit closes once before finish; no-change history/model preserved. Not a Control child bracket and not a universal pending/exception guarantee.'
        elif '_set' in label:fact='BODY(env-cell,Var*out,CallContext*)->out/arity1/VOID. Guard checks actual typed parent Group+2C0 (Note edits), distinct fromControl2C4. LIVE under real Note prepare: official Lua pcall catches InvocationError with matching methodName and localized unfinished-group message for all five setters acrossPoint/Curve. Canonical/clone ownership and all captured values/history unchanged; source continues, bracket commit/finish succeeds. No nested Control setter or arbitrary malformed/self/tag input proof.'
        else:fact='BODY/env/result/context getter, native result owns its reference. LIVE canonical Point/Curve fields and full208-point Curve getter match file while either Group2C4 Control clone orGroup2C0 Note edit is pending; clone getters separately match same saved values, cleanup passes. Scalars statically read typed canonical40/48. Numerically divergent canonical-vs-clone selection remains untested; do not infer a global edit lock or universal pending semantics.'
        note=textwrap.fill('RV20261019 build131585 pending-edit-v1: '+fact+' Evidence static-v2/static-replay-v3(73),reads-live-v1/reads-replay-v1(359),live-v1/replay-v1(270). PID64984/FILETIME134368819959163195. No raw writes/hooks or public Control C writer added; observer/audio/allocation failure/per-free not proved.',width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'label':label,'before':before,'after':after,'evidence':str(path),'sha256':sha(path)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}
def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();notes=out/'annotations.json';rows=json.loads(notes.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(notes),'input_sha256':sha(image)};(out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
