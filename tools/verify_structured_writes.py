"""Replay actual bridge FX/scale writes from frozen raw evidence without a host."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
SCALE_TYPES = ('Major', 'NaturalMinor', 'HarmonicMinor', 'MelodicMinor',
               'MajorPentatonic', 'MinorPentatonic', 'MajorBlues', 'MinorBlues',
               'Dorian', 'Phrygian', 'Lydian', 'Mixolydian', 'Locrian', 'WholeTone', 'Octatonic')
SCALE_ROOTS = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')


def without_scale_addresses(state):
    value = copy.deepcopy(state)
    for track in value['tracks']:
        for ref in track['refs']:
            for key in ('model', 'typed'):
                ref['musicalScaleRaw'].pop(key)
    return value


def fixture_projection(state, fixture, check):
    value = copy.deepcopy(state)
    library = {group['uuid']: group for group in fixture['library']}
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        for ri, ref in enumerate(track['refs']):
            group = saved['mainGroup'] if not ri else library[saved['groups'][ri - 1]['groupID']]
            scale = group.get('musicalScale', {'type': 'Major', 'root': 'C'})
            actual = ref.pop('musicalScaleRaw')
            check('independent file scale ' + str((ti, ri)),
                  actual['type'] == SCALE_TYPES.index(scale['type'])
                  and actual['root'] == SCALE_ROOTS.index(scale['root'])
                  and type(actual['model']) is int and actual['model'] > 0
                  and type(actual['typed']) is int and actual['typed'] > 0)
    file_projection(value, fixture, check)


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups']) if library[ref['groupID']]['notes']]
    check('saved existing nonempty library-group target', bool(candidates))
    ti, ri, group = candidates[0]
    scale = group.get('musicalScale', {'type': 'Major', 'root': 'C'})
    check('selected group independently matches file', baseline['tracks'][ti]['refs'][ri]['uuid'] == group['uuid'])

    def f32_tree(value):
        if isinstance(value, dict):
            return {key: f32_tree(item) for key, item in value.items()}
        if isinstance(value, list):
            return [f32_tree(item) for item in value]
        return struct.unpack('<f', struct.pack('<f', value))[0] if isinstance(value, float) else value

    original_fx = f32_tree(fixture['tracks'][0]['mixer']['fxParams'])
    changed_fx = copy.deepcopy(original_fx)
    changed_fx['postRoomEq']['filters'][0]['gain'] = 3.0
    changed_fx['reverb'].update(enabled=True, type='hall', dryWetRatio=0.25)
    new_scale = {'type': 'Dorian', 'root': 'F#'}
    check('both structured writes change independent saved values', scale != new_scale and original_fx != changed_fx)
    specifications = [
        ('structured-refused', 'read', 0, 0, False, False),
        ('structured-fx-changed', 'read', 1, 1, True, False),
        ('structured-scale-changed', 'read', 1, 1, True, True),
        ('structured-fx-undo', 'undo', 1, 0, False, True),
        ('structured-fx-redo', 'redo', 1, 1, True, True),
        ('structured-fx-undo-final', 'undo', 1, 0, False, True),
        ('structured-scale-restored', 'read', 1, 0, False, False),
    ]
    check('exact native sequence', list(steps) == ['structured-writes-initial']
          + [row[0] for row in specifications] + ['structured-writes-final'])
    for label, action, count, cursor, fx_changed, scale_changed in specifications:
        check(label + ' exact actual action and scale observation', queries[label]['action'] == action
              and queries[label]['groupScaleRead'] is True)
        state = without_scale_addresses(steps[label]['after'])
        expected = without_scale_addresses(baseline)
        if fx_changed:
            for index, value in ((7, 3.0), (21, True), (22, 1), (25, 0.25)):
                expected['tracks'][0]['mixer']['fxValues'][index] = value
        for track in expected['tracks']:
            for ref in track['refs']:
                if ref['uuid'] == group['uuid']:
                    ref['musicalScaleRaw'] = {'type': 8, 'root': 6} if scale_changed else {
                        'type': SCALE_TYPES.index(scale['type']), 'root': SCALE_ROOTS.index(scale['root'])}
        check(label + ' complete captured tracks', state['tracks'] == expected['tracks'])
        for key in ('path', 'timeaxis', 'current'):
            check(label + ' unchanged ' + key, state[key] == expected[key])
        check(label + ' unchanged automation', ('automation' in state) == ('automation' in expected)
              and state.get('automation') == expected.get('automation'))
        check(label + ' exact history', [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            before, after = [without_scale_addresses(steps[label][key]) for key in ('before', 'after')]
            before.pop('sessionActive', None)
            after.pop('sessionActive', None)
            check(label + ' read capture adds no mutation', before == after)
    for label in ('structured-writes-initial', 'structured-writes-final'):
        check(label + ' actual scale read enabled', queries[label]['groupScaleRead'] is True)
    check('invalid nested owner preserves entire model/history',
          without_scale_addresses(steps['structured-refused']['after']) == without_scale_addresses(baseline))

    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact official request ' + str(position), query['params'] == params)
        if error is not None:
            check('exact pre-native argument refusal', response.get('error', {}).get('code') == error)
        else:
            check('official success ' + str(position), 'result' in response and 'error' not in response)
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        result = call(method, args, handle)
        check('typed owned result ' + str(position), result['__type__'] == kind)
        return result['__handle__']

    project = obj('getProject', kind='Project')
    fx_track = obj('getTrack', [1], project, 'Track')
    mixer = obj('getMixer', handle=fx_track, kind='TrackMixer')
    track = fx_track if ti == 0 else obj('getTrack', [ti + 1], project, 'Track')
    ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    target = obj('getTarget', handle=ref, kind='NoteGroup')
    check('official fixture UUID', call('getUUID', handle=target) == group['uuid'])
    check('official file scale', call('getScale', handle=target) == scale)
    check('official file full FX', call('getFxParams', handle=mixer) == original_fx)
    invalid = {'room': {'size': 16}, 'eq': {'filters': {'1': {'gain': {'__handle__': 2147483647}}}}}
    call('TrackMixer.setFxParams', [invalid], mixer, -32602)
    check('normal getter after refused nested owner', call('getFxParams', handle=mixer) == original_fx)
    fx_input = {'eq': {'filters': {'1': {'gain': 3.0}}},
                'reverb': {'enabled': True, 'type': 1, 'dryWet': 0.25}}
    check('FX setter returns VOID', call('TrackMixer.setFxParams', [fx_input], mixer) is None)
    check('official changed getter schema', call('getFxParams', handle=mixer) == changed_fx)
    check('scale setter returns VOID', call('NoteGroup.setScale', [new_scale], target) is None)
    check('official changed scale', call('getScale', handle=target) == new_scale)
    for changed in (False, True, False):
        check('official FX undo/redo result ' + str(position), call('getFxParams', handle=mixer)
              == (changed_fx if changed else original_fx))
        check('official scale persists through unrelated history ' + str(position), call('getScale', handle=target) == new_scale)
    check('explicit scale restore returns VOID', call('NoteGroup.setScale', [scale], target) is None)
    check('official scale explicitly restored', call('getScale', handle=target) == scale)
    check('every official request replayed', position == len(official))
    active, errors = set(), []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('actual published receiver ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('new published owner ' + str(query['id']), token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('one actual owner release ' + str(query['id']), token in active and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only fixture/session support calls', method in {'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'}
                  and 'error' not in response)
        if 'error' in response:
            errors.append((method, response['error']['code']))
    check('all published wrappers released', not active)
    check('only independently specified nested-owner refusal', errors == [('bridge.call', -32602)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_structured_writes.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One sparse nested bridge FX write and one library-group scale change; no all-fields FX setter or coercion matrix claim.',
        'FX has one undo transaction; scale is officially non-undoable, persists through unrelated FX undo/redo and is explicitly restored.']}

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
        check('completed restored structured-write run', run['status'] == 'passed_structured_writes'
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
        tools = {'tools/probe_sdk_product.py': 'tool.py',
                 'tools/exercise_structured_writes.py': 'exercise_structured_writes.py',
                 'tools/verify_structured_writes.py': 'verify_structured_writes.py'}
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
            required = {0x140BA42A0, 0x140B8ED20, 0x140C11CF0, 0x140C11B30,
                        0x140BA7750, 0x140B8E850, 0x140C56AA0, 0x140C4FD10,
                        0x140BB1A60, 0x140BB1460, 0x140B8CAC0, 0x140B8CB70,
                        0x140BCBC00, 0x140C54DD0, 0x140C54C40, 0x140C55160}
            check('structured-write loaded evidence coverage ' + row['label'],
                  required <= {item['address'] for item in queries[row['label']]['ranges']})
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['structured-writes-initial']['after'], steps['structured-writes-final']['after']
        fixture_projection(baseline, fixture, check)
        fixture_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'} for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('complete clean restoration', content(without_scale_addresses(final)) == content(without_scale_addresses(baseline)) and not final['sessionActive']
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
        report['status'] = 'passed_structured_writes_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
