"""Append C Track evidence to the authoritative IDB; save separately via MCP."""
from pathlib import Path
import hashlib
import json

from annotate_object_creation_ida import checkpoint

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'
CONSUMER_FUNCTIONS = {
    'libraryCountClosure': 0x140B8F770, 'libraryCountBody': 0x140BA1140,
    'libraryGroupClosure': 0x140B8FB90, 'libraryGroupBody': 0x140BA0280,
    'nestedParent': 0x140709A80, 'nestedDetached': 0x140D9B110,
    'noteCtor': 0x140BEACD0, 'automationCtor': 0x140BE39D0,
    'refDefaultCtor': 0x140C0D2F0, 'refTargetCtor': 0x140C11930,
}


def capture_consumers(db, output):
    """Bounded static evidence for current library and parent consumers."""
    import struct
    from annotate_lock_imports_ida import identity, sha
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True)
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    report = dict(status='incomplete', image=str(image), image_sha256=sha(image),
                  idb=str(idb), functions=[], tables=[])
    for label, address in CONSUMER_FUNCTIONS.items():
        f = db.functions.get_at(address)
        assert f and f.start_ea == address and 0 < f.end_ea-address < 32768
        code = db.bytes.get_bytes_at(address, f.end_ea-address)
        assert code == raw[address-0x140000000:f.end_ea-0x140000000], label
        path = out/(label+'.json')
        path.write_text(json.dumps(dict(va=hex(address), end_va=hex(f.end_ea), bytes_hex=code.hex(),
            disassembly=db.functions.get_disassembly(f), pseudocode=db.functions.get_pseudocode(f).to_text()), indent=2)+'\n', encoding='utf8')
        report['functions'].append(dict(label=label, path=str(path), sha256=sha(path)))
    tables = [('NotePrimaryPrefix', 0x14159CCD0, 4, 0x140709A80),
              ('AutomationPrimaryPrefix', 0x14159CA50, 4, 0x140709A80),
              ('RefPrimaryPrefix', 0x14159CB38, 4, 0x140709A80),
              ('libraryCountClosure', 0x1415999E0, 3, 0x140B8F770),
              ('libraryGroupClosure', 0x141599900, 3, 0x140B8FB90)]
    for label, address, count, last in tables:
        code = db.bytes.get_bytes_at(address, count*8)
        assert code == raw[address-0x140000000:address-0x140000000+count*8]
        assert struct.unpack('<'+'Q'*count, code)[-1] == last, label
        report['tables'].append(dict(label=label, va=hex(address), bytes_hex=code.hex()))
    report['status'] = 'passed_library_parent_static'
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    return dict(status=report['status'], functions=len(report['functions']))


