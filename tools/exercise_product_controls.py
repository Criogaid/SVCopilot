"""Representative live product reads and controls, using controller-owned I/O."""
import copy
import math
import struct


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    def typed(method, kind, handle=None, values=None):
        value = bridge(method, handle, values)
        same('typed product owner', value['__type__'], kind)
        token = value['__handle__']
        if token not in handles:
            handles.append(token)
        return token

    def finish():
        if rpc('session.status')['active']:
            same('product notifications finish', rpc('session.finish')['ok'], True)
        same('product session finished', rpc('session.status')['active'], False)

    def model(label, state, tracks=None):
        same(label + ' tracks', state['tracks'], baseline['tracks'] if tracks is None else tracks)
        for key in ('timeaxis', 'automation', 'path'):
            if key in baseline:
                same(label + ' ' + key, state[key], baseline[key])

    def mixer_model(label, state, gain, pan, mix):
        expected = copy.deepcopy(baseline['tracks'])
        actual_gain = state['tracks'][0]['mixer']['gainDecibel']
        check(label + ' native gain', math.isfinite(actual_gain) and abs(actual_gain - gain) <= 1e-12)
        # Only the measured gain may differ by the verified coefficient/dB
        # roundtrip. Every other model and complete FX field is exact.
        expected[0]['mixer']['gainDecibel'] = actual_gain
        expected[0]['mixer']['pan'] = pan
        expected[0]['mixer']['fxValues'][-1] = mix
        model(label, state, expected)

    def history(action, count=1):
        key = 'undone' if action == 'undo' else 'redone'
        for _ in range(count):
            same('actual ' + action + ' result', rpc('sv_' + action), {'status': 'ok', key: True})

    def stopped_head(label, state, seconds):
        playback = state['playbackRead']
        same(label + ' native status', playback['sdkStatus'], 0)
        head = struct.unpack('<d', struct.pack('<Q', playback['sdkHeadBits']))[0]
        same(label + ' native seconds', head, seconds)

    tracks = baseline['tracks']
    check('product fixture has navigation and Unicode-name targets', len(tracks) > 1 and len(tracks[0]['refs']) > 2)
    selected_ref = tracks[0]['refs'][2]
    check('product reference has nonzero offset and notes', selected_ref['offset'] != 0 and bool(selected_ref['notes']))
    same('product begins with empty history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    same('empty undo reports native false', rpc('sv_undo'), {'status': 'ok', 'undone': False})
    same('empty redo reports native false', rpc('sv_redo'), {'status': 'ok', 'redone': False})

    project = typed('getProject', 'Project')
    editor = typed('getMainEditor', 'MainEditorView')
    old_track = typed('getCurrentTrack', 'Track', editor)
    old_group = typed('getCurrentGroup', 'NoteGroupReference', editor)
    old_selection = rpc('sv_get_selection')
    duration = bridge('Project.getDuration', project)
    track_zero = typed('Project.getTrack', 'Track', project, [1])
    track_one = typed('Project.getTrack', 'Track', project, [2])
    offset_ref = typed('Track.getGroupReference', 'NoteGroupReference', track_zero, [3])
    finish()

    # All six read routes are compared with independent C snapshots, except
    # project duration, which also has an official bridge getter observation.
    project_info = rpc('sv_get_project_info')
    same('project metadata read', project_info, {
        'fileName': baseline['path'], 'durationBlick': duration, 'trackCount': len(tracks),
        'playbackStatus': 'STOPPED', 'playheadSeconds': 0})
    same('track metadata read', rpc('sv_get_track_info', {'trackIndex': 0}), {
        'status': 'ok', 'name': tracks[0]['name'], 'numGroups': len(tracks[0]['refs']),
        'mainGroupUuid': tracks[0]['refs'][0]['uuid']})
    note_keys = {'p': 'pitch', 'on': 'onset', 'd': 'duration', 'dt': 'detune',
                 'l': 'lyrics', 'ph': 'phonemes', 'lang': 'language'}
    expected_notes = [{key: note[source] for key, source in note_keys.items()}
                      for note in selected_ref['notes'][:3]]
    same('bounded note fields read', rpc('sv_get_notes', {'track': 0, 'ref': 2, 'max': 3}),
         {'total': len(selected_ref['notes']), 'notes': expected_notes})
    axis = baseline['timeaxis']
    same('TimeAxis count read', rpc('sv_timeaxis_info'),
         {'tempoCount': len(axis['tempo']), 'meterCount': len(axis['meter'])})
    tempo = axis['tempo'][0]
    same('tempo position maps to blick', rpc('sv_timeaxis_get_tempo', {'index': 0}),
         {'index': 0, 'blick': tempo['position'], 'bpm': tempo['bpm']})
    meter = axis['meter'][0]
    same('meter index and position mapping', rpc('sv_timeaxis_get_meter', {'index': 0}), {
        'index': 0, 'measure': meter['index'], 'blick': meter['positionBlick'],
        'numerator': meter['numerator'], 'denominator': meter['denominator']})
    for method, params, code in (
        ('sv_get_track_info', {'trackIndex': False}, -32602),
        ('sv_get_notes', {'track': 0, 'ref': -2}, -32602),
        ('sv_get_notes', {'max': 257}, -32602),
        ('sv_timeaxis_get_tempo', {}, -32602),
        ('sv_timeaxis_get_meter', {'index': 0.0}, -32602),
        ('sv_get_track_info', {'trackIndex': len(tracks)}, -32007),
        ('sv_timeaxis_get_tempo', {'index': len(axis['tempo'])}, -32007),
        ('sv_select_track', {'index': False}, -32602),
        ('sv_select_track', {'trackIndex': len(tracks)}, -32002),
    ):
        rpc(method, params, code)
    same('product reads close implicit session', rpc('session.status')['active'], False)
    same('reads and refused calls preserve complete state', native('controls-reads-clean')['after'], baseline)

    bridge('MainEditorView.setCurrentGroup', editor, [{'__handle__': offset_ref}])
    finish()
    same('selection reads actual nonzero offset', rpc('sv_get_selection'), {
        'status': 'ok', 'trackIndex': 0, 'hasGroup': True, 'groupTimeOffset': selected_ref['offset']})
    selected = native('controls-selection-changed')['after']
    model('selection', selected)
    same('selection changes no history', selected['history'], baseline['history'])
    same('selection actual C track', selected['current'], 0)

    def restore_selection():
        bridge('MainEditorView.setCurrentTrack', editor, [{'__handle__': old_track}])
        bridge('MainEditorView.setCurrentGroup', editor, [{'__handle__': old_group}])
        finish()
        same('original group selection restored', rpc('sv_get_selection'), old_selection)

    restore_selection()
    same('selection restoration preserves complete state', native('controls-selection-restored')['after'], baseline)

    name = '选轨 " 🎵\n声部'
    same('new record only marks boundary', rpc('sv_new_undo_record'), {'status': 'ok'})
    bridge('Track.setName', track_one, [name])
    finish()
    same('selection returns escaped actual name', rpc('sv_select_track', {'index': 1}),
         {'status': 'ok', 'trackIndex': 1, 'trackName': name})
    same('Unicode track metadata read', rpc('sv_get_track_info', {'trackIndex': 1}), {
        'status': 'ok', 'name': name, 'numGroups': len(tracks[1]['refs']),
        'mainGroupUuid': tracks[1]['refs'][0]['uuid']})
    renamed = copy.deepcopy(tracks)
    renamed[1]['name'] = name
    state = native('controls-name-changed')['after']
    model('Unicode rename', state, renamed)
    same('Unicode rename current track', state['current'], 1)
    same('boundary plus rename adds one record', [state['history'][k] for k in ('count', 'cursor')], [1, 1])
    history('undo')
    restore_selection()
    name_restored = native('controls-name-restored')['after']
    model('Unicode rename undo', name_restored)
    same('Unicode rename undo cursor', name_restored['history']['cursor'], 0)

    for params in ({'gainDb': -3.25, 'reverbMix': True},
                   {'gainDb': -3.25, 'shadow': {'pan': -0.25}}, {'pan': 1.01}):
        rpc('sv_set_mixer_params', params, -32602)
    same('mixer refusals preserve complete state', native('controls-mixer-refused')['after'], name_restored)
    float_mix = struct.unpack('<f', struct.pack('<f', 0.3))[0]
    mixed = rpc('sv_set_mixer_params', {'trackIndex': 0, 'gainDb': -3.25, 'pan': -0.25, 'reverbMix': 0.3})
    same('compound mixer result fields', set(mixed), {'status', 'trackIndex', 'gainDb', 'pan', 'reverbMix'})
    same('compound mixer metadata', [mixed['status'], mixed['trackIndex'], mixed['pan'], mixed['reverbMix']],
         ['ok', 0, -0.25, float_mix])
    check('compound returns actual gain near request', math.isfinite(mixed['gainDb']) and abs(mixed['gainDb'] + 3.25) <= 1e-12)
    same('compound mixer closes implicit session', rpc('session.status')['active'], False)
    state = native('controls-mixer-changed')['after']
    mixer_model('compound mixer', state, -3.25, -0.25, float_mix)
    same('mixer response gain is C readback', mixed['gainDb'], state['tracks'][0]['mixer']['gainDecibel'])
    same('compound trims name redo branch and records three native actions',
         [state['history'][k] for k in ('count', 'cursor')], [3, 3])
    for action, label in (('undo', 'undo'), ('redo', 'redo'), ('undo', 'undo-final')):
        history(action, 3)
        state = native('controls-mixer-' + label)['after']
        if action == 'redo':
            mixer_model('compound redo', state, -3.25, -0.25, float_mix)
        else:
            model('compound undo', state)
        same('compound history cursor', state['history']['cursor'], 3 if action == 'redo' else 0)

    same('explicit mixer begin', rpc('session.begin')['active'], True)
    same('sparse mixer actual readback', rpc('sv_set_mixer_params', {'pan': 0.5}),
         {'status': 'ok', 'trackIndex': 0, 'pan': 0.5})
    same('mixer retains caller session', rpc('session.status')['active'], True)
    finish()
    sparse = copy.deepcopy(tracks)
    sparse[0]['mixer']['pan'] = 0.5
    state = native('controls-pan-explicit')['after']
    model('explicit sparse pan', state, sparse)
    same('sparse pan trims redo and adds one action', [state['history'][k] for k in ('count', 'cursor')], [1, 1])
    history('undo')
    # Playback diagnostics add history.nextTransaction. Capture the same
    # history shape before playback so later equality checks include it.
    pan_restored = native('controls-pan-restored', structured={'playbackRead': True})['after']
    model('sparse pan undo', pan_restored)
    same('sparse pan undo cursor', pan_restored['history']['cursor'], 0)

    same('seek returns actual head', rpc('sv_playback_seek', {'seconds': 2.5}),
         {'status': 'ok', 'playheadSeconds': 2.5})
    same('playback status after seek', rpc('sv_playback_status'),
         {'playbackStatus': 'STOPPED', 'playheadSeconds': 2.5})
    state = native('controls-seek', structured={'playbackRead': True})['after']
    stopped_head('seek', state, 2.5)
    model('seek', state)
    same('seek leaves history unchanged', state['history'], pan_restored['history'])
    for params in ({}, {'seconds': True}, {'shadow': {'seconds': 0}}):
        rpc('sv_playback_seek', params, -32602)
    state = native('controls-seek-refused', structured={'playbackRead': True})['after']
    stopped_head('refused seek', state, 2.5)
    model('refused seek', state)
    same('refused seek preserves history', state['history'], pan_restored['history'])

    # Keep the play/pause pair adjacent; only status behavior is claimed.
    played = rpc('sv_playback_play')
    paused = rpc('sv_playback_pause')
    same('play reports actual playing state', played, {'status': 'ok', 'playbackStatus': 'PLAYING'})
    same('pause reports actual stopped state', paused, {'status': 'ok', 'playbackStatus': 'STOPPED'})
    same('restore playhead', rpc('sv_playback_seek', {'seconds': 0}), {'status': 'ok', 'playheadSeconds': 0})
    same('final playback status', rpc('sv_playback_status'), {'playbackStatus': 'STOPPED', 'playheadSeconds': 0})
    state = native('controls-playback-restored', structured={'playbackRead': True})['after']
    stopped_head('restored playback', state, 0)
    model('all product values restored', state)
    same('playback creates no history', state['history'], pan_restored['history'])
    same('all product current track restored', state['current'], baseline['current'])
    same('all product sessions finished', rpc('session.status')['active'], False)
    return {'reads': True, 'selection': {'track': 0, 'ref': 2, 'offset': selected_ref['offset']},
            'unicode_track': 1, 'mixer': True, 'explicit_session': True, 'playback': True}
