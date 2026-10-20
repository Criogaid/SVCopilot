"""Review SDK admission policies and remaining root/getter consumers.

IDA capture checks native methods; CLI reuses the compiled producer and raw
observations. Numeric guard windows are SDK policy, not PE section boundaries.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import capture_functions, without_comments
from probe_factory_arities import file_projection

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261019/sdk-admission'
POLICIES = ('SV_HOST_CODE_BEGIN', 'SV_HOST_CODE_LIMIT', 'SV_HOST_TABLE_BEGIN',
            'SV_HOST_TABLE_LIMIT', 'SV_HOST_STACK_LOW_BEGIN', 'SV_HOST_STACK_LOW_LIMIT',
            'SV_HOST_STACK_HIGH_BEGIN', 'SV_HOST_STACK_HIGH_LIMIT')
SPANS = ('SV_MIXER_ACCESS_BYTES', 'SV_PROJECT_ACCESS_BYTES',
         'SV_REF_ACCESS_BYTES', 'SV_TRACK_ACCESS_BYTES')
NATIVE_FACTS = ('SV_HOST_IMAGE_BASE', 'SV_DB_FIELDS', 'SV_TRACK_FIELD_UNFINISHED_EDITS')
METHODS = ('SV.getArrangement', 'NoteGroupReference.isInstrumental')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture(db, output):
    image, idb = identity(db)
    original = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    methods = json.loads((ROOT / 'captures/thunk-tables.json').read_bytes())
    selected = (*METHODS, 'ArrangementView.getSelection')
    tables = {int(methods[name], 16): 3 for name in selected}
    targets = {name.replace('.', '_'): int.from_bytes(db.bytes.get_bytes_at(int(methods[name], 16) + 16, 8), 'little') for name in selected}
    targets.update(instrumentalBody=0x140BAEBC0, arrangementSelectionBody=0x140B95CB0)
    fresh = capture_functions(db, out / 'methods', targets, tables)
    report = {'status': 'incomplete', 'image_sha256': sha(image), 'idb': str(idb),
              'methods': str(out / 'methods/index.json'), 'inputs': {}, 'functions': {},
              'limits': ['Read-only static comparison; inherited names/types are not proof.']}
    try:
        assert all(row['bytes_equal_flat_rva'] for row in fresh['functions'] + fresh['tables'])
        for relative, labels in (
            ('captures/revalidation-20261019/ref-offsets/static', ('prepare', 'commit')),
            ('captures/revalidation-20261018/voice-c-v1/static-v1', ('resolvedDescriptor', 'releaseDescriptor')),
        ):
            for label in labels:
                path = ROOT / relative / (label + '.json')
                body = json.loads(path.read_bytes())
                lo, hi = int(body['va'], 16), int(body['end_va'], 16)
                f = db.functions.get_at(lo)
                assert f and (f.start_ea, f.end_ea) == (lo, hi)
                code = db.bytes.get_bytes_at(lo, hi - lo)
                assert code.hex() == body['bytes_hex'] and code == original[lo - 0x140000000:hi - 0x140000000]
                report['inputs'][str(path)] = sha(path)
                report['functions'][label] = {'va': hex(lo), 'end': hex(hi), 'sha256': hashlib.sha256(code).hexdigest()}
        report['status'] = 'passed_current_admission_native_functions'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return {'status': report['status']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Guard windows and ACCESS_BYTES are SDK admission policies, not executable sections, allocation sizes, unwind or lifetime proof.',
        'Actual Arrangement root/typed selection and instrumental reads only; no new mutation or audio/paint proof.',
        'Track removal/pending brackets and seven descriptor strings reuse their original scoped native/C evidence.']}

    def load(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        assert passed, label

    try:
        static = load(BATCH / 'static/report.json')
        check('complete native dependency evidence', static['status'] == 'passed_current_admission_native_functions')
        for path, digest in static['inputs'].items():
            check('original native bytes ' + path, sha(path) == digest)
        build = load(ROOT / 'captures/revalidation-20261019/binding-wrapper/build-v1/report.json')
        check('complete producer build', build['status'] == 'passed' and all(row['exit'] == 0 for row in build['commands']))
        for row in build['sources']:
            check('frozen producer source ' + row['path'], sha(row['snapshot']) == row['sha256'])
            if row['path'].startswith(('sdk/', 'adapter/')):
                current = ROOT / row['path']
                def tokens(path):
                    return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))
                check('current execution source ' + row['path'], tokens(current) == tokens(row['snapshot']))
        for row in build['outputs']:
            check('unchanged product output ' + row['path'], sha(ROOT / row['path']) == sha(row['snapshot']) == row['sha256'])
        removal = load(ROOT / 'captures/revalidation-20261018/track-removal-v1/admission-current-reuse-20261020/report.json')
        check('instrumental current C removal reuse', removal['status'] == 'passed' and all(row['passed'] for row in removal['checks']))
        for row in removal['inputs']:
            check('original C removal input ' + row['path'], sha(row['path']) == row['sha256'])
        live = load(a.live)
        check('closed root controller', live['status'] == 'passed_current_admission_roots' and live['restored'] and not live['pending_remote_completion'])
        for row in live['inputs']:
            check('immutable root input ' + row['path'], sha(row['path']) == row['sha256'])
        owner = load(live['inputs'][0]['path'])
        check('installed producer', owner['installed_after_sha256'] == next(row['sha256'] for row in build['outputs'] if row['path'] == 'adapter/dwmapi.dll'))
        fixture = load(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        snapshots = []
        for step in live['steps']:
            check('raw root files', sha(step['request']) == step['request_sha256'] and sha(step['output']) == step['output_sha256'])
            q, v = load(step['request']), load(step['output'])
            check('terminal C reader', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('actual C GUI/identity', v['snapshotValid'] and v['pid'] == live['pid'] == owner['new_pid'] and v['guiBefore'] == v['guiAfter'] != v['worker'])
            check('loaded complete native gate', len(v['loadedByteChecks']) == len(q['ranges']) and all(x['match'] and x['actualHex'] == row['hex'] == image[row['address'] - 0x140000000:row['address'] - 0x140000000 + len(bytes.fromhex(row['hex']))].hex() for x, row in zip(v['loadedByteChecks'], q['ranges'])))
            check('read-only C statuses', q['action'] == 'read' and [v[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0])
            file_projection(v['after'], fixture, check)
            snapshots.append(v['after'])
        check('entire model/history unchanged', len(snapshots) == 2 and snapshots[0] == snapshots[1])
        calls = [(row['request'], json.loads(row['response'])) for row in live['calls']]
        roots = next(r['result'] for q, r in calls if q['method'] == 'bridge.root')
        check('actual Arrangement root type', roots['arrangement']['__type__'] == 'ArrangementView')
        check('actual typed Arrangement receiver', any(q['method'] == 'bridge.call' and q['params'].get('handle') == roots['arrangement']['__handle__'] and q['params']['method'] == 'getSelection' and r.get('result', {}).get('__type__') == 'ArrangementSelectionState' for q, r in calls))
        flags = [r['result'] for q, r in calls if q['method'] == 'bridge.call' and q['params']['method'] == 'isInstrumental']
        check('instrumental flag vs source', flags == [fixture['tracks'][0]['mainRef']['isInstrumental']])
        check('all emitted owners freed', sum(q['method'] == 'bridge.free' and r.get('result', {}).get('freed') is True for q, r in calls) == 7)
        report['policies'] = list(POLICIES)
        report['spans'] = list(SPANS)
        report['native_facts'] = list(NATIVE_FACTS)
        report['status'] = 'passed_current_sdk_admission_and_roots'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
