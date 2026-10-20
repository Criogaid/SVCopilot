"""Actual bridge FX dictionary changes and officially non-undoable scale writes."""
import copy
import json
from pathlib import Path
import struct


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    tracks = baseline['tracks']
    candidates = [(ti, ri, ref) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ri and ref['notes']]
    check('structured writes fixture has existing nonempty group', bool(candidates))
    ti, ri, selected = candidates[0]
    saved_group = next(group for group in fixture['library'] if group['uuid'] == selected['uuid'])
    original_scale = saved_group.get('musicalScale', {'type': 'Major', 'root': 'C'})
    original_pair = {key: selected['musicalScaleRaw'][key] for key in ('type', 'root')}
    new_scale = {'type': 'Dorian', 'root': 'F#'}
    check('structured scale actually changes', original_scale != new_scale)
    same('structured writes clean initial history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])

    def stored(value):
        if isinstance(value, dict):
            return {key: stored(item) for key, item in value.items()}
        if isinstance(value, list):
            return [stored(item) for item in value]
        if isinstance(value, float):
            return struct.unpack('<f', struct.pack('<f', value))[0]
        return value

    original_fx = stored(fixture['tracks'][0]['mixer']['fxParams'])
    changed_fx = copy.deepcopy(original_fx)
    changed_fx['postRoomEq']['filters'][0]['gain'] = 3.0
    changed_fx['reverb'].update(enabled=True, type='hall', dryWetRatio=0.25)
    check('structured FX actually changes', original_fx != changed_fx)
    # Official setter schema differs from getter/file: eq, numbered filters,
    # integer type and dryWet. The public C v2 owner uses the same schema.
    fx_input = {'eq': {'filters': {'1': {'gain': 3.0}}},
                'reverb': {'enabled': True, 'type': 1, 'dryWet': 0.25}}
    project = obj('getProject')
    fx_track = obj('getTrack', project, [1])
    mixer = obj('getMixer', fx_track)
    track = fx_track if ti == 0 else obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    group = obj('getTarget', ref)
    same('structured writes saved group UUID', bridge('getUUID', group), selected['uuid'])
    same('structured writes original scale', bridge('getScale', group), original_scale)
    same('structured writes original FX', bridge('getFxParams', mixer), original_fx)

    def state(label, count, cursor, fx_changed=False, scale_changed=False, action='read'):
        step = native(label, action, structured={'groupScaleRead': True})
        expected = copy.deepcopy(tracks)
        if fx_changed:
            for index, value in ((7, 3.0), (21, True), (22, 1), (25, 0.25)):
                expected[0]['mixer']['fxValues'][index] = value
        for item in expected:
            for entry in item['refs']:
                if entry['uuid'] == selected['uuid']:
                    entry['musicalScaleRaw'].update({'type': 8, 'root': 6} if scale_changed else original_pair)
        value = step['after']
        same(label + ' all captured tracks', value['tracks'], expected)
        for key in ('path', 'timeaxis', 'current'):
            same(label + ' unchanged ' + key, value[key], baseline[key])
        same(label + ' automation presence', 'automation' in value, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' automation unchanged', value['automation'], baseline['automation'])
        same(label + ' actual history',
             [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [count, cursor, bool(cursor)])
        return value

    invalid = {'room': {'size': 16}, 'eq': {'filters': {'1': {'gain': {'__handle__': 2147483647}}}}}
    bridge('TrackMixer.setFxParams', mixer, [invalid], -32602)
    same('structured invalid tree keeps normal getter usable', bridge('getFxParams', mixer), original_fx)
    state('structured-refused', 0, 0)
    same('structured FX setter VOID', bridge('TrackMixer.setFxParams', mixer, [fx_input]), None)
    same('structured FX actual official readback', bridge('getFxParams', mixer), changed_fx)
    state('structured-fx-changed', 1, 1, fx_changed=True)
    same('structured scale setter VOID', bridge('NoteGroup.setScale', group, [new_scale]), None)
    same('structured scale actual official readback', bridge('getScale', group), new_scale)
    state('structured-scale-changed', 1, 1, fx_changed=True, scale_changed=True)
    for label, action, cursor in (
        ('structured-fx-undo', 'undo', 0), ('structured-fx-redo', 'redo', 1),
        ('structured-fx-undo-final', 'undo', 0),
    ):
        state(label, 1, cursor, fx_changed=bool(cursor), scale_changed=True, action=action)
        same(label + ' official FX', bridge('getFxParams', mixer), changed_fx if cursor else original_fx)
        same(label + ' official nonundo scale persists', bridge('getScale', group), new_scale)
    same('structured explicit scale restore VOID', bridge('NoteGroup.setScale', group, [original_scale]), None)
    same('structured scale restored readback', bridge('getScale', group), original_scale)
    state('structured-scale-restored', 1, 0)
    return {'track': ti, 'ref': ri, 'groupUUID': selected['uuid'], 'fxTransactions': 1,
            'scaleUndoable': False, 'scaleExplicitlyRestored': True}
