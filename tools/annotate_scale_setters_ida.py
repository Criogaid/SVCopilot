"""Append real scale setter evidence preserving prior comments; MCP save next."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    for folder,status,count in (('static-replay-v1','passed_scale_setter_static',68),('reads-replay-v1','passed_raw_scale_input_reads',340),('replay-v1','passed_raw_scale_setters_and_history',3180)):
        gate=json.loads((BATCH/folder/'report.json').read_bytes());assert gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks'])
        for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    facts={
      'setter':'SCOPED LIVE379 direct diagnostic closure calls arity1/VOID;360 canonical writes cover all15x12 pairs '
               'on one library and one inline main Group. Separate RTTI/String admission:10 fixed graphs/12 conversions. '
               'Own input IDs/Strings released/poisoned before getters. Missing either key skips both values(6 calls); '
               'unknown type->0 with valid G retained,unknown root->0 with NaturalMinor retained,empty->Major/C. '
               'Actual action/stamp history unchanged by tested scale calls; C Note pitch seed then undo/redo/undo '
               'changes Note only,scale Dorian/F# persists. No invented scale undo. Real Note pending1 accepts '
               'HarmonicMinor/A; commit closes clone/flag/count and scale persists until explicit official restore. '
               'Final native sample reopen restores clean state. Not malformed nonobject/arbitrary coercion/OOM '
               'or per-callback/audio proof; setter still not exposed in public bridge catalogue.',
      'getter':'SCOPED LIVE4 admission +394 write/history owned native results. Raw int32 pair/input/file matches '
               'all180 canonical combinations for each of2 Group ownership paths,missing/unknown/empty cases, '
               'real Note pending1 and scale surviving unrelated Note undo/redo. Decode before release on GUI. '
               'No arbitrary invalid stored enum or stale/lifetime proof.',
      'typeParser':'INDIRECT LIVE canonical input types0..14 on2 Group kinds through official setScale. '
                   'Input not-a-scale and empty String return type0(Major),valid root retained. Canonical mixed '
                   'case normalizes; no standalone entry signature,all Unicode/spacing/alias or refcount trace.',
      'rootParser':'INDIRECT LIVE root vector0..11 through official setScale,all15 types per root on2 Group kinds. '
                   'Input not-a-root and empty String return0(C),valid NaturalMinor retained. Canonical sharps only; '
                   'no standalone entry signature,flat/enharmonic/case alias or allocator/refcount proof.'}
    rows=[]
    for label,fact in facts.items():
        data=json.loads((BATCH/'static-v1'/(label+'.json')).read_bytes());va,end=int(data['va'],16),int(data['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(data['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        note='RV20261019 build131585 group-scale-setters-v1 static68/read340/live3180: '+fact+' PID66412/FILETIME134368673029754368 GUI86872.'
        after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();p=out/'annotations.json';assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
