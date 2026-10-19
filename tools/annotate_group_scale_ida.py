"""Append scoped scale facts; save via IDA MCP before checkpoint()."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'


def annotate(db, output):
    image, _ = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    static = json.loads((BATCH / 'static-replay-v3/report.json').read_bytes())
    live = json.loads((BATCH / 'read-replay-v1/report.json').read_bytes())
    assert static['status'] == 'passed_static_group_scale_binding_and_schema' and all(row['passed'] for row in static['checks'])
    assert live['status'] == 'passed_raw_scale_reads_and_restoration' and live['scale_reads'] == 140 and live['native_steps'] == 5
    for report in (static, live):
        for row in report['inputs']: assert sha(Path(row['path'])) == row['sha256']
    facts = {
        ('static-v1', 'getScale'): 'STATIC BODY(env-cell,Var*out,CallContext*)->out,arity0; '
            'closure14159BC40 slot2 B8CAC0 adds8. Typed Group+298 passed to BCBC00; owned OBJECT '
            'dictionary {type:String,root:String}, not pitch array. LIVE rebuilt bridge invokes '
            'official closure140 times on2 fixtures (28 library+42reference groups each), matches '
            'independent file across15 type enums at root C.5 GUI native snapshots read typed pair '
            'and preserve captured model/history. Handles freed, source unchanged, byte-exact copy restored. '
            'No new public typed C scale getter; nonzero roots, malformed/error cleanup and temporary edits unverified.',
        ('static-v1', 'setScale'): 'STATIC ONLY BODY(env-cell,Var*out,CallContext*)->out,arity1/VOID; '
            'closure141599628 slot2 B8CB70 adds8. Requires type/root property keys, tests tag metadata+0A '
            'zero then converts through slot+28; NOT a String identity guard: STRING/NUMBER/OBJECT/VOID '
            'all zero (tag-flags-v2). Missing keys skip; unchecked DynamicObject cast forbids malformed live probes. '
            'Independent owned Strings consumed by C54DD0/C54C40; paired int32 store Group+298/+29C atBB18E9; '
            'notification descriptor14159DC40 viaD9B120(...,0). No prepare/action built in BODY. '
            'Accepted-type details, notification effects, temporary states and undo remain UNVERIFIED. '
            'Setter not promoted in maintained catalogue; not raw(Group*,Cstruct*) or public C writer.',
        ('dependencies-v1', 'scaleDictionary'): 'STATIC builder reads int32 type/root at pair+0/+4; '
            'owned OBJECT with type/root strings. LIVE indirect official getScale15 canonical types at root C '
            'match file; no standalone call ABI or nonzero-root coverage.',
        ('dependencies-v2', 'groupLoad'): 'STATIC loader stores musicalScale type/root independently to '
            'typed Group+298/+29C at C3D90A/C3D934. LIVE indirect native open: sample and14 changed library '
            'musicalScale values covering15 enums at root C. All other fixture content structurally identical; '
            'typed reference fields and official getter match file. No setter or arbitrary malformed load proof.',
        ('dependencies-v2', 'scaleTypeToString'): 'STATIC jump table decodes enum0..14 canonical names; '
            'LIVE indirect through official getter all15 types at root C match fixture. Invalid enum fallback '
            'not live-proven; no independent call-entry signature inference.'}
    rows = []
    raw = image.read_bytes()
    for (phase, label), fact in facts.items():
        path = BATCH / phase / (label + '.json')
        body = json.loads(path.read_bytes())
        va, end = int(body['va'], 16), int(body['end_va'], 16)
        assert db.bytes.get_bytes_at(va, end - va) == bytes.fromhex(body['bytes_hex']) == raw[va - 0x140000000:end - 0x140000000]
        function = db.functions.get_at(va)
        before = db.functions.get_comment(function, repeatable=True) or ''
        note = 'RV20261019 build131585 group-scale-v1: ' + fact + ' Evidence static-replay-v3/read-live-v2/read-replay-v1.'
        after = before if note in before else (before + '\n' + note).strip()
        rows.append({'va': hex(va), 'before': before, 'after': after, 'evidence': str(path), 'sha256': sha(path)})
    out.mkdir(parents=True)
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'tool_sha256': sha(Path(__file__))}, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(function, row['after'], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    return {'appended': len(rows), 'save_required': True}


def checkpoint(db, output):
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not (out / 'checkpoint.json').exists()
    path = out / 'annotations.json'
    rows = json.loads(path.read_bytes())['rows']
    for row in rows:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'], 16)), repeatable=True) == row['after']
    report = {'status': 'saved_and_readback_passed', 'readback': len(rows), 'idb_path': str(idb),
              'idb_sha256': sha(idb), 'notes_sha256': sha(path), 'input_sha256': sha(image)}
    (out / 'checkpoint.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report
