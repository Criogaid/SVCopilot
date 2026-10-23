"""Replay legacy wrapper diagnostics against actual C/file/native evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from probe_factory_arities import file_projection

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('SV_VA_DOC_TREE_ROOT', 'SV_DOC_TREE_FIELD_NODE', 'SV_DOC_NODE_VALUE_OFF',
         'SV_VA_HANDLE_VTABLE', 'SV_VA_WRAPPER_VT',
         'SV_THUNK_TABLE_BYTES', 'SV_THUNK_TOKEN_FIELD_ALIVE', 'SV_THUNK_TOKEN_WORDS',
         'SvThunkHandle', 'SvThunkContext', 'SvThunkClosure')
# The old env+88 namespace-lifetime claim was disproved by
# client-host-acceptance/heap-origin-static-v1/independent-ownership. The new
# SV_VA_SV_NAMESPACE_CREATE is not covered by this historical live batch.


def capture_method_table(db, output):
    from annotate_lock_imports_ida import identity
    image, idb = identity(db)
    original = image.read_bytes()
    catalogue = ROOT / 'captures/thunk-tables.json'
    table = int(json.loads(catalogue.read_bytes())['SV.getProject'], 16)
    data = db.bytes.get_bytes_at(table, 24)
    assert data == original[table - 0x140000000:table - 0x140000000 + len(data)]
    invoker = int.from_bytes(data[16:24], 'little')
    target = json.loads((ROOT / 'captures/revalidation-20261019/binding-wrapper/static/projectRoot.json').read_bytes())
    assert invoker == int(target['va'], 16)
    result = {'table': hex(table), 'bytes_hex': data.hex(), 'invoker': hex(invoker),
              'idb': str(idb), 'image_sha256': sha(image), 'catalogue_sha256': sha(catalogue),
              'limits': 'Three method slots are a required prefix, not the complete vtable size. SV.getProject uses the closure directly, with env at+8 and CallContext argc+10.'}
    path = Path(output)
    assert path.resolve().is_relative_to(ROOT / 'captures') and not path.exists()
    path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    return result


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'checks': [], 'limits': [
        'Actual project/string/weak-handle diagnostics and bounded-output recovery only.',
        'No live destructor/refcount trace; ownership counts and error cleanup are isolated production-callback regressions.',
        'No arbitrary raw receiver, stale/ABA, multiple document or universal lifetime guarantee.']}

    def load(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label

    try:
        batch = ROOT / 'captures/revalidation-20261019/binding-wrapper'
        before = load(batch / 'before-rpc.json')
        old_duration = load(batch / 'before-duration.json')
        check('retained old document mismatch', int(before['expected_project'], 16) != int(before['observed_project'], 16) and before['pending'] is False)
        full = old_duration['expected_C_duration']
        low = full & 0xffffffff
        check('retained old int32 truncation', full != old_duration['actual_legacy_duration'] == (low if low < 0x80000000 else low - 0x100000000))
        old_source = batch / 'legacy-before.c'
        check('old observed source', sha(old_source) == before['source_sha256'])
        old_callback = old_source.read_text(encoding='utf8').split('static void invoke_chain_main_cb(void* param) {', 1)[1].split('\ntypedef struct {\n    const char* source;', 1)[0]
        check('old ownership gap is static evidence', 'sv_thunk_native_release' not in old_callback)
        live = load(a.live)
        check('closed controller', live['status'] == 'passed_production_legacy_wrapper' and live['restored'] and not live['pending_remote_completion'])
        for row in live['inputs']:
            check('immutable controller input ' + row['path'], sha(row['path']) == row['sha256'])
        owner = load(live['inputs'][0]['path'])
        build = load(a.build)
        check('complete producer build', build['status'] == 'passed' and all(row['exit'] == 0 for row in build['commands']))
        for row in build['sources'] + build['outputs']:
            check('frozen producer ' + row['path'], sha(row['snapshot']) == row['sha256'])
        check('installed producer', owner['installed_after_sha256'] == next(row['sha256'] for row in build['outputs'] if row['path'] == 'adapter/dwmapi.dll'))
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        fixture = load(owner['fixture']['source'])
        snapshots = []
        for step in live['steps']:
            check('raw request/output', sha(step['request']) == step['request_sha256'] and sha(step['output']) == step['output_sha256'])
            q, v = load(step['request']), load(step['output'])
            check('terminal native operation', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('C GUI and identity', v['snapshotValid'] and v['pid'] == owner['new_pid'] == live['pid'] and v['guiBefore'] == v['guiAfter'] != v['worker'])
            check('complete loaded code gate', len(v['loadedByteChecks']) == len(q['ranges']) and all(
                x['match'] and x['actualHex'] == row['hex'] == image[row['address'] - 0x140000000:row['address'] - 0x140000000 + len(bytes.fromhex(row['hex']))].hex()
                for x, row in zip(v['loadedByteChecks'], q['ranges'])))
            check('read-only C request/status', q['action'] == 'read' and [v[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0])
            file_projection(v['after'], fixture, check)
            snapshots.append(v['after'])
        check('full model/history unchanged', len(snapshots) == 2 and snapshots[0] == snapshots[1])
        calls = [(row['request'], json.loads(row['response'])) for row in live['calls']]
        wire = next(r['result'] for q, r in calls if q['method'] == 'session.wire')
        check('typed C wired document/project', wire['ok'] and int(wire['document'], 16) and int(wire['project'], 16))
        chains = [(q['params']['steps'], r) for q, r in calls if q['method'] == 'invoke.chain']
        probe = next(r['result']['steps'][-1] for q, r in chains if q == 'SV.getProject;probe')
        check('actual direct document/project/weak target', int(probe['doc'], 16) == int(wire['document'], 16) and int(probe['p2718'], 16) == int(probe['raw'], 16) == int(wire['project'], 16))
        cast = next(r['result']['steps'][0] for q, r in chains if q.startswith('cast.self=@raw='))
        check('actual cast cell/native unwrap', int(cast['h'], 16) and int(cast['cell'], 16) and int(cast['value'], 16) == int(cast['unwrapped'], 16) == int(wire['project'], 16))
        texts = [r['result']['steps'][-1]['value'] for q, r in chains if q == 'SV.getProject;Project.getFileName']
        check('actual native strings before/after refusal', texts == [snapshots[0]['path']] * 2)
        duration = next(r['result']['steps'][-1]['value'] for q, r in chains if q == 'SV.getProject;Project.getDuration')
        info = next(r['result'] for q, r in calls if q['method'] == 'sv_get_project_info')
        check('actual signed64 duration', duration == info['durationBlick'])
        refused = [r['error'] for q, r in chains if 'error' in r]
        check('explicit encoding bound', len(refused) == 1 and refused[0]['code'] == -32001 and 'too large' in refused[0]['message'])
        for key in ('source', 'copy'):
            check('byte-exact fixture ' + key, sha(owner['fixture'][key]) == owner['fixture']['sha256'])
        report['status'] = 'passed_raw_legacy_wrapper_and_restore'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
