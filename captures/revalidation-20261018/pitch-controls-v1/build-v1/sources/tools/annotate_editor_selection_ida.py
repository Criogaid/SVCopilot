"""Append bounded editor-selection findings through authoritative IDA MCP."""
from pathlib import Path
import hashlib
import json
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/"captures/revalidation-20261018/selection-controller-v1"
FACTS={
 "navigation-static-v2/document_select":"STATIC+LIVE: effective void(document*,Track*,uint8 flag,optional Ref*), NOT (Project*,Track*). Official setter supplies flag0/refNULL; notification is sent only if document current track is NULL or target mainRef.isInstrumental(+441h)==0. LIVE actual C worker track setters observe all4 inputs on GUI50972. Instrumental target returns official VOID while current vocal track stays unchanged. SDK adds no extra undo boundary; native navigation may finalize pre-existing pending edits, not covered in this normal-state batch.",
 "navigation-static-v2/editor_select":"STATIC+LIVE: inputs (MainEditor*,Track*,uint8 flag,optional Ref*); third and fourth positions must not be swapped. Updates current track260h/ref268h, clears/binds selection, emits native view notifications. Public C now routes official setter closures, not this lower-level core. LIVE cross-track group/track navigation observes flag0/refNULL on GUI; state and file-derived names/UUID/offsets agree. No full drag/global UI flush proof.",
 "navigation-static-v2/official_track_setter":"STATIC+LIVE: one-argument BODY(&env,result,CallContext*), typed MainEditor self and wrapped Track argument. Parent project check then A853B0(document,track,0,NULL), VOID result. New public C uses generated closure14159BB60 and two distinct call-local borrowed wrappers; old Project/two-arg call removed. LIVE11 tracks plus NULL/wrong-type rejection, cold env setups and official readback. Instrumental activation is ignored by host; successful return does not guarantee requested selection.",
 "navigation-static-v2/official_group_setter":"STATIC+LIVE: one-argument BODY(&env,result,CallContext*), MainEditor self and Ref argument. Resolves owning Track/project; if changing track calls document activation then AA30D0(editor,C118F0(ref),0). Public C enforces reachable current-project membership before entry. LIVE42 refs, including main0 and cross-track extras, actual C/file/official UUID+offset readback. Instrumental ref activation ignored, focus0 selects current vocal main instead. Preserve this host limit; detached/stale targets not live tested.",
 "focus-static-v1/focus_group":"STATIC+LIVE: effective inputs (MainEditor*,int32 referenceIndex,uint8 flag), return ignored. Index0 chooses embedded track+3F0h; extras index1..N use array+(index-1)*8. Official group setter passes0 flag. LIVE42 group requests observe index/receiver/flag on GUI50972; vocal selections match file UUID/time offset. Includes native synchronous notifications and an async1 view notification; not global redraw completion/undo proof.",
 "registration-static-v1/main_editor_register":"STATIC: B972F0 registers MainEditorView.setCurrentTrack with closure14159BB60 and setCurrentGroup with14159A650 via Identifier intern and F360E0 factory. Invokers B91A80/B91B30, one-arg bodies B964F0/B96010. Maintained extractor and catalogue generator preserve all inherited entries and add these2; LIVE public C reaches correct bodies. Closure data addresses are not native setter VAs.",
 "registration-static-v1/track_trampoline":"STATIC+LIVE: method-closure invoker adjusts RCX+8 before calling B964F0, which consumes env-cell,result,CallContext*. One wrapped Track arg, VOID output. Table14159BB60 is closure data. Public C/file/official live selection evidence in live-v2; no direct scalar invocation of this trampoline/body.",
 "registration-static-v1/group_trampoline":"STATIC+LIVE: method-closure invoker adjusts RCX+8 before B96010. Table14159A650; one wrapped Ref arg, VOID output. Independent self/argument wrappers both survive synchronous call, native BODY observes distinct cells. No native refcount cleanup on borrowed wrappers; only result cleanup. Instrumental focus limitation recorded.",
 "../automation-overlay-v1/selection-static-v2/selection_prepare_virtual":"STATIC LIMIT: extraction label selection_prepare_virtual is unproven. controller-links-v1 found no IDA xrefs or full-flat-image pointer occurrence for BF7110. Body calls BF89A0, BFAE90(self+38h,0), BFD180(self+90h), tail BF7380. Real caller D18400 inlines those4 calls. Not a verified virtual entry and NOT called by SDK/probe.",
 "../automation-overlay-v1/selection-static-v1/select_curve_points":"STATIC ONLY in this controller batch: resolves current Ref through self+180h weak binding, gets its group+200h, enumerates parameter IDs, copies selected blick keys from self+E8h list, clears list count then BE1220(curve,borrowed keys). Core BE1220 was live tested in prior automation-overlay batch; this selection-controller receiver/state contract is not yet live exercised.",
 "../automation-overlay-v1/selection-static-v1/commit_selection":"STATIC ONLY: BF8410 enumerates current group curves, rebuilds selected-key lists from curve selected60h tree, calls BE09F0 commit, replaces selection points container atself+E8h. Real curve UI commit caller CDE130 uses this for mode2. Prior core BE09F0 live proof does not establish full controller lifetime/cleanup; no direct probe call here.",
 "static-v1/curve_stage_caller":"STATIC ONLY: extraction label curve_stage_caller is only a convenience. Native parameter drag controller mode2 calls BF89A0(selection=editor+C8h), then on updates enumerates curves and BE0E70; it does not call BF7380 in that branch. Event/controller layout not reconstructed fully; no mouse-event simulation or direct controller call.",
 "static-v1/curve_commit_caller":"STATIC ONLY: native controller mode2 calls BF8410(editor+C8h), then mode=0. Other modes use distinct point editing paths; do not generalize parameter selected-point behavior to all modes or Note/parent unfinished counters. No direct UI event/controller call in this batch.",
 "static-v1/selection_finish":"STATIC ONLY: BF6BF0 handles selected Note time/pitch deltas and snapshots, calls BF8410 for curve commit, BFAD20(self+38h), BFCF90(self+90h). Distinct from parameter-only curve commit. No full-controller live proof, ignored-return input observations only; not directly invoked by SDK/probe."
}


