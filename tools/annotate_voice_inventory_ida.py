"""Persist static inventory corrections; never call the live host."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-inventory-v1'
FACTS = {
    'picker-static-v1/selectionSnapshot.json':
        'CORRECTION STATIC: effective(owner,out Array<Ref*>)->out, RCX/RDX/RAX. '
        'Copies this+8B8 -> data+138/count+144, fallback this+8B0 -> currentRef+268. '
        'D746D0/D7C840 feed returned objects to C13070 Ref descriptor resolver; '
        'D74860 mutates Ref acoustic fields under Track transaction. These are '
        'selected/current Ref pointers, NOT database objects or installed inventory. '
        'Only pointer-array storage is owned; callers free it via A16150. No live call.',
    'manager-static-v1/managerAccessor.json':
        'STATIC: qword14191CC38 is global manager*. Lazy accessor constructs136B '
        'viaAB1360 under singleton lock; recursion guard may return NULL. '
        'Calling it can initialize/mutate state; read-only probes must not assume purity. '
        'Manager array is mixed version-loaded and record fallback entries; no installed count proof.',
    'manager-static-v1/descriptorLookup.json':
        'STATIC effective(manager,out shared_pair,owned descriptor[7],bool fallback)->out. '
        'RCX/RDX/R8/R9b, RAX=out. Uses name/version lookup, optionally version-1 fallback, '
        'then unconditionally709AF0 consumes all7 input String owners. Do not pass borrowed slots. '
        'Returned16B pair is object/control ownership, not a String or borrowed object. No live call.',
    'manager-static-v1/lookupByNameVersion.json':
        'STATIC effective(manager,out shared_pair,name String*,version String*)->out. '
        'Locks manager+30, scans16B shared pairs via+10 data/+1C count; object+10 name. '
        'Versions-1/-2 select object key+44/+4C, otherwise parse explicit key; AACB90 searches '
        'version vector object+130/+138. Name/version input owners consumed even failure. '
        'Not an installed/activation predicate; output control block requires release. No live call.',
    'manager-static-v2/managerRefresh.json':
        'STATIC MUTATING refresh: obtains AFBE10 merged local/catalogue280B records, '
        'checks directory paths from host state; path ctorAAF620 or record ctorAAF210. '
        'Path branch publishes only AACCD0-accepted entries, record branch also appends fallbacks. '
        'Sorts/publishes manager Array<shared pair> at+10 under+30 critical section. '
        'Total manager count is not installed/activated inventory; do not invoke as a read probe.',
    'manager-static-v2/entryUsable.json':
        'STATIC: if entry+128 fallback flag, success iff name+10 and vendor+18 are nonempty. '
        'Otherwise lookup preferred version+44/+4C in+130/+138 shared pair vector and call '
        'version interface vtable+8. Thus true alone does not prove installation/activation. '
        'AAF620 may set fallback when preferred version absent. No live call or broad validity claim.',
    'records-static-v1/mergedVoiceRecords.json':
        'STATIC: Application singleton703B10/14191CD28 owner+A8 data/+B4 count are contiguous '
        '280B PRODUCT records, not descriptor pointers. Filters kind String+20 == Voice Database; '
        'merges catalogue+B8/+C4 including catalogue-only records selected by flags. '
        'Output owns copied records; mere membership/name/count is not installed or activated. '
        'No standalone runtime call or cleanup ABI validation in this batch.',
}


def annotate(db, output, batch=None, facts=None):
    import ida_bytes
    out = Path(output).resolve()
    batch = Path(batch or BATCH).resolve()
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    assert not out.exists() and batch.is_relative_to(ROOT / 'captures') and out.is_relative_to(batch)
    assert Path(db.path).resolve() == image and hashlib.sha256(raw).hexdigest() == db.sha256
    rows = []
    for relative, fact in (facts or FACTS).items():
        path = batch / relative
        evidence = json.loads(path.read_text(encoding='utf-8'))
        start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        assert ida_bytes.get_bytes(start, end-start) == bytes.fromhex(evidence['bytes_hex']) == raw[start-0x140000000:end-0x140000000]
        func = db.functions.get_at(start)
        before = db.functions.get_comment(func, repeatable=True) or ''
        note = 'RV20261018 build131585 ' + batch.name + ': ' + fact + ' Evidence ' + relative + '.'
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(start), 'before': before, 'after': after,
                     'evidence': str(path), 'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'input_sha256': db.sha256,
        'saved': False}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        func = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(func, row['after'], repeatable=True)
        assert db.functions.get_comment(func, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}


def checkpoint(db, notes, output, batch=None):
    import ida_loader
    notes, output = Path(notes).resolve(), Path(output).resolve()
    batch = Path(batch or BATCH).resolve()
    assert batch.is_relative_to(ROOT / 'captures') and notes.is_relative_to(batch) and output.is_relative_to(batch) and not output.exists()
    rows = json.loads(notes.read_text(encoding='utf-8'))['rows']
    for row in rows:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
    result = {'status': 'saved_and_readback_passed', 'readback_count': len(rows),
              'input_sha256': db.sha256, 'idb_path': str(idb), 'idb_sha256': hashlib.sha256(idb.read_bytes()).hexdigest(),
              'notes_path': str(notes), 'notes_sha256': hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result
