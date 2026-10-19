"""Append scoped runtime import facts in the authoritative IDA database.

Call annotate(db, new_directory), save through IDA MCP, then checkpoint(db,
same_directory). Does not invoke host code or assign inferred data types.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity(db):
    import ida_loader
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    assert Path(db.path).resolve() == image and db.sha256 == sha(image)
    assert db.sha256 == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
    return image, idb


def annotate(db, output):
    import ida_bytes
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    evidence = BATCH / 'import-abi-v3/report.json'
    gate = json.loads(evidence.read_bytes())
    assert gate['status'] == 'passed_runtime_import_and_owned_process_lock_abi'
    assert len(gate['checks']) == 25 and all(row['passed'] for row in gate['checks'])
    for row in gate['inputs']:
        assert sha(Path(row['path'])) == row['sha256'], row['path']
    raw = image.read_bytes()
    rows = []
    for item in gate['imports']:
        address = int(item['slot_va'], 16)
        original = ida_bytes.get_bytes(address, 8)
        assert original == raw[address - 0x140000000:address - 0x140000000 + 8]
        before = ida_bytes.get_cmt(address, True) or ''
        note = ('RV20261019 build131585 SCOPED RUNTIME import-abi-v3: '
                + item['name'] + ' pointer SLOT, not a callable VA. '
                'Exact owned PID60736/FILETIME134368610581586621 read-only8-byte read '
                'equals mapped System32 ntdll base plus GetProcAddress export RVA. '
                'Effective Win64 RCX=LPCRITICAL_SECTION, EAX=LONG NTSTATUS, NTAPI; '
                'separate owned-process test observes statuses0/0/0/0 and recursion1/2/1/0 '
                'using SDK CRITICAL_SECTION (40B), LONG4B. '
                'Rebuilt unpacked PE import directory does NOT establish these original slot names. '
                'No host lock call, pool lifetime, contention or exceptional-path proof. '
                'Evidence captures/revalidation-20261018/inline-signatures-v1/import-abi-v3/report.json.')
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(address), 'bytes_hex': original.hex(), 'before': before, 'after': after})
    out.mkdir(parents=True)
    report = {'evidence': str(evidence), 'evidence_sha256': sha(evidence), 'rows': rows,
              'input_sha256': db.sha256, 'tool_sha256': sha(Path(__file__).resolve())}
    (out / 'annotations.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        assert ida_bytes.set_cmt(int(row['va'], 16), row['after'], True)
        assert ida_bytes.get_cmt(int(row['va'], 16), True) == row['after']
    return {'annotated': len(rows), 'output': str(out), 'save_required': True}


def checkpoint(db, output):
    import ida_bytes
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    notes = out / 'annotations.json'
    report = json.loads(notes.read_bytes())
    for row in report['rows']:
        assert ida_bytes.get_cmt(int(row['va'], 16), True) == row['after']
    saved = {'status': 'saved_and_readback_passed', 'readback': len(report['rows']),
             'idb_path': str(idb), 'idb_sha256': sha(idb), 'annotations_sha256': sha(notes),
             'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(saved, indent=2) + '\n', encoding='utf-8')
    return saved
