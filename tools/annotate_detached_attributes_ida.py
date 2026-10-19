"""Append factory/detached/redo evidence, then save and read back through MCP."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from annotate_note_attributes_live_ida import checkpoint

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    for folder,status,count in (('detached-reads-replay-v3','passed_raw_detached_attribute_reads',228),('detached-replay-v2','passed_raw_detached_attribute_transfer',679)):
        gate=json.loads((BATCH/folder/'report.json').read_bytes());assert gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks'])
        for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    notes={'noteCtor':'INDIRECT LIVE3 actual SDK-owned factory Notes match defaults: pitch60,detune/onset/duration0, '
           'eight canonical qNaN overrides,even1/muted0,empty Strings/phonemes. Diagnostic never calls ctor '
           'directly. SDK owner retained through detached getters/setters; end or transfer handles cleanup.',
           'getter':'SCOPED LIVE1 factory read +6 mutation/transfer native getters. Owned result read before '
           'cleanup matches72B canonical attrs on factory default,detached configured,attached and redo '
           'Note. Redo object resolved afresh from Group; no stale/discarded pointer read or overlay proof.',
           'setter':'SCOPED LIVE2 valid detached full calls return VOID. Own borrowed input retained unchanged '
           'during call,Identifier/String refs released and input poisoned before native getters. Captured '
           'project/history/dirty remains unchanged while detached. One configured Note attached via actual '
           'C add, then undo/redo/undo preserves all attrs on redo-resolved Note and finally removes it. '
           'Final native sample reopen clean. SDK legacy commits counter includes newUndoRecord boundaries '
           '(5 scalar calls+finish=6,optional add gives7); it is NOT native action/notification count.',
           'rootPath':'STATIC NULL provider+28 sets result word+30=0100h (missing-root byte+31). '
           'INDIRECT LIVE detached attributes+scalar writes preserve captured project/history. No raw '
           'provider writes, per-entry tracing or arbitrary root/subtype lifetime proof.',
           'route':'STATIC missing-root flag disposes provided descriptor via virtual deleting slot0 '
           'flags1,skips D99CE0 dispatch. INDIRECT LIVE detached attributes notify returns normally and '
           'captured project remains unchanged. No descriptor/free hook or per-observer callback trace.',
           'actionInsert':'INDIRECT LIVE configured detached Note with8float/2bool/2String/2phonemes transfers '
           'to sample main group; C undo removes,redo recreates same scalar/attribute values,undo removes. '
           'Actual getter resolves redo Note by Group index0,not old raw pointer. Static ctor/assign '
           'call sites captured, no entry/register or individual deep-copy/refcount trace.',
           'noteAssign':'INDIRECT LIVE via C add/undo/redo: all configured attrs incl2 owned Strings and '
           '2phoneme records preserved on newly resolved redo Note after original SDK session ended. '
           'Not an entry/register trace or per-field atomic/deep-copy/allocation-failure proof.'}
    rows=[]
    for label,note in notes.items():
        fdata=json.loads((BATCH/'detached-static-v1'/(label+'.json')).read_bytes());va,end=int(fdata['va'],16),int(fdata['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(fdata['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or '';addition='RV20261019 build131585 note-attributes-v1/detached-static-replay-v1(54),reads-replay-v3(228),detached-replay-v2(679): '+note+' PID66412/FILETIME134368673029754368. No real pending/temporary or audio proof.'
        after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
