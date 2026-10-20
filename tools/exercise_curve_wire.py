"""Exercise an owned nested bridge array through the official curve setter."""
import copy
import json
from pathlib import Path
import struct

from probe_pitch_control_collections import semantic


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, ci, library[ref['groupID']], control)
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups'])
                  for ci, control in enumerate(library[ref['groupID']]['pitchControls'])
                  if control['type'] == 'curve']
    same('curve wire unique saved curve', len(candidates), 1)
    ti, ri, ci, saved_group, saved_curve = candidates[0]
    flat = saved_curve['points']
    same('curve wire admitted saved point count', len(flat), 416)
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    original = [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]
    selection = [207, 0, 5, 0]
    supplied = [copy.deepcopy(original[index]) for index in selection]
    changed = [list(pair) for pair in sorted(dict(supplied).items())]
    same('curve wire selected sorted deduplicated count', len(changed), 3)
    check('curve wire actually changes', original != changed)
    same('curve wire initial history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])

    def official_points(label, value):
        for track in value['tracks']:
            for ref in track['refs']:
                for control in ref['pitchControlsRaw']:
                    if control['type'] == 'curve':
                        same(label + ' full native official points', control['officialPoints'], control['points'])
                        same(label + ' native owned result',
                             [control[key] for key in ('officialStatus', 'officialReleaseStatus', 'officialTag')],
                             [0, 0, 0x1415C0E50])

    official_points('curve wire baseline', baseline)
    same('curve wire file/raw original full curve',
         baseline['tracks'][ti]['refs'][ri]['pitchControlsRaw'][ci]['points'], original)
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    group = obj('getTarget', ref)
    same('curve wire official group UUID', bridge('getUUID', group), saved_group['uuid'])
    same('curve wire official saved control count', bridge('getNumPitchControls', group), len(saved_group['pitchControls']))
    curve = obj('getPitchControl', group, [ci + 1])

    def state(label, count, cursor, changed_points=False, action='read'):
        step = native(label, action, structured={'pitchControlsRead': True})
        for key in ('before', 'after'):
            official_points(label + ' ' + key, step[key])
        expected = semantic(baseline)
        if changed_points:
            for item in expected['tracks']:
                for entry in item['refs']:
                    if entry['uuid'] == saved_group['uuid']:
                        entry['pitchControlsRaw'][ci]['points'] = copy.deepcopy(changed)
        actual = semantic(step['after'])
        expected.pop('history')
        actual.pop('history')
        same(label + ' complete captured model', actual, expected)
        same(label + ' actual history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        if action == 'read':
            same(label + ' read itself preserves model/history', semantic(step['before']), semantic(step['after']))
        return step

    invalid = [copy.deepcopy(original[0]), [original[5][0], {'__handle__': 2147483647}]]
    bridge('PitchControlCurve.setPoints', curve, [invalid], -32602)
    same('curve wire normal getter after nested refusal', bridge('getNumPitchControls', group), len(saved_group['pitchControls']))
    refused = state('curve-wire-refused', 0, 0)
    same('curve wire refused entire captured model/history', semantic(refused['after']), semantic(baseline))
    same('curve wire official new transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('curve wire official setter VOID', bridge('PitchControlCurve.setPoints', curve, [supplied]), None)
    same('curve wire small bridge result', bridge('getPoints', curve), changed)
    state('curve-wire-changed', 1, 1, True)
    state('curve-wire-undo', 1, 0, action='undo')
    state('curve-wire-redo', 1, 1, True, 'redo')
    # Undo may replace the child object. Reacquire its current wrapper rather
    # than making this data-transport exercise a weak-wrapper lifetime test.
    redone_curve = obj('getPitchControl', group, [ci + 1])
    same('curve wire reacquired redo bridge points', bridge('getPoints', redone_curve), changed)
    state('curve-wire-undo-final', 1, 0, action='undo')
    return {'track': ti, 'ref': ri, 'controlIndex': ci, 'groupUUID': saved_group['uuid'],
            'selection': selection, 'inputPairs': supplied, 'originalPoints': len(original),
            'changedPoints': len(changed), 'transactions': 1}
