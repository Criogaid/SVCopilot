"""Independently replay retained scalar/name boundary evidence, without a host."""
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
    scalar = 'sv_set_group_ref_pitch_offset'
    name_set = 'sv_set_track_name'
    tracks = baseline['tracks']
    ti, ri = next((ti, ri) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ref['notes'])
    indices = {'trackIndex': ti, 'refIndex': ri}
    check('actual nonempty extra-reference fixture', ri > 0 and len(tracks) > 1)
    check('independent saved reference pitch origin',
          fixture['tracks'][ti]['groups'][ri - 1].get('pitchOffset', 0) == tracks[ti]['refs'][ri]['pitchOffset'])
    check('real pitch changes requested', tracks[ti]['refs'][ri]['pitchOffset'] not in (2, -3))
    name = '边界 " 🎵\n声部'

    def select(method, params, code=None, count=1):
        encoded = json.dumps(params, sort_keys=True, ensure_ascii=False)
        matches = [(q, v) for q, v in calls if q['method'] == method
                   and json.dumps(q['params'], sort_keys=True, ensure_ascii=False) == encoded]
        check('exact wire count ' + method + ' ' + repr(params), len(matches) == count)
        check('exact wire error ' + method + ' ' + repr(params),
              all(v.get('error', {}).get('code') == code for _, v in matches))
        return matches

    def typed_error(label, method, response, code, sdk, attempted=False):
        error = response.get('error', {})
        field = 'mutationMayHaveOccurred' if method in (name_set, 'sv_get_track_name', 'sv_track_add_main_ref') else 'attempted'
        check(label + ' complete typed error', 'result' not in response and
              [error.get(k) for k in ('code', 'sdkCode', 'cleanupCode', field)]
              == [code, sdk, 0, attempted])

    def unchanged(label):
        left, right = [copy.deepcopy(steps[label][key]) for key in ('before', 'after')]
        left.pop('sessionActive', None)
        right.pop('sessionActive', None)
        check(label + ' complete model/history unchanged', left == right)

    def raw(label, method, params, setup=1, capacity=4096, long_id=False,
            duplicate=None, code=None, sdk=None, active=False, attempted=False):
        query, value = queries[label], steps[label]['rawRpcC']
        check(label + ' actual deployed C export', steps[label]['rpcExported'] is True)
        check(label + ' actual exported-C request mode', query['action'] == 'rpc-dispatch'
              and query['rawRpcCapacity'] == capacity and query['rawRpcSetup'] == setup
              and query['rawRpc'] == value['request'])
        wire = json.loads(value['request'])
        expected = {'jsonrpc': '2.0', 'id': 'i' * 80 if long_id else 55, 'method': method, 'params': params}
        check(label + ' exact wire values and types',
              json.dumps(wire, sort_keys=True, ensure_ascii=False) == json.dumps(expected, sort_keys=True, ensure_ascii=False))
        pairs = json.loads(value['request'], object_pairs_hook=lambda entries: entries)
        param_pairs = next(value for key, value in pairs if key == 'params')
        keys = [key for key, _ in param_pairs]
        check(label + ' direct parameter key occurrences',
              len(param_pairs) == len(params) + int(duplicate is not None)
              and all(keys.count(key) == (2 if duplicate and key == duplicate[0] else 1) for key in params))
        if duplicate and duplicate[1]:
            check(label + ' escaped duplicate spelling actually sent', duplicate[1] in value['request'])
        check(label + ' capacity guards', value['capacity'] == capacity and value['guards'])
        check(label + ' preserved caller activity', value['activeBefore'] == value['activeAfter'] == active)
        check(label + ' environment before call', value['environmentBefore'] == (setup != 2))
        if capacity < 4096:
            check(label + ' bounded output failure before mutation', value['status'] == -1 and value['response'] == ''
                  and value['sameEnvironment'] and value['environmentAfter'] == value['environmentBefore'])
        else:
            response = json.loads(value['response'])
            check(label + ' raw response envelope', value['status'] == 0 and response['jsonrpc'] == '2.0'
                  and response['id'] == expected['id'])
            typed_error(label, method, response, code, sdk, attempted)
            check(label + ' environment retained after completion', value['environmentAfter']
                  and value['sameEnvironment'] == (setup != 2))
        unchanged(label)

    raw('scalar-cold-target', scalar, {**indices, 'trackIndex': len(tracks), 'value': 2.75},
        setup=2, code=-32000, sdk=-4)
    raw('name-cold-target', name_set, {'trackIndex': len(tracks), 'name': 'unused'},
        setup=2, code=-32004, sdk=-4)
    raw('main-ref-attached', 'sv_track_add_main_ref', {'trackIndex': ti},
        setup=2, code=-32602, sdk=-3, attempted=True)
    check('attached-main refusal explains the existing C contract',
          'detached Track' in json.loads(steps['main-ref-attached']['rawRpcC']['response'])['error']['message'])
    for label, method, params, key, spelling in (
        ('scalar-duplicate-value', scalar, {**indices, 'value': 2.75}, 'value', None),
        ('scalar-duplicate-track', scalar, {**indices, 'value': 2.75}, 'trackIndex', None),
        ('scalar-duplicate-escaped-ref', scalar, {**indices, 'value': 2.75}, 'refIndex', '"\\u0072efIndex"'),
        ('name-duplicate-name', name_set, {'trackIndex': 1, 'name': 'unused'}, 'name', None),
        ('name-duplicate-track', name_set, {'trackIndex': 1, 'name': 'unused'}, 'trackIndex', None),
        ('name-read-duplicate-track', 'sv_get_track_name', {'trackIndex': 1}, 'trackIndex', '"\\u0074rackIndex"'),
    ):
        raw(label, method, params, duplicate=(key, spelling), code=-32602, sdk=-3)
    for prefix, method, params in (
        ('scalar', scalar, {**indices, 'value': 2.75}),
        ('name', name_set, {'trackIndex': 1, 'name': name}),
    ):
        for long_id in (False, True):
            raw(prefix + '-capacity-' + ('long' if long_id else 'small'), method, params,
                capacity=128 if long_id else 64, long_id=long_id)
    invalid = (
        (scalar, {**indices, 'value': True}),
        (scalar, {**indices, 'refIndex': float(ri), 'value': 2.75}),
        (scalar, {**indices, 'shadow': {'value': 2.75}}),
        ('sv_set_group_ref_time_offset', {**indices, 'value': 2.0}),
        ('sv_set_track_muted', {'trackIndex': ti, 'value': 0}),
        ('sv_set_note_lyrics', {**indices, 'noteIndex': 0, 'value': False}),
        (name_set, {'trackIndex': False, 'name': name}),
        (name_set, {'trackIndex': 1, 'shadow': {'name': name}}),
        (name_set, {'trackIndex': 1, 'name': 'a\0b'}),
        (name_set, {'trackIndex': 1, 'name': 'a' * 256}),
    )
    for method, params in invalid:
        typed_error('HTTP invalid ' + method, method, select(method, params, -32602)[0][1], -32602, -3)
    refused = {(method, json.dumps(params, sort_keys=True, ensure_ascii=False)) for method, params in invalid}
    actual_refused = [(query['method'], json.dumps(query['params'], sort_keys=True, ensure_ascii=False))
                      for query, value in calls if 'error' in value]
    check('only the intended HTTP errors occurred', len(actual_refused) == len(refused) and set(actual_refused) == refused)
    check('all 15 exported C cases independently accounted for',
          sum('rawRpcC' in value for value in steps.values()) == 15)
    check('all initial refusals preserve complete state', steps['scalar-refused']['after'] == baseline)

    def state(label, expected, cursor):
        actual = steps[label]['after']
        check(label + ' actual read action', queries[label]['action'] == 'read')
        check(label + ' complete tracks', actual['tracks'] == expected)
        for field in ('timeaxis', 'path', 'current'):
            check(label + ' unchanged ' + field, actual[field] == baseline[field])
        check(label + ' automation presence', ('automation' in actual) == ('automation' in baseline))
        if 'automation' in baseline:
            check(label + ' observed automation unchanged', actual['automation'] == baseline['automation'])
        check(label + ' one actual undo record',
              [actual['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, cursor, bool(cursor)])
        check(label + ' notifications finished', actual['sessionActive'] is False)

    def session_after(request, active):
        following = [(q, v) for q, v in calls if q['id'] > request['id']]
        check('immediate activity observation for ' + str(request['id']), bool(following)
              and following[0][0]['method'] == 'session.status' and following[0][1]['result']['active'] == active)

    changed = copy.deepcopy(tracks)
    changed[ti]['refs'][ri]['pitchOffset'] = 2
    q, v = select(scalar, {**indices, 'value': 2.75})[0]
    check('numeric scalar publishes actual truncation', v['result'] == {'value': 2})
    session_after(q, False)
    state('scalar-inactive-changed', changed, 1)
    renamed = copy.deepcopy(tracks)
    renamed[1]['name'] = name
    q, v = select(name_set, {'trackIndex': 1, 'name': name})[0]
    check('name result preserves Unicode and controls', v['result'] == {'status': 'ok', 'name': name})
    session_after(q, False)
    check('name getter reads actual name', select('sv_get_track_name', {'trackIndex': 1})[0][1]['result'] == {'status': 'ok', 'name': name})
    state('name-inactive-changed', renamed, 1)
    for prefix, expected in (('scalar', changed), ('name', renamed)):
        for suffix, cursor in (('undo', 0), ('redo', 1), ('undo-final', 0)):
            state(prefix + '-inactive-' + suffix, expected if cursor else tracks, cursor)

    for prefix, method, bad, code, params, result, expected in (
        ('scalar', scalar, {**indices, 'trackIndex': len(tracks), 'value': -3.75}, -32000,
         {**indices, 'value': -3.75}, {'value': -3}, copy.deepcopy(tracks)),
        ('name', name_set, {'trackIndex': len(tracks), 'name': 'unused'}, -32004,
         {'trackIndex': 1, 'name': name + ' caller'}, {'status': 'ok', 'name': name + ' caller'}, copy.deepcopy(tracks)),
    ):
        raw(prefix + '-caller-target', method, bad, setup=0, code=code, sdk=-4, active=True)
        q, v = select(method, params)[0]
        check(prefix + ' caller actual result', v['result'] == result)
        session_after(q, True)
        if prefix == 'scalar':
            expected[ti]['refs'][ri]['pitchOffset'] = -3
        else:
            expected[1]['name'] = name + ' caller'
        state(prefix + '-caller-changed', expected, 1)
        state(prefix + '-caller-undo', tracks, 0)

    lyrics = '原文 " 🎵\\\n次行'
    q, v = select('sv_set_note_lyrics', {**indices, 'noteIndex': 0, 'value': lyrics})[0]
    check('literal scalar text published intact', v['result'] == {'value': lyrics})
    session_after(q, True)
    changed = copy.deepcopy(tracks)
    uuid = tracks[ti]['refs'][ri]['uuid']
    for track in changed:
        for ref in track['refs']:
            if ref['uuid'] == uuid:
                ref['notes'][0]['lyrics'] = lyrics
    check('literal scalar text changes saved value', tracks[ti]['refs'][ri]['notes'][0]['lyrics'] != lyrics)
    state('lyrics-caller-changed', changed, 1)
    state('lyrics-caller-undo', tracks, 0)
    for method, wanted in (('getPitchOffset', [2, -3]), ('getName', [name, name + ' caller']), ('getLyrics', [lyrics])):
        actual = [v['result'] for q, v in calls if q['method'] == 'bridge.call' and q['params'].get('method') == method]
        check('official independent getters ' + method, actual == wanted)
    # This branch's undo/redo calls can coexist with a later controller-owned
    # library-reference scenario. Check only the prefix through lyrics undo.
    end = next(q['id'] for q, _ in calls if q['method'] == 'sv_set_note_lyrics'
               and q['params'].get('value') == lyrics)
    history_calls = [(q, v) for q, v in calls if q['method'] in ('sv_undo', 'sv_redo')]
    early = [(q, v) for q, v in history_calls if q['id'] < end]
    check('actual scalar/name history wire sequence', [q['method'] for q, _ in early]
          == ['sv_undo', 'sv_redo', 'sv_undo'] * 2 + ['sv_undo'] * 2)
    late = [(q, v) for q, v in history_calls if q['id'] > end]
    check('literal text actual undo observed', bool(late) and late[0][0]['method'] == 'sv_undo')
    for q, v in early + late[:1]:
        check('history reports actual native result ' + str(q['id']),
              v['result'] == {'status': 'ok', 'undone' if q['method'] == 'sv_undo' else 'redone': True})


def replay_library_reference(steps, queries, calls, baseline, fixture, check):
    def invocation(method):
        rows = [(query, value) for query, value in calls
                if query['method'] == 'bridge.call' and query['params'].get('method') == method]
        check('one official invocation ' + method, len(rows) == 1)
        return rows[0]

    track_query, project_track = invocation('Project.getTrack')
    check('library attachment resolves first existing Track', track_query['params']['args'] == [1]
          and project_track['result']['__type__'] == 'Track')
    group_query, group_response = invocation('Project.getNoteGroup')
    check('library attachment resolves first library group', group_query['params']['args'] == [1]
          and group_query['params']['handle'] == track_query['params']['handle']
          and group_response['result']['__type__'] == 'NoteGroup')
    group = group_response['result']['__handle__']
    uuid_query, uuid_response = invocation('NoteGroup.getUUID')
    saved = fixture['library'][0]
    check('official donor UUID independently matches saved project', uuid_query['params']['handle'] == group
          and uuid_query['params']['args'] == [] and uuid_response['result'] == saved['uuid'])
    create_query, created = invocation('create')
    check('normal reference factory uses verified group argument',
          create_query['params']['args'] == ['NoteGroupReference', {'__handle__': group}])
    reference = created['result']['__handle__']
    add_query, added = invocation('Track.addGroupReference')
    check('official attachment receives the actual factory owner',
          add_query['params']['handle'] == project_track['result']['__handle__']
          and add_query['params']['args'] == [{'__handle__': reference}])
    returned_index = added['result']
    check('official attachment reports a positive extra-ref index',
          isinstance(returned_index, (int, float)) and not isinstance(returned_index, bool)
          and returned_index >= 2 and int(returned_index) == returned_index)
    index = int(returned_index) - 1
    attached = steps['library-ref-attached']['after']
    check('one additional reference in actual Track',
          len(attached['tracks'][0]['refs']) == len(baseline['tracks'][0]['refs']) + 1
          and 0 < index < len(attached['tracks'][0]['refs']))
    actual = attached['tracks'][0]['refs'][index]
    notes = [{'pitch': note['pitch'], 'onset': note['onset'], 'duration': note['duration'],
              'lyrics': note.get('lyrics', ''), 'phonemes': note.get('phonemes', ''),
              'detune': note.get('detune', 0), 'language': note.get('attributes', {}).get('languageOverride', '')}
             for note in saved['notes']]
    check('new reference targets independent saved group and notes',
          actual['uuid'] == saved['uuid'] and actual['name'] == saved.get('name', '') and actual['notes'] == notes)
    check('new reference starts at neutral offsets', actual['offset'] == actual['pitchOffset'] == 0)
    check('new reference inherits effective Track database', actual['database'] == baseline['tracks'][0]['refs'][0]['database'])
    removed = copy.deepcopy(attached['tracks'])
    del removed[0]['refs'][index]
    check('all preexisting tracks/references and fields preserved', removed == baseline['tracks'])
    boundaries = [(query, value) for query, value in calls if query['method'] == 'sv_new_undo_record']
    check('one actual boundary immediately before attachment', len(boundaries) == 1
          and boundaries[0][0]['id'] == add_query['id'] - 1 and boundaries[0][1]['result'] == {'status': 'ok'})

    for label, action, cursor in (('library-ref-attached', 'read', 1), ('library-ref-undo', 'undo', 0),
                                  ('library-ref-redo', 'redo', 1), ('library-ref-undo-final', 'undo', 0)):
        state = steps[label]['after']
        check(label + ' real native action', queries[label]['action'] == action)
        check(label + ' exact complete track state', state['tracks'] == (attached['tracks'] if cursor else baseline['tracks']))
        check(label + ' actual native history',
              [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [1, cursor, bool(cursor)])
        for field in ('timeaxis', 'path', 'current'):
            check(label + ' unchanged ' + field, state[field] == baseline[field])
        check(label + ' automation presence', ('automation' in state) == ('automation' in baseline))
        if 'automation' in baseline:
            check(label + ' observed automation unchanged', state['automation'] == baseline['automation'])
        check(label + ' session notifications finished', state['sessionActive'] is False)

    published = {value['result']['__handle__'] for query, value in calls if query['method'] == 'bridge.call'
                 and isinstance(value.get('result'), dict) and '__handle__' in value['result']}
    frees = [(query, value) for query, value in calls if query['method'] == 'bridge.free']
    check('all published bridge owners released exactly once', len(frees) == len(published)
          and {query['params']['handle'] for query, _ in frees} == published
          and all(value['result'] == {'freed': True} and query['id'] > add_query['id'] for query, value in frees))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_scalar_boundaries.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Representative sample scalar/name routes and serialized calls only; other scalar owners retain isolated regression coverage.',
        'Cold backend failures, inactive and caller writes, complete output preflight and retained C snapshots are observed; no allocator failure or concurrent edit proof.',
        'The existing first populated reference is used for scalar edits. New library reference checks cover target/name/notes, neutral offsets, inherited effective database and history; other new default fields have no independent default-value oracle.',
        'No newly created multi-reference edit propagation or audible-output claim.']}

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
        build = read(args.build / 'report.json')
        check('complete successful frozen build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category,
                  all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored scalar boundary run', run['status'] == 'passed_scalar_name_boundaries'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer input bytes ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict) and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict) and 'features' in value and 'outputs' in value and 'sources' in value]
        check('one deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('retained deployed DLL from this build', sha(args.build / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product_sources = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('product sources match frozen build', bool(product_sources)
              and all(compiled.get(path) == digest for path, digest in product_sources.items()))
        source_tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_scalar_boundaries.py': 'exercise_scalar_boundaries.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product_sources) | set(source_tools))
        for source, snapshot in source_tools.items():
            path = args.live / snapshot
            check('independent executed tool snapshot ' + source, sha(path) == run['sources'][source])
            report['inputs'][str(path.resolve())] = sha(path)
        check('native helper compiled sources and outputs', helper['status'] == 'passed'
              and {'timeaxis', 'rpc-dispatch'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('independent source and test-copy bytes',
              all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image',
              hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('unique native step labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request/output hashes ' + row['label'], sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            queries[row['label']] = read(row['request'])
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['scalar-initial']['after'], steps['scalar-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{key: value for key, value in row.items() if key != 'positionBlick'} for row in baseline['timeaxis']['meter']]
              == fixture['time']['meter'])
        check('complete model/history restored', content(final) == content(baseline) and not final['sessionActive']
              and [final['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
        calls = []
        for row in run['calls']:
            request, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(request['id']), row['http_status'] == 200 and response.get('jsonrpc') == '2.0'
                  and response['id'] == request['id'] and (('result' in response) != ('error' in response)))
            if 'wire_json' in row:
                check('retained escaped wire meaning', json.loads(row['wire_json']) == request)
            calls.append((request, response))
        check('unique sequential wire IDs', [query['id'] for query, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [value['result'] for query, value in calls if query['method'] == 'session.status']
        check('final caller session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(steps, queries, calls, baseline, fixture, check)
        replay_library_reference(steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_scalar_boundaries_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
