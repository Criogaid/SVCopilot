"""Append verified Note-selection facts and checkpoint the authoritative IDB."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/selection-parent-counters-v1'
FACTS={
 'static-v1/note_selection_prepare':'STATIC+LIVE BFAE90 effective inputs(NoteSelection*,uint8 flag), return ignored. Receiver is embedded selection+38h. Calls C109B0 per selected Note, builds separate contiguous312B originals at self+38h. Nonzero flag also zeros canonical duration; not a harmless prepare flag. live-v4 flag0 for1/2 official selected Notes, group+2C0 increments0->N; active118h/saved120h/128h/clone130h agree with file originals. No flag1/resize proof.',
 'static-v4/note_selection_move':'STATIC+LIVE BFA7F0 inputs(NoteSelection*,int64 timeDelta,int32 pitchDelta,unused R9 placeholder,optional Ref* fifth stack arg), ignored return. Writes canonical70h/64h from separate selection originals and emits synchronous Note notifications. live-v4 +16 local blick/+1semitone on1/2 nonoverlapping Notes: canonical moved while public C/official pitch/onset/duration remain original snapshots. Selected Notes/durations/unselected12-note content checked against independent SVP. Adjacent-note trimming, preference, clamp/negative/boundary branches static-only; not a public setter contract.',
 'static-v1/note_selection_commit':'STATIC+LIVE BFAD20(NoteSelection*), return ignored. C104F0(group,index,-1,1) for selected and optional adjacent Notes. live-v4 selected1/2: each native commit reduces group+2C0 by1, clears snapshots; public/official reads expose moved canonical values after commit. Two public C undo/redo/undo sequences agree with file/+16/+1. Adjacent-note branches not exercised; no full event-controller completion claim.',
 'static-v1/selection_parent_prepare':'STATIC ONLY BF7380 is not the Note group+2C0 prepare. Bound Ref resolves group; operates selected child map+F8h/weak list+188h and child snapshots+58h, increments group+2C4 after clone creation. C09650 releases these snapshots/decrements that distinct counter. No direct invocation or positive child-counter live proof; do not mix with BFAE90 Note selection or infer a universal edit lock.',
 'static-v5/group_child_snapshot_release':'STATIC ONLY C09650(group*) iterates child list+2B0h/count2BCh, releases nonnull child+58h snapshots, decrements group+2C4 and clears group+2C9 when the last snapshot leaves; sends native notifications and clears temporary child list. This is distinct from Note snapshots/group+2C0. Live Note cases read+2C4=0 only, not this helper or positive child-state proof.',
 'static-v5/track_ref_prepare':'STATIC ONLY C10350 inputs(Track*,int32 refIndex), return ignored. Increments Track+618h and marks selected Ref+1E8h, distinct from NoteGroup+2C0/+2C4. live-v4 Note cases only observe Track+618h=0; no native reference transaction in this batch. Main/extras and invalid-index behavior must follow actual body, not Note-selection offsets.',
 'static-v5/track_ref_commit':'STATIC ONLY C0F780 effective inputs(Track*,int32 refIndex,int32 targetIndex,uint8 record). Clears Ref+1E8h, builds native undo operation and eventually decrements Track+618h. Reference counter is not NoteGroup+2C0. No call in live-v4 Note selection; keep distinct transaction families and do not infer universal pending-edit rejection from one field.',
 'static-v4/select_note_body':'STATIC+LIVE integration: official arity1 object argument Note, typed selection, requires Note parent equal bound current group, then C010E0(selection+38h,Note*); VOID result. live-v4 calls official selectNote with retained bridge Note objects for1/2 nonoverlapping file Notes; getSelectedNotes plus qualified Note getters and GUI raw selected-list identities agree. BODY entry itself not hooked in this batch. getSelectedNotes nested handles carry Unknown metadata; use full Class.method for getters.',
 'static-v5/note_select_native':'STATIC native helper C010E0 is called by official selectNote with(NoteSelection*,Note*). live-v4 verifies official selection integration and real list raw identities, but helper entry itself not hooked/directly invoked. Do not invent a synthetic NoteSelection object or confuse selection pointer with model NoteGroup; prepare/move/commit require its native internal original copies.',
 'static-v3/selection_update':'STATIC ONLY BF5920 inputs(selection*,int64 timeDelta,int32 pitchDelta), return ignored. Calls Ref-selection move onself+90h, Note-selection BFA7F0 onself+38h with actual Ref as fifth arg, then shifts group curves BE0E70 with zero value delta. live-v4 calls only the verified Note subcontroller, not BF5920; no full cross-domain/controller claim. Do not invoke curve shift without establishing staging prerequisites.',
 '../note-time-v1/static-v1/0x140c109b0':'LIVE scope extension: selection-parent-counters-v1/live-v4 real official selected1/2 Notes use BFAE90 flag0. C109B0(group,index) enters with group+2C0=k and leaves k+1, creates active118h/saved times/owned pitch clone. Public C pitch is double (internal BEA770 is int32); wrong probe FFI was preserved as failed live-v3 before any native edit. Partial controller movement +16/+1 keeps public/official reads on original snapshots until commit.',
 '../note-time-v1/static-v1/0x140c104f0':'LIVE scope extension: selection-parent-counters-v1/live-v4 BFAD20 emits(group,selectedIndex,-1,1) for1/2 Notes, each entry countN-k -> leaveN-k-1; after all commits snapshots clear and public C/official reads expose file-derived +16 local blick/+1semitone. Two actual public C undo/redo/undo sequences restore/reapply values, all12 Notes checked. No collision/reorder/adjacent/invalid-index or full GUI event parity proof.'
}


def annotate(db,output):
 import ida_bytes
 image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();out=Path(output).resolve()
 assert Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256 and not out.exists() and out.is_relative_to(BATCH)
 assert json.loads((BATCH/'verification-live-v1.json').read_text(encoding='utf-8'))['status']=='passed'
 rows=[]
 for rel,fact in FACTS.items():
  path=(BATCH/(rel+'.json')).resolve();e=json.loads(path.read_text(encoding='utf-8'));a,b=int(e['va'],16),int(e['end_va'],16)
  assert ida_bytes.get_bytes(a,b-a)==bytes.fromhex(e['bytes_hex'])==raw[a-0x140000000:b-0x140000000]
  f=db.functions.get_at(a);assert f and f.start_ea==a
  before=db.functions.get_comment(f,repeatable=True) or ''
  addition='RV 2026-10-18 build131585 selection-parent-counters-v1: '+fact+' Evidence '+rel+'.json; live-v4/report.json; verification-live-v1.json.'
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
