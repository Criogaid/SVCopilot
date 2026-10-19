"""Persist the four scoped host-signature conclusions; save via IDA MCP."""
import json
from pathlib import Path

from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'


def annotate(db, output):
    import ida_bytes
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate = json.loads((BATCH / 'static-replay-v3/report.json').read_bytes())
    assert gate['status'] == 'passed_selected_static_signatures_and_layout_owners'
    assert len(gate['checks']) == 43 and all(row['passed'] for row in gate['checks'])
    for row in gate['inputs']:
        assert sha(Path(row['path'])) == row['sha256'], row['path']
    live = json.loads((BATCH / 'factory-replay-v1/report.json').read_bytes())
    assert live['status'] == 'passed_actual_c_factory_unwrap_and_restoration' and live['restored']
    facts = {
        'bindingUnwrap': 'STATIC effective one input RCX=DynamicObject*, RAX=borrowed raw model/NULL. '
            'Incoming RDX unused before getter(void), overwritten before intern. Temporary __ptr__ Identifier released; '
            'model not retained. INDIRECT LIVE actual exported C cold Note factory on rebuilt product reaches '
            'one-argument product unwrap, reads canonical detached defaults, session_end discards; captured full '
            'project/history restored (factory-replay-v1:1111 checks). No register trace, exact destructor or stale-model proof.',
        'poolGet': 'STATIC effective(void)->opaque singleton1419307C8. TLS lazy initialization is a side effect; '
            'not a pure read. Layout owns SvHostPoolGetFn. INDIRECT LIVE rebuilt product normal sample reads '
            'and cold C Note factory pass; no forced TLS first-init or entry-register trace.',
        'poolEntry': 'STATIC effective(pool in RCX), return ignored. Count/time-gated pruning may enter '
            'pool+10h recursive critical section, release Strings and compact storage; caller outer lock remains. '
            'Layout owns SvHostPoolEntryFn. INDIRECT LIVE ordinary rebuilt product read/factory paths pass; '
            'pruning branch, contention and exceptional cleanup not forced or claimed.',
        'projectOpen': 'STATIC effective(document in RCX,owned path String* in RDX), return ignored. '
            'Input path preserved in R12 and consumed by final text-16 atomic release. '
            'SCOPED LIVE rebuilt adapter native-opens a byte-exact sample copy on owned PID21328; '
            'three-round file/official/actual-C read replay verifies42refs/518 Note instances (41694 checks). '
            'No entry RAX observation or meaningful success-code inference.'}
    rows = []
    raw = image.read_bytes()
    for label, fact in facts.items():
        evidence = BATCH / ('static-v1/' + label + '.json')
        body = json.loads(evidence.read_bytes())
        start, end = int(body['va'], 16), int(body['end_va'], 16)
        assert ida_bytes.get_bytes(start, end - start) == bytes.fromhex(body['bytes_hex']) == raw[start - 0x140000000:end - 0x140000000]
        function = db.functions.get_at(start)
        before = db.functions.get_comment(function, repeatable=True) or ''
        note = 'RV20261019 build131585 inline-signatures-v1: ' + fact + ' Evidence static-replay-v3; factory-replay-v1; playback-v1/inline-signatures-read-replay-v1.'
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(start), 'before': before, 'after': after, 'evidence': str(evidence), 'sha256': sha(evidence)})
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'tool_sha256': sha(Path(__file__).resolve())}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        db.functions.set_comment(function, row['after'], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    return {'appended': len(rows), 'save_required': True}


def checkpoint(db, output):
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    notes = out / 'annotations.json'
    rows = json.loads(notes.read_bytes())['rows']
    for row in rows:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    result = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'idb_path': str(idb),
              'idb_sha256': sha(idb), 'notes_sha256': sha(notes), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
