"""Append numeric setter evidence after independent replay, then checkpoint."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-numeric-setters-v1'
FACTS={
 'static-v1/set_pitch':'BODY(&env,result,CallContext*) -> result*, arity1; Var converts to int32 and unsigned <=127. Parent vt[3] -> ParentObject/NoteGroup RTTI, group+2C0 guard, actual provider index, C109B0/dirty/C104F0(group,index,-1,1). Detached branch lacks attached undo. Public C bare/group/direct verified on two indices, fractional and pitch0/127; finite input bounds are SDK contract.',
 'static-v1/set_onset':'BODY(&env,result,CallContext*) -> result*, arity1 int64 local blick. Actual typed parent/index, group+2C0 guard, C109B0/notify/C104F0. BODY itself does not reject negative onset; SDK explicitly rejects onset<0. Public C bare/group +16 verified on two indices.',
 'static-v1/set_duration':'BODY(&env,result,CallContext*) -> result*, arity1 positive int64 local blick. Actual typed parent/index, group+2C0 guard and official prepare/notify/commit. Public C bare/group -16 verified on two indices, implicit and explicit sessions.',
 'static-v2/pitch_invoker':'Closure table14159B8F8 slot2, invoker adjusts closure+8 to &env and calls BBC310. Not a direct scalar Note*(int) function. Actual public C invocation observed via official BODY.',
 'static-v2/onset_invoker':'Closure table1415994D8 slot2, invoker adjusts closure+8 and calls BBCE80 with native context/result. Actual public C invocation observed via official BODY, int64 retained.',
 'static-v2/duration_invoker':'Closure table141598EB8 slot2, invoker adjusts closure+8 and calls BBCAD0 with native context/result. Actual public C invocation observed via official BODY, int64 retained.',
 '../note-time-v1/static-v1/0x140c109b0':'Numeric repaired public C entrypoints reach prepare(group*,int32 actual index), group+2C0 0->1, on GUI. No hand-built callback bracket or stale index=-1 on attached tested Notes.',
 '../note-time-v1/static-v1/0x140c104f0':'Numeric repaired public C entrypoints reach commit(group*,actual index,-1,1), group+2C0 1->0, on GUI; whole12-Note readback and undo/redo/undo pass. No reorder/collision or detached live proof.'
}


def annotate(db,output):
 import ida_bytes
 image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();out=Path(output).resolve()
 assert Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256 and not out.exists() and out.is_relative_to(BATCH)
 assert json.loads((BATCH/'verification-live-v1/report.json').read_text(encoding='utf-8'))['status']=='passed'
 rows=[]
 for rel,fact in FACTS.items():
  path=(BATCH/(rel+'.json')).resolve();e=json.loads(path.read_text(encoding='utf-8'));a,b=int(e['va'],16),int(e['end_va'],16)
  assert ida_bytes.get_bytes(a,b-a)==bytes.fromhex(e['bytes_hex'])==raw[a-0x140000000:b-0x140000000]
  f=db.functions.get_at(a);assert f and f.start_ea==a
  before=db.functions.get_comment(f,repeatable=True) or ''
  addition='RV 2026-10-18 build131585 note-numeric-setters-v1: '+fact+' Evidence '+rel+'.json; live-v2/report.json; verification-live-v1/report.json. Total17 successful C setters/51 history/44 rejections; real pending guard rejects before BODY/session/history; synchronous four-listener delivery, not rendering/AI completion. No arbitrary stale-pointer or reentrant wrapper proof.'
  after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(a),'before':before,'after':after,'evidence':str(path),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes());(out/'annotations.json').write_text(json.dumps({'rows':rows,'input_sha256':db.sha256,'saved':False},indent=2)+'\n',encoding='utf-8')
 for row in rows:
  f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
 return {'count':len(rows),'saved':False}


def checkpoint(db,notes,output):
 import ida_loader
 notes,output=Path(notes).resolve(),Path(output).resolve();assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
 record=json.loads(notes.read_text(encoding='utf-8'))
 for row in record['rows']:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
 idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve();assert idb==ROOT/'captures/synthv-unpacked-fixed.exe.i64'
 result={'status':'saved_and_readback_passed','readback_count':len(record['rows']),'input_sha256':db.sha256,'idb_path':str(idb),'idb_sha256':hashlib.sha256(idb.read_bytes()).hexdigest(),'notes_path':str(notes),'notes_sha256':hashlib.sha256(notes.read_bytes()).hexdigest()}
 output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
