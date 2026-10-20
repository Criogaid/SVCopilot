"""Replay raw callback delivery, singer-alias and TimeAxis RPC evidence.

Read retained C responses, native snapshots and compiled artifacts only. The
producer's check array and summarized expected results are not test oracles.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from probe_factory_arities import file_projection
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def filetime(started):
    whole, fraction = started.rstrip('Z').split('.')
    elapsed = datetime.fromisoformat(whole).replace(tzinfo=timezone.utc) - datetime(1601, 1, 1, tzinfo=timezone.utc)
    return (elapsed.days * 86400 + elapsed.seconds) * 10000000 + int(fraction.ljust(7, '0'))


def content(snapshot):
    value = copy.deepcopy(snapshot)
    value.get('automation', {}).pop('raw', None)
    for key in ('document', 'manager'):
        value.get('history', {}).pop(key, None)
    return value


def replay_run(directory, build_dir, build, old, read, check, image):
    run = read(directory / 'report.json')
    prefix = 'before ' if old else 'after '
    expected_status = 'observed_rpc_followup_defects' if old else 'passed_rpc_followup_mutations_and_delivery'
    check(prefix + 'completed and restored', run['status'] == expected_status and run['restored'] and not run['pending_remote_completion'])
    inputs = []
    for row in run['inputs']:
        check(prefix + 'retained input ' + row['path'], sha(row['path']) == row['sha256'])
        inputs.append(read(row['path']))
    owners = [v for v in inputs if isinstance(v, dict) and v.get('status') == 'deployed_and_open_readback_passed']
    helpers = [v for v in inputs if isinstance(v, dict) and 'structured-bridge' in v.get('features', [])]
    check(prefix + 'one owner and helper', len(owners) == len(helpers) == 1)
    owner, helper = owners[0], helpers[0]
    check(prefix + 'exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
          and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
          # Listener discovery rounds to microseconds; the native driver uses
          # the retained full GetProcessTimes FILETIME including its last digit.
          and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
    artifact = build_dir / ('before' if old else 'outputs') / 'adapter/dwmapi.dll'
    check(prefix + 'actual retained deployed DLL', sha(artifact) == owner['installed_after_sha256'])
    check(prefix + 'native helper build', helper['status'] == 'passed' and 'timeaxis' in helper['features']
          and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
    check(prefix + 'source and copy bytes', all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
    fixture = read(owner['fixture']['source'])
    if not old:
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        check('new run sources match frozen build', all(compiled.get(path) == digest for path, digest in run['sources'].items()))
    check(prefix + 'native request/output hashes', all(sha(row['request']) == row['request_sha256']
          and sha(row['output']) == row['output_sha256'] for row in run['steps']))
    steps = verify_native_steps(run, read, lambda label, ok: check(prefix + label, ok), image)
    baseline, final = steps['bridge-initial']['after'], steps['bridge-final']['after']
    file_projection(baseline, fixture, lambda label, ok: check(prefix + label, ok))
    file_projection(final, fixture, lambda label, ok: check(prefix + 'final ' + label, ok))
    check(prefix + 'independent file TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
          and [{k: v for k, v in m.items() if k != 'positionBlick'} for m in baseline['timeaxis']['meter']] == fixture['time']['meter'])
    check(prefix + 'complete restored model/history', content(final) == content(baseline)
          and not final['sessionActive'] and [final['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
    calls = []
    for row in run['calls']:
        request, response = row['request'], json.loads(row['response'])
        check(prefix + 'RPC envelope ' + str(request['id']), row['http_status'] == 200 and response['id'] == request['id']
              and response.get('jsonrpc') == '2.0' and (('result' in response) != ('error' in response)))
        if 'wire_json' in row:
            check(prefix + 'actual escaped request', json.loads(row['wire_json']) == request)
        calls.append((request, response))
    statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
    check(prefix + 'final session inactive', statuses and statuses[-1]['active'] is False)

    for label, capacity in (('small', 128), ('long-id', 64)):
        emitted = steps['poll-' + label + '-emit']
        observed = steps['poll-' + label + '-capacity']
        row = observed['callbackPollC']
        request = json.loads(row['request'])
        token = request['params']['handle']
        check(prefix + label + ' real fixed Lua producer', 'for i=1,40 do q.callback(i)' in emitted['structuredLuaSource']
              and 'assert(n==1)' in emitted['structuredLuaSource'])
        check(prefix + label + ' C buffer guard and request', row['guards'] and row['capacity'] == capacity
              and request['method'] == 'bridge.callback.poll' and request['params'] == {'handle': token, 'limit': 8})
        if label == 'small':
            response = json.loads(row['response'])
            check(prefix + 'small complete C error', row['status'] == 0 and response['id'] == request['id']
                  and response['error']['code'] == -32006 and 'result' not in response)
        else:
            check(prefix + 'long ID C refusal clears output', row['status'] == -1 and row['response'] == '' and request['id'] == 'i' * 80)
        polls = [v['result'] for q, v in calls if q['method'] == 'bridge.callback.poll' and q['params']['handle'] == token]
        first = 9 if old else 1
        expected = [{'argc': 1, 'arg1': i} for i in range(first, 33)]
        check(prefix + label + ' exact ordered retained events', len(polls) == (4 if old else 5)
              and [event for page in polls for event in page['events']] == expected
              and all(len(page['events']) == 8 for page in polls[:-1]) and polls[-1]['events'] == [])
        check(prefix + label + ' dropped acknowledgement once', [page['dropped'] for page in polls] == [0 if old else 8] + [0] * (len(polls) - 1))
        created = [v['result'] for q, v in calls if q['method'] == 'bridge.callback.create' and v['result']['__handle__'] == token]
        released = [v['result'] for q, v in calls if q['method'] == 'bridge.free' and q['params']['handle'] == token]
        check(prefix + label + ' collector lifecycle', len(created) == 1 and created[0]['__type__'] == 'ScriptCallback' and released == [{'freed': True}])
        check(prefix + label + ' callback leaves model unchanged', emitted['before'] == emitted['after'] and observed['before'] == observed['after'])
    check(prefix + 'callbacks preserve complete state', steps['callbacks-clean']['after'] == baseline)
    for method in ('sv_set_singer', 'sv_set_track_singer'):
        found = [v for q, v in calls if q['method'] == method and q['params'] == {'singer': '__sv2_no_project_donor__', 'trackIndex': 0}]
        check(prefix + method + ' unavailable donor response', len(found) == 1 and
              (found[0].get('result') == {'status': 'ok', 'trackIndex': 0, 'singer': '__sv2_no_project_donor__'} if old
               else found[0].get('error', {}).get('code') == -32602))
    check(prefix + 'unavailable donor never changes state', steps['aliases-refused']['after'] == baseline)
    return run, steps, calls, baseline, fixture


def replay_mutations(steps, calls, baseline, fixture, check):
    def response(method, params, error=None):
        matches = [v for q, v in calls if q['method'] == method and q['params'] == params]
        check('one actual wire call ' + method + ' ' + repr(params), len(matches) == 1)
        value = matches[0]
        check('wire status ' + method + ' ' + repr(params), value.get('error', {}).get('code') == error)
        return value.get('result')

    donor = next(t['refs'][0]['database'] for t in baseline['tracks'] if t['refs'][0]['database']['name']
                 and t['refs'][0]['database']['name'] != baseline['tracks'][0]['refs'][0]['database']['name'])
    for method, params, code in (
        ('sv_set_singer', {'singer': donor['name'], 'trackIndex': 0.5}, -32602),
        ('sv_set_track_singer', {'singer': donor['name'], 'trackIndex': 2**32}, -32602),
        ('sv_set_singer', {'shadow': {'singer': donor['name']}}, -32602),
        ('sv_set_track_singer', {'singer': donor['name'], 'trackIndex': len(baseline['tracks'])}, -32002)):
        response(method, params, code)
    check('all invalid aliases preserve state', steps['aliases-invalid']['after'] == baseline)
    changed = steps['alias-bound']['after']
    derived = copy.deepcopy(fixture)
    derived['tracks'][0]['mainRef']['database'] = copy.deepcopy(donor)
    file_projection(changed, derived, lambda label, ok: check('bound ' + label, ok))
    restored = copy.deepcopy(changed['tracks'])
    for ti, track in enumerate(restored):
        for ri, ref in enumerate(track['refs']):
            for key in ('database', 'localDatabase'):
                ref[key] = baseline['tracks'][ti]['refs'][ri][key]
    check('alias changes descriptor only', restored == baseline['tracks'] and changed['timeaxis'] == baseline['timeaxis'])
    wanted = {'status': 'ok', 'trackIndex': 0, 'singer': donor['name']}
    for method in ('sv_set_singer', 'sv_set_track_singer'):
        check('alias actual response ' + method, response(method, {'singer': donor['name'], 'trackIndex': 0}) == wanted)
    check('alias real one-record mutation and no-op', [changed['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, 1, True]
          and steps['alias-noop']['after'] == changed)
    for label, redo in (('alias-history-undo', False), ('alias-history-redo', True), ('alias-history-undo-final', False)):
        state = steps[label]['after']
        check('alias actual C history ' + label, state['tracks'] == (changed['tracks'] if redo else baseline['tracks'])
              and state['timeaxis'] == baseline['timeaxis']
              and [state['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, int(redo), redo])

    axis = steps['axis-before']['after']['timeaxis']
    check('TimeAxis initial unchanged', axis == baseline['timeaxis'])
    wanted_tempo = copy.deepcopy(axis)
    wanted_tempo['tempo'] = sorted(axis['tempo'] + [{'position': 705600000, 'bpm': 173.5}], key=lambda x: x['position'])
    response('sv_add_tempo_mark', {'blick': 705600000, 'bpm': 173.5})
    response('sv_remove_tempo_mark', {'blick': 705600000})
    for params in ({}, {'blick': 'x'}, {'blick': 0.5}, {'shadow': {'blick': 0}}, {'blick': 2**63}):
        response('sv_remove_tempo_mark', params, -32602)
    check('invalid tempo removal with two markers preserves state', steps['axis-tempo-added']['after'] == steps['axis-tempo-refused']['after'])

    wanted_meter = copy.deepcopy(axis)
    preceding = max((m for m in axis['meter'] if m['index'] < 3), key=lambda x: x['index'])
    position = preceding['positionBlick'] + (3 - preceding['index']) * preceding['numerator'] * 4 * 705600000 // preceding['denominator']
    wanted_meter['meter'] = sorted(axis['meter'] + [{'index': 3, 'positionBlick': position, 'numerator': 7, 'denominator': 8}], key=lambda x: x['index'])
    response('sv_add_meter_mark', {'measure': 3, 'num': 7, 'den': 8})
    response('sv_remove_meter_mark', {'measure': 3})
    for method, params in (('sv_remove_meter_mark', {}), ('sv_remove_meter_mark', {'measure': False}),
                           ('sv_add_meter_mark', {'measure': 3, 'num': 0, 'den': 8}),
                           ('sv_add_tempo_mark', {'blick': 0, 'bpm': 0}), ('sv_add_tempo_mark', {'bpm': 160})):
        response(method, params, -32602)
    check('invalid meter/tempo writes preserve state', steps['axis-meter-added']['after'] == steps['axis-meter-refused']['after'])
    for kind, added in (('tempo', wanted_tempo), ('meter', wanted_meter)):
        states = [('axis-' + kind + '-added', added, 1), ('axis-' + kind + '-removed', axis, 2)]
        states += [('axis-' + kind + '-history-' + str(i), wanted, cursor)
                   for i, (wanted, cursor) in enumerate(((added, 1), (axis, 2), (added, 1), (axis, 0)))]
        for label, wanted, cursor in states:
            state = steps[label]['after']
            check('actual C TimeAxis/history ' + label, state['timeaxis'] == wanted and state['history']['cursor'] == cursor
                  and state['tracks'] == baseline['tracks'] and state['history']['stampMismatch'] == (cursor != 0))
    restored = steps['followup-restored-values']['after']
    check('all values restored before reload', restored['tracks'] == baseline['tracks'] and restored['timeaxis'] == baseline['timeaxis'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_rpc_followup.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Historical deployed artifact identifies the before run; its source hashes describe the capture-time workspace, not the old compiled binary.',
        'Serialized sample callback/alias/TimeAxis scenarios only; native guard observations do not prove arbitrary concurrency or OOM behavior.']}

    def read(path):
        path = Path(path); raw = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build / 'report.json')
        check('complete frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('frozen ' + category + ' bytes', all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original image', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        replay_run(args.before, args.build, build, True, read, check, image)
        _, steps, calls, baseline, fixture = replay_run(args.live, args.build, build, False, read, check, image)
        replay_mutations(steps, calls, baseline, fixture, check)
        report['status'] = 'passed_rpc_followup_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
