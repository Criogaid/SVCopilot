"""Replay raw owner-publication, tune and pitch acceptance without host calls.

Uses retained requests, exported-C responses and SDK snapshots. The producer's
check list and expected-model summaries are never acceptance oracles.
"""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct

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
    result = copy.deepcopy(snapshot)
    result.get('automation', {}).pop('raw', None)
    for name in ('document', 'manager'):
        result.get('history', {}).pop(name, None)
    return result


def replay_publication(steps, queries, calls, baseline, check):
    projects = [(q, v) for q, v in calls if q['method'] == 'bridge.call'
                and q['params'].get('method') == 'getProject']
    check('one sentinel Project owner', len(projects) == 1 and projects[0][1]['result']['__type__'] == 'Project')
    sentinel = projects[0][1]['result']['__handle__']

    def release(token):
        found = [v for q, v in calls if q['method'] == 'bridge.free' and q['params'] == {'handle': token}]
        check('exactly one successful release ' + str(token), found == [{'jsonrpc': '2.0', 'id': v['id'], 'result': {'freed': True}} for v in found] and len(found) == 1)

    for kind in ('factory', 'callback'):
        created = [(q, v) for q, v in calls if
                   (q['method'] == 'bridge.callback.create' if kind == 'callback' else
                    q['method'] == 'bridge.call' and q['params'].get('method') == 'create'
                    and q['params'].get('args') == ['Note'])]
        check(kind + ' exact normal control and postfailure creations', len(created) == 4)
        for offset, long_id in enumerate((False, True)):
            label = 'publication-' + kind + ('-long' if long_id else '-short')
            step, query = steps[label], queries[label]
            actual = step['publicationC']; wire = json.loads(actual['request'])
            capacity = 128 if long_id else 78 if kind == 'callback' else 64
            check(label + ' native request mode', query['action'] == 'structured-oracle'
                  and query['publicationKind'] == kind and query['publicationCapacity'] == capacity
                  and query['publicationLongId'] == long_id and query['publicationSetup'] == 0)
            expected_request = {'jsonrpc': '2.0', 'id': 'i' * 80 if long_id else 55,
                                'method': 'bridge.callback.create' if kind == 'callback' else 'bridge.call',
                                'params': {} if kind == 'callback' else {'method': 'create', 'args': ['Note']}}
            check(label + ' actual exported C request and guards', wire == expected_request and actual['guards'] and actual['capacity'] == capacity)
            if capacity == 78:
                response = json.loads(actual['response'])
                check(label + ' complete bounded error', actual['status'] == 0 and response['jsonrpc'] == '2.0'
                      and response['id'] == wire['id'] and response.get('error', {}).get('code') == -32006 and 'result' not in response)
            else:
                check(label + ' unrepresentable response cleared', actual['status'] == -1 and actual['response'] == '')
            check(label + ' caller active environment retained', all(actual[k] for k in
                  ('environmentBefore', 'environmentAfter', 'sameEnvironment', 'activeBefore', 'activeAfter')))
            before, after = [v['result'] for _, v in created[offset * 2:offset * 2 + 2]]
            old_token, new_token = before['__handle__'], after['__handle__']
            expected_type = 'ScriptCallback' if kind == 'callback' else 'Unknown'
            check(label + ' exact type and free-slot generation', before['__type__'] == after['__type__'] == expected_type
                  and 0 < old_token < new_token <= 2147483647 and new_token - old_token == 1024
                  and (new_token - 1) % 512 == (old_token - 1) % 512)
            release(old_token); release(new_token)
            if kind == 'callback':
                emitted = steps[label + '-collector']; emission = queries[label + '-collector']
                check(label + ' actual one-collector Lua assertion', emission['callbackEmit'] == 1
                      and "q.callback(42,true,'回调',nil)" in emitted['structuredLuaSource']
                      and 'assert(n==1)' in emitted['structuredLuaSource'])
                polls = [v['result'] for q, v in calls if q['method'] == 'bridge.callback.poll'
                         and q['params'] == {'handle': new_token}]
                check(label + ' only published collector receives event', polls == [
                    {'events': [{'argc': 4, 'arg1': 42, 'arg2': True, 'arg3': '回调'}], 'dropped': 0}])
            else:
                reads = [v['result'] for q, v in calls if q['method'] == 'bridge.call'
                         and q['params'] == {'method': 'Note.getPitch', 'args': [], 'handle': new_token}]
                check(label + ' published factory usable', reads == [60])
            for field in ('tracks', 'timeaxis', 'history'):
                check(label + ' no attached mutation ' + field, step['before'][field] == step['after'][field])
    sentinel_reads = [v['result'] for q, v in calls if q['method'] == 'bridge.call'
                      and q['params'] == {'method': 'getNumTracks', 'args': [], 'handle': sentinel}]
    check('all four failures preserve sentinel owner', sentinel_reads == [len(baseline['tracks'])] * 4)
    release(sentinel)
    for label, setup in (('publication-inactive', 1), ('publication-cold', 2)):
        actual, query = steps[label]['publicationC'], queries[label]
        wire = json.loads(actual['request']); response = json.loads(actual['response'])
        check(label + ' actual C setup and refusal', query['publicationSetup'] == setup
              and query['publicationKind'] == 'callback' and query['publicationCapacity'] == 78
              and not query['publicationLongId'] and actual['capacity'] == 78 and actual['guards']
              and actual['status'] == 0 and wire == {'jsonrpc': '2.0', 'id': 55, 'method': 'bridge.callback.create', 'params': {}}
              and response['id'] == 55 and response['error']['code'] == -32006 and 'result' not in response)
        check(label + ' exact environment/session restoration', not actual['activeBefore'] and not actual['activeAfter']
              and actual['environmentBefore'] == actual['environmentAfter'] == (setup == 1)
              and actual['sameEnvironment'])
    for field in ('tracks', 'timeaxis', 'history'):
        check('publication retains full ' + field, steps['publication-clean']['after'][field] == baseline[field])


