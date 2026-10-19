"""Append scoped root-map facts; save via IDA MCP before checkpoint()."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-roots-v1'


def annotate(db, output):
    image, _ = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    static = json.loads((BATCH / 'static-replay-v1/report.json').read_bytes())
    live = json.loads((BATCH / 'read-replay-v1/report.json').read_bytes())
    assert static['status'] == 'passed_static_root_initialization_and_mapping' and all(row['passed'] for row in static['checks'])
    assert live['status'] == 'passed_raw_scale_reads_and_restoration' and live['observed_roots'] == list(range(12)) and live['scale_reads'] == 140
    for report in (static, live):
        for row in report['inputs']: assert sha(Path(row['path'])) == row['sha256']
    facts = [
        (0x1406F0120, 'STATIC initializes12 contiguous32B inline strings, vector141930530/538: '
         'C,C#,D,D#,E,F,F#,G,G#,A,A#,B. Original initializer stores and metadata decoded independently; '
         'constructor7076B0 preserves32B sequence. LIVE indirect mixed15type/12root sample loading '
         'and official/native reads agree; initializer entry ABI not independently invoked.'),
        (0x140C54C40, 'STATIC consumes owned root String, scans same32B-name vector, returns matching '
         'zero-based index or0. LIVE indirect project load covers12 canonical roots, library targets '
         'and11 nonzero-root inline main groups; native int32 fields and official getScale agree. '
         'Noncanonical aliases/invalid root fallback not live-tested; not a setter validation claim.'),
        (0x140BCBC00, 'ROOT EXTENSION: STATIC signed root int32 pair+4 selects same vector, fallback C '
         'outside signed bounds. LIVE indirect official getScale140 reads/5 GUI native snapshots across '
         'sample and mixed15types/12roots match independent files; sample restored. '
         'Not all180 pairs, aliases, invalid enums, temporary edits or allocation failures.'),
        (0x140BB1A60, 'ROOT EXTENSION LIVE official closure140 reads on sample/mixed fixture cover '
         '12 canonical root enums0..11 with15 mixed types, including11 nonzero-root inline main groups. '
         'Independent100790 raw checks agree file/native typed int32 pair/official dictionary, '
         'captured model/history preserved and byte-exact sample restored. No new public typed C '
         'getter, no setScale/undo, all180-pair, aliases/invalid roots or temporary-state proof.')]
    rows = []
    original = image.read_bytes()
    for va, fact in facts:
        function = db.functions.get_at(va)
        count = function.end_ea - va
        code = db.bytes.get_bytes_at(va, count)
        assert code == original[va - 0x140000000:va - 0x140000000 + count]
        before = db.functions.get_comment(function, True) or ''
        note = 'RV20261019 build131585 group-roots-v1: ' + fact + ' Evidence static-replay-v1/read-live-v1/read-replay-v1.'
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(va), 'before': before, 'after': after, 'bytes_hex': code.hex()})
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
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    path = out / 'annotations.json'
    rows = json.loads(path.read_bytes())['rows']
    for row in rows: assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), True) == row['after']
    value = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'notes_sha256': sha(path),
             'idb_path': str(idb), 'idb_sha256': sha(idb), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    return value
