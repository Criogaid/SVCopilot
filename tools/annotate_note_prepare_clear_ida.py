"""Append independently replayed flag1 prepare evidence, preserving old notes."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_note_prepare_clear_ida import BATCH

FACTS={
0x140BFAE90:'STATIC nonzero DL takes typed Group prepare/snapshot then writes canonical duration0; zero branch snapshots without clear. Both rebuild originals afterwards using copyBE9440/312B stride. SCOPED LIVE flag1 eight cases:10prepared canonical durations0 but saved getter duration remains positive file value. Return ignored.',
0x140C109B0:'INDIRECT flag1 composition: prepare snapshot precedes canonical duration clear.38active clone/saved-time observations match source file while originals have post-clear duration0. Not direct standalone call or per-allocation instrumentation.',
0x140C104F0:'INDIRECT flag1 resize commit composition eight transactions,16undo/8redo, selected and adjacent notes restore together. No per-call hook or independent direct return proof.',
0x140BE9440:'INDIRECT original-copy composition after flag1 canonical clear:70original-array observations duration0. This312B copy baseline is separate from positive undo snapshot. Cached originals remain0 through commit/undo/redo/restored before project reopen; no cache lifetime proof across reopen, not pending indication.',
0x14070FBE0:'STATIC prepare clears originals before reserve/rebuild; INDIRECT eight live flag1 cases with correct post-clear copies. No standalone destructor/per-free proof.',
0x140BE9330:'SCOPED LIVE duration visible through official and actual C getter preserves positive undo snapshot through flag1 prepare/resize despite canonical0.38duration canonical-vs-getter divergences; originals0 must not replace saved time. Not direct hooked call.',
0x140BBE590:'SCOPED LIVE actual official getter and exported C duration values match file/snapshot/zero-baseline oracle across64phases.800Note records/2400official and2400C scalar values collectively. Public setter zero acceptance not inferred.',
0x140BE9350:'SCOPED LIVE flag1 left/right core resize:8onset canonical-vs-getter divergences; saved file onset visible until commit. Actual nonzero Ref matters for18time outputs. Not standalone direct call.',
0x140BBE9F0:'SCOPED LIVE official and actual C onset match file/snapshot/integer-snap oracle through flag1 prepared/resized/committed/undo/redo states. Shared aliases add1216Note records/3648actual C scalar values. No raw field writes.',
0x140BFA2C0:'SCOPED LIVE16direct resize calls/eight flag1 cases, fixed actual division8/snap1. Right grows from zero-duration originals, left keeps post-clear original end(onset), not file end. NonzeroRef global snap differs from forced0 in18time outputs. Two left cases are direct core combinations, not full UI event proof.',
0x140D08860:'FRESH STATIC ONLY UI caller editor+100 NoteSelection prepare flag1 then right resize controller(EDX0), real grid editor+B8. This UI event code NOT invoked. Core flag1 live cases do not prove full new-note/create UI workflow.'}

def annotate(db,output):
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[]
    for rel,status,n in [('static-replay-v1/report.json','passed_note_prepare_clear_static',20),('admission-replay-v1/report.json','passed_raw_note_prepare_clear_admission',640),('first-replay-v1/report.json','passed_raw_note_prepare_clear_live',1797),('replay-v1/report.json','passed_raw_note_prepare_clear_live',15424)]:
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']==status and len(r['checks'])==n and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        evidence.append({'path':str(p),'sha256':sha(p)})
    rows=[];raw=image.read_bytes()
    for va,fact in FACTS.items():
        b=db.bytes.get_bytes_at(va,8);assert b==raw[va-0x140000000:va-0x140000000+8];f=db.functions.get_at(va);before=db.functions.get_comment(f,repeatable=True) or ''
        note=textwrap.fill('RV20261019 build131585 note-prepare-clear-v1: '+fact+' Evidence static-v1/static-replay-v1(20/64loaded gates),admission-replay-v1(640),first-replay-v1(1797),replay-v1(15424); full live18terminal/109RPC/2018controller checks.8cases/64phases/2774methods/16resize;8native sample reopens restore captured model/current/history. No hooks/input simulation/raw writes. Failure-only zero-pixel normalization never triggered. Other grids/settings/full UI/render/audio/per-free remain unverified; full ABI goal active.',width=750,break_long_words=False,break_on_hyphens=False)
        after=before if note in before else (before+'\n'+note).strip();rows.append({'va':hex(va),'before':before,'after':after,'bytes_hex':b.hex()})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:assert db.functions.set_comment(db.functions.get_at(int(row['va'],16)),row['after'],repeatable=True)
    return {'appended':len(rows),'save_required':True}

def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)};(out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r

def correct_cache_scope(db,output):
    """Correct only our v1 suffix; all pre-existing useful notes stay intact."""
    identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    previous=BATCH/'ida-v1/annotations.json';old=json.loads(previous.read_bytes());rows=[]
    for row in old['rows']:
        va=int(row['va'],16);current=db.functions.get_comment(db.functions.get_at(va),repeatable=True);assert current==row['after']
        if va==0x140BE9440:
            assert current.startswith(row['before']);suffix=current[len(row['before']):];assert suffix.count('Cached originals remain0 after commit/undo/reload; not pending indication.')==1
            suffix=suffix.replace('Cached originals remain0 after commit/undo/reload; not pending indication.','Cached originals remain0 through commit/undo/redo/restored before project reopen; no cache lifetime proof across reopen, not pending indication.')
            revised=row['before']+'\n'+textwrap.fill(suffix.strip(),width=750,break_long_words=False,break_on_hyphens=False);assert revised.startswith(row['before']);row={**row,'after':revised}
        rows.append(row)
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':old['evidence']+[{'path':str(previous),'sha256':sha(previous)}],'tool_sha256':sha(Path(__file__)),'correction':'v1 cache lifetime wording included reopen without observation; v2 corrects only own suffix, all pre-milestone notes preserved.'},indent=2)+'\n',encoding='utf-8')
    for row in rows:assert db.functions.set_comment(db.functions.get_at(int(row['va'],16)),row['after'],repeatable=True)
    return {'notes':len(rows),'corrected_own_suffix':1,'save_required':True}
