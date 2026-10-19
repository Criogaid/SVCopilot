"""Append verified text/ownership evidence, preserving existing IDA comments."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-text-setters-v1'
FACTS={
 'static-v1/set_lyrics':'BODY(&env,result,CallContext*) -> result*, arity1 string-convertible Var. Note/parent RTTI, group+2C0 guard, actual provider index, prepare C109B0/commit C104F0(group,index,-1,1). Var+28h produces owned String, swap Note+48h/release old, descriptor14159CC60 synchronous notify. Actual bare/group C checks Unicode/empty/NULL-as-empty bare, parent assertions and real pending rejection; no detached live proof.',
 'static-v1/set_phonemes':'BODY(&env,result,CallContext*) -> result*, arity1 string-convertible Var. Same typed parent/pending/index/official bracket as lyrics; Note+50h owned String and descriptor14159CC60. No phoneme-vocabulary validation in BODY; C verifies UTF-8. Actual bare/group C writes and undo/redo verified.',
 'static-v2/lyrics_invoker':'Closure14159A688 slot2 B8A9C0 adjusts closure+8 to &env, calls BBDFF0 with native result/context; not a direct Note/string scalar ABI.',
 'static-v2/phonemes_invoker':'Closure141598E10 slot2 B8AC80 adjusts closure+8 to &env, calls BBD1B0 with native result/context; not a direct Note/string scalar ABI.',
 'string-static-v1/string_to_string':'String Var slot+28h effective outString*(outString*,const text-slot*); copies text pointer and LOCK INC text-16 unless empty singleton. C text setter BODY observation matches source/output pointer and +1 before publishing into model. Later global refcounts include other owners; do not infer unique ownership from BODY return count.',
 'string-static-v1/utf8_ctor':'Effective native String constructor(outString*,NUL-terminated UTF8 bytes), RAX=out. Public C text setter creates native String with same Unicode/long bytes, native pointer distinct from caller buffer; clearing probe-owned caller bytes after return leaves C/official values/history correct. Live long inputs remain below bridge result cap; 8191-byte path isolated only.',
 'string-static-v1/string_release':'Effective void(native String slot*), text pointer -16 header; empty singleton exempt. MOV EAX,-1; LOCK XADD [RCX],EAX at709978; EAX at70997C is atomic old count. GUI SDK argument release enters/exits once; exactly one matching atomic event for nonempty text. Whole function entry/exit refcount delta is unreliable with background owners (retained live-v2 failure 6->4). No global owner decomposition/leak-free lifetime proof.'
}


def annotate(db,output):
 import ida_bytes
 out=Path(output).resolve();image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
 assert not out.exists() and out.is_relative_to(BATCH) and Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256
 replay=json.loads((BATCH/'verification-live-v2/report.json').read_text(encoding='utf-8'));assert replay['status']=='passed'
 rows=[]
 for rel,fact in FACTS.items():
  path=BATCH/(rel+'.json');e=json.loads(path.read_text(encoding='utf-8'));a,b=int(e['va'],16),int(e['end_va'],16)
  assert ida_bytes.get_bytes(a,b-a)==bytes.fromhex(e['bytes_hex'])==raw[a-0x140000000:b-0x140000000]
  f=db.functions.get_at(a);assert f and f.start_ea==a;before=db.functions.get_comment(f,repeatable=True) or ''
  addition='RV 2026-10-18 build131585 note-text-setters-v1: '+fact+' Evidence '+rel+'.json; live-v4/report.json; verification-live-v2/report.json. All12 Notes compared with independent SVP values/intended deltas, official and actual C reads; explicit/cold sessions and four-listener delivery. No reentrancy, arbitrary stale pointer, inference/render completion or universal string-schema proof.'
  after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(a),'before':before,'after':after,'evidence':str(path),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes());(out/'annotations.json').write_text(json.dumps({'input_sha256':db.sha256,'rows':rows,'saved':False},indent=2)+'\n',encoding='utf-8')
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
