"""Append static attribute setter facts; save through IDA MCP before checkpoint."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def annotate(db, output):
    image, _ = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate = json.loads((BATCH / 'static-replay-v2/report.json').read_bytes())
    assert gate['status'] == 'passed_static_note_attribute_binding_schema_and_transaction_sites'
    assert len(gate['checks']) == 106 and all(row['passed'] for row in gate['checks'])
    for row in gate['inputs']: assert sha(Path(row['path'])) == row['sha256']
    facts = {
        'setAttributes': 'STATIC ONLY BODY(env-cell,Var*out,CallContext*)->out,arity1/VOID; '
            'closure14159A2F0 slot2 B8B0A0 adds8. Resolves Note and argument DynamicObject before '
            'parent Group pending+2C0 guard. Attached prepareC109B0; BEA700 notification; '
            'commitC104F0(index,-1,1). Detached skips group undo.8 overrides atNote+80..9C use '
            'numeric slot+20 then float32 with no intervening BODY bound; missing keys skip. '
            'Metadata+0A zero is NOT strict Number/String identity. Bool slot+30 at+B1/+B0; '
            'language/phoneset String slot+28 transfers owned pointer at+B8/+C0 and releases old. '
            'phonemes array metadata+8/slot+40 clears count, skips non-DynamicObject elements, '
            'rebuilds20B entries (4floats plus zero int32); finite position/activity clamp0..1, '
            'strength-1..1, leftOffset directly converts; absent phonemes preserves. '
            'No live input admission, setter/error/NaN/temporary/notification completion or undo proof; '
            'not a public C attrs struct writer.',
        'noteNotify': 'STATIC caller setAttributes invokes this after field updates and before '
            'attached group commit. Builds32B descriptor14159CC78 from host Note queryBE8E10 '
            'then tail-posts D9B120 with flag0. Return ignored. '
            'Not the numeric setter helper BEAB20. No direct call ABI or notification completion live proof.'}
    raw = image.read_bytes()
    rows = []
    for label, fact in facts.items():
        path = BATCH / 'static-v2' / (label + '.json')
        body = json.loads(path.read_bytes())
        va, end = int(body['va'], 16), int(body['end_va'], 16)
        assert db.bytes.get_bytes_at(va, end - va) == bytes.fromhex(body['bytes_hex']) == raw[va - 0x140000000:end - 0x140000000]
        function = db.functions.get_at(va)
        before = db.functions.get_comment(function, True) or ''
        note = 'RV20261019 build131585 note-attributes-v1: ' + fact + ' Evidence static-v2/registrations-v1/static-replay-v2.'
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(va), 'before': before, 'after': after, 'evidence': str(path), 'sha256': sha(path)})
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'tool_sha256': sha(Path(__file__))}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(function, row['after'], True)
        assert db.functions.get_comment(function, True) == row['after']
    return {'appended': len(rows), 'save_required': True}


def checkpoint(db, output):
    image, idb = identity(db)
    out = Path(output).resolve()
    path = out / 'annotations.json'
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    rows = json.loads(path.read_bytes())['rows']
    for row in rows: assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), True) == row['after']
    value = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'idb_path': str(idb), 'idb_sha256': sha(idb),
             'notes_sha256': sha(path), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    return value
