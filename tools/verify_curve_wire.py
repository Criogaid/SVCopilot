"""Independently replay the nested curve-array bridge workflow without a host."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

from probe_factory_arities import file_projection
from probe_pitch_control_collections import semantic
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
STATIC = {
    'pitch-control-setters-v1/static-v1/functions': (
        'PitchControlCurve_setPoints', 'closure0x14159a618', 'arrayGetElement',
        'arrayAccess', 'arrayCopy', 'arrayCleanup', 'prepare', 'commit'),
    'pitch-controls-v1/static-v2/functions': (
        'NoteGroup_getNumPitchControls', 'NoteGroup_getNumPitchControls_closure',
        'NoteGroup_getPitchControl', 'NoteGroup_getPitchControl_closure',
        'PitchControlCurve_getPoints', 'PitchControlCurve_getPoints_closure'),
}


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, ci, library[ref['groupID']], control)
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups'])
                  for ci, control in enumerate(library[ref['groupID']]['pitchControls'])
                  if control['type'] == 'curve']
    check('independent saved unique curve', len(candidates) == 1)
    ti, ri, ci, group, curve = candidates[0]
    flat = curve['points']
    check('independent saved complete 208-point curve', len(flat) == 416)
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    original = [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]
    supplied = [copy.deepcopy(original[index]) for index in (207, 0, 5, 0)]
    by_position = {}
    for position, pitch in supplied:
        by_position[position] = pitch
    changed = [[position, by_position[position]] for position in sorted(by_position)]
    check('independent unsorted duplicate input and three-point result',
          supplied[0][0] > supplied[1][0] and supplied[1] == supplied[3]
          and len(changed) == 3 and changed != original)
    check('independent saved selected UUID and points',
          baseline['tracks'][ti]['refs'][ri]['uuid'] == group['uuid']
          and baseline['tracks'][ti]['refs'][ri]['pitchControlsRaw'][ci]['points'] == original)
    specifications = [
        ('curve-wire-refused', 'read', 0, 0, False),
        ('curve-wire-changed', 'read', 1, 1, True),
        ('curve-wire-undo', 'undo', 1, 0, False),
        ('curve-wire-redo', 'redo', 1, 1, True),
        ('curve-wire-undo-final', 'undo', 1, 0, False),
    ]
    check('exact native sequence', list(steps) == ['curve-wire-initial']
          + [row[0] for row in specifications] + ['curve-wire-final'])
    for label, value in steps.items():
        check(label + ' actual complete control read requested', queries[label]['pitchControlsRead'] is True)
        check(label + ' exact test-copy path', queries[label]['expectedPath'] == baseline['path'])
        for phase in ('before', 'after'):
            for track in value[phase]['tracks']:
                for ref in track['refs']:
                    for control in ref['pitchControlsRaw']:
                        check(label + ' ' + phase + ' nonnull native object',
                              type(control['object']) is int and control['object'] > 0)
                        if control['type'] == 'curve':
                            check(label + ' ' + phase + ' native full official/raw points',
                                  control['officialPoints'] == control['points'])
                            check(label + ' ' + phase + ' actual owned result release',
                                  [control[key] for key in ('officialStatus', 'officialReleaseStatus', 'officialTag')]
                                  == [0, 0, 0x1415C0E50])
    for label, action, count, cursor, is_changed in specifications:
        check(label + ' exact native action', queries[label]['action'] == action)
        expected = semantic(baseline)
        if is_changed:
            for track in expected['tracks']:
                for ref in track['refs']:
                    if ref['uuid'] == group['uuid']:
                        ref['pitchControlsRaw'][ci]['points'] = copy.deepcopy(changed)
        state = semantic(steps[label]['after'])
        expected.pop('history')
        state.pop('history')
        check(label + ' all captured model fields including control order/position/pitch', state == expected)
        check(label + ' actual transaction count/cursor/stamp',
              [steps[label]['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' capture itself does not mutate',
                  semantic(steps[label]['before']) == semantic(steps[label]['after']))
    for label in ('curve-wire-initial', 'curve-wire-final'):
        check(label + ' read-only action', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    check('pre-native nested refusal preserves full model/history',
          semantic(steps['curve-wire-refused']['after']) == semantic(baseline))
    for previous, current in zip(
        ('curve-wire-changed', 'curve-wire-undo', 'curve-wire-redo'),
        ('curve-wire-undo', 'curve-wire-redo', 'curve-wire-undo-final'),
    ):
        check(current + ' complete observed prior model/history',
              semantic(steps[current]['before']) == semantic(steps[previous]['after']))

    official = [(query, response) for query, response in calls if query['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact actual bridge request ' + str(position), query['params'] == params)
        check('actual bridge result category ' + str(position),
              response.get('error', {}).get('code') == error if error is not None
              else 'result' in response and 'error' not in response)
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        value = call(method, args, handle)
        check('typed published wrapper ' + str(position), value['__type__'] == kind
              and type(value['__handle__']) is int and value['__handle__'] > 0)
        return value['__handle__']

    project = obj('getProject', kind='Project')
    track = obj('getTrack', [ti + 1], project, 'Track')
    ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    target = obj('getTarget', handle=ref, kind='NoteGroup')
    check('actual bridge saved UUID', call('getUUID', handle=target) == group['uuid'])
    check('actual bridge saved control count', call('getNumPitchControls', handle=target) == len(group['pitchControls']))
    receiver = obj('getPitchControl', [ci + 1], target, 'PitchControlCurve')
    invalid = [copy.deepcopy(original[0]), [original[5][0], {'__handle__': 2147483647}]]
    call('PitchControlCurve.setPoints', [invalid], receiver, -32602)
    check('normal bridge getter after pre-native refusal', call('getNumPitchControls', handle=target) == len(group['pitchControls']))
    check('one official transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('nested-array setter returns VOID', call('PitchControlCurve.setPoints', [supplied], receiver) is None)
    check('actual small bridge point array', call('getPoints', handle=receiver) == changed)
    redone = obj('getPitchControl', [ci + 1], target, 'PitchControlCurve')
    check('actual reacquired redo bridge point array', call('getPoints', handle=redone) == changed)
    check('every bridge request independently consumed', position == len(official))

    active, errors = set(), []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('actual receiver is published ' + str(query['id']),
                  'handle' not in params or params['handle'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('unique published owner ' + str(query['id']), token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('one successful owner release ' + str(query['id']),
                  token in active and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only expected fixture/session support calls', method in
                  {'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
        if 'error' in response:
            errors.append((method, response['error']['code']))
    check('every published wrapper released', not active)
    check('only the independently specified nested-token refusal', errors == [('bridge.call', -32602)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_curve_wire.py', 'verify_owner_publication.py', 'verify_write_scenarios.py',
                 'probe_factory_arities.py', 'probe_pitch_control_collections.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing saved 208-point curve, four nested wire pairs, sorted three-point replacement, and undo/redo/undo.',
        'Reuses the admitted raw setter path; no new numeric-coercion matrix, interpolation, weak-wrapper lifetime, audio or per-free tracing claim.']}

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
              and len(build['commands']) == 2
              and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category,
                  all(sha(args.build_report.parent / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored curve wire run', run['status'] == 'passed_curve_wire'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict)
                  and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict)
                   and 'features' in value and 'outputs' in value and 'sources' in value]
        check('one actual deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached host identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL from frozen product build',
              sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        projected_layout = 'diagnostic_layout' in run
        if projected_layout:
            verify_diagnostic_layout(run['diagnostic_layout'], build, helper, run, check)
        check('actual product sources match frozen build', bool(product)
              and all(compiled.get(path) == digest for path, digest in product.items()
                      if not (projected_layout and path == 'sdk/backend/live/sv_layout.h')))
        producer_tools = {'tools/probe_sdk_product.py': 'tool.py',
                          'tools/exercise_curve_wire.py': 'exercise_curve_wire.py',
                          'tools/probe_pitch_control_collections.py': 'probe_pitch_control_collections.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product) | set(producer_tools))
        for source, snapshot in producer_tools.items():
            check('executed producer snapshot ' + source, sha(args.live / snapshot) == run['sources'][source])
        check('compiled complete native helper', helper['status'] == 'passed'
              and {'structured-bridge', 'timeaxis', 'pitch-controls-read'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('source and test-copy bytes preserved',
              all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        required = {}
        for relative, names in STATIC.items():
            for name in names:
                body = read(ROOT / 'captures/revalidation-20261018' / relative / (name + '.json'))
                address, end = int(body['va'], 16), int(body['end_va'], 16)
                check('whole original static body ' + name,
                      body['bytes_hex'] == image[address - 0x140000000:end - 0x140000000].hex())
                required[address] = body['bytes_hex']
        check('fourteen independent complete function gates', len(required) == 14)
        check('unique native stage labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw native request/output hashes ' + row['label'],
                  sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
            query = queries[row['label']] = read(row['request'])
            observed = {item['address']: item['hex'] for item in query['ranges']}
            check('complete selected curve ABI loaded gates ' + row['label'],
                  all(observed.get(address) == raw for address, raw in required.items()))
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['curve-wire-initial']['after'], steps['curve-wire-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{key: value for key, value in row.items() if key != 'positionBlick'}
                   for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('complete restored captured state and clean history',
              content(semantic(final)) == content(semantic(baseline)) and not final['sessionActive']
              and all([state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False]
                      for state in (baseline, final)))
        calls = []
        for row in run['calls']:
            query, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(query['id']), row['http_status'] == 200
                  and response.get('jsonrpc') == '2.0' and response['id'] == query['id']
                  and (('result' in response) != ('error' in response)))
            calls.append((query, response))
        check('sequential wire IDs', [query['id'] for query, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [response['result'] for query, response in calls if query['method'] == 'session.status']
        check('final actual session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_curve_wire_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