FACTS = {
    'factory-static-v1/factory_body': 'BODY(env-cell,Var*out,ctx),1..2 args: optional argv[1] receives two owning copies through tag+60h and cleanup through tag+58h. Borrowed synthetic OBJECT shells cannot be used here. Fixed C obtains real owned Group result from Track.getGroupReference(1)->Ref.getTarget, retains it across SV.create and cleans it afterwards. C NULL-name/long UTF8 Track and detached main Ref creation/disposal passed. Earlier c-live-v2 PID83240 exit has no final exception attribution.',
    'factory-dispatch-static-v1/factory_dispatch': 'Actual C Track factory retains the owned native OBJECT wrapper in a GUI-only SDK owner list. finish retains it; end/eval-error/open discard releases untransferred models; successful Project.addTrack transfers model ownership then releases SDK wrapper. Does not introduce a new raw allocation/free ABI.',
    'c-getters-static-v1/getMainRef': 'Closure14159B7E0 slot2 invoker -> BODY BA8F30, argc1; generated catalogue remains owner of registration addresses.',
    'c-getters-static-v1/getTarget': 'Closure141598E80 slot2 invoker -> BODY BADE70, argc0. C main-reference factory uses this owned result as optional OBJECT input.',
    'c-getters-static-v1/libraryCount': 'Closure1415999E0 slot2 invoker -> BODY BA1140, argc0; C populated Track validation consumes NUMBER count.',
    'c-getters-static-v1/libraryGroup': 'Closure141599900 slot2 invoker -> BODY BA0280, argc1; C library validation uses numeric Lua-base1 index and releases returned OBJECT.',
    'c-getters-static-v2/mainRefBody': 'BODY(env-cell,out,ctx) validates Track and index; Lua1 selects embedded Track+3F0h Ref. env wrapping returns owned OBJECT. C keeps result until getTarget has returned; synthetic self is only a borrowed non-copying input.',
    'c-getters-static-v2/targetBody': 'BODY(env-cell,out,ctx),argc0; typed Ref+200h target nonNULL -> env wrapper and retained OBJECT, else VOID. Successful C main-target path requires OBJECT and independently checks raw target identity.',
    'c-getters-static-v2/libraryCountBody': 'BODY(env-cell,out,ctx),argc0; typed Project count+BCh -> NUMBER1415C0F80. C consumes count and releases result; no new handwritten Project library-container macro.',
    'c-getters-static-v2/libraryGroupBody': 'BODY(env-cell,out,ctx),argc1; numeric index subtracts env index base and bounds-checks, returns owned Group OBJECT. String UUID lookup/missing NULL is a separate static branch; this C consumer uses numeric branch only.',
    'entry-static-v1/project_add_track_body': 'Actual C sv_project_add_track invokes official one-Track closure, accepts NUMBER result and converts Lua-base1 index internally. Validates detached/type/unfinished/current Project and stored Ref target UUID library membership before BODY. Empty C-created and official populated/library Track attach and undo/redo/undo passed. NOT stale/foreign Project/all clone topologies proof.',
    'factory-static-v1/project_add_track_core': 'int32(Project*,Track**consumed,int32 insertion,u8 undo). Actual C addTrack observed insertion-1/undo1, holderNULL/native C11 vs BODY Lua12; model survives env end. Redo uses explicit insertion11/undo0 and reconstructed model.',
    'factory-static-v1/ref_ctor': 'Ref ctor(this,NoteGroup*,u8 isMain) copies Group UUID+40h to Ref+48h and binds raw target+200h. Actual C detached add-main-ref passes a real owned Group wrapper through copying SV.create and disposes populated tree. An attached Track main-group target is rejected before factory/BODY.',
    'factory-static-v1/track_add_ref_core': 'int32(Track*,Ref**consumed,int32 insertion,u8 undo). Actual C detached add-main-ref passes insertion0/undo1, holderNULL, returns C1; subsequent Project.addTrack rejects stored main UUID absent from library with OUT_OF_PROJECT before BODY. No duplicate-key/multi-project C proof.',
    'redo-uuid-static-v3/track_action_reinsert': 'Track action reinsert alloc620h -> C12050 ctor -> C08820 copy -> BEFBD0 insert(undo0). Main group UUID is freshly constructed. Official reference and three actual C/RPC attach undo-redo-undo cycles observe fresh main UUID; exact UUID equality across redo is an invalid test expectation. Earlier redo-uuid-static-v2/track_action_insert file is C17520 REMOVE, despite its filename.',
    'destructors-static-v1/track_scalar_dtor': 'C owner disposal tracked per observed constructor lifetime. c-live-v3 wrongly counted two destructors at same raw address on reload. c-live-v4 observes original gen3 delete, nonfactory ctor gen4 at same address, gen4 delete, then ctor gen5; independent verifier rejects duplicate destruction within one generation. Diagnostic generations do not add public raw-pointer lifetime protection.',
}


def annotate(db, output):
    import ida_bytes
    out = Path(output).resolve()
    assert not out.exists() and out.is_relative_to(BATCH)
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    assert Path(db.path).resolve() == image and db.base_address == 0x140000000
    assert hashlib.sha256(raw).hexdigest() == db.sha256
    for rel in ('c-live-v4', 'c-replay-v1', 'c-restored-content-v1'):
        report = json.loads((BATCH / rel / 'report.json').read_text(encoding='utf-8'))
        assert report['status'] == 'passed' and all(c['passed'] for c in report['checks'])
    rows = []
    for rel, fact in FACTS.items():
        path = BATCH / (rel + '.json')
        evidence = json.loads(path.read_text(encoding='utf-8'))
        start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        assert ida_bytes.get_bytes(start, end-start) == bytes.fromhex(evidence['bytes_hex']) == raw[start-0x140000000:end-0x140000000]
        function = db.functions.get_at(start)
        assert function and function.start_ea == start
        before = db.functions.get_comment(function, repeatable=True) or ''
        addition = ('RV 2026-10-18 build131585 object-creation-v1 C verification: ' + fact +
                    ' Evidence ' + rel + '.json; c-live-v4/c-replay-v1. Sample-copy only, no general reentrancy/render/allocation-failure safety.')
        after = before if addition in before else (before + '\n' + addition).strip()
        rows.append({'va': hex(start), 'before': before, 'after': after, 'evidence': str(path),
                     'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'input_sha256': db.sha256, 'rows': rows, 'saved': False}, indent=2)+'\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(function, row['after'], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}
