"""Independently replay Curve clone ownership, copy points and two transactions."""
import argparse
import copy
import hashlib
import json
import math
import struct
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'curve-clone-'
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/curve-clone/static-v1/index.json'
STATIC_SHA = '9e5df5623fddaf35826c4971192208ac05c6368ab136e5d17020e98dd42c6138'
SPECIFICATIONS = (
    ('attached', 'read', 1, 1, True, False),
    ('wrapper-released', 'read', 1, 1, True, False),
    ('points-changed', 'read', 2, 2, True, True),
    ('undo-points', 'undo', 2, 1, True, False),
    ('undo-add', 'undo', 2, 0, False, False),
    ('redo-add', 'redo', 2, 1, True, False),
    ('redo-points', 'redo', 2, 2, True, True),
    ('undo-points-final', 'undo', 2, 1, True, False),
    ('undo-add-final', 'undo', 2, 0, False, False),
)


def verify_static(read, check, image):
    check('exact frozen Curve clone static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    expected_counts = {'functions': 1, 'tables': 2, 'reused_evidence': 43, 'reused_table_evidence': 6}
    check('complete bounded Curve clone static scope', all(len(index[k]) == n for k, n in expected_counts.items()))
    checkpoint = read(STATIC_INDEX.parent / 'checkpoint.json')
    read(STATIC_INDEX.parent / 'annotations.json')
    check('saved Curve clone static annotation checkpoint', checkpoint['status'] == 'passed_static_curve_clone_original_bytes_and_annotations'
          and checkpoint['counts'] == expected_counts and checkpoint['idb_saved'] is True
          and checkpoint['post_save_annotation_readback_equal'] is True
          and checkpoint['index_sha256'] == STATIC_SHA
          and checkpoint['annotations_sha256'] == sha(STATIC_INDEX.parent / 'annotations.json'))
    required = {}

    def function(body, row, label):
        address, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('complete original function ' + label, body['va'] == row['va'] and body['end_va'] == row['end_va']
              and len(raw) == end - address and raw == image[address - 0x140000000:end - 0x140000000])
        required[address] = raw.hex()
        return raw

    def table(body, row, label):
        address, raw = int(body['va'], 16), bytes.fromhex(body['bytes_hex'])
        check('complete original bounded table ' + label, len(raw) == row['size']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
        required[address] = raw.hex()

    for row in index['functions']:
        body = read(STATIC_INDEX.parent / (row['label'] + '.json'))
        raw = function(body, row, row['label'])
        check('indexed new function digest ' + row['label'], hashlib.sha256(raw).hexdigest() == row['sha256'])
    for row in index['reused_evidence']:
        path = ROOT / row['path']
        check('frozen reused function ' + row['path'], sha(path) == row['sha256'])
        function(read(path), row, row['path'])
    for row in index['tables']:
        table(row, row, row['label'])
    for row in index['reused_table_evidence']:
        path = ROOT / row['path']
        check('frozen reused table file', sha(path) == row['file_sha256'])
        matches = [item for item in read(path)['tables'] if item['va'] == row['va']]
        check('one exact reused table prefix', len(matches) == 1)
        table(matches[0], row, row['va'])
    for method in ('NoteGroup_getNumPitchControls', 'NoteGroup_getPitchControl',
                   'PitchControlCurve_getPosition', 'PitchControlCurve_getPitch', 'PitchControlCurve_getPoints'):
        for suffix in ('', '_closure'):
            label = method + suffix
            body = read(ROOT / 'captures/revalidation-20261018/pitch-controls-v1/static-v2/functions' / (label + '.json'))
            function(body, body, label)
    check('exactly62 complete Curve clone loaded gates', len(required) == 62)
    return required




def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    for track in value['tracks']:
        for ref in track['refs']:
            for control in ref['pitchControlsRaw']:
                control.pop('object')
                for key in ('officialPoints', 'officialStatus', 'officialReleaseStatus', 'officialTag'):
                    control.pop(key, None)
    return value


def validate_controls(snapshot, check):
    for ti, track in enumerate(snapshot['tracks']):
        for ri, ref in enumerate(track['refs']):
            check('complete native Control array ' + str((ti, ri)), isinstance(ref['pitchControlsRaw'], list))
            for ci, control in enumerate(ref['pitchControlsRaw']):
                label = str((ti, ri, ci))
                check('native Point/Curve type ' + label, control['type'] in ('point', 'curve'))
                keys = {'type', 'pos', 'pitch', 'object'}
                if control['type'] == 'curve':
                    keys |= {'points', 'officialPoints', 'officialStatus', 'officialReleaseStatus', 'officialTag'}
                check('exact actual Control read schema ' + label, set(control) == keys)
                check('native complete object pointer and signed position ' + label,
                      type(control['object']) is int and control['object'] > 0
                      and type(control['pos']) is int and -(1 << 63) <= control['pos'] < (1 << 63))
                check('native finite canonical float32 pitch ' + label, type(control['pitch']) in (int, float)
                      and math.isfinite(control['pitch']) and f32(control['pitch']) == control['pitch'])
                if control['type'] == 'curve':
                    check('owned official Curve points equal raw tree ' + label, control['officialPoints'] == control['points']
                          and [control[k] for k in ('officialStatus', 'officialReleaseStatus', 'officialTag')]
                          == [0, 0, 0x1415c0e50])
                    for pair in control['points']:
                        check('complete finite Curve pair ' + label, isinstance(pair, list) and len(pair) == 2
                              and type(pair[0]) is int and -(1 << 63) <= pair[0] < (1 << 63)
                              and type(pair[1]) in (int, float) and math.isfinite(pair[1]) and f32(pair[1]) == pair[1])


def fixture_projection(snapshot, fixture, check):
    validate_controls(snapshot, check)
    for ti, track in enumerate(snapshot['tracks']):
        refs = [fixture['tracks'][ti]['mainRef'], *fixture['tracks'][ti]['groups']]
        check('complete local voice Ref count ' + str(ti), len(track['refs']) == len(refs))
        for ri, (ref, saved) in enumerate(zip(track['refs'], refs)):
            voice = saved['voice']
            fields = ('paramLoudness', 'paramTension', 'paramBreathiness', 'paramGender', 'paramToneShift', 'consonantStrength')
            bits = lambda value: struct.unpack('<I', struct.pack('<f', value))[0]
            expected = {'floatBits': [bits(voice[k]) if k in voice else 0x7fc00000 for k in fields]
                        + [bits(voice.get('choirSeatingSeparation', 0.7))], 'singers': voice.get('choirNumStems', 1),
                        'inherited': voice.get('vocalModeInherited', True), 'preset': voice.get('vocalModePreset', '')}
            check('independent saved local voice bits ' + str((ti, ri)), ref['voiceState'] == expected)
    project_file_projection(snapshot, fixture, check)


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    library = {g['uuid']: g for g in fixture['library']}
    source_id = fixture['tracks'][9]['groups'][0]['groupID']
    destination_id = fixture['tracks'][0]['groups'][0]['groupID']
    source, destination = library[source_id], library[destination_id]
    saved = source['pitchControls'][1]
    position, pitch = saved['pos'], f32(saved['pitch'])
    flat = saved['points']
    check('complete serialized coordinate pairs', len(flat) % 2 == 0)
    original_pairs = [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]
    selection = [0, 5, 207]
    supplied = [copy.deepcopy(original_pairs[i]) for i in selection]
    changed_pairs = [list(pair) for pair in sorted(dict(supplied).items())]
    check('independent distinct source/destination and complete Curve input', source_id != destination_id
          and len(source['pitchControls']) == 2 and saved['type'] == 'curve'
          and not destination['pitchControls'] and position == 120715483122
          and pitch == 55.8701171875 and len(original_pairs) == 208
          and [pair[0] for pair in changed_pairs] == [0, 8417291, 873541449]
          and [pair[1] for pair in changed_pairs] == [0.0, 0.0, f32(0.303058624267578)])
    aliases = lambda identifier: [(ti, ri) for ti, t in enumerate(baseline['tracks'])
                                  for ri, ref in enumerate(t['refs']) if ref['uuid'] == identifier]
    check('independent actual source/destination aliases', aliases(source_id) == [(9, 1)]
          and aliases(destination_id) == [(0, 1)])
    check('summary independently computed from file', run['curve_clone'] == {
        'sourceTrack': 9, 'sourceRef': 1, 'sourceControl': 1,
        'destinationTrack': 0, 'destinationRef': 1, 'destinationControl': 0,
        'sourceGroupUUID': source_id, 'groupUUID': destination_id, 'position': position,
        'pitch': pitch, 'selection': selection, 'inputPairs': supplied,
        'originalPoints': 208, 'changedPoints': 3, 'returnedIndex': 1, 'transactions': 2})
    check('exact ordered native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    original_objects = {c['object'] for t in baseline['tracks'] for ref in t['refs'] for c in ref['pitchControlsRaw']}
    for label, step in steps.items():
        query = queries[label]
        check(label + ' actual complete Control read and sample path', query.get('pitchControlsRead') is True
              and query['expectedPath'] == baseline['path'])
        check(label + ' no unrelated reader', not query.get('retakesRead') and not query.get('refRangesRead')
              and not query.get('libraryRead') and not query.get('playbackRead'))
        for phase in ('before', 'after'):
            value = step[phase]
            validate_controls(value, lambda name, ok: check(label + phase + ' ' + name, ok))
            if label != PREFIX + 'final':
                for ti, track in enumerate(baseline['tracks']):
                    for ri, ref in enumerate(track['refs']):
                        for ci, control in enumerate(ref['pitchControlsRaw']):
                            check(label + phase + ' all original Control objects stay allocated and unchanged ' + str((ti, ri, ci)),
                                  value['tracks'][ti]['refs'][ri]['pitchControlsRaw'][ci] == control)
    first = steps[PREFIX + 'attached']['after']['tracks'][0]['refs'][1]['pitchControlsRaw'][0]
    check('initial attached copy distinct from every live original Control', first['object'] not in original_objects)
    for suffix, action, count, cursor, present, edited in SPECIFICATIONS:
        label = PREFIX + suffix
        expected_file = copy.deepcopy(fixture)
        pairs = changed_pairs if edited else original_pairs
        expected = semantic(baseline)
        if present:
            # Runtime ID is absent from this reader, so it is deliberately not a file oracle.
            curve = {'type': 'curve', 'pos': position, 'pitch': pitch, 'points': copy.deepcopy(pairs)}
            saved_copy = copy.deepcopy(curve)
            saved_copy['points'] = [coordinate for pair in pairs for coordinate in pair]
            next(g for g in expected_file['library'] if g['uuid'] == destination_id)['pitchControls'] = [saved_copy]
            for track in expected['tracks']:
                for ref in track['refs']:
                    if ref['uuid'] == destination_id:
                        ref['pitchControlsRaw'] = [copy.deepcopy(curve)]
        value = steps[label]['after']
        fixture_projection(value, expected_file, lambda name, ok: check(label + ' ' + name, ok))
        actual = semantic(value)
        expected.pop('history')
        actual.pop('history')
        check(label + ' entire model with UUID-based copy changes only', actual == expected)
        check(label + ' actual native action and two transactions', queries[label]['action'] == action
              and [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' read-only native capture', semantic(steps[label]['before']) == semantic(value))
    raw = [copy.deepcopy(steps[PREFIX + suffix]['after']) for suffix in ('attached', 'wrapper-released')]
    for value in raw:
        value.pop('sessionActive', None)
    check('parent retains exact copy after initial wrapper release', raw[0] == raw[1])
    for previous, current in zip(('points-changed', 'undo-points', 'undo-add', 'redo-add', 'redo-points', 'undo-points-final'),
                                 ('undo-points', 'undo-add', 'redo-add', 'redo-points', 'undo-points-final', 'undo-add-final')):
        check(current + ' actual complete prior state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' native read preserves complete model/history', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    replay_calls(run, calls, baseline, source_id, destination_id, position, pitch, supplied, changed_pairs, check)


def replay_calls(run, calls, baseline, source_uuid, target_uuid, position, pitch, supplied, changed_pairs, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}
    offset, last_id = 0, 0

    def call(method, args=None, handle=None, error=None):
        nonlocal offset, last_id
        check('next actual Curve business request ' + method, offset < len(official))
        query, response = official[offset]
        offset += 1
        last_id = query['id']
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact actual Curve business request ' + str(offset), query['params'] == params)
        check('actual native Curve business result ' + str(offset), ('result' in response and 'error' not in response)
              if error is None else ('result' not in response and response.get('error', {}).get('code') == error))
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        result = call(method, args, handle)
        check('typed published Curve business owner ' + str(offset), isinstance(result, dict)
              and result.get('__type__') == kind and type(result.get('__handle__')) is int and result['__handle__'] > 0)
        return result['__handle__']

    def readback(receiver, small=False):
        actual_position = call('PitchControlCurve.getPosition', handle=receiver)
        actual_pitch = call('PitchControlCurve.getPitch', handle=receiver)
        check('independent official Curve position/pitch ' + str(offset), type(actual_position) is int
              and actual_position == position and type(actual_pitch) in (int, float) and actual_pitch == pitch)

        if small:
            check('independent small official Curve pairs ' + str(offset), call('PitchControlCurve.getPoints', handle=receiver) == changed_pairs)

    def immediate_free(token):
        next_calls = [(q, v) for q, v in calls if q['id'] > last_id]
        check('fresh Curve reader owner immediately released ' + str(last_id), bool(next_calls)
              and next_calls[0][0]['method'] == 'bridge.free' and next_calls[0][0]['params'] == {'handle': token}
              and next_calls[0][1].get('result') == {'freed': True})

    project = obj('getProject', kind='Project')
    source_track = obj('getTrack', [10], project, 'Track')
    source_ref = obj('getGroupReference', [2], source_track, 'NoteGroupReference')
    source_group = obj('getTarget', handle=source_ref, kind='NoteGroup')
    check('original file source Group official UUID', call('NoteGroup.getUUID', handle=source_group) == source_uuid)
    source_curve = obj('NoteGroup.getPitchControl', [2], source_group, 'PitchControlCurve')
    target_track = obj('getTrack', [1], project, 'Track')
    target_ref = obj('getGroupReference', [2], target_track, 'NoteGroupReference')
    target_group = obj('getTarget', handle=target_ref, kind='NoteGroup')
    check('original file destination Group official UUID', call('NoteGroup.getUUID', handle=target_group) == target_uuid)
    check('original official destination Control count', call('NoteGroup.getNumPitchControls', handle=target_group) == 0)

    def stage_reader(suffix, present, edited):
        check(suffix + ' native cursor between actual prior write/readback and fresh reads',
              last_id <= cursors[PREFIX + suffix] < official[offset][0]['id'])
        readback(source_curve)
        count = call('NoteGroup.getNumPitchControls', handle=target_group)
        check('official native history destination count', type(count) is int and count == int(present))
        if present:
            fresh = obj('NoteGroup.getPitchControl', [1], target_group, 'PitchControlCurve')
            readback(fresh, edited)
            immediate_free(fresh)

    readback(source_curve)
    clone = obj('PitchControlCurve.clone', handle=source_curve, kind='PitchControlCurve')
    readback(clone)
    check('first attach transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    result = call('NoteGroup.addPitchControl', [{'__handle__': clone}], target_group)
    check('addPitchControl actual INT32 Lua1', type(result) is int and result == 1)
    stage_reader('attached', True, False)
    stage_reader('wrapper-released', True, False)
    edit = obj('NoteGroup.getPitchControl', [1], target_group, 'PitchControlCurve')
    readback(edit)
    check('independent copy points transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('copy Curve points setter VOID', call('PitchControlCurve.setPoints', [supplied], edit) is None)
    stage_reader('points-changed', True, True)
    for suffix, action, count, cursor, present, edited in SPECIFICATIONS:
        if action in ('undo', 'redo'):
            stage_reader(suffix, present, edited)
    check('all actual Curve business calls independently consumed', offset == len(official))
    final_business = last_id
    permanent = {project, source_track, source_ref, source_group, source_curve, target_track, target_ref, target_group}
    check('eight original model owners retained across histories', len(permanent) == 8)
    active, states, errors = set(), {0: set()}, []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('published receiver alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:
                    check('nested Curve argument owner alive', arg['__handle__'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('fresh live wrapper owner', token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('successful actual Curve owner release', token in active and response.get('result') == {'freed': True})
            if token in permanent:
                check('original owners retained through all history readback', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful fixture/session support RPC', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('actual notification finish succeeds', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
        states[query['id']] = set(active)
    check('all Curve/model owners explicitly released', not active)
    check('all Curve clone business calls successful', errors == [])
    check('actual native RPC cursor ordering', all(type(n) is int and 0 <= n <= len(calls) for n in cursors.values())
          and list(cursors.values()) == sorted(cursors.values()))
    for suffix in ('initial', 'final'):
        check(suffix + ' native capture has no bridge owner', states[cursors[PREFIX + suffix]] == set())
    check('initial clone owner exists during attach capture', states[cursors[PREFIX + 'attached']] == permanent | {clone})
    check('clone owner gone before wrapper-release capture', states[cursors[PREFIX + 'wrapper-released']] == permanent)
    check('copy setter owner alive during actual points snapshot', states[cursors[PREFIX + 'points-changed']] == permanent | {edit})
    for suffix, action, *_ in SPECIFICATIONS:
        if action in ('undo', 'redo'):
            check(suffix + ' every copy reader/setter wrapper freed before native history', states[cursors[PREFIX + suffix]] == permanent)
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one exact clean native sample reopen after business owners released', len(opens) == 1
          and opens[0][0]['id'] > final_business and opens[0][0]['params'] == {'path': baseline['path']}
          and opens[0][1]['result'].get('status') == 'ok' and not states[opens[0][0]['id']])

def verify_shared(read, check, run, compiled):
    rows = read(STATIC_INDEX)['shared_closed_evidence']
    expected = {
        'point-clone/static-v1/index.json': None,
        'point-clone/live-v1/report.json': 'passed_point_clone',
        'point-clone/replay-v1/report.json': 'passed_point_clone_raw_evidence_replay',
        'retake-core/fixed-curve-live-v1/report.json': 'passed_curve_wire',
        'retake-core/fixed-curve-replay-v1/report.json': 'passed_curve_wire_raw_evidence_replay'}
    check('exact previously closed shared cases', len(rows) == len(expected)
          and {row['path'].removeprefix('captures/revalidation-20261020/'): row['status'] for row in rows} == expected)
    lives = {}
    replays = []
    for row in rows:
        path = ROOT / row['path']
        check('shared frozen report ' + row['path'], sha(path) == row['sha256'])
        value = read(path)
        if row['status'] is None:
            continue
        check('shared actual successful status ' + row['path'], value['status'] == row['status'])
        if 'sources' in value:
            check('shared live fully restored without pending completion', value['restored'] is True
                  and value['pending_remote_completion'] is False)
            prior = {path: digest for path, digest in value['sources'].items()
                     if path.startswith(('sdk/', 'adapter/')) and path != 'sdk/backend/live/sv_layout.h'}
            check('shared live applicable to same frozen product implementation', bool(prior)
                  and all(compiled.get(path) == digest and sha(ROOT / path) == digest
                          for path, digest in prior.items()))
            owners = [read(item['path']) for item in value['inputs']
                      if read(item['path']).get('status') == 'deployed_and_open_readback_passed']
            check('shared same frozen deployment DLL', len(owners) == 1
                  and owners[0]['installed_after_sha256'] == next(
                      read(item['path'])['installed_after_sha256'] for item in run['inputs']
                      if read(item['path']).get('status') == 'deployed_and_open_readback_passed'))
            lives[str(path.resolve())] = row['sha256']
        else:
            check('shared independent replay has no failed checks', bool(value['checks'])
                  and all(item['passed'] for item in value['checks']))
            replays.append(value)
    check('shared replays retain exact applicable live reports', len(lives) == len(replays) == 2
          and all(any(replay['inputs'].get(path) == digest for replay in replays)
                  for path, digest in lives.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_curve_clone.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing 208-pair Curve clone attaches to an empty library Group, then changes only copy points to three saved float32 pairs in a second transaction.',
        'Runtime scope covers captured Control data, initial distinct storage, unchanged source controls and two transactions. Control IDs are not captured and remain static-only. No runtime Control ID, tree-node address, arbitrary history path, stale pointer or audio claim.']}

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
        check('complete successful frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0
                  and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category, all(sha(args.build_report.parent / category / row['path'])
                  == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored workflow', run['status'] == 'passed_curve_clone'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict)
                  and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict) and 'features' in value and 'outputs' in value]
        check('one actual deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL from frozen product build', sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll')
              == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        projected = 'diagnostic_layout' in run
        if projected:
            verify_diagnostic_layout(run['diagnostic_layout'], build, helper, run, check)
        check('executed product sources match frozen build', bool(product) and all(
            compiled.get(path) == digest for path, digest in product.items()
            if not (projected and path == 'sdk/backend/live/sv_layout.h')))
        for row in build['sources']:
            path = row['path']
            if path.startswith(('sdk/', 'adapter/')) and not path.startswith(('sdk/tests/', 'adapter/tests/')):
                if projected and path == 'sdk/backend/live/sv_layout.h':
                    continue
                check('complete unchanged product source ' + path, sha(ROOT / path) == row['sha256'])
        check('four unchanged product artifacts', {row['path'] for row in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
            and all(sha(ROOT / row['path']) == row['sha256'] for row in build['outputs']))
        tools = {'tools/probe_sdk_product.py': 'tool.py',
                 'tools/exercise_curve_clone.py': 'exercise_curve_clone.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py',
                 'tools/probe_pitch_control_collections.py': 'probe_pitch_control_collections.py',
                 'tools/probe_track_retention.py': 'probe_track_retention.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and set(helper['features']) == {'automation', 'timeaxis', 'pitch-controls-read'} and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                  for row in helper['sources'] + helper['outputs']))
        check('reused helper frozen sources equal current diagnostic inputs', all(
            sha(ROOT / row['path']) == row['sha256'] for row in helper['sources']))
        check('original and test-copy files unchanged', all(
            sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        required = verify_static(read, check, image)
        verify_shared(read, check, run, compiled)
        queries = {}
        check('unique native labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        for row in run['steps']:
            label = row['label']
            check(label + ' actual request/output hashes', sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            query = queries[label] = read(row['request'])
            observed = {item['address']: item['hex'] for item in query['ranges']}
            check(label + ' whole selected static gates are loaded', all(
                observed.get(address) == raw for address, raw in required.items()))
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps[PREFIX + 'initial']['after'], steps[PREFIX + 'final']['after']
        check('exact sample test-copy path', baseline['path'] == owner['fixture']['copy'])
        fixture_projection(baseline, fixture, check)
        fixture_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'}
                   for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('entire captured model restored and final inactive', content(semantic(baseline))
              == content(semantic(final)) and final['sessionActive'] is False
              and all([state['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
                  == [0, 0, False] for state in (baseline, final)))
        calls = []
        for index, row in enumerate(run['calls'], 1):
            query, response = row['request'], json.loads(row['response'])
            check('actual raw RPC envelope ' + str(index), row['http_status'] == 200
                  and query['id'] == response['id'] == index and response.get('jsonrpc') == '2.0'
                  and (('result' in response) != ('error' in response)))
            calls.append((query, response))
        statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
        check('actual final session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(run, steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_curve_clone_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
