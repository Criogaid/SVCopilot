"""Append verified rejection evidence; save via MCP then checkpoint/read back."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha
from annotate_note_attributes_live_ida import checkpoint

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db, output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate_path=BATCH/'rejections-replay-v1/report.json';gate=json.loads(gate_path.read_bytes())
    assert gate['status']=='passed_raw_attribute_rejection_matrix' and gate['rejected']==7 and all(r['passed'] for r in gate['checks'])
    for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    notes={'setter':'SCOPED LIVE: actual Lua pcall rejects arity0/2 and nil,false,true,42,String root. '
           'All7 return InvocationError(methodName=setAttributes); exact Chinese UTF8 message retained. '
           'Lua continues after7, SDK source OK/finish completes. Batch before/after raw attrs and full '
           'captured model/current/history identical, final native reopen clean. Root guards precede '
           'prepareUndo statically. NOT per-case model snapshots, field coercion, invalid self, pending '
           'or malformed native tag/pointee proof. First controller failed English-only expectation '
           'after all7 had been caught; original retained. Do not run invalid direct MinGW thunk calls.',
           'luaInvocationError':'STATIC+SCOPED LIVE: Lua env table1415974A0 slot7, distinct observer '
           'table14159C420. R8 error descriptor, builds error table(name/methodName/message etc); '
           'terminal E56A80->E4DC80->E4D820(status2) uses C++ lua_longjmp* throw under active Lua '
           'error boundary.7 Note.setAttributes rejections caught within official Lua pcall, source '
           'continues and normal finish completes. No ordinary return or MinGW exception compatibility '
           'guarantee. Old accidental observer+38 read is NOT evidence of this slot.'}
    rows=[]
    for label,note in notes.items():
        body=json.loads((BATCH/'rejections-static-v1'/(label+'.json')).read_bytes());va,end=int(body['va'],16),int(body['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(body['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        addition='RV20261019 build131585 note-attributes-v1/rejections-live-v2,rejections-replay-v1 (281 checks): '+note+' PID66412/FILETIME134368673029754368.'
        after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True)
    (out/'annotations.json').write_text(json.dumps({'rows':rows,'gate':str(gate_path),'gate_sha256':sha(gate_path),'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}
