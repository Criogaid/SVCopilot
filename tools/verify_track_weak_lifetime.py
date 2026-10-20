"""Replay one Track and embedded-child weak lifetime from retained raw evidence."""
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
    ti = len(fixture['tracks']) - 1
    saved = fixture['tracks'][ti]
    original = tracks[ti]
    check('saved last Track empty and noncurrent', ti >= 1 and ti != baseline['current']
          and saved['groups'] == [] and saved['mainGroup']['notes'] == []
          and len(original['refs']) == 1 and original['refs'][0]['notes'] == [])
    stages = [('track-weak-deleted', 'read', 1), ('track-weak-deleted-refused', 'read', 1),
              ('track-weak-undo', 'undo', 0), ('track-weak-undo-refused', 'read', 0),
              ('track-weak-redo', 'redo', 1), ('track-weak-redo-refused', 'read', 1),
              ('track-weak-undo-final', 'undo', 0), ('track-weak-restored', 'read', 0)]
    check('exact native stage sequence', list(steps) == ['track-weak-initial'] + [row[0] for row in stages] + ['track-weak-final'])
    identifiers = [saved['mainGroup']['uuid']]
    for label, action, cursor in stages:
        state = steps[label]['after']
        wanted = copy.deepcopy(tracks[:ti] if cursor else tracks)
        if not cursor:
            identifier = state['tracks'][ti]['refs'][0]['uuid']
            check(label + ' valid main group UUID', str(uuid.UUID(identifier)) == identifier and uuid.UUID(identifier).int != 0)
            if action == 'undo':
                check(label + ' independent constructor identity', identifier not in identifiers)
                identifiers.append(identifier)
            else:
                check(label + ' same undo replacement', identifier == identifiers[-1])
            wanted[ti]['refs'][0]['uuid'] = identifier
        check(label + ' actual native action', queries[label]['action'] == action)
        check(label + ' whole saved model except fresh main UUID', state['tracks'] == wanted)
        for key in ('path', 'timeaxis', 'current'):
            check(label + ' unchanged ' + key, state[key] == baseline[key])
        check(label + ' unchanged automation', ('automation' in state) == ('automation' in baseline)
              and state.get('automation') == baseline.get('automation'))
        check(label + ' actual history', [state['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, cursor, bool(cursor)])
    for first, last in (('deleted', 'deleted-refused'), ('undo', 'undo-refused'), ('redo', 'redo-refused'), ('undo-final', 'restored')):
        check(last + ' no extra mutation/history', steps['track-weak-' + first]['after'] == steps['track-weak-' + last]['after'])
    official = [(q['params'], v) for q, v in calls if q['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        params, response = official[position]
        position += 1
        wanted = {'method': method, 'args': args or []}
        if handle is not None:
            wanted['handle'] = handle
        check('exact official call ' + str(position), params == wanted)
        if error is not None:
            check('native invalid object ' + str(position), response.get('error', {}).get('code') == error)
            return None
        check('official success ' + str(position), 'result' in response and 'error' not in response)
        return response['result']

    def obj(method, args=None, handle=None, kind=None):
        value = call(method, args, handle)
        check('typed published wrapper ' + str(position), value['__type__'] == kind)
        return value['__handle__']

    project = obj('getProject', kind='Project')

    def acquire(identifier):
        track = obj('getTrack', [ti + 1], project, 'Track')
        mixer = obj('getMixer', handle=track, kind='TrackMixer')
        ref = obj('getGroupReference', [1], track, 'NoteGroupReference')
        group = obj('getTarget', handle=ref, kind='NoteGroup')
        check('independent official UUID agrees with C', call('getUUID', handle=group) == identifier)
        for method, token, value in (('getName', track, original['name']), ('getPan', mixer, original['mixer']['pan']),
                                     ('getTimeOffset', ref, original['refs'][0]['offset'])):
            check('independent official ' + method + ' ' + str(position), call(method, handle=token) == value)
        return track, mixer, ref

    def refuse(method, token, count):
        call(method, handle=token, error=-32005)
        check('normal Project getter after native invalid object', call('getNumTracks', handle=project) == count)

    old = acquire(identifiers[0])
    check('official removal returns VOID', call('Project.removeTrack', [ti + 1], project) is None)
    for method, token in zip(('Track.getName', 'TrackMixer.getPan', 'NoteGroupReference.getTimeOffset'), old):
        refuse(method, token, ti)
    replacement = acquire(identifiers[1])
    check('undo wrappers never revive original tokens', not set(old) & set(replacement))
    refuse('Track.getName', old[0], len(tracks))
    refuse('TrackMixer.getPan', replacement[1], ti)
    restored = acquire(identifiers[2])
    check('final wrappers never revive deleted tokens', not set(restored) & set(old + replacement))
    check('all official calls replayed', position == len(official))
    active = set()
    for query, response in calls:
        if query['method'] == 'bridge.call':
            params = query['params']
            check('wire receiver still published ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('new wrapper owner ' + str(query['id']), token not in active)
                active.add(token)
        elif query['method'] == 'bridge.free':
            token = query['params']['handle']
            check('one actual owner release ' + str(query['id']), token in active and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only lifecycle support RPCs', query['method'] in ('session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project') and 'error' not in response)
    check('all wrappers released', not active)
    check('exact five native invalid object errors', sum('error' in value for _, value in calls) == 5)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.build = args.build_report.resolve().parent
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_track_weak_lifetime.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing empty noncurrent last Track and its embedded Mixer/mainRef; no populated Track, arbitrary descendant or concurrent lifetime proof.',
        'Full saved-project projection allows only a fresh main-group UUID on undo; no raw deleted-model pointer is dereferenced.']}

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
            check('retained frozen ' + category, all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored weak Track run', run['status'] == 'passed_track_weak_lifetime'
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
        check('deployed DLL from frozen build', sha(args.build / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('product sources match frozen build', bool(product) and all(compiled.get(path) == digest for path, digest in product.items()))
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_track_weak_lifetime.py': 'exercise_track_weak_lifetime.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product) | set(tools))
        for source, snapshot in tools.items():
            check('executed producer snapshot ' + source, sha(args.live / snapshot) == run['sources'][source])
        check('compiled native helper inputs', helper['status'] == 'passed' and 'timeaxis' in helper['features']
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
            required = {0x140BEF3E0, 0x14076DF60, 0x14076DBF0, 0x14076DC10,
                        0x140C175D0, 0x140C08820, 0x14076E060, 0x14076B3E0,
                        0x14076DE10, 0x14076DC30, 0x14075F380, 0x140709990,
                        0x140BC2FA0, 0x140BA83F0, 0x140BA8F30, 0x140BA7980,
                        0x140BAE990, 0x140BAA490, 0x140C17520, 0x140C12050}
            check('Track lifetime loaded evidence coverage ' + row['label'],
                  required <= {item['address'] for item in queries[row['label']]['ranges']})
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['track-weak-initial']['after'], steps['track-weak-final']['after']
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
        report['status'] = 'passed_track_weak_lifetime_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
