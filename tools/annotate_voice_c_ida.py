"""Append byte-checked voice C read evidence; save separately via IDA MCP."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-c-v1'
INPUT_SHA = 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
FACTS = {
    'resolvedDescriptor': (
        'STATIC effective MSx64: RCX=typed Ref*, RDX=out[7], RAX=out. '
        'Seven independent owned String references; copy Ref+80h, inherit main '
        'descriptor for empty extra-ref name, local nonempty languageOverride '
        'replaces both overrides, version -2 inherits/normalizes to -1. '
        'LIVE corrected sv_voice.c: GUI typed Track/mainRef/Ref snapshots, '
        '106 public voice/database reads across 11 Tracks and 42 Refs match '
        'file oracle; 12 NULL/wrong-type refusals preserve output canaries. '
        'Production releases each non-NULL slot in reverse with709960. '
        'Not installed/activated inventory or arbitrary stale/foreign/pending proof.'),
    'releaseDescriptor': (
        'STATIC effective MSx64 RCX=seven String slots; releases slots6..0, '
        'does not clear slots, dereferences every slot without NULL checks. '
        'Return registers are not a semantic result; inherited double type '
        'does not establish a return contract. Never call on partial arrays. '
        'Corrected sv_voice.c uses individually verified709960 instead; '
        'partial slots/decoding failures are isolated-test covered, not '
        'deliberately induced in host. This aggregate was not newly called by '
        'the public C live batch.'),
}


def annotate(db, output):
    import ida_bytes
    out = Path(output).resolve()
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    assert not out.exists() and out.is_relative_to(BATCH)
    assert Path(db.path).resolve() == image and hashlib.sha256(raw).hexdigest() == db.sha256 == INPUT_SHA
    proof_path = BATCH / 'sdk-replay-v1/report.json'
    proof = json.loads(proof_path.read_text(encoding='utf-8'))
    assert proof['status'] == 'passed' and all(row['passed'] for row in proof['checks'])
    rows = []
    for label, fact in FACTS.items():
        path = BATCH / 'static-v1' / (label + '.json')
        evidence = json.loads(path.read_text(encoding='utf-8'))
        start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        assert ida_bytes.get_bytes(start, end-start) == bytes.fromhex(evidence['bytes_hex']) == raw[start-0x140000000:end-0x140000000]
        func = db.functions.get_at(start)
        before = db.functions.get_comment(func, repeatable=True) or ''
        note = ('RV20261018 build131585 voice-c-v1: ' + fact +
                ' Evidence static-v1/' + label + '.json, sdk-live-v1, sdk-replay-v1.')
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(start), 'before': before, 'after': after,
                     'evidence': str(path), 'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'input_sha256': INPUT_SHA,
        'proof_path': str(proof_path), 'proof_sha256': hashlib.sha256(proof_path.read_bytes()).hexdigest(),
        'saved': False}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        func = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(func, row['after'], repeatable=True)
        assert db.functions.get_comment(func, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}


def checkpoint(db, notes, output):
    import ida_loader
    notes, output = Path(notes).resolve(), Path(output).resolve()
    assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
    rows = json.loads(notes.read_text(encoding='utf-8'))['rows']
    for row in rows:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64' and db.sha256 == INPUT_SHA
    result = {'status': 'saved_and_readback_passed', 'readback_count': len(rows),
              'input_sha256': db.sha256, 'idb_path': str(idb),
              'idb_sha256': hashlib.sha256(idb.read_bytes()).hexdigest(),
              'notes_path': str(notes), 'notes_sha256': hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
