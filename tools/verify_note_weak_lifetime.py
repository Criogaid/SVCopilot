"""Independently replay one Note weak-wrapper deletion/undo lifecycle."""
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
    tracks = baseline['tracks']
    # Select independently using the actual saved project's first nonempty
    # extra reference, rather than accepting the producer's summary indices.
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups']) if library[ref['groupID']]['notes']]
    check('saved fixture has existing nonempty extra reference', bool(candidates))
    ti, ri, saved = candidates[0]
    selected = tracks[ti]['refs'][ri]
    check('selected saved group identity', selected['uuid'] == saved['uuid'])
    original = selected['notes'][0]
    deleted = copy.deepcopy(tracks)
    for track in deleted:
        for ref in track['refs']:
            if ref['uuid'] == saved['uuid']:
                ref['notes'].pop(0)

    expected = [('note-weak-deleted', 1, 'read')]
    for name, cursor in (('old-receiver', 1), ('old-argument', 1)):
        expected.extend(('note-weak-' + name + suffix, cursor, 'read') for suffix in ('-before', '-after'))
    expected.append(('note-weak-undo', 0, 'undo'))
    expected.extend(('note-weak-old-after-undo' + suffix, 0, 'read') for suffix in ('-before', '-after'))
    expected.append(('note-weak-redo', 1, 'redo'))
    expected.extend(('note-weak-replacement-after-redo' + suffix, 1, 'read') for suffix in ('-before', '-after'))
    expected.extend([('note-weak-undo-final', 0, 'undo'), ('note-weak-restored', 0, 'read')])
    check('exact native stage sequence', list(steps) == ['note-weak-initial'] + [row[0] for row in expected] + ['note-weak-final'])
    for label, cursor, action in expected:
        state = steps[label]['after']
        check(label + ' actual action', queries[label]['action'] == action)
        check(label + ' all projected Note fields and surrounding tracks', state['tracks'] == (deleted if cursor else tracks))
        for key in ('path', 'timeaxis', 'current'):
            check(label + ' unchanged ' + key, state[key] == baseline[key])
        check(label + ' unchanged automation', ('automation' in state) == ('automation' in baseline)
              and state.get('automation') == baseline.get('automation'))
        check(label + ' actual history', [state['history'][k] for k in ('count', 'cursor', 'stampMismatch')]
              == [1, cursor, bool(cursor)])
    for name in ('old-receiver', 'old-argument', 'old-after-undo', 'replacement-after-redo'):
        prefix = 'note-weak-' + name
        check(prefix + ' no extra mutation/history', steps[prefix + '-before']['after'] == steps[prefix + '-after']['after'])

    bridge_calls = [(q['params'], v) for q, v in calls if q['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        params, response = bridge_calls[position]
        position += 1
        wanted = {'method': method, 'args': args or []}
        if handle is not None:
            wanted['handle'] = handle
        check('exact official call ' + str(position), params == wanted)
        if error is not None:
            check('official native invalid-object refusal ' + str(position),
                  response.get('error', {}).get('code') == error)
            return None
        check('official success ' + str(position), 'result' in response and 'error' not in response)
        return response['result']

    def obj(method, args=None, handle=None, kind=None):
        value = call(method, args, handle)
        check('typed wrapper ' + str(position), value['__type__'] == kind)
        return value['__handle__']

    project = obj('getProject', kind='Project')
    track = obj('getTrack', [ti + 1], project, 'Track')
    ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    group = obj('getTarget', handle=ref, kind='NoteGroup')
    check('official saved UUID', call('getUUID', handle=group) == saved['uuid'])
    old = obj('getNote', [1], group, 'Note')

    def note(token):
        for method, key in (('getPitch', 'pitch'), ('getOnset', 'onset'), ('getDuration', 'duration'),
                            ('getLyrics', 'lyrics'), ('getPhonemes', 'phonemes')):
            check('official saved Note ' + key + ' ' + str(position), call(method, handle=token) == original[key])

    def refused(token, cursor, argument=False):
        if argument:
            call('NoteGroup.addNote', [{'__handle__': token}], group, -32005)
        else:
            call('Note.getPitch', handle=token, error=-32005)
        check('normal getter works after invalid native wrapper', call('getNumNotes', handle=group) == len(selected['notes']) - cursor)

    note(old)
    check('official native delete VOID', call('NoteGroup.removeNote', [1], group) is None)
    refused(old, 1)
    refused(old, 1, True)
    check('undo official count restored', call('getNumNotes', handle=group) == len(selected['notes']))
    replacement = obj('getNote', [1], group, 'Note')
    check('undo replacement never aliases old token', replacement != old)
    note(replacement)
    refused(old, 0)
    refused(replacement, 1)
    restored = obj('getNote', [1], group, 'Note')
    check('final replacement never aliases deleted wrappers', restored not in (old, replacement))
    note(restored)
    check('final official count restored', call('getNumNotes', handle=group) == len(selected['notes']))
    check('no unverified extra official call', position == len(bridge_calls))
    active = set()
    for query, response in calls:
        if query['method'] == 'bridge.call':
            params = query['params']
            tokens = ([params['handle']] if 'handle' in params else [])
            tokens += [arg['__handle__'] for arg in params['args']
                       if isinstance(arg, dict) and '__handle__' in arg]
            check('all wire tokens still published ' + str(query['id']), all(token in active for token in tokens))
        if query['method'] == 'bridge.call' and isinstance(response.get('result'), dict) and '__handle__' in response['result']:
            token = response['result']['__handle__']
            check('new published wrapper remains owned ' + str(query['id']), token not in active)
            active.add(token)
        elif query['method'] == 'bridge.free':
            token = query['params']['handle']
            check('one actual owner release ' + str(query['id']), token in active and response.get('result') == {'freed': True})
            active.remove(token)
        elif query['method'] != 'bridge.call':
            check('only lifecycle support RPCs', query['method'] in ('sv_get_project_info', 'session.status', 'session.finish', 'ui.open_project')
                  and 'error' not in response)
    check('all wrappers released', not active)
    check('exact four native invalid-object errors', sum('error' in value for _, value in calls) == 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_note_weak_lifetime.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing attached Note, official native deletion, weak receiver/argument refusal and undo replacement; no other object family or concurrent lifetime proof.',
        'Full saved-project projection verifies the captured Note fields; no raw deleted-model pointer is dereferenced.']}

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
            check('retained frozen ' + category, all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored weak Note run', run['status'] == 'passed_note_weak_lifetime'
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
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_note_weak_lifetime.py': 'exercise_note_weak_lifetime.py'}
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
            required = {0x14075F380, 0x14075F8E0, 0x140C12660, 0x14076B9B0,
                        0x140BE99A0, 0x140709990, 0x140C15E80, 0x140BC2FA0, 0x140BBEE50}
            check('weak lifetime loaded evidence coverage ' + row['label'],
                  required <= {item['address'] for item in queries[row['label']]['ranges']})
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['note-weak-initial']['after'], steps['note-weak-final']['after']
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
        report['status'] = 'passed_note_weak_lifetime_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
