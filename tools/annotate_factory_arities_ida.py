"""Append scoped SV.create arity repair evidence, then save through IDA MCP."""
import json
from pathlib import Path
import textwrap
from annotate_lock_imports_ida import identity, sha
ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/factory-arity-v1'


def annotate(db, output):
    image, _ = identity(db); out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    proof = BATCH / 'replay-v1/report.json'; report = json.loads(proof.read_bytes())
    assert report['status'] == 'passed_raw_factory_arity_replay' and all(x['passed'] for x in report['checks'])
    for x in report['inputs']: assert sha(Path(x['path'])) == x['sha256']
    evidence = ROOT / 'captures/revalidation-20261018/pitch-control-mutations-v1/static-v1/functions/SV_create.json'
    raw = json.loads(evidence.read_bytes()); va = int(raw['va'], 16); b = bytes.fromhex(raw['bytes_hex'])
    assert db.bytes.get_bytes_at(va, len(b)) == b == image.read_bytes()[va-0x140000000:va-0x140000000+len(b)]
    note = textwrap.fill('RV20261019 build131585 factory-arity-v1: prior inherited catalogue exact2 mismatch RESOLVED in private metadata and bridge/legacy gates. Native BODY still accepts inclusive argc1..2, first argument native String, absent second VOID; supplied second owning copy. Global bridge SV.create Point/Curve argc1 and argc2(false optional) each returns owned handle; typed official position/pitch0 and empty Curve getPoints pass, handles released. Actual exported C Note factory still uses2 and canonical defaults/session_end discard passes. Bridge0/3 refusals occur before session/native entry; legacy0/3 return valid JSON range errors, legacy successful admission covered offline only. Full sample native captures/208-point curve, full captured model/history, source/copy hashes and bounded survival preserved. No universal optional coercion, setter, pending, observer/audio, per-free lifetime or complete CRUD claim. Evidence live-v2/replay-v1, build-v2, deployment-v1; original function bytes rechecked through IDA.', width=800, break_long_words=False, break_on_hyphens=False)
    f = db.functions.get_at(va); before = db.functions.get_comment(f, repeatable=True) or ''
    after = before if note in before else (before + '\n' + note).strip()
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'rows': [{'va': hex(va), 'before': before, 'after': after}],
        'evidence': [{'path': str(proof), 'sha256': sha(proof)}, {'path': str(evidence), 'sha256': sha(evidence)}], 'tool_sha256': sha(Path(__file__))}, indent=2) + '\n', encoding='utf-8')
    assert db.functions.set_comment(f, after, repeatable=True)
    assert db.functions.get_comment(f, repeatable=True) == after
    return {'appended': 1, 'save_required': True}


def checkpoint(db, output):
    image, idb = identity(db); out = Path(output).resolve(); assert out.is_relative_to(BATCH)
    notes = out / 'annotations.json'; rows = json.loads(notes.read_bytes())['rows']
    for row in rows: assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)), repeatable=True) == row['after']
    assert not (out / 'checkpoint.json').exists()
    result = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'idb_path': str(idb), 'idb_sha256': sha(idb),
              'notes_sha256': sha(notes), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
