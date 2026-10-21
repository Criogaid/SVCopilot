"""Exercise the official two-field Note time setter through the ordinary bridge."""
import copy
import json
from pathlib import Path


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups'])
                  if library[ref['groupID']]['notes']]
    check('time range saved nonempty group', bool(candidates))
    ti, ri, group = candidates[0]
    saved = group['notes'][0]
    original = [saved['onset'], saved['duration']]
    changed = [original[0] + 1, original[1] - 2]
    check('time range positive changed duration', changed[1] > 0)
    check('time range no integer overflow', all(0 <= value < (1 << 63)
          for value in (*original, *changed, sum(original), sum(changed))))
    if len(group['notes']) > 1:
        check('time range retains note ordering', changed[0] < group['notes'][1]['onset'])
    same('time range saved group UUID', baseline['tracks'][ti]['refs'][ri]['uuid'], group['uuid'])
    same('time range initial history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    target = obj('getTarget', ref)
    same('time range official group UUID', bridge('getUUID', target), group['uuid'])
    same('time range official note count', bridge('getNumNotes', target), len(group['notes']))
    note = obj('getNote', target, [1])

    def readback(label, token, values):
        same(label + ' onset', bridge('getOnset', token), values[0])
        same(label + ' duration', bridge('getDuration', token), values[1])
        same(label + ' end', bridge('getEnd', token), sum(values))

    def state(label, count, cursor, values, action='read'):
        step = native(label, action)
        expected = semantic(baseline)
        for item in expected['tracks']:
            for entry in item['refs']:
                if entry['uuid'] == group['uuid']:
                    entry['notes'][0]['onset'], entry['notes'][0]['duration'] = values
        actual = semantic(step['after'])
        expected.pop('history')
        actual.pop('history')
        same(label + ' complete captured model', actual, expected)
        same(label + ' actual history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        if action == 'read':
            same(label + ' capture preserves model/history', semantic(step['before']), semantic(step['after']))
        return step

    readback('time range original', note, original)
    bridge('Note.setTimeRange', note, [original[0] + 17, 0], -32005)
    readback('time range after duration refusal', note, original)
    refused = state('note-time-range-refused', 0, 0, original)
    same('time range refusal preserves complete model/history', semantic(refused['after']), semantic(baseline))
    same('time range transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('time range setter VOID', bridge('Note.setTimeRange', note, changed), None)
    for label, action, cursor, values in (
            ('note-time-range-changed', 'read', 1, changed),
            ('note-time-range-undo', 'undo', 0, original),
            ('note-time-range-redo', 'redo', 1, changed),
            ('note-time-range-undo-final', 'undo', 0, original)):
        state(label, 1, cursor, values, action)
        # Undo may replace children: resolve the current Note rather than relying
        # on a wrapper acquired before history changed the document.
        current = obj('getNote', target, [1])
        readback(label + ' current wrapper', current, values)
    return {'track': ti, 'ref': ri, 'note': 0, 'groupUUID': group['uuid'],
            'original': original, 'changed': changed, 'transactions': 1}
