"""Append bounded creation/attachment evidence; never replace old IDA comments."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'
FACTS = {
    'entry-static-v1/factory_invoker': 'Closure14159A9A8 slot2 adjusts closure+8 to &env, calls BCA680 BODY. Not raw Track factory ABI.',
    'entry-static-v1/track_add_ref_invoker': 'Closure14159AB78 slot2 adjusts closure+8 to &env, calls BA88D0 BODY. Raw core C11F40 has different receiver/arguments.',
    'entry-static-v1/project_add_track_invoker': 'Closure14159AF08 slot2 adjusts closure+8 to &env, calls B9F300 BODY. Not project command-controller ABI.',
    'factory-static-v1/factory_body': 'BODY(&env,Var*out,CallContext*) accepts 1..2 args. Copies optional second Var (default VOID), calls BCA890, returns owned OBJECT1415C38B0. LIVE Track with1/2 args and Ref default/library/main target; argc2 catalogue does not encode optionality.',
    'factory-dispatch-static-v1/factory_dispatch': 'SV.create dispatch allocates Track620h/C12050, NoteGroup2D0h/C12D10, Ref218h/C11930(raw,target,isMain0) or default C0D2F0. Env slot1 wraps model. LIVE detached Track/Ref ctor, wrapper and disposal only; other factory cases not proved.',
    'constructors-static-v1/track_ctor': 'Track ctor(this)->this, allocation620h. Embedded main group+120h belongs to Track; main Ref+3F0h isMain1 targets that group. LIVE detached name empty/index-1/group count1 and main ownership; one official addTrack and history cycle also observed.',
    'factory-static-v1/ref_ctor': 'Ref ctor(this,NoteGroup*nonNULL,u8 isMain)->this, allocation218h; target+200h, UUID copy+48h. LIVE factory passes0; valid construction targeting embedded main group does NOT authorize attached Track.addGroupReference (official BODY rejects it).',
    'constructors-static-v1/ref_default_ctor': 'Default Ref ctor(this)->this, allocation218h, target/parent NULL. LIVE detached wrapper release calls scalar deleting dtor flags1 exactly once. Later setTarget is not covered.',
    'handles-static-v1/owning_handle_ctor': 'Native48B handle ctor(this,rawModel)->this. LIVE cell+10h contains raw, control+18h strong2, control+28h strong1 after construction. Model lifetime belongs to this native ownership path, not unwrapped raw pointer.',
    'handles-static-v4/handle_base_dtor': 'Base handle dtor checks handle+28h control strong(+8)==1, handle+18h control strong(+8)==2 and model detached virtual before scalar delete(flags1); releases control owners. LIVE five detached factories each deleted once inside release; attached Ref/Track survive env disposal and are deleted on first undo. Decimal40 is28h, not40h.',
    'ownership-static-v1/env_wrap_new': 'Env slot1 wrapper(env,raw) allocates DynamicObject32B and handle48B/C75F380, registers __ptr__ and class methods. Factory output is an owning wrapper. LIVE downstream handle ctor/disposal and output identity; generic wrapper error branches remain static.',
    'ownership-static-v1/env_index_base': 'Lua environment slot2 returns int32 constant1. Official addRef/addTrack BODY adds this base to core C index. LIVE Ref C1->Lua2, Track C11->Lua12 in sample attachment-v2.',
    'entry-static-v1/track_add_ref_body': 'Arity1 resolves typed Track/Ref, requires detached Ref and nonNULL target. For attached Track, target parent must equal destination Project. LIVE embedded main target rejected before core; library target accepted, sorted C1/Lua2. Offset0 does not mean append.',
    'entry-static-v1/project_add_track_body': 'Arity1 resolves Project/Track, requires detached Track; extra Ref UUIDs must identify library groups. Calls BEFBD0(project,Track**holder,-1,undo1), adds Lua base1. LIVE empty newly created Track accepted; rejection branches/extra-ref library resolution not all exercised.',
    'factory-static-v1/track_add_ref_core': 'int32(Track*,Ref**consumed,int32 insertion,u8 undo). Sets parent, clears holder, insertion<=0 sorted inserts by range begin/duration; >0 explicit extras slot insertion-1. Returns extras slot+1 (C index incl embedded main0), NOT offset. Posts14159DE08, records616B action. LIVE official Ref C1/Lua2, holderNULL, end survives, undo/redo/undo restores file projections. SDK legacy count+result/main target is wrong.',
    'factory-static-v1/project_add_track_core': 'int32(Project*,Track**consumed,int32 insertion,u8 undo). Official passes-1,1, clears holder, returns C track index. LIVE new named Track C11/Lua12, correct embedded-main ownership, end survives, C undo/redo/undo. SDK sv_project_add_track still UNSUPPORTED; official reference is not SDK implementation proof.',
    'sorted-ref-static-v1/ref_insert_sorted': 'Extras owning pointer array: C08320 computes sorted slot; grow/shift/write Ref*, increment count; returns slot. Full bytes match input. LIVE new range begin0 precedes old begin2822400000, inserted extras0/C1. No equal-key live coverage.',
    'sorted-ref-static-v2/ref_insertion_search': 'Search(array data,new Ref,count fifth stack arg), initializes low0 (R9 unused). Compares signed int64 secondary Ref+38h slots1/2 lexicographically (range begin,duration). Equal key at current low returns low+1 immediately; otherwise midpoint narrows, final compare inserts after low if >=0. Not general lower_bound/upper_bound. LIVE strict-before-all sample only.',
    'sorted-ref-static-v3/ref_compare': 'Effective int32(ignoredRCX,rangeInterfaceA,rangeInterfaceB): signed int64 slot1 then slot2 compare -> -1/0/1. Secondary Ref+38h interface, NOT blickOffset comparator. Full bytes match input; tie behavior is search policy, not comparator alone.',
    'sorted-ref-static-v4/ref_sort_key1': 'int64(Ref+38h): normal range begin=rawRef+68h; forwards to snapshot secondary interface when raw+210h !=NULL and raw+1E8h !=0. Distinct from time offset raw+58h. LIVE sample insertion order only; no transient branch execution.',
    'sorted-ref-static-v4/ref_sort_key2': 'int64(Ref+38h): normal end raw+70h (negative -> C0A8A0(raw)) minus begin raw+68h. Snapshot forwards secondary slot2 under same conditions as begin. This is duration sort key. Static only for fallback/snapshot internals.',
    'sorted-ref-static-v5/ref_effective_end': 'int64(rawRef) derives fallback end: follows snapshot chain; instrumental uses parent Project TimeAxis/sample duration; vocal uses target last note end+blickOffset, clamped to >=0, or max(offset,0) when empty. Full bytes match input; branches not independently live-covered here.',
    'ownership-static-v1/ref_undo_ctor': '616B Ref insertion/removal action snapshots Ref by value and stores Track/index/removal. LIVE actual public C undo/redo/undo restores sorted reference projection; no arbitrary detached action lifetime proof.',
    'ownership-static-v1/track_undo_ctor': '1648B Track insertion/removal action stores Project/index/removal and by-value Track copy. LIVE one empty named Track insertion/undo/redo/undo, not populated Track clone parity.',
    'destructors-static-v1/track_scalar_dtor': 'Scalar deleting dtor(this,u8 flags), flags1 observed on final detached native handle release and first undo of attached created Track. Delegates base dtor/free; no direct diagnostic call.',
    'destructors-static-v1/ref_scalar_dtor': 'Scalar deleting dtor(this,u8 flags), flags1 observed for default/library/main-target detached refs and first undo after successful attached library Ref. No raw model free issued by probe.',
    'parent-static-v1/nested_get_parent': 'Effective pointer(rawModel) returns field+28h. Field is polymorphic parent/index provider; Track main group parent is Track, library group parent is Project. Do not treat every object+28h as NoteGroup*.',
    'parent-static-v1/nested_detached': 'Effective bool(rawModel): parent/index-provider field+28h ==NULL. Used by official attachment validation and last detached-owner deletion, not a separate stored detached flag.',
}


def annotate(db, output):
    import ida_bytes
    out = Path(output).resolve()
    raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert not out.exists() and out.is_relative_to(BATCH)
    assert Path(db.path).resolve() == ROOT / 'captures/synthv-unpacked-fixed.exe'
    assert hashlib.sha256(raw).hexdigest() == db.sha256
    for rel in ('factory-replay-v2', 'attachment-replay-v2'):
        replay = json.loads((BATCH / rel / 'report.json').read_text(encoding='utf-8'))
        assert replay['status'] == 'passed' and all(c['passed'] for c in replay['checks'])
    rows = []
    for rel, fact in FACTS.items():
        path = BATCH / (rel + '.json')
        e = json.loads(path.read_text(encoding='utf-8'))
        a, b = int(e['va'], 16), int(e['end_va'], 16)
        assert ida_bytes.get_bytes(a, b - a) == bytes.fromhex(e['bytes_hex']) == raw[a - 0x140000000:b - 0x140000000]
        f = db.functions.get_at(a)
        assert f and f.start_ea == a
        before = db.functions.get_comment(f, repeatable=True) or ''
        addition = ('RV 2026-10-18 build131585 object-creation-v1: ' + fact +
                    ' Evidence ' + rel + '.json; factory-live-v2/attachment-live-v2 and independent replay-v2. No SDK creation implementation, general stale safety or render proof.')
        after = before if addition in before else (before + '\n' + addition).strip()
        rows.append({'va': hex(a), 'before': before, 'after': after, 'evidence': str(path),
                     'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'input_sha256': db.sha256, 'rows': rows, 'saved': False}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        f = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(f, row['after'], repeatable=True)
        assert db.functions.get_comment(f, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}


def checkpoint(db, notes, output):
    import ida_loader
    notes, output = Path(notes).resolve(), Path(output).resolve()
    assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
    record = json.loads(notes.read_text(encoding='utf-8'))
    for row in record['rows']:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
    result = {'status': 'saved_and_readback_passed', 'readback_count': len(record['rows']), 'input_sha256': db.sha256,
              'idb_path': str(idb), 'idb_sha256': hashlib.sha256(idb.read_bytes()).hexdigest(),
              'notes_path': str(notes), 'notes_sha256': hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