def replay_writes(steps, queries, calls, baseline, check):
    def matches(method, params, error=None, count=1):
        found = [(q, v) for q, v in calls if q['method'] == method and q['params'] == params]
        check('wire count ' + method + ' ' + repr(params), len(found) == count)
        check('wire error ' + method + ' ' + repr(params), all(v.get('error', {}).get('code') == error for _, v in found))
        return found

    def state(label, tracks, cursor, dirty, action=None):
        actual = steps[label]['after']
        check(label + ' all model values', actual['tracks'] == tracks and actual['timeaxis'] == baseline['timeaxis'])
        check(label + ' actual history', [actual['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, cursor, dirty])
        if action is not None:
            check(label + ' actual C history request', queries[label]['action'] == action)
        return actual

    for method, params, code in (
            ('sv_tune', {'tension': 1, 'vibrato': 0.5}, -32006),
            ('sv_tune_track', {'breathiness': 1, 'pitchShift': 2}, -32006),
            ('sv_tune', {'tension': True}, -32602),
            ('sv_tune_track', {'tension': 1, 'trackIndex': 0.5}, -32602)):
        matches(method, params, code)
    check('tune refusal full model/history', steps['tune-refused']['after'] == steps['publication-clean']['after'])
    changed = copy.deepcopy(baseline['tracks'])
    bits = lambda value: struct.unpack('<I', struct.pack('<f', value))[0]
    changed[0]['refs'][0]['voiceState']['floatBits'][1:3] = [bits(1.25), bits(-0.75)]
    first = matches('sv_tune', {'trackIndex': 0, 'tension': 1.25, 'breathiness': -0.75})
    check('tune actual masked response', first[0][1]['result'] == {
        'status': 'ok', 'trackIndex': 0, 'tuning': {'tension': 1.25, 'breathiness': -0.75}})
    check('implicit tune session finished', not state('tune-changed', changed, 1, True)['sessionActive'])
    for i, redo in enumerate((False, True, False)):
        state('tune-history-' + str(i), changed if redo else baseline['tracks'], int(redo), redo, 'redo' if redo else 'undo')
    sparse = copy.deepcopy(baseline['tracks'])
    sparse[0]['refs'][0]['voiceState']['floatBits'][1] = bits(-1.5)
    second = matches('sv_tune_track', {'tension': -1.5}, count=2)
    check('sparse alias and no-op actual results', all(v['result'] == {
        'status': 'ok', 'trackIndex': 0, 'tuning': {'tension': -1.5}} for _, v in second))
    between = [(q, v) for q, v in calls if second[0][0]['id'] < q['id'] < second[1][0]['id']]
    check('explicit tune caller stays active', any(q['method'] == 'session.status' and v['result']['active'] is True for q, v in between))
    state('tune-sparse', sparse, 1, True)
    state('tune-sparse-undo', baseline['tracks'], 0, False, 'undo')
    ti, ri = next((ti, ri) for ti, track in enumerate(baseline['tracks']) for ri, ref in enumerate(track['refs']) if ref['notes'])
    index = {'track': ti, 'ref': ri, 'note': 0}
    for params in ({**index, 'pitch': True}, {**index, 'pitch': '61'},
                   {**index, 'shadow': {'pitch': 61}}, {**index, 'pitch': 61, 'ref': 0.5}):
        matches('sv_set_pitch', params, -32602)
    check('pitch refusals preserve complete state', steps['pitch-refused']['after'] == steps['pitch-before']['after'])
    response = matches('sv_set_pitch', {**index, 'pitch': 61.9})[0][1]
    check('pitch response returns stored integer', response['result'] == {'status': 'ok', 'pitch': 61.0})
    target = baseline['tracks'][ti]['refs'][ri]
    check('pitch is a real change', target['notes'][0]['pitch'] != 61)
    pitched = copy.deepcopy(baseline['tracks']); affected = 0
    for track in pitched:
        for ref in track['refs']:
            if ref['uuid'] == target['uuid']:
                check('target note identity at each existing reference', ref['notes'][0] == target['notes'][0])
                ref['notes'][0]['pitch'] = 61.0; affected += 1
    check('all existing target appearances accounted for', affected > 0)
    state('pitch-changed', pitched, 1, True)
    for i, redo in enumerate((False, True, False)):
        state('pitch-history-' + str(i), pitched if redo else baseline['tracks'], int(redo), redo, 'redo' if redo else 'undo')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Retained serialized sample scenarios only; no arbitrary concurrency, OOM, cancellation or audible-output proof.',
        'Buffer guards and environment identity are native helper observations; no individual allocator/destructor trace is claimed.',
        'The first populated fixture group has one reference; this run does not establish propagation across multiple references.']}

    def read(path):
        path = Path(path); data = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return json.loads(data.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build / 'report.json')
        check('complete frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category, all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored run', run['status'] == 'passed_owner_publication_and_real_tune_pitch'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [v for v in retained if isinstance(v, dict) and v.get('status') == 'deployed_and_open_readback_passed']
        helpers = [v for v in retained if isinstance(v, dict) and 'structured-bridge' in v.get('features', [])]
        check('one exact owner and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('detached owner process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('retained deployed product DLL', sha(args.build / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product_sources = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('product source matches frozen build', bool(product_sources)
              and all(compiled.get(path) == digest for path, digest in product_sources.items()))
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_owner_publication.py': 'exercise_owner_publication.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product_sources) | set(tools))
        for source, snapshot_name in tools.items():
            path = args.live / snapshot_name
            check('retained executed tool ' + source, sha(path) == run['sources'][source])
            report['inputs'][str(path.resolve())] = sha(path)
        check('native helper compiled sources and binaries', helper['status'] == 'passed' and 'timeaxis' in helper['features']
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('source project and test copy unchanged', all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative host image', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('unique native step labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request and output bytes ' + row['label'], sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
            queries[row['label']] = read(row['request'])
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['bridge-initial']['after'], steps['bridge-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent file tempo/meter', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'} for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('full final model/history restoration', content(final) == content(baseline) and not final['sessionActive']
              and [final['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
        calls = []
        for row in run['calls']:
            request, response = row['request'], json.loads(row['response'])
            check('actual RPC envelope ' + str(request['id']), row['http_status'] == 200
                  and response['id'] == request['id'] and response.get('jsonrpc') == '2.0'
                  and (('result' in response) != ('error' in response)))
            if 'wire_json' in row:
                check('retained escaped request', json.loads(row['wire_json']) == request)
            calls.append((request, response))
        check('unique increasing wire IDs', [q['id'] for q, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
        check('final session inactive on wire', statuses and statuses[-1]['active'] is False)
        replay_publication(steps, queries, calls, baseline, check)
        replay_writes(steps, queries, calls, baseline, check)
        report['status'] = 'passed_owner_publication_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
