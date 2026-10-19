"""Append verified pitch-control facts; save via MCP before checkpoint()."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha
from extract_pitch_control_reads_ida import METHODS
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-controls-v1'


def annotate(db, output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    evidence=[]
    for rel,status in (('static-replay-v2/report.json','passed_pitch_control_read_static'),
                       ('legacy-replay-v2/report.json','passed_raw_pitch_control_reads_legacy'),
                       ('fixed-replay-v1/report.json','passed_raw_pitch_control_reads_fixed')):
        path=BATCH/rel;v=json.loads(path.read_bytes());assert v['status']==status and all(x['passed'] for x in v['checks'])
        for x in v['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(path),'sha256':sha(path)})
    facts={
        'NoteGroup.getNumPitchControls':'Typed Group int32 count+1BC, NUMBER result, arity0.',
        'NoteGroup.getPitchControl':'Arity1, index conversion minus env index base, rejects outside count; '
            '70EB40(Group+180,index) returns complete child, env wrapper receives child+8 NestedObject. '
            'Owned OBJECT may represent Point OR Curve; catalogue fixed Point was WRONG for saved Curve. '
            'Bridge now uses PitchControl family marker and typed RTTI, never file/caller inference.',
        'PitchControlPoint.getPitch':'Arity0, target TD1418ADFD8, float32+48 promoted DOUBLE semitones.',
        'PitchControlPoint.getPosition':'Arity0, target TD1418ADFD8, int64+40 -> INT64 local blick.',
        'PitchControlCurve.getPitch':'Arity0, target TD1418AE000, float32+48 promoted DOUBLE semitones.',
        'PitchControlCurve.getPosition':'Arity0, target TD1418AE000, int64+40 -> INT64 local blick.',
        'PitchControlCurve.getPoints':'Arity0, target TD1418AE000, tree+60; node key+20 int64, value+28 float32 '
            'promoted DOUBLE; owned ARRAY of owned [blick,value] ARRAYs. '
            '4 native owned getter/cleanup observations per run decode all208 file points. '
            'Full bridge result correctly exceeds shared512 total elements/2048 bytes; -32006 is wire limit, not ABI failure.'}
    rows=[];raw=image.read_bytes()
    for name,(_,va) in METHODS.items():
        path=BATCH/'static-v2/functions'/(name.replace('.','_')+'.json');v=json.loads(path.read_bytes());body=bytes.fromhex(v['bytes_hex'])
        assert db.bytes.get_bytes_at(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or ''
        note=('RV20261019 build131585 pitch-controls-v1 STATIC+SCOPED LIVE: BODY(env-cell,Var*out,CallContext*)->out; '
              'closure adjusts+8, not a scalar C core. '+facts[name]+' Reads cover28 library+42 reference groups,38 returned '
              'controls against saved fixture and typed native fields; fixed bridge bare reads classify both siblings. '
              'No setter, pending, interpolation, stale lifetime or full CRUD proof. Evidence static-v2,legacy-live-v2,fixed-live-v2 and independent replays.')
        after=before if note in before else (before+'\n'+note).strip()
        rows.append({'va':hex(va),'before':before,'after':after,'evidence':str(path),'sha256':sha(path)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'tool_sha256':sha(Path(__file__)),'rows':rows,'evidence':evidence},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True)
        assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}


def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
