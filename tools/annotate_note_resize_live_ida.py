"""Append independently replayed resize and adjacency findings to authoritative IDA."""
import json,textwrap
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from extract_note_resize_ida import ROOT,BATCH

FACTS={0x140BFA2C0:'Effective ignored-return(NoteSelection* RCX,uint8 left DL,int32 pixels R8D,actual grid R9,actual Ref fifth).20native calls across10distinct cases. Signed pixels/actual scale and original-relative second call match independent file/integer oracle; left/right neighbour trim, selected minimum, absolute origin clamp, neighbour end bounds and pair branch all covered. Fixed8/snap1/configured overlapless1, zero-offset realRef only.',
0x140BFAE90:'Effective ignored-return(NoteSelection*,uint8 flag). Only flag0 live: selected1/2 get typed clones and separate312Boriginal copies before resize. Official UI normal edge path flag0; alternate flag1 clears duration before copying originals and remains UNTESTED. Cache may persist inactive after reload; count is not a pending flag.',
0x140BFAD20:'Effective ignored-return(NoteSelection*).10commits include4single-neighbour trim cases and2pair cases. Clears selected and adjacent snapshot flags/clone owners and48/50 pointers. One transaction per case; actual20undo/10redo restore all affected notes, including neighbour. No full UI controller claim.',
0x140766650:'STATIC actual Note secondary vtable slot3 int64(secondary_this), virtual onset+virtual duration. INDIRECT resize bounds agree with saved original end while adjacent canonical onset/duration change. Direct standalone end call not tested.',
0x140BE9350:'Scoped native resize reads add16divergent canonical/onset visibility records across10cases. Secondary Note+38 interface reads saved times while active118, canonical after commit.80phases/960Note records; direct method entry not hooked.',
0x140BE9330:'Scoped native resize reads add32divergent canonical/duration visibility records across10cases. Selected and adjacent canonical duration can differ from official and actual C snapshots until commit.80phases/960Note records/2880official scalar values and2880actual C values. Direct entry not hooked.',
0x140C109B0:'INDIRECT resize composition: selected snapshots plus left/right neighbour snapshots give real group counter1->2 in single-neighbour cases,2 for pair.44active typed clone/time snapshot records across10cases, saved file values correct. Only true owned group/note indices, no invalid receiver or standalone tracing.',
0x140C104F0:'INDIRECT commit composition: selected plus optional neighbours closed into one real transaction per10cases, flags/counters/clone owners clear.20undo/10redo restore all; no raw mutation bracketing introduced.',
0x140BBE9F0:'Official BODY onset reads from actual closures plus actual public C reads match independent file/resize/snapshot oracle.16divergent canonical onset records. Native results owned/released; no arbitrary lifetime proof.',
0x140BBE590:'Official BODY duration reads from actual closures plus actual public C reads match independent file/resize/snapshot oracle.32divergent canonical duration records;2880official and2880C total scalar values,960Note records. Native results owned/released.',
0x140BEAB20:'INDIRECT adjacent resize trim branch calls this notify helper statically; exact loaded bytes and end-to-end model/history agree. No hook, direct entry trace or independent listener/render completion proof. Native session finish completes before unload.',}
DATA={0x14159CCA8:'STATIC loaded actual Note time interface slots1/2/3=onset/duration/end. End uses virtual snapshot getters, not canonical sum; indirect bound behavior corroborated by10resize cases. No standalone virtual end call.',0x141366010:'Original Editor/overlaplessResizingMode descriptor returnsAL1. Runtime single selection trims adjacent Note; pair branch leaves unselected neighbours unchanged even with overlap. Corroborates enabled-mode branch only; no preference writes or disabled-mode live proof.'}

def annotate(db,output,repair_from=None):
    import ida_bytes
    image,_=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();evidence=[];counts={}
    for rel in ('write-replay-v1/report.json','write-left-limit-replay-v1/report.json','write-right-limit-replay-v1/report.json'):
        p=BATCH/rel;r=json.loads(p.read_bytes());assert r['status']=='passed_raw_note_resize_live' and all(x['passed'] for x in r['checks'])
        for x in r['inputs']:assert sha(Path(x['path']))==x['sha256']
        for k,v in r['counts'].items():counts[k]=counts.get(k,0)+v
        evidence.append({'path':str(p),'sha256':sha(p)})
    assert counts=={'cases':10,'phases':80,'methodCalls':3332,'resizeCalls':20,'noteRecords':960,'officialNoteValues':2880,'sdkNoteValues':2880,'activeClones':44,'unfinishedTrue':30,'divergentOnsetReads':16,'divergentDurationReads':32,'adjacentPhases':8},counts
    raw=image.read_bytes();rows=[];repair={}
    if repair_from:
        old=Path(repair_from).resolve();assert old.is_relative_to(BATCH);repair={x['va']:x for x in json.loads((old/'annotations.json').read_bytes())['rows']}
        assert sha(old/'tool.py')==json.loads((old/'annotations.json').read_bytes())['tool_sha256']
    for kind,items in (('function',FACTS),('data',DATA)):
        for va,fact in items.items():
            b=ida_bytes.get_bytes(va,8);assert b==raw[va-0x140000000:va-0x140000000+8];before=(db.functions.get_comment(db.functions.get_at(va),repeatable=True) if kind=='function' else ida_bytes.get_cmt(va,True)) or ''
            note='RV20261019 build131585 note-selection-resize-v1 LIVE: '+fact+' Evidence edge-static-v1/edge-static-replay-v2(17checks/64immutable gates),write-live-v1(8cases),write-left-limit-v1,write-right-limit-v1 and corresponding independent raw replays(12195/1557/1557checks). First left-adjacent admission separately retained in write-first-v1/replay-v2(1556). Source-copy hash577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098;source never changed, native sample reopened after everycase; captured model/current/history clean restored. No Frida/hooks/input simulation/raw model writes. No flag1,fullUI,other modes/nonzeroRef-offset,individual-free/render/audio proof. Full ABI goal active.'
            if repair:
                old=repair[hex(va)];assert old['after'].startswith(before) and before.startswith(old['before']);before=old['before']
            if kind=='data':
                fact='snapshot end confirmed indirectly.' if va==0x14159CCA8 else 'enabled single trims neighbour; pair does not; disabled untested.'
                note='RV20261019 resize10cases: '+fact+' Evidence note-selection-resize-v1/write-replay-v1; ledger.'
            else:note=textwrap.fill(note,width=750,break_long_words=False,break_on_hyphens=False)
            after=before if note in before else (before+'\n'+note).strip()
            if kind=='data':assert len(after.encode('utf-8'))<1024
            rows.append({'kind':kind,'va':hex(va),'before':before,'after':after,'bytes_hex':b.hex()})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'evidence':evidence,'counts':counts,'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        va=int(row['va'],16)
        if row['kind']=='function':assert db.functions.set_comment(db.functions.get_at(va),row['after'],repeatable=True)
        else:assert ida_bytes.set_cmt(va,row['after'],True)
    return {'appended':len(rows),'save_required':True,'counts':counts}

def checkpoint(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not(out/'checkpoint.json').exists();p=out/'annotations.json';rows=json.loads(p.read_bytes())['rows']
    for row in rows:
        va=int(row['va'],16);actual=db.functions.get_comment(db.functions.get_at(va),repeatable=True) if row['kind']=='function' else ida_bytes.get_cmt(va,True);assert actual==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(p),'input_sha256':sha(image)};(out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
