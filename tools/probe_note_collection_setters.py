"""Exact-owned C Note factory/add/remove/history against unchanged sample data.

No hooks, input simulation, raw model writes, saves or recovery edits. The
native helper calls actual C exports from its worker; all raw results and
whole loaded ABI ranges are retained. Never retry an unobserved remote call.
"""
import argparse
import copy
import http.client
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone

import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/note-collection-setters-v1'
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return transport.reads.sha(Path(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--helpers', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cleanup-only', action='store_true',
                        help='Read/verify restored sample and finish read-created sessions; no Note mutations')
    parser.add_argument('--cold-factory-only', action='store_true',
                        help='End probe-owned environment, directly create/discard Note, verify full restoration')
    parser.add_argument('--representative', action='store_true',
                        help='One remove/add/history path, attached-note and end-index refusals; reuse unchanged historical boundaries separately')
    parser.add_argument('--reset-history', action='store_true',
                        help='Cleanup-only: reopen the owned byte-exact fixture before verifying clean history')
    parser.add_argument('--scalar-setters', action='store_true',help='Current attached Note numeric/text setters, history and a bounds refusal')
    args = parser.parse_args()
    if args.cleanup_only and args.cold_factory_only: parser.error('Choose only one restricted mode')
    if args.representative and (args.cleanup_only or args.cold_factory_only): parser.error('Representative mode is a mutation run')
    if args.reset_history and not args.cleanup_only: parser.error('--reset-history requires --cleanup-only')
    if args.scalar_setters and (args.cleanup_only or args.cold_factory_only or args.representative):parser.error('Scalar setters is a separate mutation mode')
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'mode': 'cleanup_only' if args.cleanup_only else 'cold_factory_only' if args.cold_factory_only else 'scalar_setters' if args.scalar_setters else 'representative' if args.representative else 'matrix',
              'calls': [], 'steps': [], 'checks': [], 'counts': {'changes': 0, 'history': 0, 'refusals': 0},
              'limits': ['Sample attached groups and detached C-created Notes only; no arbitrary stale/foreign/pending or live atomic lifetime proof.',
                         'Captured voice/FX fields are preservation checks, not a new complete oracle or audible synthesis test.']}
    process = None
    owner = None
    pending = mutated = admitted = False
    baseline = fixture_path = None
    ranges = []
    base_query = {'track': 0, 'ref': 0, 'operation': 'discard'}
    def save(): (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value:
            save()
            raise AssertionError(label)
    def same(label, actual, expected):
        if actual != expected: report['difference'] = {'label': label, 'actual': actual, 'expected': expected}
        check(label, actual == expected)
    def rpc(method, params=None):
        same('RPC exact live process', process.state(), (True, None))
        request = {'jsonrpc': '2.0', 'id': len(report['calls'])+1, 'method': method, 'params': params or {}}
        row = {'request': request}
        report['calls'].append(row)
        conn = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 5)
        try:
            conn.request('POST', '/', json.dumps(request).encode('utf-8'), {'Content-Type': 'application/json'})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            value = json.loads(raw)
            check('RPC envelope '+method, response.status == 200 and len(raw) <= 65536 and value.get('id') == request['id'] and 'error' not in value)
            return value['result']
        except Exception as error:
            row['failure'] = repr(error)
            raise
        finally:
            conn.close()
            save()
    def native(action, label, query=None, explicit=False, wanted=0):
        nonlocal pending
        same(label+' listener', snapshot(), owner['after'])
        same(label+' process', process.state(), (True, None))
        n = len(report['steps'])
        target, request = out/f'{n:03d}-native.json', out/f'{n:03d}-request.json'
        frame = {'action': action, 'argument': 'project', 'index': 0, 'explicit': explicit,
                 'extended': True, 'voiceState': True, 'localDatabase': True, 'noteWrite': query or base_query,
                 'expectedPath': str(fixture_path), 'output': str(target), 'ranges': ranges}
        request.write_text(json.dumps(frame, ensure_ascii=False)+'\n', encoding='utf-8')
        row = {'label': label, 'request': str(request), 'request_sha256': sha(request), 'rpc_cursor': len(report['calls'])}
        report['steps'].append(row)
        pending = True
        save()
        run = subprocess.run([str(helpers/'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                              str(report['creation_filetime']), str(helpers/'probe_track_removal_native.dll'), str(request)],
                             capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=run.returncode, driver_stdout=run.stdout, driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'): pending = False
        check(label+' observed run/unload', not pending and run.returncode == 0 and 'run terminal 0\n' in run.stdout)
        value = load(target)
        row.update(output=str(target), output_sha256=sha(target))
        check(label+' GUI/status', value['pid'] == report['pid'] and value['guiBefore'] == value['guiAfter'] != value['worker'] and
              value['snapshotValid'] and value['setupStatus'] == value['cleanupStatus'] == 0 and value['status'] == wanted)
        if action in ('undo', 'redo'):
            same(label+' history cursor', value['after']['history']['cursor'], value['before']['history']['cursor'] + (-1 if action == 'undo' else 1))
        same(label+' loaded range count', len(value['loadedByteChecks']), len(ranges))
        for actual, source in zip(value['loadedByteChecks'], ranges):
            check(label+' loaded '+source['label'], actual['match'] and actual['actualHex'] == source['hex'])
        save()
        return value
    def finish_read_session(label):
        # FX/bridge reads can create and retain an environment. Finish after
        # the last content read; a pre-read finish does not establish cleanup.
        active = rpc('session.status')['active']
        report.setdefault('read_session_cleanup', []).append({'label': label, 'active_before': active})
        if active:
            check(label+' observed finish', rpc('session.finish')['ok'] is True)
        check(label+' inactive after final read', rpc('session.status')['active'] is False)
    def normalize(tracks):
        tracks = copy.deepcopy(tracks)
        for t, track in enumerate(tracks): track['refs'][0]['uuid'] = fixture['tracks'][t]['mainGroup']['uuid']
        return tracks
    def state(label, value, query=None, notes=None):
        expected = copy.deepcopy(baseline)
        if query is not None:
            uuid = baseline[query['track']]['refs'][query['ref']]['uuid']
            for track in expected:
                for ref in track['refs']:
                    if ref['uuid'] == uuid: ref['notes'] = notes
        same(label+' complete captured content', normalize(value['tracks']), normalize(expected))
    def official(query, expected):
        handles = []
        def call(method, handle=None, values=None):
            p = {'method': method, 'args': values or []}
            if handle is not None: p['handle'] = handle
            return rpc('bridge.call', p)
        def obj(method, handle=None, values=None):
            token = call(method, handle, values)['__handle__']
            handles.append(token)
            return token
        try:
            project = obj('getProject')
            track = obj('getTrack', project, [query['track']+1])
            ref = obj('getGroupReference', track, [query['ref']+1])
            group = obj('getTarget', ref)
            same('official Note count', call('getNumNotes', group), len(expected))
            for i, note in enumerate(expected):
                token = obj('getNote', group, [i+1])
                for key, method in (('pitch', 'getPitch'), ('onset', 'getOnset'), ('duration', 'getDuration'),
                                    ('lyrics', 'getLyrics'), ('phonemes', 'getPhonemes'), ('detune', 'getDetune'), ('language', 'getLanguageOverride')):
                    same(f'official n{i} '+key, call(method, token), note[key])
                rpc('bridge.free', {'handle': handles.pop()})
        finally:
            for handle in reversed(handles): rpc('bridge.free', {'handle': handle})
    try:
        owner_path = args.owned_report.resolve()
        report['tool_sha256'] = sha(Path(__file__))
        report['product_sources'] = {path: sha(ROOT/path) for path in (
            'sdk/backend/live/sv_access.c','sdk/backend/live/sv_track.c','sdk/backend/live/sv_cores.c',
            'sdk/backend/live/sv_scalar_setters.cpp','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c',
            'sdk/backend/live/sv_thunk_tables.h','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h')}
        owner = load(owner_path)
        check('dedicated ownership', owner_path.is_relative_to(ROOT/'captures') and owner['status'] == 'deployed_and_open_readback_passed' and
              owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('initial exact listener', snapshot(), owner['after'])
        process = transport.Process(owner['new_pid'])
        fixture_path = Path(owner['fixture']['copy']).resolve()
        fixture = load(fixture_path)
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owner_path), 'sha256': sha(owner_path)}, fixture={'path': str(fixture_path), 'sha256': sha(fixture_path)})
        for path in (fixture_path, Path(owner['fixture']['source'])): same('fixture '+str(path), sha(path), owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): same('DLL '+str(path), sha(path), owner['installed_after_sha256'])
        same('loaded fixture', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(fixture_path))
        helpers = args.helpers.resolve()
        build = load(helpers/'report.json')
        check('Notes helper identity', helpers.is_relative_to(BATCH) and build['status'] == 'passed' and build['features'] == ['notes'])
        for row in build['sources']+build['outputs']: same('helper '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
        report['helper_build'] = {'path': str(helpers/'report.json'), 'sha256': sha(helpers/'report.json')}
        image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        report['static_evidence'] = []
        evidence_paths=[]
        if args.scalar_setters:
            for folder,keys in (
                ('note-numeric-setters-v1/live-v2',('pitchBody','onsetBody','durationBody','pitchInvoker','onsetInvoker','durationInvoker','prepare','commit','newUndo','notify','finish')),
                ('note-text-setters-v1/live-v4',('lyricsBody','phonemesBody','lyricsInvoker','phonemesInvoker','stringCtor','stringRelease','stringCopy')),
            ):
                prior=load(ROOT/'captures/revalidation-20261018'/folder/'report.json')
                evidence_paths.extend(Path(prior['static_evidence'][key]['path']) for key in keys)
        else:
            for phase in range(1,7):evidence_paths.extend(path for path in sorted((BATCH/f'static-v{phase}').glob('*.json')) if path.stem not in ('index','methods'))
        for path in evidence_paths:
            e = load(path)
            label=e.get('label',path.stem)
            start, end = int(e['va'], 16), int(e['end_va'], 16)
            same('static '+label, e['bytes_hex'], image[start-0x140000000:end-0x140000000].hex())
            ranges.append({'label': label, 'address': start, 'hex': e['bytes_hex']})
            report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        same('whole loaded range count', len(ranges), 18 if args.scalar_setters else 32)
        admitted = True
        if args.reset_history:
            rpc('ui.open_project', {'path': fixture_path.as_posix()})
            report['history_reset'] = True
        active = rpc('session.status')['active']
        initial = native('finish' if active else 'read', 'initial')
        baseline = copy.deepcopy(initial['after']['tracks'])
        report['baseline'] = baseline
        expected = transport.projection(fixture)
        ordinary = normalize(baseline)
        for track in ordinary:
            track.pop('mixer')
            for ref in track['refs']:
                for key in ('database', 'localDatabase', 'voiceState'): ref.pop(key)
        same('independent full sample projection', ordinary, expected)
        if args.cleanup_only:
            report['status'] = 'checks_passed_cleanup_pending'
            return
        if args.cold_factory_only:
            item = native('note', 'cold-factory-discard', dict(base_query, coldFactory=True))
            state('cold preserves full project', item['after'])
            same('cold full history preserved', item['after']['history'], item['before']['history'])
            result = item['noteWrite']
            same('cold reset/cleanup', [result['coldResetStatus'], result['ownerCleanupStatus']], [0, 0])
            for name in ('coldBeforeFactory', 'coldAfterDiscard'):
                same(name, result[name], {'gui': item['guiBefore'], 'env': 0, 'document': 0, 'active': False})
            env = result['coldAfterFactory']
            check('cold factory wired on GUI and implicit finish', env['gui'] == item['guiBefore'] and
                  env['env'] != 0 and env['document'] == item['before']['history']['document'] and not env['active'])
            defaults = {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True}
            same('cold factory canonical defaults', result['created'], defaults)
            same('cold configured canonical defaults', result['configured'], defaults)
            same('cold call status', result['configurationStatus'], 0)
            same('cold implicit retention', result['activeAfterCall'], False)
            finish_read_session('cold factory')
            report['status'] = 'checks_passed_cleanup_pending'
            return
        nonempty = next((t, r) for t, track in enumerate(baseline) for r, ref in enumerate(track['refs']) if ref['notes'])
        query = {'track': nonempty[0], 'ref': nonempty[1]}
        original = baseline[query['track']]['refs'][query['ref']]['notes']
        if args.scalar_setters:
            pitch=original[0]['pitch']+(1.5 if original[0]['pitch']<126 else -1.5)
            for field,value,in_group in (('pitch',pitch,False),('lyrics','标量复核🎵',True)):
                q=dict(query,operation='set',index=0,field=field,value=value,inGroup=in_group)
                changed=copy.deepcopy(original);changed[0][field]=int(value) if field=='pitch' else value
                mutated=True
                result=native('note','scalar-'+field,q,explicit=in_group)
                state('scalar before',result['before']);state('scalar after',result['after'],q,changed)
                same('scalar session ownership',result['noteWrite']['activeAfterCall'],in_group)
                same('scalar history advances',result['after']['history']['cursor'],result['before']['history']['cursor']+1)
                official(q,changed);report['counts']['changes']+=1
                for action,wanted in (('undo',original),('redo',changed),('undo',original)):
                    result=native(action,field+'-'+action+'-'+str(report['counts']['history']),q)
                    state('scalar '+action,result['after'],q,wanted);official(q,wanted)
                    report['counts']['history']+=1
                mutated=False
            result=native('note','scalar-invalid-pitch',dict(query,operation='set',index=0,field='pitch',value=-1),wanted=-3)
            state('scalar refusal content',result['after'])
            same('scalar refusal history',result['after']['history'],result['before']['history'])
            report['counts']['refusals']+=1
            finish_read_session('scalar setters');report['status']='checks_passed_cleanup_pending'
            return
        for i, index in enumerate((0,) if args.representative else (0, len(original)//2, len(original)-1)):
            q = dict(query, operation='remove', index=index)
            changed = copy.deepcopy(original)
            changed.pop(index)
            mutated = True
            result = native('note', f'remove-{i}', q, explicit=bool(i%2))
            state('remove before', result['before'])
            state('remove after', result['after'], q, changed)
            same('remove session retention', result['noteWrite']['activeAfterCall'], bool(i%2))
            same('remove history advances', result['after']['history']['cursor'], result['before']['history']['cursor']+1)
            check('remove marks dirty', result['after']['history']['stampMismatch'])
            official(q, changed)
            report['counts']['changes'] += 1
            for action, wanted in (('undo', original), ('redo', changed), ('undo', original)):
                item = native(action, f'remove-{i}-{action}', q)
                state(action, item['after'], q, wanted)
                same('remove history dirty '+action, item['after']['history']['stampMismatch'], action == 'redo')
                official(q, wanted)
                report['counts']['history'] += 1
            mutated = False
            print(f'remove {i} restored', flush=True)
        add_queries = (dict(query, operation='add'),) if args.representative else (dict(query, operation='add'), {'track': 0, 'ref': 0, 'operation': 'add'})
        for i, q in enumerate(add_queries):
            old = baseline[q['track']]['refs'][q['ref']]['notes']
            onset = 17 if i == 0 else 23
            value = {'pitch': 62+i, 'onset': onset, 'duration': 705600000, 'lyrics': '复核🎵"\\', 'phonemes': 'hh ah'}
            q['values'] = value
            note = dict(value, detune=0, language='')
            check('unique sort key', not any((n['onset'], n['duration']) == (onset, value['duration']) for n in old))
            changed = sorted(copy.deepcopy(old)+[note], key=lambda n: (n['onset'], n['duration']))
            mutated = True
            explicit = args.representative or bool(i%2)
            result = native('note', f'add-{i}', q, explicit=explicit)
            state('add before', result['before'])
            state('add after', result['after'], q, changed)
            same('created canonical default', result['noteWrite']['created'], {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True})
            same('configured detached values', result['noteWrite']['configured'], dict(note, detached=True))
            same('add session retention', result['noteWrite']['activeAfterCall'], explicit)
            same('add history advances', result['after']['history']['cursor'], result['before']['history']['cursor']+1)
            check('add marks dirty', result['after']['history']['stampMismatch'])
            official(q, changed)
            report['counts']['changes'] += 1
            if i == 1:
                # Empty main group now contains exactly one Note. Test removal
                # of its last child, reacquiring after every history operation.
                empty = native('note', 'remove-last', dict(q, operation='remove', index=0))
                state('remove last', empty['after'], q, [])
                same('last removal history advances', empty['after']['history']['cursor'], empty['before']['history']['cursor']+1)
                check('last removal remains dirty', empty['after']['history']['stampMismatch'])
                report['counts']['changes'] += 1
                for action, wanted in (('undo', changed), ('redo', []), ('undo', changed)):
                    item = native(action, 'last-'+action, q)
                    state('last '+action, item['after'], q, wanted)
                    check('last child history remains dirty '+action, item['after']['history']['stampMismatch'])
                    official(q, wanted)
                    report['counts']['history'] += 1
                item = native('undo', 'undo-add-after-last', q)
                state('fully restored empty main', item['after'], q, old)
                check('last child clean baseline restored', not item['after']['history']['stampMismatch'])
                report['counts']['history'] += 1
            else:
                for action, wanted in (('undo', old), ('redo', changed), ('undo', old)):
                    item = native(action, f'add-{i}-{action}', q)
                    state(action, item['after'], q, wanted)
                    same('add history dirty '+action, item['after']['history']['stampMismatch'], action == 'redo')
                    official(q, wanted)
                    report['counts']['history'] += 1
            mutated = False
            print(f'add {i} restored', flush=True)
        refusals = (
                (dict(query, operation='add', noteTarget='attached'), -3),
                (dict(query, operation='add', noteTarget='null'), -2),
                (dict(query, operation='add', noteTarget='wrong'), -3),
                (dict(query, operation='remove', index=0, target='null'), -2),
                (dict(query, operation='remove', index=0, target='wrong'), -3),
                *[(dict(query, operation='remove', index=index), status) for index, status in ((-1, -3), (len(original), -7), (2147483647, -7))])
        if args.representative: refusals = (refusals[0], refusals[-2])
        for i, (q, wanted) in enumerate(refusals):
            item = native('note', f'refusal-{i}', q, wanted=wanted)
            state('refusal', item['after'])
            same('refusal history unchanged', item['after']['history'], item['before']['history'])
            report['counts']['refusals'] += 1
        item = native('note', 'detached-create-discard', base_query)
        state('discard preserves project', item['after'])
        same('discard cleanup', item['noteWrite']['ownerCleanupStatus'], 0)
        finish_read_session('matrix')
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        try:
            if process and process.state() == (True, None):
                if pending: report['cleanup_unavailable'] = 'Unobserved remote completion: no retry or reload.'
                elif admitted:
                    same('cleanup exact listener', snapshot(), owner['after'])
                    if mutated or ((args.representative or args.scalar_setters) and report['counts']['changes']):
                        rpc('ui.open_project', {'path': fixture_path.as_posix()})
                        report['history_reset'] = True
                    final = native('read', 'final restored read')
                    if baseline is not None: state('final restored', final['after'])
                    if report.get('history_reset'):
                        same('final clean history', [final['after']['history'][k] for k in ('count','cursor','stampMismatch')], [0,0,False])
                    finish_read_session('cleanup')
                    report['restored'] = True
                else: report['cleanup_not_admitted'] = 'Preflight failed; no native helper or reload executed.'
                same('10s survival', process.state(10000), (True, None))
                for path in (fixture_path, Path(owner['fixture']['source'])): same('retained fixture '+str(path), sha(path), owner['fixture']['sha256'])
            else: report['cleanup_unavailable'] = 'Exact host not alive.'
        except Exception as error:
            report.update(status='cleanup_failed', cleanup_failure=repr(error))
        finally:
            report['pending_remote_completion'] = pending
            if process: process.close()
            if report['status'] == 'checks_passed_cleanup_pending': report['status'] = 'passed' if not report.get('cleanup_unavailable') else 'cleanup_unavailable'
            save()
            print(json.dumps({'status': report['status'], 'counts': report['counts'], 'steps': len(report['steps'])}))
            if (args.cleanup_only or args.cold_factory_only) and report['status'] != 'passed': raise SystemExit(1)
    if report['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__': main()
