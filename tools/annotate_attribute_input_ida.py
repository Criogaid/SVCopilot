"""Append scoped live admission facts; save via MCP before checkpoint."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def annotate(db, output):
    image, _ = identity(db); raw = image.read_bytes(); out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate_path = BATCH / 'input-admission-replay-v3/report.json'; gate = json.loads(gate_path.read_bytes())
    assert gate['status'] == 'passed_raw_fixed_attribute_input_admission' and all(row['passed'] for row in gate['checks'])
    for row in gate['inputs']: assert sha(Path(row['path'])) == row['sha256']
    facts = {
        'arrayAccess': 'SCOPED LIVE ARRAY tag.slot40: RCX=const value-slot*, dereference object; '
            'RTTI JEFUHNTJ(1418C5708) to array(1418C2258), returns object+10/null. '
            'Official builder uses32B object vt1415C6048 refs+8/header+10. '
            'Fixed borrowed arrays with2/0 elements admitted on GUI. Do NOT cleanup/copy this stack object as native owner.',
        'stringCopy': 'SCOPED LIVE STRING tag.slot28: RCX=owned output String slot, RDX=const input value slot, '
            'copy text pointer, retain text-16 unless empty singleton, RAX=out. '
            '4 copies including UTF8 CJK+supplementary musical symbol observed return/pointer/text equality, then explicitly released. '
            'Separate2 own nested String refs per full graph released; no per-atomic/free trace.',
        'doubleRead': 'SCOPED LIVE DOUBLE tag.slot20: double(const uintptr_t* value-slot), XMM0 output. '
            '33 exact conversions across fixed attribute/phoneme inputs incl sparse. No arbitrary tag/coercion/NaN/bound proof.',
        'boolRead': 'SCOPED LIVE BOOL tag.slot30: uint8(const uintptr_t* value-slot), low-byte input/EAX output. '
            '4 conversions (true/false in2 full graphs). No arbitrary tag truthiness proof.'}
    rows = []
    for label, fact in facts.items():
        path = BATCH / 'input-static-v2' / (label + '.json'); f = json.loads(path.read_bytes()); va, end = int(f['va'], 16), int(f['end_va'], 16)
        assert db.bytes.get_bytes_at(va, end - va) == bytes.fromhex(f['bytes_hex']) == raw[va - 0x140000000:end - 0x140000000]
        function = db.functions.get_at(va); before = db.functions.get_comment(function, True) or ''
        note = ('RV20261019 build131585 note-attributes-v1: ' + fact +
                ' Evidence input-static-v2/input-static-replay-v1,input-admission-live-v1/input-admission-replay-v3; '
                '7 load/run/unload steps PID66412/FILETIME134368673029754368; no setter/session/model mutation/undo proof.')
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(va), 'before': before, 'after': after})
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'gate': str(gate_path), 'gate_sha256': sha(gate_path),
        'tool_sha256': sha(Path(__file__))}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16)); assert db.functions.set_comment(function, row['after'], True)
        assert db.functions.get_comment(function, True) == row['after']
    return {'appended': len(rows), 'save_required': True}


def checkpoint(db, output):
    image, idb = identity(db); out = Path(output).resolve(); path = out / 'annotations.json'
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    rows = json.loads(path.read_bytes())['rows']
    for row in rows: assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), True) == row['after']
    value = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'idb_path': str(idb), 'idb_sha256': sha(idb),
             'notes_sha256': sha(path), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8'); return value
