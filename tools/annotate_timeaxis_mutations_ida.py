"""Append evidence-backed TimeAxis comments; preserve inherited annotations."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/timeaxis-crud-v1'
FACTS = {
    'static-v1/add_tempo': 'Script BODY(&env,result*,CallContext*) -> result*, arity2 int64 blick/double BPM; 24B {blick,bpm,seconds=0}. C07610 INSERT returns index/-1. TEST EAX/JNZ means C074A0 UPDATE only at index0; duplicate -1 is a successful no-op, NOT upsert. LIVE negative blick inserts at0 then update, single public undo restores baseline. SDK finite-positive BPM guard is a separate C boundary, not a BODY range check.',
    'static-v1/remove_tempo': 'Script BODY arity1 int64 blick; C07380(axis,blick,undo=1), BOOL Var1415C3930. Actual C hides existence bool: absent returns SV_OK with BOOL false/no action. Origin removal with other marks present has bool true and undo/redo; last-mark removal not exercised.',
    'static-v1/add_meter': 'Script BODY arity3 converts int32 measure/numerator/denominator, builds24B {i32 measure,num,den,padding,i64 blick=0}. Descriptor+Ch is uninitialized padding, NOT proven flags=1. C07070 INSERT returns index/-1, C06EF0 UPDATE only at index0. Duplicate no-op; deleting then reinserting origin with3/4 recomputes later marks and undoes in one insertion transaction. Positive den3/num17 accepted; no BODY range checks.',
    'static-v1/remove_meter': 'Script BODY arity1 int32 measure; C06DD0(axis,measure,undo=1) -> BOOL Var. No guard protecting measure0 in core. C remove origin tested with other marks present; absent returns false with no action. C SDK maps either bool to SV_OK. Last-mark removal remains untested.',
    'cores-static-v1/add_tempo_invoker': 'Closure14159ADF0 slot2 B8F400 adjusts closure+8 to &env and calls BA22D0 BODY. Not a direct TimeAxis*/blick/BPM function. Actual C uses generated catalogue; full bytes independently checked.',
    'cores-static-v1/remove_tempo_invoker': 'Closure141599A88 slot2 B8F4B0 adjusts closure+8 to &env and calls BA2080 BODY. Arity1/result bool belong to BODY/context, not a direct scalar core.',
    'cores-static-v1/add_meter_invoker': 'Closure14159BBD0 slot2 B8F560 adjusts closure+8 to &env and calls BA1DC0 BODY. Three int32 Vars, measure is not a blick-sized argument.',
    'cores-static-v1/remove_meter_invoker': 'Closure14159B850 slot2 B8F610 adjusts closure+8 to &env and calls BA1B70 BODY. One int32 measure, BOOL native result wrapper.',
    'cores-static-v1/tempo_update': 'Despite initial evidence filename tempo_update, C07610 is INSERT(axis,const24Bmark*,u8 recordUndo) -> int32 index/-1. Allocates/copies24B, sorted insertion, duplicate temporary removed and -1 returned; successful insert recomputes/posts14159D6A8 and optionally records action. LIVE hook primary receiver index/-1 and undo1; notification mirror uses a different axis and undo0, so do not aggregate all hook events as one object.',
    'cores-static-v1/tempo_insert': 'Despite filename tempo_insert, C074A0 is UPDATE(axis,const24Bmark*,u8 recordUndo) -> bool AL. Looks up key, false if absent; records old/new24B values, writes BPM+8, recomputes and posts14159D6A8. Official add BODY only calls at insert index0, NOT when duplicate is -1. No direct SDK host NativeFunction used in live probes.',
    'cores-static-v1/tempo_remove': 'Effective bool AL(axis,int64 blick,u8 recordUndo). Finds exact key or returns false without action/notify. Undo action104B snapshots24B mark; erase pointer slot, recompute C06910, post48B descriptor14159D6A8. LIVE existing/absent/origin with remaining marks; GUI primary undo1, separate mirror undo0 observed.',
    'cores-static-v1/meter_update': 'Despite initial filename meter_update, C07070 is INSERT(axis,const24Bmark*,u8 recordUndo) -> int32 index/-1. Copies24B, sorted int32 measure insertion; duplicate deleted and -1 returned. Recompute C069C0, post40B14159D6C0, record104B action. Primary/mirror receiver distinction required in live traces.',
    'cores-static-v1/meter_insert': 'Despite filename meter_insert, C06EF0 is UPDATE(axis,const24Bmark*,u8 recordUndo) -> bool AL. Existing-key lookup, snapshots old/new24B records, writes num+4/den+8, recomputes, posts14159D6C0. Official BODY calls only on index0 insertion. Origin reinsert3/4 exercises both primary insert/update and reversible downstream positions.',
    'cores-static-v1/meter_remove': 'Effective bool AL(axis,int32 measure,u8 recordUndo). Exact-key search, absent false/no action. Origin is not protected here; snapshots104B action, erase, recompute C069C0, post40B14159D6C0. LIVE origin only with remaining marks and immediate restoration/history; not last-mark removal proof.',
    'recompute-static-v1/tempo_recompute': 'Recomputes each24B tempo record seconds+10h from axis double origin+58h and preceding BPM; current count+54h/array+48h. Thus mutation readable span includes origin through60h, distinct from58h count/getter span. Static arithmetic plus independent Fraction oracle matched actual C/official markers, including negative first blick. Span is not allocation or lifetime proof.',
    'recompute-static-v1/meter_recompute': 'Integrates from default {measure0,num4,den4,blick0}; uses signed integer division 2822400000/previousDen, multiplies previousNum and measure delta, writes each24B record blick+10h. No denominator guard inside core. C rejects nonpositive denominators; live tested positive4/8/3 only, exact divisors, not arbitrary overflow/nonintegral beats.',
    'recompute-static-v1/tempo_undo_ctor': '104B insert/remove action ctor(this,axis,int32 index,u8 removal) -> this; snapshots24B mark at+50h, index+48h, removal+4Ch. LIVE public undo/redo restores full sorted tempo values; no detached action lifetime proof.',
    'recompute-static-v1/meter_undo_ctor': '104B insert/remove action ctor(this,axis,int32 index,u8 removal) -> this; copies24B mark from pointer array+38h into action+50h, index+48h/removal+4Ch. LIVE origin reinsertion index0 creates insertion+update actions within one SDK boundary; public undo reverses both. Explicit SDK sessions retain per-setter boundaries rather than grouping two setters.'
}


def annotate(db, output):
    import ida_bytes
    out = Path(output).resolve()
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    assert not out.exists() and out.is_relative_to(BATCH)
    assert Path(db.path).resolve() == image and hashlib.sha256(raw).hexdigest() == db.sha256
    for rel in ('verification-live-v1', 'verification-extension-v2'):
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
        addition = 'RV 2026-10-18 build131585 timeaxis-crud-v1: ' + fact + ' Evidence ' + rel + '.json; live-v2/report.json; extension-v1/report.json; verification-live-v1 and verification-extension-v2. No last-mark/arbitrary stale object/render or universal integer-boundary proof.'
        after = before if addition in before else (before + '\n' + addition).strip()
        rows.append({'va': hex(a), 'before': before, 'after': after, 'evidence': str(path), 'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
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
    assert notes.is_relative_to(ROOT / 'captures') and output.is_relative_to(notes.parent) and not output.exists()
    record = json.loads(notes.read_text(encoding='utf-8'))
    for row in record['rows']:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
    result = {'status': 'saved_and_readback_passed', 'readback_count': len(record['rows']), 'input_sha256': db.sha256, 'idb_path': str(idb),
              'idb_sha256': hashlib.sha256(idb.read_bytes()).hexdigest(), 'notes_path': str(notes), 'notes_sha256': hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result


def annotate_final_mark(db, output):
    """Static empty-axis finding; live containment is recorded separately."""
    import ida_bytes
    out = Path(output).resolve()
    batch = ROOT / 'captures/revalidation-20261019/timeaxis-final'
    assert out.is_relative_to(batch) and not out.exists()
    facts = {
        'tempoRemove': 'Exact-key erase can empty the tempo list; no last-entry guard. An absent key is false/no action. Public C now refuses a sole existing key before session/history; no synthetic replacement.',
        'meterRemove': 'Exact measure-key erase can empty the meter list; no last-entry guard. Public C now refuses a sole existing key, retaining absent-key success/no-op. Measure is int32, not blick.',
        'tempoAt': 'Empty tempo count returns NULL. BA3080 official getTempoMarkAt forwards this result to BCDE00 without a NULL check.',
        'meterAt': 'Empty meter count returns NULL. BA3550 official getMeasureMarkAt forwards this result to BCE160 without a NULL check.',
        'tempoAtBody': 'No empty-axis guard between C072D0 lookup and BCDE00 descriptor construction. Static NULL dereference chain, not a deliberately reproduced live crash.',
        'meterAtBody': 'No empty-axis guard between C07A10 lookup and BCE160 descriptor construction. Static NULL dereference chain, not a deliberately reproduced live crash.',
        'tempoBuilder': 'First source-field read dereferences the supplied tempo pointer. Does not accept NULL from empty-axis lookup.',
        'meterBuilder': 'First source-field read dereferences the supplied meter pointer. Does not accept NULL from empty-axis lookup.',
        'tempoMenu': 'Delete-mark item availability requires signed int64 mark position !=0. This UI protection is separate from the unguarded removal core.',
        'meterMenu': 'Delete-mark item availability requires int32 measure index !=0. This UI protection is separate from the unguarded removal core.',
        'tempoSeconds': 'Empty tempo list explicitly defaults to120 BPM plus axis startTimeSeconds; does not make the official mark-at descriptor path safe.',
        'tempoBlicks': 'Empty tempo list explicitly defaults to120 BPM with axis startTimeSeconds adjustment; distinguish from unsafe mark-at descriptor path.',
    }
    raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    rows = []
    for label, fact in facts.items():
        path = batch / 'static' / (label + '.json')
        e = json.loads(path.read_text(encoding='utf-8'))
        a, b = int(e['va'], 16), int(e['end_va'], 16)
        assert ida_bytes.get_bytes(a, b-a) == bytes.fromhex(e['bytes_hex']) == raw[a-0x140000000:b-0x140000000]
        f = db.functions.get_at(a)
        assert f and f.start_ea == a
        before = db.functions.get_comment(f, repeatable=True) or ''
        addition = 'RV 2026-10-19 build131585 timeaxis-final/static: ' + fact + ' Complete function bytes match original unpacked image. Generic Lua bridge retains native semantics.'
        after = before if addition in before else (before + '\n' + addition).strip()
        rows.append({'va': hex(a), 'before': before, 'after': after, 'evidence': str(path), 'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'input_sha256': db.sha256, 'rows': rows, 'saved': False}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        f = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(f, row['after'], repeatable=True)
        assert db.functions.get_comment(f, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}
