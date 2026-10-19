"""Append fresh native selection read evidence, preserving inherited comments."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_selection_reads_ida import ROOT,BATCH

FACTS={
 'MainEditorView_getSelection':'BODY(env-cell,Var*out,CallContext*) arity0 returns owned OBJECT wrapping embedded editor+C8. Native true owner held across89selection method calls in each round; raw==editor+C8 and primary vptr14159D2A8.',
 'TrackInnerSelectionState_getSelectedNotes':'Arity0/owned ARRAY of owned OBJECT model wrappers. Canonical Note* data40/count4C equal child unwrapped actual C Notes; outer owner stays live until inspection. File12Note group indices0/2, duplicate select stays unique; selected5nonempty arrays per round match actual C pitch/onset/duration/lyrics vs unchanged SVP.',
 'TrackInnerSelectionState_getSelectedPoints':'Arity1 String type -> owned ARRAY INT64 Blick keys, not point indices. ParamDefinition715BC0/715EA0 and lookup763550(selection+E8) can allocate missing set. Native15phases compare official arrays to canonical ParamID8/empty suffix keys and file points. Existing sets only; no observed allocation in this matrix.',
 'TrackInnerSelectionState_hasSelectedNotes':'Arity0 BOOL from canonical int32 Note count4C. Native empty/1/2/deduplicate/unselect/clear/mixed phases track actual owned Note arrays. Does not imply no point selection.',
 'TrackInnerSelectionState_hasSelectedContent':'Arity0 BOOL via SelectionStateBase virtual+48 (primaryslot9 BF93A0). Native true for Note-only, point-only and mixed selections, false after clean clear. No direct virtual call made.',
 'TrackInnerSelectionState_hasUnfinishedEdits':'Arity0 BOOL via base virtual+50 (primaryslot10 BF9410). Native false/true/false around core-only Automation stage/commit with no value shift. Static covers Note118 and BF9310 current-group selected68; only Automation pending live-tested.',
 'TrackInnerSelectionState_selectNote':'Arity1 typed OBJECT Note; compares actual Note virtual parent with current reference target Group. Native current-scope0/2 selections, duplicate0 and mixed0, returns VOID. No out-of-scope/invalid input live call.',
 'TrackInnerSelectionState_unselectNote':'Arity1 typed OBJECT Note -> BOOL, NOT VOID. Calls BFE820(NoteSelection+38,Note*,0). Native removes Note0 while returning false: result reports whether pending edit committed, not removal success or selection emptiness.',
 'TrackInnerSelectionState_clearNotes':'Arity0 -> BOOL, invokes BFE710(selection+38,DL1). Native clears actual Note2 and returns false with no pending edit. Static loop can commit Note118 pending before reset; pending Note branch not live-tested.',
 'TrackInnerSelectionState_selectPoints':'Arity2 String/ARRAY -> VOID. ARRAY tag40 -> header;733020 copies individual INT64 through tag60, conversion+18 and tempcleanup+58. BODY builds host-owned consumed key buffer before BFE400. Borrowed real-layout outer/INT64 children remain byte-identical. Native positive2,duplicate2,all4 source keys; no direct core buffer fabrication.',
 'TrackInnerSelectionState_unselectPoints':'Arity2 String/ARRAY -> VOID. Same independently captured borrowed input/element copy+cleanup ownership route as selectPoints; host-owned consumed buffer to BFE120. Native v2 removes first actual source key from4 to3. v1 accidentally removed missing key from2; both records retained and separately labelled.',
 'TrackInnerSelectionState_clearAll':'Arity0 -> BOOL virtual+58(primaryslot11 BF5460) with DL1. May COMMIT pending edits. Native invokes only after own Automation pending was committed/undone and official unfinished false; mixed1Note/3points clears while returnfalse (no edit commit). Not a safe unconditional cancellation operation.',
 'selectionCtor':'Original instructions install primary14159D2A8, embedded Note selection38, pointsetsE8/F4 and weak currentref180. Fresh native owned getter raw identity/primaryvptr and named-field canonical reads tested on GUI, no raw model writes.',
 'unfinishedCore':'Effective bool(selection*) AL, official primaryslot10. Checks selected Note118 and other snapshots before tail BF9310. Fresh official native BOOL true only during no-shift Automation stage, false after commit. No direct diagnostic call or Note/pitch pending proof.',
 'unfinishedCurves':'Weak handle180 -> token28/alive8 -> cell10 -> Ref200 -> Group curve pointer array48/count54; tests each curve selected count68. Fresh15phase native weak resolution equals actual C-selected ref track6/ref1; official unfinished false/true/false. Expiry/other group/lifetime races not tested.',
 'pointLookup':'Effective lookup/ensure in pointsets container, can allocate32B typed set and own suffix ref. getSelectedPoints is not side-effect-free by contract. Native sampled container already contains ParamID8; before/after getter sets identical in15phases. Missing-set allocation not newly live-tested.',
 'noteRemove':'Effective pending commit/result flag: normal selected Note removal can return false despite changed list. Static pending Note118+mode0 ->Group C104F0 and result1. Fresh native official unselectNote0 returns BOOLfalse and actual array becomes Note2. No pending Note commit test.',
 'notesClear':'DL commit flag: iterates Note118 snapshots to commit and sets BOOL result1 only for those commits; resets canonical count+14, clears other selection state and notifies. Fresh official clearNotes empties selectedNote2 yet returns false. Direct core not diagnostic-called.'}

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status in [('static-replay-v1/report.json','passed_selection_reads_static'),('replay-v2/report.json','passed_raw_selection_reads')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for row in r['inputs']:assert sha(Path(row['path']))==row['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    manifest=json.loads((BATCH/'static-v2/functions/index.json').read_bytes());raw=image.read_bytes();rows=[]
    for item in manifest['functions']:
        name=item['label'];p=BATCH/'static-v2/functions'/(name+'.json');r=json.loads(p.read_bytes());va=int(r['va'],16);b=bytes.fromhex(r['bytes_hex']);assert db.bytes.get_bytes_at(va,len(b))==b==raw[va-0x140000000:va-0x140000000+len(b)]
        fact=FACTS.get(name,'STATIC original function/closure caller captured and byte-replayed; no separate direct diagnostic call. End-to-end official method use is not a complete standalone core ABI/lifetime proof.')
        note=textwrap.fill('RV20261019 build131585 selection-reads-v1: '+fact+' Evidence static-v2(35full functions/13tables),static-replay-v1(115checks/57loaded immutable ranges);live-v2(3terminal/21RPC),replay-v2(618checks).15GUI phases/89selection calls/30ARRAY getters; core-only no-shift stage records a real undo action and official unfinishedtrue; actual undo restores history cursor/stamp, native sample reload restores clean full model/current/history. Pure selection operations do not create model actions. Source/copy/products unchanged. Earlier live-v1/replay-v1(618) retained as partial4->3 scenario; helper-v1 Werror failure before host calls retained. No Frida/hooks/input simulation/raw model writes. No arbitrary receiver/coercion, Note/pitch pending, full GUI edit controller, per-free/render/audio proof. Full ABI goal active.',width=800,break_long_words=False,break_on_hyphens=False)
        f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or '';after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'label':name,'before':before,'after':after,'evidence':str(p),'sha256':sha(p)})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True);assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
