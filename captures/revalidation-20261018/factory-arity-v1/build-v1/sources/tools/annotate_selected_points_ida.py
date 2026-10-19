"""Append scoped controller facts through IDA, then verify durable save."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/selected-points-controller-v1'
FACTS={
 '../automation-overlay-v1/selection-static-v1/select_curve_points':'STATIC+LIVE update: BF89A0 effective input TrackInnerSelectionState*, return ignored. Resolves Ref through self+180h weak handle, reads group+200h and self+E8h selected-key sets; consumes lists into BE1220 curve staging. live-v3 GUI50972 partial2/all4 existing mouthOpening keys; list empty while staged, four native trees and actual public C getters compared with independent sample. Native select input BFE400, not successful official selectPoints BODY. No full mouse-event/Note/parent-counter proof.',
 '../automation-overlay-v1/selection-static-v1/commit_selection':'STATIC+LIVE update: BF8410 input selection*, return ignored. Rebuilds parameter lists from selected60h trees, calls BE09F0 and replaces self+E8h container. live-v3 moves keys +16blick/zero value delta, selected lists repopulate moved keys; target commit and synchronous curve notifications observed. Two public C undo/redo/undo sequences restore file points. Set objects/count may change (12->9); do not retain set pointers across commit.',
 'selection-static-v1/has_unfinished':'STATIC+LIVE: primary selection vtable slot10/+50h, bool in AL. Checks Note/pitch/other snapshots then BF9310 current-group curve selected counts. live-v3 direct native bool before/staged/shifted/committed=0/1/1/0 in partial2/all4; official getter false before/after. No parent unfinished-counter, Note/pitch live or event-controller completion inference.',
 'selection-static-v2/curve_has_unfinished':'STATIC: resolve self+180h bound Ref, group+200h curve pointer array48h/count54h, return bool if any curve selected count68h nonzero. Used by BF9410, whose positive curve cases are live observed. Helper entry itself not directly hooked or invoked in this batch; no empty/base-count equivalence.',
 'selection-static-v2/selection_ctor':'STATIC: installs primary vtable14159D2A8 and secondary +38h/+90h bases; initializes owned pointer arrayE8h/capacityF0h/countF4h, creates32B ParamID+blick-list sets, null weak handle180h. LIVE diagnostic vptr/embedded editor+C8h identity and list traversal agree. Constructor entry not directly invoked/hooked; primary COL141617960 offset0 distinguishes secondary tables.',
 'static-v1/point_selection_lookup':'STATIC: effective set*(owned pointer array*, consumed ParamID*). Searches type0/suffix8, allocates32B missing set, zeroes key header10h/18h, appends. B9B230 getter calls this, so getSelectedPoints may allocate a missing entry. No direct probe invocation; live reads existing/generated sets only, not universal no-allocation proof.',
 'selection-static-v3/get_selected_points':'STATIC+LIVE: official BODY arity1 String parameter name; casts raw NestedObject to TD1418AF768. Lookup at selection+E8h returns sorted int64 blick keys from set+10h/count1Ch, not indices. live-v3 official reads agree with native selection and moved keys. Typed cast supplies raw selection, embedded editor+C8h and weak bound Ref independently checked on GUI while owners held. Getter can allocate missing parameter entry.',
 'selection-static-v3/select_points':'STATIC ONLY BODY: arity2 parameter String and list; converts items to int64 keys, builds a separate owned JUCE key array, calls BFE400(selection,ParamID*,array*). Native consumes suffix ref/buffer, then BODY frees its separate conversion buffer. live-v1 bridge rejects list input -32602 before BODY, no successful invocation claim. live-v3 exercises underlying native method using independently verified host allocation; bridge contract unchanged.',
 'selection-static-v3/select_points_native':'STATIC+LIVE: BFE400 effective inputs(selection*, consumed ParamID*, consumed JUCE array<int64>*buffer). Return ignored. Validates existing curve base keys, inserts selection set keys and emits selection notification; does not itself stage trees. live-v3 partial2/all4 type8/empty suffix, GUI50972 host-allocated key buffer freed exactly once; header count0 after call, source point values unchanged, official selected keys match. Native-only positive cases; invalid/missing params and nonempty suffix not certified.',
 'argument-static-v1/reserve_blick_array':'STATIC+LIVE: effective inputs(array{data,capacity,count}*,int32 newCapacity), ignored return. Resizes backing storage via A16280(data,8*capacity), zero/negative path frees; leaves count unchanged. live-v3 empty temporary header allocated for2/4keys, capacity/data checked before writes; transfer to BFE400 then exact native free observed. Not arbitrary realloc/failure/negative-capacity coverage.',
 'argument-static-v1/host_free':'STATIC+LIVE: effective input buffer pointer, return ignored. Used by native key-array cleanup. live-v3 observer restricted to exact transferred buffer within selection call onGUI50972; one matching free for each2/4key argument. Unrelated global/background frees are not this ownership proof. General allocator ABI/failure/other allocation families not certified.',
 'selection-static-v1/clear_selection':'STATIC ONLY: primary vtable slot11, effective bool(selection*,uint8 commitFlag). Requires bound Ref, calls BFE710(self+38h), BFDA40(self+90h), BFEE00(self), BFDC00(self) and ORs results. Official clearAll passes1; can COMMIT pending model edits. Not a harmless cleanup or emptiness query. No clearAll/native clear invocation in this batch; restoration uses verified internal project loader.',
 'selection-static-v2/clear_curve_points':'STATIC ONLY: BFEE00(selection*,uint8 commitFlag). With flag1 enumerates curves and commits nonempty selected trees via BE09F0; clears all selected key lists and emits notification. Returned bool tracks committed edits, not whether selection had content. No direct invocation/clearAll live proof; do not use blindly to clean up a probe.'
}


def annotate(db,output):
 import ida_bytes
 out=Path(output).resolve();image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
 assert not out.exists() and out.is_relative_to(BATCH) and Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256
 assert json.loads((BATCH/'verification-live-v4.json').read_text(encoding='utf-8'))['status']=='passed'
 rows=[]
 for relative,fact in FACTS.items():
  path=(BATCH/(relative+'.json')).resolve();e=json.loads(path.read_text(encoding='utf-8'));a,b=int(e['va'],16),int(e['end_va'],16)
  assert ida_bytes.get_bytes(a,b-a)==bytes.fromhex(e['bytes_hex'])==raw[a-0x140000000:b-0x140000000]
  f=db.functions.get_at(a);assert f and f.start_ea==a
  before=db.functions.get_comment(f,repeatable=True) or ''
  addition='RV 2026-10-18 build131585 selected-points-controller-v1: '+fact+' Evidence '+relative+'.json; live-v3/report.json; verification-live-v4.json.'
  after=before if addition in before else (before+'\n'+addition).strip()
  rows.append({'va':hex(a),'before':before,'after':after,'evidence':str(path),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
 (out/'annotations.json').write_text(json.dumps({'input_sha256':db.sha256,'rows':rows,'saved':False},indent=2)+'\n',encoding='utf-8')
 for row in rows:
  f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
 return {'annotations':len(rows),'saved':False,'output':str(out)}


def checkpoint(db,notes,output):
 import ida_loader
 notes,output=Path(notes).resolve(),Path(output).resolve()
 assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
 record=json.loads(notes.read_text(encoding='utf-8'))
 for row in record['rows']:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
 idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve();assert idb==ROOT/'captures/synthv-unpacked-fixed.exe.i64'
 result={'status':'saved_and_readback_passed','readback_count':len(record['rows']),'input_sha256':db.sha256,'idb_path':str(idb),'idb_sha256':hashlib.sha256(idb.read_bytes()).hexdigest(),'notes_path':str(notes),'notes_sha256':hashlib.sha256(notes.read_bytes()).hexdigest()}
 output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
