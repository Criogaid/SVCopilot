"""Replay nested callback owners and queued-event/timer project replacement."""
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
    check('saved fixture nonempty extra reference', bool(candidates))
    ti, ri, group = candidates[0]
    pitch, name = group['notes'][0]['pitch'], fixture['tracks'][ti]['name']
    labels = ['callback-lifetime-initial', 'callback-nested-emitted', 'callback-models-retained',
              'callback-pending-reloaded', 'callback-fresh-observed', 'callback-lifetime-final']
    check('exact native stage sequence', list(steps) == labels)

    def normalized(state):
        value = content(state)
        value.pop('sessionActive', None)
        return value

    for label in labels:
        for side in ('before', 'after'):
            state = steps[label][side]
            check(label + ' complete captured model/automation/history ' + side,
                  normalized(state) == normalized(baseline))
        check(label + ' actual native action', queries[label]['action'] ==
              ('structured-oracle' if label in ('callback-nested-emitted', 'callback-pending-reloaded', 'callback-fresh-observed') else 'read'))

    emit = steps['callback-nested-emitted']
    emit_source = (
        f"local t=SV:getProject():getTrack({ti + 1});local g=t:getGroupReference({ri + 1}):getTarget();local note=g:getNote(1);"
        "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%d+$') and not q.closed then "
        "n=n+1;q.callback({title='回调持有',items={false,{note=note}},track=t},note,nil) end end;assert(n==1)")
    check('fixed saved-fixture event source/selector', queries['callback-nested-emitted']['callbackLifetime'] ==
          {'mode': 'emit', 'track': ti, 'ref': ri} and emit['callbackLifetimeSource'] == emit_source)
    reload = steps['callback-pending-reloaded']
    reload_source = (
        "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%d+$') and not q.closed then "
        "n=n+1;assert(#q.events==0);q.callback('queued-before-reload');assert(#q.events==1);"
        "SV:setTimeout(2500,q.callback) end end;assert(n==1)")
    check('fixed nonempty queue and pending timer before reload', queries['callback-pending-reloaded']['callbackLifetime'] ==
          {'mode': 'reload'} and reload['callbackLifetimeSource'] == reload_source)
    for label in ('callback-nested-emitted', 'callback-pending-reloaded'):
        value = steps[label]
        check(label + ' successful actual GUI eval', value['callbackLifetimeEvalStatus'] == 0
              and value['callbackLifetimeThread'] == value['guiBefore'] == value['guiAfter'] != value['worker'])
    raw_request, raw_response = json.loads(reload['callbackReloadRequest']), json.loads(reload['callbackReloadResponse'])
    check('actual deployed exported RPC opens exact owned copy', reload['callbackReloadDispatchStatus'] == 0
          and raw_request == {'jsonrpc': '2.0', 'id': 77, 'method': 'ui.open_project', 'params': {'path': baseline['path']}}
          and raw_request['params']['path'] == queries['callback-pending-reloaded']['expectedPath'])
    check('actual native reload response', raw_response == {'jsonrpc': '2.0', 'id': 77,
          'result': {'status': 'ok', 'trackCount': len(fixture['tracks']), 'fileName': baseline['path']}})
    check('reload finished before old timer deadline', type(reload['callbackReloadElapsedMs']) is int
          and 0 <= reload['callbackReloadElapsedMs'] < 2500)
    observed = steps['callback-fresh-observed']
    check('host clock confirms old timer deadline passed', queries['callback-fresh-observed']['callbackLifetime'] == {'mode': 'observe'}
          and type(observed['callbackLifetimeTicks']) is int and type(reload['callbackLifetimeTicks']) is int
          and observed['callbackLifetimeTicks'] - reload['callbackLifetimeTicks'] >= 2500)

    business = [(q, v) for q, v in calls if q['method'].startswith('bridge.')]
    cursor = 0

    def take(method, params=None, error=None):
        nonlocal cursor
        query, response = business[cursor]
        cursor += 1
        check('exact business request ' + str(cursor), query['method'] == method and query['params'] == (params or {}))
        if error is not None:
            check('exact invalidated-token error ' + str(cursor), response.get('error', {}).get('code') == error)
            return query, response['error']
        check('business success ' + str(cursor), 'result' in response and 'error' not in response)
        return query, response['result']

    def create():
        query, value = take('bridge.callback.create')
        check('native callback type ' + str(cursor), set(value) == {'__handle__', '__type__'} and value['__type__'] == 'ScriptCallback')
        return query, value['__handle__']

    def free(token):
        query, value = take('bridge.free', {'handle': token})
        check('wire free acknowledgement ' + str(query['id']), value == {'freed': True})
        return query

    first_query, first = create()
    _, page = take('bridge.callback.poll', {'handle': first})
    note = page['events'][0]['arg2']['__handle__']
    nested_note = page['events'][0]['arg1']['items'][1]['note']['__handle__']
    track = page['events'][0]['arg1']['track']['__handle__']
    note_tokens = list(dict.fromkeys((note, nested_note)))
    model_owners = list(dict.fromkeys((note, nested_note, track)))
    expected = {'events': [{'argc': 3, 'arg1': {'title': '回调持有',
                'items': [False, {'note': {'__handle__': nested_note}}], 'track': {'__handle__': track}},
                'arg2': {'__handle__': note}}], 'dropped': 0}
    check('complete typed nested tree and nil arity', json.dumps(page, sort_keys=True, ensure_ascii=False)
          == json.dumps(expected, sort_keys=True, ensure_ascii=False))
    check('distinct callback and distinct model types', first not in model_owners and track not in note_tokens
          and all(type(token) is int and token > 0 for token in [first] + model_owners))
    _, empty = take('bridge.callback.poll', {'handle': first})
    check('queue acknowledged exactly once', empty == {'events': [], 'dropped': 0})
    released_first = free(first)
    for token in note_tokens:
        note_read, value = take('bridge.call', {'method': 'Note.getPitch', 'args': [], 'handle': token})
        check('retained Note after outer value/queue/collector release ' + str(token), value == pitch and released_first['id'] < note_read['id'])
        _, value = take('bridge.call', {'method': 'Note.getIndexInParent', 'args': [], 'handle': token})
        check('retained Note exact saved index ' + str(token), type(value) in (int, float) and value == 1)
        _, value = take('bridge.call', {'method': 'Note.getParent', 'args': [], 'handle': token})
        check('owned parent wrapper returned ' + str(token), set(value) == {'__handle__', '__type__'} and value['__type__'] == 'NestedObject')
        parent = value['__handle__']
        check('parent independent of still held models ' + str(token), parent not in model_owners)
        _, value = take('bridge.call', {'method': 'NoteGroup.getUUID', 'args': [], 'handle': parent})
        check('retained Note exact saved parent identity ' + str(token), value == group['uuid'])
        free(parent)
    track_read, value = take('bridge.call', {'method': 'Track.getName', 'args': [], 'handle': track})
    check('retained Track after outer value/queue/collector release', value == name and released_first['id'] < track_read['id'])
    old_query, old = create()
    check('pending collector created after retained-model getters', old_query['id'] > track_read['id'])
    stale_query, _ = take('bridge.callback.poll', {'handle': old}, -32004)
    for token in note_tokens:
        take('bridge.call', {'method': 'Note.getPitch', 'args': [], 'handle': token}, -32004)
    take('bridge.call', {'method': 'Track.getName', 'args': [], 'handle': track}, -32004)
    # Successful native project open reset already released these native
    # owners. Stale wire free acknowledges idempotence, not another native free.
    for token in [old] + model_owners:
        free(token)
    fresh_query, fresh = create()
    check('new callback generations never alias retained/stale tokens', len({first, old, fresh}) == 3
          and not set(model_owners) & {first, old, fresh})
    take('bridge.call', {'method': 'setTimeout', 'args': [1, {'__handle__': fresh}]})
    events = []
    while cursor < len(business) and business[cursor][0]['method'] == 'bridge.callback.poll':
        _, page = take('bridge.callback.poll', {'handle': fresh})
        check('fresh poll exact envelope and no dropped events ' + str(cursor), set(page) == {'events', 'dropped'}
              and page['dropped'] == 0 and isinstance(page['events'], list))
        events.extend(page['events'])
        if events:
            break
    check('fresh native timer delivered once', events == [{'argc': 0}])
    _, page = take('bridge.callback.poll', {'handle': fresh})
    check('no old queued/timer event enters fresh collector after deadline', page == {'events': [], 'dropped': 0})
    released_fresh = free(fresh)
    check('all business calls independently replayed', cursor == len(business))
    errors = [(q['method'], v['error']['code']) for q, v in calls if 'error' in v]
    check('only expected stale-token errors', errors == [('bridge.callback.poll', -32004)]
          + [('bridge.call', -32004)] * (len(note_tokens) + 1))
    finishes = [(q, v) for q, v in calls if q['method'] == 'session.finish' and q['id'] > released_fresh['id']]
    check('fresh caller notifications finished', finishes and all(v.get('result', {}).get('ok') is True
          and type(v['result'].get('commits')) is int and v['result']['commits'] >= 0 for _, v in finishes))
    for query, response in calls:
        if not query['method'].startswith('bridge.'):
            check('only lifecycle/preamble support RPCs ' + str(query['id']), query['method'] in
                  {'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
    resets = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('controller final restore after all owners released', resets and all(q['id'] > released_fresh['id']
          and q['params'] == {'path': baseline['path']} and v.get('result', {}).get('status') == 'ok' for q, v in resets))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_callback_lifetime.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One nested callback event with retained Note/Track wrappers, queue acknowledgement and collector release; no arbitrary callback result or concurrent ownership proof.',
        'One queued event and pending native timer during atomic GUI project reload; weak-owner invocation suppression, not physical timer cancellation or per-owner native destructor tracing.']}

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
        check('completed restored callback lifetime run', run['status'] == 'passed_callback_lifetime'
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
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_callback_lifetime.py': 'exercise_callback_lifetime.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product) | set(tools))
        for source, snapshot in tools.items():
            check('executed producer snapshot ' + source, sha(args.live / snapshot) == run['sources'][source])
        check('compiled native helper inputs', helper['status'] == 'passed' and {'structured-bridge', 'timeaxis'} <= set(helper['features'])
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
            required = {0x140B839D0, 0x140B830F0, 0x140F2DC40, 0x140762180,
                        0x140800480, 0x1407FE740, 0x14080A160, 0x1407041A0,
                        0x140B855A0, 0x140B84F00, 0x140B84900, 0x140762760,
                        0x140B856B0, 0x140761D80, 0x140BC9E10, 0x140B86EC0,
                        0x140BD11E0, 0x140762A30, 0x140BD03B0, 0x140B83310,
                        0x140BC2A40, 0x140BC25C0}
            check('callback lifetime loaded evidence coverage ' + row['label'],
                  required <= {item['address'] for item in queries[row['label']]['ranges']})
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['callback-lifetime-initial']['after'], steps['callback-lifetime-final']['after']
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
        report['status'] = 'passed_callback_lifetime_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
