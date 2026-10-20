"""Replay RPC root/session cleanup from immutable raw evidence, without a host."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import uuid

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    tracks = baseline['tracks']
    check('independent saved main group starts empty', fixture['tracks'][0]['mainGroup']['notes'] == []
          and tracks[0]['refs'][0]['notes'] == [])
    # file_projection has already checked every effective descriptor against
    # the saved project. First occurrence in track/main/extra order is retained.
    seen, singers = set(), []
    for track in tracks:
        for ref in track['refs']:
            database = ref['database']
            if not database['name'] or database['name'] in seen:
                continue
            seen.add(database['name'])
            singers.append({'name': database['name'], 'vdbUri': database['name'], 'vendor': '',
                            'version': database['version'], 'lang': database['language'], 'pitchRange': ''})
    expected_singers = {'count': len(singers), 'singers': singers}
    check('independent nonempty project-binding list', bool(singers))

    def raw(label, method, params, setup=1, capacity=4096, long_id=False,
            duplicate=None, code=None, result=None, active=False, mutates=False):
        step, query = steps[label], queries[label]
        value = step['rawRpcC']
        identifier = 'i' * 80 if long_id else '列表 "\n🎵'
        expected = {'jsonrpc': '2.0', 'id': identifier, 'method': method, 'params': params}
        check(label + ' exported deployed entry', step['rpcExported'] is True)
        check(label + ' actual single raw C call', query['action'] == 'rpc-dispatch'
              and query['rawRpc'] == value['request'] and query['rawRpcCapacity'] == capacity
              and query['rawRpcSetup'] == setup)
        parsed = json.loads(value['request'])
        check(label + ' exact typed wire values', json.dumps(parsed, sort_keys=True, ensure_ascii=False)
              == json.dumps(expected, sort_keys=True, ensure_ascii=False))
        pairs = json.loads(value['request'], object_pairs_hook=lambda entries: entries)
        direct = next(value for key, value in pairs if key == 'params')
        keys = [key for key, _ in direct]
        check(label + ' direct key multiplicity', len(keys) == len(params) + int(duplicate is not None)
              and all(keys.count(key) == (2 if duplicate and key == duplicate[0] else 1) for key in params))
        if duplicate and duplicate[1]:
            check(label + ' actual escaped duplicate', duplicate[1] in value['request'])
        check(label + ' bounded guarded output', value['capacity'] == capacity and value['guards'])
        check(label + ' immediate owner activity', value['activeBefore'] == value['activeAfter'] == active)
        check(label + ' actual environment restoration', value['environmentBefore'] == (setup != 2)
              and value['environmentAfter'] and value['sameEnvironment'] == (setup != 2))
        if long_id:
            check(label + ' unrepresentable output cleared', value['status'] == -1 and value['response'] == '')
        else:
            response = json.loads(value['response'])
            check(label + ' complete response identity', value['status'] == 0
                  and response['jsonrpc'] == '2.0' and response['id'] == identifier
                  and (('result' in response) != ('error' in response)))
            if code is None:
                check(label + ' independently expected result', response['result'] == result)
            else:
                check(label + ' expected refusal', response['error']['code'] == code)
                if method in ('sv_add_notes', 'sv_batch_edit_notes'):
                    check(label + ' first error with no partial insertion and completed cleanup',
                          [response['error'][key] for key in ('sdkCode', 'cleanupCode', 'added', 'notesCount')] == [-4, 0, 0, 1])
        if not mutates:
            left, right = [copy.deepcopy(step[key]) for key in ('before', 'after')]
            left.pop('sessionActive', None)
            right.pop('sessionActive', None)
            check(label + ' complete observed model/history unchanged', left == right)
        return step['after']

    bad = {'trackIndex': 2147483647, 'timeUnit': 'blick', 'notes': [{}]}
    raw('cleanup-notes-cold-target', 'sv_add_notes', bad, setup=2, code=-32602)
    raw('cleanup-singers-cold', 'sv_list_singers', {}, setup=2, result=expected_singers)
    raw('cleanup-singers-small', 'sv_list_singers', {}, capacity=128, code=-32006)
    raw('cleanup-singers-long', 'sv_list_singers', {}, capacity=128, long_id=True)
    raw('cleanup-track-duplicate-name', 'sv_add_track', {'name': 'must not appear'},
        duplicate=('name', None), code=-32602)
    raw('cleanup-track-duplicate-singer', 'sv_add_track', {'name': 'must not appear', 'singer': ''},
        duplicate=('singer', '"\\u0073inger"'), code=-32602)
    raw('cleanup-notes-caller-target', 'sv_batch_edit_notes', bad, setup=0, code=-32602, active=True)
    raw('cleanup-singers-caller', 'sv_list_singers', {}, setup=0, result=expected_singers, active=True)
    check('refusals and all reads preserve full baseline', steps['cleanup-refused']['after'] == baseline)

    notes = [{'pitch': 60.75, 'onset': 10, 'duration': 3, 'lyrics': '冷态 "\n🎵', 'phonemes': 't a'},
             {'pitch': 62, 'onset': 20, 'duration': 4, 'lyrics': 'second', 'phonemes': ''}]
    params = {'trackIndex': 0, 'timeUnit': 'blick', 'notes': notes}
    expected = copy.deepcopy(tracks)
    expected[0]['refs'][0]['notes'] = [dict(note, pitch=int(note['pitch']), detune=0, language='') for note in notes]
    raw('cleanup-notes-cold-added', 'sv_add_notes', params, setup=2, mutates=True,
        result={'status': 'ok', 'diagStatus': 0, 'trackIndex': 0, 'added': 2, 'notesCount': 2,
                'durationBlick': 24, 'refreshed': True})
    check('all nine actual exported C scenarios covered', sum('rawRpcC' in value for value in steps.values()) == 9)

    def model(label, wanted, cursor, action, current_expected=None):
        state = steps[label]['after']
        check(label + ' actual native action', queries[label]['action'] == action)
        check(label + ' complete tracks', state['tracks'] == wanted)
        for key in ('path', 'timeaxis'):
            check(label + ' unchanged ' + key, state[key] == baseline[key])
        check(label + ' actual current Track', state['current'] ==
              (baseline['current'] if current_expected is None else current_expected))
        check(label + ' automation observation presence', ('automation' in state) == ('automation' in baseline))
        if 'automation' in baseline:
            check(label + ' unchanged observed automation', state['automation'] == baseline['automation'])
        check(label + ' actual single history transaction',
              [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [1, cursor, bool(cursor)])
        check(label + ' notifications complete', state['sessionActive'] is False)

    model('cleanup-notes-cold-added', expected, 1, 'rpc-dispatch')
    for label, action, cursor in (('undo', 'undo', 0), ('redo', 'redo', 1), ('undo-final', 'undo', 0)):
        model('cleanup-notes-' + label, expected if cursor else tracks, cursor, action)

    def official(method):
        return [(query, value) for query, value in calls if query['method'] == 'bridge.call'
                and query['params']['method'] == method]

    for method, key in (('getPitch', 'pitch'), ('getOnset', 'onset'), ('getDuration', 'duration'),
                        ('getLyrics', 'lyrics'), ('getPhonemes', 'phonemes')):
        check('official inserted note values ' + method,
              [value['result'] for _, value in official(method)] == [note[key] for note in expected[0]['refs'][0]['notes']])
    check('official inserted then new-main note counts', [value['result'] for _, value in official('getNumNotes')] == [2, 0])
    requests = [(query, value) for query, value in calls if query['method'] == 'sv_add_track']
    name, count = '新轨 "\n🎵', len(tracks)
    check('one normal add-Track request', len(requests) == 1 and requests[0][0]['params'] == {'name': name}
          and requests[0][1]['result'] == {'status': 'ok', 'trackIndex': count, 'trackName': name})
    after_add = next((query, value) for query, value in calls if query['id'] == requests[0][0]['id'] + 1)
    check('normal add-Track immediate inactive owner', after_add[0]['method'] == 'session.status'
          and after_add[1]['result']['active'] is False)
    attached = steps['cleanup-track-added']['after']['tracks']
    check('exactly one new Track and unchanged existing data', len(attached) == count + 1 and attached[:count] == tracks)
    new_track = attached[-1]
    check('actual new Track index and decoded name', [new_track['index'], new_track['name']] == [count, name])
    check('actual new Track has one empty neutral main reference', len(new_track['refs']) == 1
          and [new_track['refs'][0][key] for key in ('offset', 'pitchOffset', 'notes')] == [0, 0, []])
    check('official new Track observations', [value['result'] for _, value in official('getName')] == [name]
          and [value['result'] for _, value in official('getNumTracks')] == [count + 1]
          and [value['result'] for _, value in official('getNumGroups')] == [1])
    initial_uuid = new_track['refs'][0]['uuid']
    redo_uuid = steps['cleanup-track-redo']['after']['tracks'][count]['refs'][0]['uuid']
    for label, actual_uuid in (('initial', initial_uuid), ('redo', redo_uuid)):
        check(label + ' new main has valid canonical UUID', uuid.UUID(actual_uuid).int != 0
              and str(uuid.UUID(actual_uuid)) == actual_uuid)
    check('official UUID readback matches each actual new main',
          [value['result'] for _, value in official('getUUID')] == [initial_uuid, redo_uuid])
    model('cleanup-track-added', attached, 1, 'read', current_expected=count)
    for label, action, cursor in (('undo', 'undo', 0), ('redo', 'redo', 1), ('undo-final', 'undo', 0)):
        wanted = tracks
        if cursor:
            wanted = copy.deepcopy(attached)
            wanted[count]['refs'][0]['uuid'] = redo_uuid
        model('cleanup-track-' + label, wanted, cursor, action,
              current_expected=count if cursor else steps['cleanup-track-' + label]['after']['current'])

    selection_reads = official('Track.getIndexInParent')
    editor_reads = official('getMainEditor')
    current_reads = official('MainEditorView.getCurrentTrack')
    check('four independent official selection observations',
          len(selection_reads) == len(editor_reads) == len(current_reads) == 4)
    labels = ('cleanup-track-added', 'cleanup-track-undo', 'cleanup-track-redo', 'cleanup-track-undo-final')
    for ordinal, label in enumerate(labels):
        state = steps[label]['after']
        current = state['current']
        check(label + ' selected native Track is a valid survivor', type(current) is int
              and 0 <= current < len(state['tracks']))
        if ordinal in (0, 2):
            check(label + ' selects actual added Track', current == count)
        else:
            check(label + ' selects an original surviving Track', current < count)
        index_query, index_value = selection_reads[ordinal]
        editor_query, editor_value = editor_reads[ordinal]
        current_query, current_value = current_reads[ordinal]
        index = index_value['result']
        check(label + ' official one-based index matches native selection',
              isinstance(index, (int, float)) and not isinstance(index, bool) and index == current + 1)
        check(label + ' freshly resolved editor/Track/index chain',
              editor_query['params'] == {'method': 'getMainEditor', 'args': []}
              and current_query['params'] == {'method': 'MainEditorView.getCurrentTrack', 'args': [],
                                               'handle': editor_value['result']['__handle__']}
              and index_query['params'] == {'method': 'Track.getIndexInParent', 'args': [],
                                             'handle': current_value['result']['__handle__']}
              and editor_value['result']['__type__'] == 'MainEditorView'
              and current_value['result']['__type__'] == 'Track'
              and editor_query['id'] < current_query['id'] < index_query['id'])
        boundary = editor_reads[ordinal + 1][0]['id'] if ordinal + 1 < len(editor_reads) else len(calls) + 1
        for token in (editor_value['result']['__handle__'], current_value['result']['__handle__']):
            frees = [(query, value) for query, value in calls if query['method'] == 'bridge.free'
                     and query['params'] == {'handle': token} and index_query['id'] < query['id'] < boundary]
            check(label + ' selection owner released once', len(frees) == 1 and frees[0][1]['result'] == {'freed': True})

    # The redo observation must reacquire the Track/ref/group chain; an old
    # borrowed owner from the removed Track is not a valid identity oracle.
    identity_reads = official('getUUID')
    last_query, _ = identity_reads[-1]
    token, before_id = last_query['params']['handle'], last_query['id']
    for method, args in (('getTarget', []), ('getGroupReference', [1]), ('getTrack', [count + 1]), ('getProject', [])):
        candidates = [(query, value) for query, value in official(method)
                      if isinstance(value.get('result'), dict) and value['result'].get('__handle__') == token
                      and identity_reads[0][0]['id'] < query['id'] < before_id]
        check('redo freshly resolves ' + method, len(candidates) == 1 and candidates[0][0]['params']['args'] == args)
        query = candidates[0][0]
        before_id = query['id']
        token = query['params'].get('handle')

    active = set()
    for query, value in calls:
        if query['method'] == 'bridge.call' and isinstance(value.get('result'), dict) and '__handle__' in value['result']:
            token = value['result']['__handle__']
            check('unique published observation owner ' + str(query['id']), token not in active)
            active.add(token)
        elif query['method'] == 'bridge.free':
            token = query['params']['handle']
            check('one actual owner release ' + str(query['id']), token in active and value['result'] == {'freed': True})
            active.remove(token)
    check('all borrowed model owners released', not active)
    check('no unexpected HTTP error or extra undo boundary', all('error' not in value for _, value in calls)
          and not any(query['method'] == 'sv_new_undo_record' for query, _ in calls))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_rpc_session_cleanup.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Serialized representative cold/caller RPC sessions, one main-group batch and one ordinary Track addition; no concurrent or allocator-failure proof.',
        'Project singer rows derive from effective saved-project descriptors; this run makes no installed inventory or authorization claim.',
        'New Track name/index/empty neutral main reference and exact undo/redo retention are verified; other new default fields have no independent default-value oracle.']}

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
        check('completed restored RPC session cleanup run', run['status'] == 'passed_rpc_session_cleanup'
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
        source_tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_rpc_session_cleanup.py': 'exercise_rpc_session_cleanup.py'}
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
        baseline, final = steps['cleanup-initial']['after'], steps['cleanup-final']['after']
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
        report['status'] = 'passed_rpc_session_cleanup_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
