"""Exercise an existing Ref's clip bounds, independently of its time offset."""
import copy
import json
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def fixture_projection(snapshot, fixture, check):
    value = copy.deepcopy(snapshot)
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        refs = [saved['mainRef'], *saved['groups']]
        check('ref range saved reference count ' + str(ti), len(track['refs']) == len(refs))
        for ri, ref in enumerate(track['refs']):
            raw = ref.pop('timeRangeRaw')
            check('ref range signed64 file bounds ' + str((ti, ri)),
                  len(raw) == 2 and all(type(item) is int and -(1 << 63) <= item < (1 << 63)
                                        for item in raw)
                  and raw == [refs[ri]['blickAbsoluteBegin'], refs[ri]['blickAbsoluteEnd']])
    project_file_projection(value, fixture, check)


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    ti, ri = 6, 5
    saved = fixture['tracks'][ti]['groups'][ri - 1]
    original = [saved['blickAbsoluteBegin'], saved['blickAbsoluteEnd']]
    delta = (original[1] - original[0]) // 96
    changed = [original[0] + delta, original[1] - delta]
    check('ref range explicit positive bounds with nonzero offset',
          0 <= original[0] < changed[0] < changed[1] < original[1] < (1 << 63)
          and saved['blickOffset'] != 0)
    ordered = fixture['tracks'][ti]['groups']
    check('ref range preserves reference order',
          ordered[ri - 2]['blickAbsoluteBegin'] < changed[0] < ordered[ri]['blickAbsoluteBegin'])
    same('ref range file target and offset',
         [baseline['tracks'][ti]['refs'][ri]['uuid'], baseline['tracks'][ti]['refs'][ri]['offset']],
         [saved['groupID'], saved['blickOffset']])
    same('ref range baseline clean history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    target = obj('getTarget', ref)
    same('ref range official target UUID', bridge('getUUID', target), saved['groupID'])

    def readback(label, token, bounds):
        same(label + ' onset', bridge('getOnset', token), bounds[0])
        same(label + ' duration', bridge('getDuration', token), bounds[1] - bounds[0])
        same(label + ' end', bridge('getEnd', token), bounds[1])
        same(label + ' independent time offset', bridge('getTimeOffset', token), saved['blickOffset'])

    def state(label, count, cursor, bounds, action='read'):
        step = native(label, action)
        expected = semantic(baseline)
        expected['tracks'][ti]['refs'][ri]['timeRangeRaw'] = list(bounds)
        actual = semantic(step['after'])
        expected.pop('history')
        actual.pop('history')
        same(label + ' complete captured model and raw bounds', actual, expected)
        same(label + ' actual history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        if action == 'read':
            same(label + ' capture preserves state', semantic(step['before']), semantic(step['after']))
        return step

    readback('ref range original', ref, original)
    bridge('NoteGroupReference.setTimeRange', ref, [original[0] + 17, 0], -32005)
    readback('ref range after refusal', ref, original)
    refused = state('ref-time-range-refused', 0, 0, original)
    same('ref range refusal preserves all state', semantic(refused['after']), semantic(baseline))
    same('ref range transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('ref range setter VOID', bridge('NoteGroupReference.setTimeRange', ref,
                                       [changed[0], changed[1] - changed[0]]), None)
    for label, action, cursor, bounds in (
            ('ref-time-range-changed', 'read', 1, changed),
            ('ref-time-range-undo', 'undo', 0, original),
            ('ref-time-range-redo', 'redo', 1, changed),
            ('ref-time-range-undo-final', 'undo', 0, original)):
        state(label, 1, cursor, bounds, action)
        current = obj('getGroupReference', track, [ri + 1])
        readback(label + ' current reference', current, bounds)
    return {'track': ti, 'ref': ri, 'referenceUUID': saved['uuid'], 'groupUUID': saved['groupID'],
            'offset': saved['blickOffset'], 'original': original, 'changed': changed, 'transactions': 1}
