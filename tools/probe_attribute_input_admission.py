"""Exact-owned, admission-only fixed attribute input on GUI; no model setter."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone
import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report', 'reference-report', 'helpers', 'static-gate', 'out'): p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--matrix', choices=('basic','bounds','coercions'), default='basic')
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(), 'steps': [], 'calls': [], 'checks': [], 'inputs': [], 'matrix': a.matrix,
         'pending_remote_completion': False, 'restored': False,
         'limits': ['Fixed borrowed graph admission via actual RTTI and selected tag conversions only; no official attribute setter or public C writer.',
                    'Own key/String/copy releases observed at call level; no per-atomic refcount, arbitrary escape, native array cleanup or OOM-in-host proof.',
                    'Complete existing snapshot fields preserved; no observer/dirty, audio, notification or undo behavior exercised.']}
    process = None; admitted = False
    def save(): (out / 'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    def check(label, ok):
        r['checks'].append({'label': label, 'passed': bool(ok)}); save(); assert ok, label
    def same(label, actual, wanted):
        if actual != wanted: r['difference'] = {'label': label, 'actual': actual, 'wanted': wanted}
        check(label, actual == wanted)
    def evidence(path):
        path = Path(path).resolve(); r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return load(path)
    def rpc(method):
        q = {'jsonrpc': '2.0', 'id': len(r['calls']) + 1, 'method': method, 'params': {}}
        row = {'request': q}; r['calls'].append(row)
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=5)
        try:
            connection.request('POST', '/', json.dumps(q).encode(), {'Content-Type': 'application/json'})
            response = connection.getresponse(); raw = response.read(65537); row.update(http_status=response.status, response=raw.decode('utf-8'))
            v = json.loads(raw); check('RPC ' + method, response.status == 200 and len(raw) <= 65536 and v.get('id') == q['id'] and 'error' not in v)
            return v['result']
        finally: connection.close(); save()
    def native(label, mode=None):
        same('exact listener before ' + label, snapshot(), owner['after'])
        same('alive before ' + label, process.state(), (True, None))
        i = len(r['steps']); request = out / f'{i:03d}-request.json'; target = out / f'{i:03d}-native.json'
        q = {'action': 'attributes' if mode else 'read', 'argument': 'project', 'index': 0,
             'expectedPath': owner['fixture']['copy'], 'output': str(target), 'extended': True,
             'voiceState': True, 'localDatabase': True, 'groupScaleRead': True, 'ranges': ranges}
        if mode: q['attributeInput'] = mode
        request.write_text(json.dumps(q) + '\n', encoding='utf-8')
        row = {'label': label, 'request': str(request), 'request_sha256': sha(request)}; r['steps'].append(row)
        r['pending_remote_completion'] = True; save()
        run = subprocess.run([str(helpers / 'probe_track_removal_native.exe'), str(r['pid']), str(process.path), str(r['creation_filetime']),
                              str(helpers / 'probe_track_removal_native.dll'), str(request)], capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=run.returncode, driver_stdout=run.stdout, driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'): r['pending_remote_completion'] = False
        check(label + ' bounded load/run/unload', run.returncode == 0 and not r['pending_remote_completion'] and 'run terminal 0\n' in run.stdout)
        v = load(target); row.update(output=str(target), output_sha256=sha(target)); save()
        same(label + ' snapshot/statuses', [v['snapshotValid'], v['setupStatus'], v['status'], v['cleanupStatus']], [True, 0, 0, 0])
        check(label + ' GUI affinity', v['pid'] == r['pid'] and v['guiBefore'] == v['guiAfter'] != v['worker'])
        same(label + ' loaded ranges', len(v['loadedByteChecks']), len(ranges))
        for requested, actual in zip(ranges, v['loadedByteChecks']): same(label + ' loaded ' + requested['label'], [actual['match'], actual['actualHex']], [True, requested['hex']])
        for key in ('tracks', 'history', 'current'): same(label + ' unchanged ' + key, v['after'][key], v['before'][key])
        if mode:
            info = v['attributeAdmission']; same(label + ' admission GUI/status', [info['gui'], info['status']], [v['guiBefore'], 0])
            same(label + ' key cleanup', info['keysCreated'], info['keysReleased']); same(label + ' String cleanup', info['stringsCreated'], info['stringsReleased'])
            same(label + ' input borrowed/poisoned', [info['borrowedInputUnchanged'], info['borrowedInputPoisoned']], [True, True])
            same(label + ' root fields', len(info['nodes'][0]['entries']), 13 if mode in ('full', 'unicode','finite-bounds','quiet-nan','typed-coercions') else 0 if mode == 'empty-object' else 1)
        print(label + ' terminal/readback passed', flush=True)
        return v
    try:
        owner = evidence(a.owned_report); reference = evidence(a.reference_report); gate = evidence(a.static_gate)
        check('detached owned deployment', owner['status'] == 'deployed_and_open_readback_passed' and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('exact listener', snapshot(), owner['after']); process = transport.Process(owner['new_pid'])
        r.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process))
        wanted_status={'bounds':'passed_attribute_nonempty_clear_matrix','coercions':'passed_attribute_rejection_matrix'}.get(a.matrix,'passed')
        same('closed reference exact creation', [reference['status'], reference['restored'], reference['pending_remote_completion'], reference['creation_filetime']], [wanted_status, True, False, r['creation_filetime']])
        same('owned executable', process.path.resolve(), Path(owner['after']['path']).resolve())
        for path in (owner['fixture']['copy'], owner['fixture']['source']): same('unchanged fixture ' + path, sha(path), owner['fixture']['sha256'])
        for path in (ROOT / 'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): same('deployed DLL ' + str(path), sha(path), owner['installed_after_sha256'])
        check('static gate', gate['status'] == 'passed_static_attribute_input_abi' and all(row['passed'] for row in gate['checks']))
        for row in gate['inputs']: same('static evidence ' + row['path'], sha(row['path']), row['sha256'])
        ranges = gate['ranges']; helpers = a.helpers.resolve(); build = evidence(helpers / 'report.json')
        if a.matrix=='coercions':
            conversions=evidence(BATCH/'coercions-static-replay-v2/report.json')
            check('coercion static gate',conversions['status']=='passed_attribute_coercions_static' and all(row['passed'] for row in conversions['checks']))
            for row in conversions['inputs']:same('coercion static source '+row['path'],sha(row['path']),row['sha256'])
            ranges=list(ranges)+[row for row in conversions['ranges'] if row['address'] not in {e['address'] for e in ranges}]
        check('frozen native helper', build['status'] == 'passed' and build['features'] == (['attribute-input-admission','attribute-write'] if a.matrix in ('bounds','coercions') else ['attribute-input-admission']))
        for row in build['sources'] + build['outputs']: same('helper ' + row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
        same('loaded test copy', Path(rpc('sv_get_project_info')['fileName']).resolve(), Path(owner['fixture']['copy']).resolve())
        initial_session = rpc('session.status'); same('initial session inactive', initial_session['active'], False)
        admitted = True; baseline = native('baseline')
        last = evidence(reference['steps'][-1]['output'])
        for key in ('tracks', 'history', 'current'): same('prior closed baseline ' + key, baseline['before'][key], last['after'][key])
        for mode in (('typed-coercions','nonarray-phonemes','mixed-phonemes','filtered-phonemes') if a.matrix=='coercions' else ('finite-bounds','quiet-nan') if a.matrix=='bounds' else ('full', 'unicode', 'sparse', 'empty-array', 'empty-object')):
            v = native(mode, mode)
            for key in ('tracks', 'history', 'current'): same(mode + ' stable baseline ' + key, v['after'][key], baseline['before'][key])
        final = native('final')
        for key in ('tracks', 'history', 'current'): same('final baseline ' + key, final['after'][key], baseline['before'][key])
        same('session unchanged', rpc('session.status'), initial_session)
        r['restored'] = True; r['status'] = {'bounds':'passed_numeric_attribute_input_admission','coercions':'passed_coercion_attribute_input_admission'}.get(a.matrix,'passed_fixed_attribute_input_admission')
    except Exception as exc: r.update(status='failed', failure=repr(exc)); raise
    finally:
        if admitted and not r['pending_remote_completion'] and process and process.state() == (True, None):
            try:
                for path in (owner['fixture']['copy'], owner['fixture']['source']): same('final fixture ' + path, sha(path), owner['fixture']['sha256'])
                same('survived10 seconds', process.state(10000), (True, None)); same('final listener', snapshot(), owner['after'])
            except Exception as exc: r.update(status='failed', cleanup_failure=repr(exc))
        if process: process.close()
        save()
    print(json.dumps({'status': r['status'], 'steps': len(r['steps']), 'pending': r['pending_remote_completion']}))


if __name__ == '__main__': main()
