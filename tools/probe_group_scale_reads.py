"""File/native/official scale reads on an exact-owned sample-copy host.

No setter calls, hooks, input simulation, source/recovery patches or model
writes. One new fixture supplies missing nonzero scale types via native open.
Unobserved native/open completion stops cleanup instead of retrying a call.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import shutil
import subprocess

import probe_track_removal_native as transport
from probe_track_retention import equal, fx_values, resolved_database
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'


def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return transport.reads.sha(Path(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report', 'helpers', 'out'): parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--matrix', choices=('types', 'roots'), default='types')
    args = parser.parse_args()
    args.helpers = args.helpers.resolve()
    out = args.out.resolve()
    evidence_batch = ROOT / 'captures/revalidation-20261018/group-roots-v1' if args.matrix == 'roots' else BATCH
    assert out.is_relative_to(evidence_batch) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(), 'checks': [], 'calls': [], 'steps': [], 'cases': [],
              'restored': False, 'limits': ['Read-only getter and file-load normalization, not setScale/undo or arbitrary temporary-state proof.',
                                          'All15 canonical type values, root C only; no nonzero root, invalid enum or allocation-failure proof.',
                                          'Captured voice/FX/database preservation is not a new complete semantic audit.']}
    report['matrix'] = args.matrix
    if args.matrix == 'roots': report['limits'][1] = 'All12 canonical roots with mixed15 type values; not all180 combinations, aliases or invalid roots.'
    process = owner = baseline_path = None
    pending = admitted = changed = False
    ranges = []
    counts = {'scale_reads': 0, 'native_steps': 0}

    def save(): (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        if not passed:
            save()
            raise AssertionError(label)

    def same(label, actual, expected):
        if not equal(actual, expected): report['difference'] = {'label': label, 'actual': actual, 'expected': expected}
        check(label, equal(actual, expected))

    def rpc(method, params=None):
        nonlocal pending
        same('exact process alive before RPC', process.state(), (True, None))
        request = {'jsonrpc': '2.0', 'id': len(report['calls']) + 1, 'method': method, 'params': params or {}}
        row = {'request': request}
        report['calls'].append(row)
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 5)
        opening = method == 'ui.open_project'
        if opening: pending = True
        save()
        try:
            connection.request('POST', '/', json.dumps(request).encode('utf-8'), {'Content-Type': 'application/json'})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            value = json.loads(raw)
            check('RPC envelope ' + method, response.status == 200 and len(raw) <= 65536 and value.get('id') == request['id'] and 'error' not in value)
            if opening: pending = False
            return value['result']
        except Exception as exc:
            row['failure'] = repr(exc)
            raise
        finally:
            connection.close()
            with (out / 'rpc.jsonl').open('a', encoding='utf-8') as stream: stream.write(json.dumps(row, ensure_ascii=False) + '\n')
            save()

    def finish(label):
        if rpc('session.status')['active']: same(label + ' session finish', rpc('session.finish')['ok'], True)
        same(label + ' inactive', rpc('session.status')['active'], False)

    def native(label, path):
        nonlocal pending
        same(label + ' listener', snapshot(), owner['after'])
        index = len(report['steps'])
        request, target = out / f'{index:03d}-request.json', out / f'{index:03d}-native.json'
        query = {'action': 'read', 'argument': 'project', 'index': 0, 'extended': True, 'voiceState': True,
                 'localDatabase': True, 'groupScaleRead': True, 'expectedPath': str(path), 'output': str(target), 'ranges': ranges}
        request.write_text(json.dumps(query) + '\n', encoding='utf-8')
        step = {'label': label, 'request': str(request), 'request_sha256': sha(request), 'rpc_cursor': len(report['calls'])}
        report['steps'].append(step)
        pending = True
        save()
        result = subprocess.run([str(args.helpers / 'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                                 str(report['creation_filetime']), str(args.helpers / 'probe_track_removal_native.dll'), str(request)],
                                capture_output=True, text=True, encoding='utf-8', timeout=110)
        step.update(driver_exit=result.returncode, driver_stdout=result.stdout, driver_stderr=result.stderr)
        if 'run terminal ' in result.stdout and result.stdout.endswith('unload terminal 1\n'): pending = False
        check(label + ' terminal/unload', result.returncode == 0 and not pending and 'run terminal 0\n' in result.stdout)
        value = load(target)
        step.update(output=str(target), output_sha256=sha(target))
        check(label + ' actual GUI snapshots', value['pid'] == report['pid'] and value['snapshotValid'] and value['guiBefore'] == value['guiAfter'] != value['worker'])
        same(label + ' statuses', [value[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0])
        same(label + ' whole loaded ranges', len(value['loadedByteChecks']), len(ranges))
        for expected, actual in zip(ranges, value['loadedByteChecks']):
            check(label + ' original loaded ' + expected['label'], actual['match'] is True and actual['actualHex'] == expected['hex'])
        for key in ('tracks', 'history', 'current'): same(label + ' native read preserves ' + key, value['before'][key], value['after'][key])
        counts['native_steps'] += 1
        save()
        return value['after']

    def file_state(label, value, fixture, types):
        actual = copy.deepcopy(value['tracks'])
        library = {group['uuid']: group for group in fixture['library']}
        for t, track in enumerate(actual):
            saved = fixture['tracks'][t]
            mixer = track.pop('mixer')
            for key in ('gainDecibel', 'pan', 'mute', 'solo'): same(label + ' file mixer ' + key, mixer[key], saved['mixer'][key])
            same(label + ' full file FX', mixer['fxValues'], fx_values(saved['mixer']['fxParams']))
            for r, ref in enumerate(track['refs']):
                group = saved['mainGroup'] if r == 0 else library[([saved['mainRef']] + saved['groups'])[r]['groupID']]
                raw = ref.pop('musicalScaleRaw')
                expected = group['musicalScale']
                same(label + ' native type/root vs file', [raw['type'], raw['root']], [types[expected['type']], roots[expected['root']]])
                check(label + ' typed group receiver', raw['model'] != 0 and raw['typed'] != 0)
                same(label + ' effective DB', ref.pop('database'), resolved_database(saved, r))
                same(label + ' local DB', ref.pop('localDatabase'), ([saved['mainRef']] + saved['groups'])[r]['database'])
                ref.pop('voiceState')
            track['refs'][0]['uuid'] = saved['mainGroup']['uuid']
        same(label + ' full Note/reference file projection', actual, transport.projection(fixture))

    def official(label, fixture):
        handles = []
        def call(method, handle=None, argv=None):
            parameters = {'method': method, 'args': argv or []}
            if handle is not None: parameters['handle'] = handle
            return rpc('bridge.call', parameters)
        def obj(method, handle=None, argv=None):
            value = call(method, handle, argv)['__handle__']
            handles.append(value)
            return value
        def release(handle):
            rpc('bridge.free', {'handle': handle})
            handles.remove(handle)
        def scale(handle, expected, location):
            result = call('getScale', handle)
            same(label + ' official ' + location, result, expected)
            counts['scale_reads'] += 1
        try:
            project = obj('getProject')
            same(label + ' official tracks', call('getNumTracks', project), len(fixture['tracks']))
            same(label + ' official library count', call('getNumNoteGroupsInLibrary', project), len(fixture['library']))
            library = {group['uuid']: group for group in fixture['library']}
            for i, group in enumerate(fixture['library']):
                token = obj('getNoteGroup', project, [i + 1])
                same(label + ' library identity', call('getUUID', token), group['uuid'])
                scale(token, group['musicalScale'], 'library' + str(i))
                release(token)
            for t, track in enumerate(fixture['tracks']):
                token = obj('getTrack', project, [t + 1])
                for r, reference in enumerate([track['mainRef']] + track['groups']):
                    ref = obj('getGroupReference', token, [r + 1])
                    group = obj('getTarget', ref)
                    saved = track['mainGroup'] if r == 0 else library[reference['groupID']]
                    scale(group, saved['musicalScale'], f'track{t}/ref{r}')
                    release(group)
                    release(ref)
                release(token)
        finally:
            for handle in reversed(handles): rpc('bridge.free', {'handle': handle})

    try:
        owner_path = args.owned_report.resolve()
        owner = load(owner_path)
        check('exact detached owner', owner_path.is_relative_to(ROOT / 'captures') and owner['status'] == 'deployed_and_open_readback_passed' and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('current listener identity', snapshot(), owner['after'])
        process = transport.Process(owner['new_pid'])
        baseline_path = Path(owner['fixture']['copy']).resolve()
        source = Path(owner['fixture']['source']).resolve()
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owner_path), 'sha256': sha(owner_path)})
        for path in (source, baseline_path): same('source/copy unchanged', sha(path), owner['fixture']['sha256'])
        for path in (ROOT / 'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): same('adapter identity', sha(path), owner['installed_after_sha256'])
        same('current loaded project', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(baseline_path))
        gate = load(BATCH / 'static-replay-v3/report.json')
        check('closed static admission', gate['status'] == 'passed_static_group_scale_binding_and_schema' and all(row['passed'] for row in gate['checks']))
        types = {row['name']: row['raw'] for row in gate['type_names']}
        roots = {'C': 0}
        root_names = [{'raw': 0, 'name': 'C'}]
        if args.matrix == 'roots':
            root_path = evidence_batch / 'static-replay-v1/report.json'
            root_gate = load(root_path)
            check('root static admission', root_gate['status'] == 'passed_static_root_initialization_and_mapping' and all(row['passed'] for row in root_gate['checks']))
            for row in root_gate['inputs']: same('root evidence unchanged', sha(row['path']), row['sha256'])
            roots = {row['name']: row['raw'] for row in root_gate['root_names']}
            root_names = root_gate['root_names']
            report['root_evidence'] = {'path': str(root_path), 'sha256': sha(root_path)}
            ranges.extend(root_gate['ranges'])
        helper = load(args.helpers / 'report.json')
        check('helper built without mutation features', helper['status'] == 'passed' and helper['features'] == [])
        for row in helper['sources'] + helper['outputs']: same('helper hash ' + row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
        report['helper_build'] = {'path': str(args.helpers / 'report.json'), 'sha256': sha(args.helpers / 'report.json')}
        report['static_evidence'] = []
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        for phase, labels in (('static-v1', ('getScale', 'setScale')), ('dependencies-v1', ('getScaleClosure', 'scaleDictionary', 'scaleTypeFromString', 'scaleRootFromString')),
                              ('dependencies-v2', ('scaleTypeToString', 'groupLoad'))):
            for label in labels:
                path = BATCH / phase / (label + '.json')
                body = load(path)
                start, end = int(body['va'], 16), int(body['end_va'], 16)
                same('static original ' + label, body['bytes_hex'], image[start - 0x140000000:end - 0x140000000].hex())
                ranges.append({'label': label, 'address': start, 'hex': body['bytes_hex']})
                report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        fixture = load(source)
        varied = copy.deepcopy(fixture)
        changes = []
        for i, (group, entry) in enumerate(zip(varied['library'], gate['type_names'])):
            previous = copy.deepcopy(group['musicalScale'])
            group['musicalScale'] = {'type': entry['name'], 'root': root_names[i % len(root_names)]['name']}
            if previous != group['musicalScale']: changes.append({'uuid': group['uuid'], 'before': previous, 'after': group['musicalScale']})
        main_changes = []
        if args.matrix == 'roots':
            for t, track in enumerate(varied['tracks']):
                previous = copy.deepcopy(track['mainGroup']['musicalScale'])
                track['mainGroup']['musicalScale'] = {'type': gate['type_names'][(t + 4) % len(types)]['name'],
                                                    'root': root_names[(t + 1) % len(root_names)]['name']}
                main_changes.append({'track': t, 'before': previous, 'after': track['mainGroup']['musicalScale']})
        reconstructed = copy.deepcopy(varied)
        for i in range(len(gate['type_names'])): reconstructed['library'][i]['musicalScale'] = fixture['library'][i]['musicalScale']
        for t in range(len(main_changes)): reconstructed['tracks'][t]['mainGroup']['musicalScale'] = fixture['tracks'][t]['mainGroup']['musicalScale']
        same('fixture differs only in selected musicalScale', reconstructed, fixture)
        check('all15 type slots available', len(fixture['library']) >= len(types) == 15)
        fixtures = out / 'fixtures'
        fixtures.mkdir()
        shutil.copyfile(source, fixtures / 'source-byte-exact.svp')
        variant = fixtures / ('scale-types-and-roots.svp' if args.matrix == 'roots' else 'scale-types.svp')
        variant.write_bytes(json.dumps(varied, ensure_ascii=False, separators=(',', ':')).encode('utf-8') + b'\0')
        same('variant roundtrip before open', load(variant), varied)
        same('byte exact fixture copy', sha(fixtures / 'source-byte-exact.svp'), sha(source))
        same('only14 nondefault type changes', len(changes), 14)
        report['fixtures'] = {'source': str(source), 'source_sha256': sha(source), 'baseline': str(baseline_path),
                              'copy': str(fixtures / 'source-byte-exact.svp'), 'variant': str(variant), 'variant_sha256': sha(variant), 'changes': changes}
        if args.matrix == 'roots': report['fixtures']['main_changes'] = main_changes
        admitted = True
        variant_label = 'mixed-types-all-roots' if args.matrix == 'roots' else 'all-type-values'
        for name, path, expected in (('sample', baseline_path, fixture), (variant_label, variant, varied)):
            finish(name + ' before')
            if path != baseline_path:
                changed = True
                rpc('ui.open_project', {'path': str(path)})
                same('loaded variant path', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(path))
            before = native(name + '-before', path)
            file_state(name, before, expected, types)
            official(name, expected)
            after = native(name + '-after', path)
            for key in ('tracks', 'history', 'current'): same(name + ' getter preserves ' + key, after[key], before[key])
            report['cases'].append({'name': name, 'path': str(path), 'sha256': sha(path), 'before_step': len(report['steps']) - 2, 'after_step': len(report['steps']) - 1})
            finish(name + ' after')
            save()
            print(name + ' native/file/official scale reads passed', flush=True)
        report['status'] = 'passed_checks_cleanup_pending'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        try:
            if process and admitted and not pending and process.state() == (True, None):
                if changed: rpc('ui.open_project', {'path': str(baseline_path)})
                restored = native('restored-byte-exact-sample', baseline_path)
                file_state('restored', restored, load(baseline_path), types)
                finish('final')
                same('10s survival', process.state(10000), (True, None))
                for path in (source, baseline_path): same('unchanged source/copy final', sha(path), owner['fixture']['sha256'])
                report['restored'] = True
            elif pending: report['cleanup_unavailable'] = 'Unobserved native/open completion; no retry/reload.'
        except Exception as exc:
            report.update(status='cleanup_failed', cleanup_failure=repr(exc))
        finally:
            report['pending_remote_completion'] = pending
            report['counts'] = counts
            if report['status'] == 'passed_checks_cleanup_pending': report['status'] = 'passed' if report['restored'] else 'cleanup_unavailable'
            if process: process.close()
            save()
            print(json.dumps({'status': report['status'], 'counts': counts, 'restored': report['restored']}), flush=True)
    if report['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__': main()
