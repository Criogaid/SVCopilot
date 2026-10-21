"""Clone a complete Curve, then replace only the copy with three saved pairs."""
import copy
import json
from pathlib import Path
import struct

from probe_factory_arities import file_projection as fixture_projection
from probe_pitch_control_collections import semantic


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    source_ti, source_ri, source_ci = 9, 1, 1
    target_ti, target_ri, target_ci = 0, 1, 0
    library = {g['uuid']: g for g in fixture['library']}
    source_uuid = fixture['tracks'][source_ti]['groups'][source_ri - 1]['groupID']
    target_uuid = fixture['tracks'][target_ti]['groups'][target_ri - 1]['groupID']
    same('Curve clone source Group UUID', source_uuid, '6c9b52ac-793e-41c3-91f3-65841d485a9f')
    same('Curve clone destination Group UUID', target_uuid, '56a3c470-ed6b-4797-aa5c-ae21aa352877')
    for identifier in (source_uuid, target_uuid):
        same('Curve clone fixture single Ref alias ' + identifier,
             sum(ref['groupID'] == identifier for track in fixture['tracks']
                 for ref in [track['mainRef'], *track['groups']]), 1)
    original = library[source_uuid]['pitchControls'][source_ci]
    same('Curve clone fixed source type', original['type'], 'curve')
    same('Curve clone empty destination', library[target_uuid]['pitchControls'], [])
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    pitch = f32(original['pitch'])
    flat = original['points']
    original_pairs = [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]
    same('Curve clone complete saved pair count', len(original_pairs), 208)
    selection = [0, 5, 207]
    supplied = [copy.deepcopy(original_pairs[index]) for index in selection]
    changed = [list(pair) for pair in sorted(dict(supplied).items())]
    same('Curve clone three sorted unique pairs', len(changed), 3)
    same('Curve clone initial clean history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    original_objects = {(ti, ri): [pc['object'] for pc in ref['pitchControlsRaw']]
                        for ti, track in enumerate(baseline['tracks'])
                        for ri, ref in enumerate(track['refs'])}
    all_original_objects = {address for row in original_objects.values() for address in row}
    def typed_curve(method, handle=None, values=None):
        result = bridge(method, handle, values)
        same('Curve clone actual published class', result['__type__'], 'PitchControlCurve')
        handles.append(result['__handle__'])
        return result['__handle__']

    project = obj('getProject')
    source_track = obj('getTrack', project, [source_ti + 1])
    source_ref = obj('getGroupReference', source_track, [source_ri + 1])
    source_group = obj('getTarget', source_ref)
    same('Curve clone official source Group', bridge('NoteGroup.getUUID', source_group), source_uuid)
    source_curve = typed_curve('NoteGroup.getPitchControl', source_group, [source_ci + 1])
    target_track = obj('getTrack', project, [target_ti + 1])
    target_ref = obj('getGroupReference', target_track, [target_ri + 1])
    target_group = obj('getTarget', target_ref)
    same('Curve clone official destination Group', bridge('NoteGroup.getUUID', target_group), target_uuid)
    same('Curve clone official empty destination', bridge('NoteGroup.getNumPitchControls', target_group), 0)

    def free(token):
        same('Curve clone release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def readback(label, token, small=False):
        same(label + ' official Curve position', bridge('PitchControlCurve.getPosition', token), original['pos'])
        same(label + ' official Curve pitch', bridge('PitchControlCurve.getPitch', token), pitch)
        if small:same(label + ' official small Curve points', bridge('PitchControlCurve.getPoints', token), changed)

    def state(label, count, cursor, present, edited=False, action='read'):
        step = native(label, action)
        expected_file = copy.deepcopy(fixture)
        copied = {'type': 'curve', 'pos': original['pos'], 'pitch': pitch,
                  'points': copy.deepcopy(changed if edited else original_pairs)}
        if present:
            saved_copy = copy.deepcopy(copied)
            saved_copy['points'] = [coordinate for pair in saved_copy['points'] for coordinate in pair]
            next(g for g in expected_file['library'] if g['uuid'] == target_uuid)['pitchControls'].append(saved_copy)
        for key in ('before', 'after'):
            # Full original Point/Curve identity stays stable. Only the new
            # child may be replaced by its own undo actions.
            for ti, track in enumerate(step[key]['tracks']):
                for ri, ref in enumerate(track['refs']):
                    addresses = original_objects[(ti, ri)]
                    same(label + ' original raw Control owners ' + str((key, ti, ri)),
                         [pc['object'] for pc in ref['pitchControlsRaw'][:len(addresses)]], addresses)
                    for control in ref['pitchControlsRaw']:
                        if control['type'] == 'curve':
                            same(label + ' complete owned official Curve points ' + key,
                                 control['officialPoints'], control['points'])
                            same(label + ' owned official Curve result ' + key,
                                 [control[k] for k in ('officialStatus', 'officialReleaseStatus', 'officialTag')],
                                 [0, 0, 0x1415C0E50])
        fixture_projection(step['after'], expected_file, check)
        expected = semantic(baseline)
        if present:
            for track in expected['tracks']:
                for ref in track['refs']:
                    if ref['uuid'] == target_uuid:ref['pitchControlsRaw'].append(copy.deepcopy(copied))
            for track in step['after']['tracks']:
                for ref in track['refs']:
                    if ref['uuid'] == target_uuid:
                        check(label + ' copy has independent native object',
                              ref['pitchControlsRaw'][0]['object'] not in all_original_objects
                              and ref['pitchControlsRaw'][0]['object'] != 0)
        actual = semantic(step['after'])
        expected.pop('history'); actual.pop('history')
        same(label + ' complete captured model', actual, expected)
        same(label + ' two-transaction history',
             [step['after']['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [count, cursor, bool(cursor)])
        if action == 'read':same(label + ' capture read-only', semantic(step['before']), semantic(step['after']))
        readback(label + ' unchanged source', source_curve)
        same(label + ' official destination count', bridge('NoteGroup.getNumPitchControls', target_group), int(present))
        if present:
            fresh = typed_curve('NoteGroup.getPitchControl', target_group, [1])
            readback(label + ' fresh copy', fresh, edited)
            free(fresh)
        return step

    readback('Curve clone source', source_curve)
    clone = typed_curve('PitchControlCurve.clone', source_curve)
    readback('Curve clone detached copy', clone)
    same('Curve clone attach transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Curve clone first Lua insertion index', bridge('NoteGroup.addPitchControl', target_group, [{'__handle__': clone}]), 1)
    attached = state('curve-clone-attached', 1, 1, True)
    free(clone)
    released = state('curve-clone-wrapper-released', 1, 1, True)
    before, after = copy.deepcopy(attached['after']), copy.deepcopy(released['after'])
    before.pop('sessionActive', None); after.pop('sessionActive', None)
    same('Curve clone releasing initial wrapper preserves complete raw model', after, before)
    current = typed_curve('NoteGroup.getPitchControl', target_group, [1])
    readback('Curve clone reacquired independent copy', current)
    same('Curve clone points transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Curve clone points setter VOID', bridge('PitchControlCurve.setPoints', current, [supplied]), None)
    state('curve-clone-points-changed', 2, 2, True, True)
    free(current)
    for label, action, cursor, present, edited in (
            ('curve-clone-undo-points', 'undo', 1, True, False),
            ('curve-clone-undo-add', 'undo', 0, False, False),
            ('curve-clone-redo-add', 'redo', 1, True, False),
            ('curve-clone-redo-points', 'redo', 2, True, True),
            ('curve-clone-undo-points-final', 'undo', 1, True, False),
            ('curve-clone-undo-add-final', 'undo', 0, False, False)):
        state(label, 2, cursor, present, edited, action)
    return {'sourceTrack': source_ti, 'sourceRef': source_ri, 'sourceControl': source_ci,
            'destinationTrack': target_ti, 'destinationRef': target_ri, 'destinationControl': target_ci,
            'sourceGroupUUID': source_uuid, 'groupUUID': target_uuid, 'position': original['pos'],
            'pitch': pitch, 'selection': selection, 'inputPairs': supplied,
            'originalPoints': len(original_pairs), 'changedPoints': len(changed),
            'returnedIndex': 1, 'transactions': 2}
