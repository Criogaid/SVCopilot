"""Independently replay mixed public-C/bridge/legacy session evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups']) if library[ref['groupID']]['notes']]
    check('saved fixture has nonempty extra reference', bool(candidates))
    ti, ri, saved = candidates[0]
    original = saved['notes'][0]
    tracks = baseline['tracks']
    check('saved selected group and pitch', tracks[ti]['refs'][ri]['uuid'] == saved['uuid']
          and tracks[ti]['refs'][ri]['notes'][0]['pitch'] == original['pitch'] < 127)
    c_name, legacy_name = '混合 C "\n🎵', '混合 legacy "\n🎵'
    old_name = fixture['tracks'][ti]['name']

    def expected(name, changed):
        result = copy.deepcopy(tracks)
        result[ti]['name'] = name
        if changed:
            for track in result:
                for ref in track['refs']:
                    if ref['uuid'] == saved['uuid']:
                        ref['notes'][0]['pitch'] = original['pitch'] + 1
        return result

    specifications = [
        ('mixed-c-name', 'name', 1, 1, c_name, False),
        ('mixed-bridge-pitch', 'read', 1, 1, c_name, True),
        ('mixed-legacy-name', 'read', 2, 2, legacy_name, True),
        ('mixed-error-after', 'read', 2, 2, legacy_name, True),
        ('mixed-undo-one', 'undo', 2, 1, c_name, True),
        ('mixed-undo-two', 'undo', 2, 0, old_name, False),
        ('mixed-redo-one', 'redo', 2, 1, c_name, True),
        ('mixed-redo-two', 'redo', 2, 2, legacy_name, True),
        ('mixed-undo-three', 'undo', 2, 1, c_name, True),
        ('mixed-undo-four', 'undo', 2, 0, old_name, False),
        ('mixed-end', 'end', 2, 0, old_name, False),
        ('mixed-end-recovered', 'read', 2, 0, old_name, False),
    ]
    check('exact native stage sequence', list(steps) == ['mixed-session-initial']
          + [row[0] for row in specifications] + ['mixed-session-final'])
    for label, action, count, cursor, name, changed in specifications:
        state = steps[label]['after']
        check(label + ' actual native action', queries[label]['action'] == action)
        check(label + ' all captured track/ref/note fields', state['tracks'] == expected(name, changed))
        for key in ('path', 'timeaxis', 'current'):
            check(label + ' preserved ' + key, state[key] == baseline[key])
        check(label + ' preserved automation', ('automation' in state) == ('automation' in baseline)
              and state.get('automation') == baseline.get('automation'))
        check(label + ' actual transaction count/cursor/stamp',
              [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [count, cursor, bool(cursor)])
        if action == 'read':
            before, after = [copy.deepcopy(steps[label][key]) for key in ('before', 'after')]
            before.pop('sessionActive', None)
            after.pop('sessionActive', None)
            check(label + ' capture itself performs no mutation', before == after)
    for previous, current in zip(['mixed-error-after', 'mixed-undo-one', 'mixed-undo-two',
                                   'mixed-redo-one', 'mixed-redo-two', 'mixed-undo-three'],
                                  ['mixed-undo-one', 'mixed-undo-two', 'mixed-redo-one',
                                   'mixed-redo-two', 'mixed-undo-three', 'mixed-undo-four']):
        check(current + ' complete observed prior model/history',
              all(steps[current]['before'][key] == steps[previous]['after'][key]
                  for key in ('tracks', 'path', 'timeaxis', 'current', 'history')))
    check('official native error changes no model or history',
          steps['mixed-legacy-name']['after'] == steps['mixed-error-after']['after'])
    c = steps['mixed-c-name']['nameWrite']
    check('exact C name worker request', queries['mixed-c-name']['nameWrite'] ==
          {'kind': 'track', 'track': ti, 'ref': ri, 'value': c_name})
    check('actual C readback after caller bytes released', c['activeAfterCall'] is True
          and c['afterSdk'] == c_name and c['nullText'] is False
          and c['callerBeforeHex'] == (c_name.encode('utf8') + b'\0').hex()
          and c['callerAfterHex'] == 'dd' * (len(c_name.encode('utf8')) + 1))
    end = steps['mixed-end']['sessionEndC']
    check('actual C end immediate environment and owner',
          [end[key] for key in ('status', 'environmentBefore', 'environmentAfter', 'activeBefore', 'activeAfter')]
          == [0, True, False, True, False])
    check('actual worker end call', end['worker'] == steps['mixed-end']['worker'] != steps['mixed-end']['guiBefore'])

    official = [(q, response) for q, response in calls if q['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact official wire call ' + str(position), query['params'] == params)
        check('official result category ' + str(position),
              response.get('error', {}).get('code') == error if error is not None else 'result' in response)
        return query, response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        query, result = call(method, args, handle)
        check('typed official wrapper ' + str(position), result['__type__'] == kind)
        return query, result['__handle__']

    _, project = obj('getProject', kind='Project')
    _, track = obj('getTrack', [ti + 1], project, 'Track')
    _, ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    _, group = obj('getTarget', handle=ref, kind='NoteGroup')
    check('official fixture UUID', call('getUUID', handle=group)[1] == saved['uuid'])
    _, note = obj('getNote', [1], group, 'Note')
    initial_pitch, pitch = call('getPitch', handle=note)
    check('official original saved pitch', pitch == original['pitch'])
    pitch_query, result = call('Note.setPitch', [original['pitch'] + 1], note)
    check('official setter VOID', result is None)
    invalid_query, _ = call('Project.getTrack', [0], project, -32005)
    normal_query, result = call('getName', handle=track)
    check('normal getter after native error', result == legacy_name)
    survivor_query, result = call('getName', handle=track)
    check('ordinary model wrapper survives C end', result == old_name)
    timer_query, result = call('setTimeout', [1, {'__handle__': next(
        response['result']['__handle__'] for query, response in calls
        if query['method'] == 'bridge.callback.create' and query['id'] > survivor_query['id'])}])
    check('timer scheduler VOID', result is None)
    check('no extra official call', position == len(official))
    legacy = [(q, v) for q, v in calls if q['method'] == 'sv_set_track_name']
    check('one exact successful legacy write', len(legacy) == 1
          and legacy[0][0]['params'] == {'trackIndex': ti, 'name': legacy_name}
          and legacy[0][1].get('result') == {'status': 'ok', 'name': legacy_name}
          and pitch_query['id'] < legacy[0][0]['id'] < invalid_query['id'] < normal_query['id'])

    creates = [(q, v['result']) for q, v in calls if q['method'] == 'bridge.callback.create']
    begins = [(q, v['result']) for q, v in calls if q['method'] == 'session.begin']
    check('two explicit caller brackets and three collectors', len(begins) == 2 and len(creates) == 3
          and all(v['active'] is True for _, v in begins)
          and all(v['__type__'] == 'ScriptCallback' for _, v in creates))
    first, old, fresh = [v['__handle__'] for _, v in creates]
    check('exact caller/collector creation order', initial_pitch['id'] < begins[0][0]['id'] < creates[0][0]['id']
          < pitch_query['id'] < legacy[0][0]['id'] < invalid_query['id']
          < begins[1][0]['id'] < creates[1][0]['id'] < survivor_query['id']
          < creates[2][0]['id'] < timer_query['id'])
    polls = {token: [(q, v) for q, v in calls if q['method'] == 'bridge.callback.poll'
                     and q['params'] == {'handle': token}] for token in (first, old, fresh)}
    check('first collector survives all three entries and native error', len(polls[first]) == 5
          and all(v.get('result') == {'events': [], 'dropped': 0} for _, v in polls[first][:4])
          and polls[first][-1][1].get('error', {}).get('code') == -32004)
    ids = [q['id'] for q, _ in polls[first]]
    check('collector probes surround actual mixed entries', creates[0][0]['id'] < ids[0] < pitch_query['id']
          < ids[1] < legacy[0][0]['id'] < ids[2] < invalid_query['id'] < normal_query['id'] < ids[3] < ids[4])
    check('C end invalidates old collector', len(polls[old]) == 1
          and polls[old][0][1].get('error', {}).get('code') == -32004
          and creates[1][0]['id'] < polls[old][0][0]['id'] < survivor_query['id'])
    finishes = [(q, v) for q, v in calls if q['method'] == 'session.finish']
    check('first explicit finish invalidates first collector', any(ids[3] < q['id'] < ids[4]
          and v.get('result', {}).get('ok') is True for q, v in finishes))
    check('new environment timer exact once delivery', len(polls[fresh]) >= 2
          and all(q['id'] > timer_query['id'] and v.get('result', {}).get('dropped') == 0 for q, v in polls[fresh])
          and [event for _, v in polls[fresh] for event in v['result']['events']] == [{'argc': 0}]
          and polls[fresh][-1][1]['result']['events'] == [])

    active = set()
    errors = []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            referenced = ([params['handle']] if 'handle' in params else [])
            referenced += [arg['__handle__'] for arg in params['args'] if isinstance(arg, dict) and '__handle__' in arg]
            check('published wire references ' + str(query['id']), all(token in active for token in referenced))
        if method in ('bridge.call', 'bridge.callback.create') and isinstance(response.get('result'), dict) and '__handle__' in response['result']:
            token = response['result']['__handle__']
            check('new owned wrapper ' + str(query['id']), token not in active)
            active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('actual one owner release ' + str(query['id']), token in active and response.get('result') == {'freed': True})
            active.remove(token)
        elif method == 'bridge.callback.poll':
            check('callback token remains published ' + str(query['id']), params['handle'] in active)
        else:
            check('only specified product/lifecycle methods ' + str(query['id']), method in
                  {'bridge.call', 'sv_set_track_name', 'bridge.callback.create', 'session.begin', 'session.status',
                   'session.finish', 'sv_get_project_info', 'ui.open_project'})
        if 'error' in response:
            errors.append((method, response['error']['code']))
    check('all ordinary and callback owners released', not active)
    check('only native invalid-index and two stale-callback errors',
          errors == [('bridge.call', -32005), ('bridge.callback.poll', -32004), ('bridge.callback.poll', -32004)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_mixed_session.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One explicit C/bridge/legacy session, two real transactions and six undo/redo steps; no concurrency or other mutation-family claim.',
        'One native-error recovery and C-end callback invalidation, surviving ordinary model token and one fresh-environment timer.']}

    def read(path):
        path = Path(path)
        data = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return json.loads(data.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build_report)
        check('complete successful frozen build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category, all(sha(args.build_report.parent / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored mixed-entry run', run['status'] == 'passed_mixed_session'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer input bytes ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [v for v in retained if isinstance(v, dict) and v.get('status') == 'deployed_and_open_readback_passed']
        helpers = [v for v in retained if isinstance(v, dict) and 'features' in v and 'outputs' in v and 'sources' in v]
        check('one deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL from frozen build', sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('product sources match frozen build', bool(product) and all(compiled.get(path) == digest for path, digest in product.items()))
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_mixed_session.py': 'exercise_mixed_session.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product) | set(tools))
        for source, snapshot in tools.items():
            check('executed producer snapshot ' + source, sha(args.live / snapshot) == run['sources'][source])
        check('compiled native helper inputs', helper['status'] == 'passed' and {'names', 'timeaxis'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('source and test-copy bytes preserved', all(sha(owner['fixture'][k]) == owner['fixture']['sha256'] for k in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('unique native step labels', len({r['label'] for r in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request/output hashes ' + row['label'], sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
            queries[row['label']] = read(row['request'])
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['mixed-session-initial']['after'], steps['mixed-session-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'} for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('complete clean restoration', content(final) == content(baseline) and not final['sessionActive']
              and all([state['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [0, 0, False] for state in (baseline, final)))
        calls = []
        for row in run['calls']:
            query, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(query['id']), row['http_status'] == 200 and response.get('jsonrpc') == '2.0'
                  and response['id'] == query['id'] and (('result' in response) != ('error' in response)))
            calls.append((query, response))
        check('unique sequential wire IDs', [q['id'] for q, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
        check('final session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_mixed_session_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