def annotate(db,output):
 import ida_bytes
 image=ROOT/"captures/synthv-unpacked-fixed.exe";raw=image.read_bytes();out=Path(output).resolve()
 assert Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256 and out.is_relative_to(BATCH) and not out.exists()
 verification=BATCH/"verification-live-v1.json";checked=json.loads(verification.read_text(encoding="utf-8"))
 assert checked["status"]=="passed" and checked["C_selection_calls"]==59
 rows=[]
 for relative,fact in FACTS.items():
  path=(BATCH/(relative+".json")).resolve();e=json.loads(path.read_text(encoding="utf-8"));a,b=int(e["va"],16),int(e["end_va"],16)
  assert ida_bytes.get_bytes(a,b-a)==bytes.fromhex(e["bytes_hex"])==raw[a-0x140000000:b-0x140000000]
  f=db.functions.get_at(a);assert f and f.start_ea==a
  before=db.functions.get_comment(f,repeatable=True) or ""
  addition="RV 2026-10-18 build131585 selection-controller-v1: "+fact+" Evidence "+relative+".json; live-v2/report.json; verification-live-v1.json."
  after=before if addition in before else (before+"\n"+addition).strip()
  rows.append({"va":hex(a),"before":before,"after":after,"evidence":str(path),"evidence_sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
 out.mkdir(parents=True);(out/"tool.py").write_bytes(Path(__file__).read_bytes())
 (out/"annotations.json").write_text(json.dumps({"input_sha256":db.sha256,"rows":rows,"saved":False,"verification":str(verification)},indent=2)+"\n",encoding="utf-8")
 for row in rows:
  f=db.functions.get_at(int(row["va"],16));assert db.functions.set_comment(f,row["after"],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row["after"]
 return {"annotations":len(rows),"saved":False,"output":str(out)}


def checkpoint(db,notes,output):
 import ida_loader
 notes,output=Path(notes).resolve(),Path(output).resolve()
 assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
 record=json.loads(notes.read_text(encoding="utf-8"))
 for row in record["rows"]:assert db.functions.get_comment(db.functions.get_at(int(row["va"],16)),repeatable=True)==row["after"]
 idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve();assert idb==ROOT/"captures/synthv-unpacked-fixed.exe.i64"
 result={"status":"saved_and_readback_passed","readback_count":len(record["rows"]),"input_sha256":db.sha256,"idb_path":str(idb),"idb_sha256":hashlib.sha256(idb.read_bytes()).hexdigest(),"notes_path":str(notes),"notes_sha256":hashlib.sha256(notes.read_bytes()).hexdigest()}
 output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");return result
