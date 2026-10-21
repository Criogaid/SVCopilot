"""Clone one attached Point into an empty Group and edit its independent pitch."""
import copy
import json
from pathlib import Path
import struct

from probe_factory_arities import file_projection as fixture_projection
from probe_pitch_control_collections import semantic


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    source_ti, source_ri, source_ci = 6, 9, 0
    target_ti, target_ri, target_ci = 0, 1, 0
    library = {g['uuid']: g for g in fixture['library']}
    source_uuid = fixture['tracks'][source_ti]['groups'][source_ri - 1]['groupID']
    target_uuid = fixture['tracks'][target_ti]['groups'][target_ri - 1]['groupID']
    same('Point clone source Group UUID', source_uuid, 'ea2a218e-b607-4f40-857c-70dcacbce934')
    same('Point clone destination Group UUID', target_uuid, '56a3c470-ed6b-4797-aa5c-ae21aa352877')
    original = library[source_uuid]['pitchControls'][source_ci]
    same('Point clone fixed source type', original['type'], 'point')
    same('Point clone empty destination', library[target_uuid]['pitchControls'], [])
    f32 = lambda value: struct.unpack('<f', struct.pack('<f', value))[0]
    pitch = f32(original['pitch'])
    changed = f32(pitch + 1)
    check('Point clone pitch actually changes', changed != pitch)
    same('Point clone initial clean history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    original_objects = {(ti, ri): [pc['object'] for pc in ref['pitchControlsRaw']]
                        for ti, track in enumerate(baseline['tracks'])
                        for ri, ref in enumerate(track['refs'])}
    all_original_objects = {address for row in original_objects.values() for address in row}
    project = obj('getProject')
    source_track = obj('getTrack', project, [source_ti + 1])
    source_ref = obj('getGroupReference', source_track, [source_ri + 1])
    source_group = obj('getTarget', source_ref)
    same('Point clone official source Group', bridge('NoteGroup.getUUID', source_group), source_uuid)
    source_point = obj('NoteGroup.getPitchControl', source_group, [source_ci + 1])
    target_track = obj('getTrack', project, [target_ti + 1])
    target_ref = obj('getGroupReference', target_track, [target_ri + 1])
    target_group = obj('getTarget', target_ref)
    same('Point clone official destination Group', bridge('NoteGroup.getUUID', target_group), target_uuid)
    same('Point clone official empty destination', bridge('NoteGroup.getNumPitchControls', target_group), 0)

    def free(token):
        same('Point clone release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def readback(label, token, expected):
        same(label + ' official Point position', bridge('PitchControlPoint.getPosition', token), original['pos'])
        same(label + ' official Point pitch', bridge('PitchControlPoint.getPitch', token), expected)

    def state(label, count, cursor, present, edited=False, action='read'):
        step = native(label, action)
        expected_file = copy.deepcopy(fixture)
        copied = {'type': 'point', 'pos': original['pos'], 'pitch': changed if edited else pitch}
        if present:
            next(g for g in expected_file['library'] if g['uuid'] == target_uuid)['pitchControls'].append(copy.deepcopy(copied))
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
        readback(label + ' unchanged source', source_point, pitch)
        same(label + ' official destination count', bridge('NoteGroup.getNumPitchControls', target_group), int(present))
        if present:
            fresh = obj('NoteGroup.getPitchControl', target_group, [1])
            readback(label + ' fresh copy', fresh, changed if edited else pitch)
            free(fresh)
        return step

    readback('Point clone source', source_point, pitch)
    bridge('NoteGroup.addPitchControl', target_group, [{'__handle__': source_point}], -32005)
    state('point-clone-refused', 0, 0, False)
    clone = obj('PitchControlPoint.clone', source_point)
    readback('Point clone detached copy', clone, pitch)
    same('Point clone attach transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Point clone first Lua insertion index', bridge('NoteGroup.addPitchControl', target_group, [{'__handle__': clone}]), 1)
    attached = state('point-clone-attached', 1, 1, True)
    free(clone)
    released = state('point-clone-wrapper-released', 1, 1, True)
    before, after = copy.deepcopy(attached['after']), copy.deepcopy(released['after'])
    before.pop('sessionActive', None); after.pop('sessionActive', None)
    same('Point clone releasing initial wrapper preserves complete raw model', after, before)
    current = obj('NoteGroup.getPitchControl', target_group, [1])
    readback('Point clone reacquired independent copy', current, pitch)
    same('Point clone pitch transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Point clone pitch setter VOID', bridge('PitchControlPoint.setPitch', current, [changed]), None)
    state('point-clone-pitch-changed', 2, 2, True, True)
    free(current)
    for label, action, cursor, present, edited in (
            ('point-clone-undo-pitch', 'undo', 1, True, False),
            ('point-clone-undo-add', 'undo', 0, False, False),
            ('point-clone-redo-add', 'redo', 1, True, False),
            ('point-clone-redo-pitch', 'redo', 2, True, True),
            ('point-clone-undo-pitch-final', 'undo', 1, True, False),
            ('point-clone-undo-add-final', 'undo', 0, False, False)):
        state(label, 2, cursor, present, edited, action)
    return {'sourceTrack': source_ti, 'sourceRef': source_ri, 'sourceControl': source_ci,
            'destinationTrack': target_ti, 'destinationRef': target_ri, 'destinationControl': target_ci,
            'sourceGroupUUID': source_uuid, 'groupUUID': target_uuid, 'position': original['pos'],
            'originalPitch': pitch, 'changedPitch': changed, 'returnedIndex': 1, 'transactions': 2}
