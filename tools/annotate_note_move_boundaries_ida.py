"""Append scoped real move boundary evidence; never overwrite prior notes."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_note_move_boundaries_ida import BATCH
FACTS={0x140BFA7F0:'SCOPED direct LIVE signed time deltas, legal pitch endpoints0/127, left/right adjacent trim and44100000floor; actual nonzeroRef permits negative local onset with absolute0. Original-relative writes, no pitch clamp in contiguous native add/store. Invalid resulting pitch never invoked; settings placement1 unchanged.',0x140BF71F0:'FRESH STATIC ONLY forwards time/pitch inputs and actual Ref fifth to move on NoteSelection+38. Core boundary live tests do not prove full UI drag/controller execution or clamp above this caller.',0x140BEA770:'SCOPED LIVE actual official/exported C pitch reads saved typed Note clone through move then canonical after commit. Legal0/127 endpoints; no out-of-range setter contract change. Direct leaf entry not hooked.',0x140BBEE50:'SCOPED LIVE official zero-arg NUMBER getter and actual exported C pitch match original file or committed boundary oracle. Pitch0 and127 are intentional valid native move results, no invalid pitch invocation.',0x140BE9350:'SCOPED LIVE move origin clamp uses saved min onset plus actual Ref. Nonzero source offset allows negative local onset, visible after commit/redo while absolute0; temporary getters keep original snapshot. Not direct standalone call.',0x140BE9330:'SCOPED LIVE both adjacent trims expose saved file duration until commit, then predicted duration including44100000floor; selected duration unchanged. Undo restores selected/neighbour together. Not per-entry tracing.',0x140766650:'INDIRECT saved-end composition in move placement trimming: compare selected canonical interval against original neighbour saved endpoints, second delta remains original-relative. Floor-bound overlap is retained, not silent public setter clamp. Direct slot3 not diagnostic-called.',0x140BFAD20:'SCOPED LIVE eight move transactions with C undo/redo/undo and native sample reopen percase. Active selected+adjacent snapshots/counters clear; full captured model/current/history restored. No full observer/render/audio/per-free proof.'}

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[];counts=None
    for rel,status in [('static-replay-v2/report.json','passed_note_move_boundaries_static'),('admission-replay-v2/report.json','passed_raw_note_move_boundaries_admission'),('first-replay-v1/report.json','passed_raw_note_move_boundaries_live'),('replay-v1/report.json','passed_raw_note_move_boundaries_live')]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(p),'sha256':sha(p),'checks':len(r['checks'])})
        if rel=='replay-v1/report.json':counts=r['counts'];assert counts['cases']==8 and counts['phases']==64 and counts['moveCalls']==16
    rows=[];raw=image.read_bytes()
    for va,fact in FACTS.items():
        b=db.bytes.get_bytes_at(va,8);assert b==raw[va-0x140000000:va-0x140000000+8];before=db.functions.get_comment(db.functions.get_at(va),repeatable=True) or ''
        note=textwrap.fill('RV20261019 build131585 note-move-boundaries-v1: '+fact+' Evidence static-v1/static-replay-v2(25),admission-replay-v2(640),first-replay-v1(1806),replay-v1('+str(evidence[-1]['checks'])+'); actual counts '+json.dumps(counts,separators=(',',':'))+'. No hooks/input simulation/raw model writes. Source/copy unchanged; full ABI goal active.',width=750,break_long_words=False,break_on_hyphens=False);after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'before':before,'after':after,'bytes_hex':b.hex()})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:assert db.functions.set_comment(db.functions.get_at(int(row['va'],16)),row['after'],repeatable=True)
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)};(out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
