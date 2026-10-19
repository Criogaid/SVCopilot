"""Append scoped real-pending evidence; MCP save and checkpoint are separate."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from annotate_note_attributes_live_ida import checkpoint

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    for folder,status,count in (('pending-static-replay-v1','passed_attribute_pending_static',50),
                               ('pending-reads-replay-v1','passed_raw_attribute_pending_reads',245),
                               ('pending-replay-v1','passed_raw_attribute_pending_rejections',276)):
        gate=json.loads((BATCH/folder/'report.json').read_bytes());assert gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks'])
        for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    notes={
        'prepare':'SCOPED LIVE2 direct GUI calls effective(group*,int32 index0),return ignored. Real pending0->1, '
                  'time flag0->1,saved times3528000000/705600000,distinct owned typed Note clone. '
                  'Canonical and clone attrs match source sample; seven owned getter results total across2 brackets. '
                  'No raw model writes, nested calls, invalid index, allocation/exception or differing overlay proof.',
        'commit':'SCOPED LIVE2 direct GUI calls effective(group*,int32 index0,int32 target=-1,uint8 record=1), '
                 'return ignored. Closes real pending1->0/time flag1->0/clone->NULL before session finish. '
                 'No canonical edits: captured count/cursor/stamps/title/nextTransaction unchanged (0/0,clean). '
                 'Static record1 still constructs/submits action; no general no-op filtering claim.',
        'getter':'SCOPED LIVE7 owned native results on selected sample Note before/during/after two real '
                 'Group brackets match canonical72B attrs/file/C scalars. While pending1 and clone exists, '
                 'clone attrs equal canonical; no differing canonical-vs-clone or arbitrary GUI overlay proof. '
                 'Each native result decoded/cleaned on GUI before unload.',
        'setter':'SCOPED LIVE via official Lua pcall inside real Group pending1: valid sparse numeric and '
                 'phoneme-array object inputs produce InvocationError(methodName=setAttributes), Chinese '
                 'unfinished-edit message. Lua empty table instead fails root input-type BEFORE pending '
                 '(historical case label empty-object does NOT establish DynamicObject). '
                 'Valid C pitch setter independently returns NOT_READY -5 without boundary bookkeeping. '
                 'All three Lua errors caught; eval returns OK; clone/flag/counter close, model/history unchanged. '
                 'First controller false same-message assumption retained in pending-live-v1; corrected '
                 'pending-live-v2 completes native clean reopen. No direct MinGW invalid thunk call.'}
    rows=[]
    for label,note in notes.items():
        fdata=json.loads((BATCH/'pending-static-v1'/(label+'.json')).read_bytes());va,end=int(fdata['va'],16),int(fdata['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(fdata['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        addition='RV20261019 build131585 note-attributes-v1/pending-static-replay-v1(50),pending-reads-replay-v1(245),pending-replay-v1(276): '+note+' PID66412/FILETIME134368673029754368 GUI86872. No per-observer/render/audio completion proof.'
        after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
