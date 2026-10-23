"""Chosen native business oracles for SV, playback and mixer.

No transport or host operation occurs on import. Missing independent evidence is
returned as an explicit gap, never promoted from a valid empty/schema response.
The outer serial runner owns cleanup, recovery and source/artifact retention.
"""
import copy
from pathlib import Path
import struct
import time

from test_bridge_nonui_live import seconds_at


ROOT = Path(__file__).resolve().parents[2]
SCALES = 'captures/revalidation-20261020/remaining-catalogue/live-after/official-lua.txt'
PLAYBACK = 'sdk/backend/live/sv_layout.h playback fields; adapter/tests/probe_track_removal_native.c playback_read/playback_transport_read'
FX = 'tools/verify_structured_writes.py; docs/BRIDGE_JSON.md official FX getter/setter schemas'
MATH = '705600000 blick/quarter; A4=440Hz; exact explicit musical-unit inputs'


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def f32_tree(value):
    if isinstance(value, dict):
        return {key: f32_tree(child) for key, child in value.items()}
    if isinstance(value, list):
        return [f32_tree(child) for child in value]
    return f32(value) if type(value) is float else value


def bits_double(value):
    return struct.unpack('<d', struct.pack('<Q', value))[0]


def expect(s, method, actual, expected, label, oracle, *, effect=False):
    if effect:
        return s.expect(method, actual, expected, label, oracle, dimension='effect')
    return s.expect(method, actual, expected, label, oracle)


def first_track(data):
    library = {group['uuid']: group for group in data['library']}
    return next(track for track in data['tracks']
                if any(library[ref['groupID']]['notes'] for ref in track['groups']))


def globals_read(s, f, gaps):
    cases = [('blackKey', [61], True), ('blick2Quarter', [705600000], 1.0),
             ('quarter2Blick', [1.25], 882000000), ('blick2Seconds', [705600000, 120], .5),
             ('seconds2Blick', [.5, 120], 705600000), ('blickRoundDiv', [705600001, 705600000], 1),
             ('blickRoundTo', [9007199254740993, 1], 9007199254740993),
             ('freq2Pitch', [440], 69.0), ('pitch2Freq', [69], 440.0)]
    for name, args, value in cases:
        expect(s, 'SV.' + name, s.call('SV.' + name, args), value,
               'exact chosen musical conversion ' + name, MATH)
    text = (ROOT / SCALES).read_text(encoding='utf-8').splitlines()
    if not text or text[-1] != 'ok':
        raise AssertionError('Retained independent scale oracle is incomplete')
    for method, prefix in [('scaleTypes', 'T\t'), ('scaleNotes', 'N\t')]:
        values = [line[len(prefix):] for line in text if line.startswith(prefix)]
        if not values:
            raise AssertionError('Retained scale catalogue is empty')
        expect(s, 'SV.' + method, s.read_result(None, 'SV.' + method), values,
               'complete ordered official scale catalogue ' + method, SCALES)

    state = s.native_snapshot('globals-current-project')
    project_result = s.call('SV.getProject')
    project = s.own(project_result)
    actual = {'path': s.call('Project.getFileName', receiver=project),
              'tracks': s.call('Project.getNumTracks', receiver=project)}
    expect(s, 'SV.getProject', actual, {'path': state['path'], 'tracks': len(state['tracks'])},
           'current Project identity via independent native snapshot', 'actualC snapshot path/full track graph')
    created = s.own(s.call('SV.create', ['Note']))
    actual = {name: s.call('Note.' + name, receiver=created) for name in
              ('getPitch', 'getOnset', 'getDuration', 'getLyrics', 'getPhonemes', 'getDetune',
               'getLanguageOverride', 'getParent', 'isMemoryManaged')}
    expected = dict(getPitch=60, getOnset=0, getDuration=0, getLyrics='', getPhonemes='',
                    getDetune=0, getLanguageOverride='', getParent=None, isMemoryManaged=True)
    expect(s, 'SV.create', actual, expected, 'fresh Note complete selected default contract',
           'tools/verify_factory_arities.py independent default Note fields')
    expect(s, 'SV.create', s.native_snapshot('globals-note-created')['tracks'], state['tracks'],
           'detached Note creation leaves complete attached tracks unchanged', 'actualC before/after tracks', effect=True)
    s.release(created)

    host = s.call('SV.getHostInfo')
    host_expected = getattr(s, 'host_info_expected', None)
    if host_expected is None:
        gaps['SV.getHostInfo'] = 'Need independently read current OS name and host language configuration; no getter self-oracle.'
    else:
        expect(s, 'SV.getHostInfo', host, host_expected, 'complete host/configuration information',
               'target PE build constants plus independently retained OS/host language configuration')
    marker = 'SV2 native business print oracle'
    printed = s.call('SV.print', [marker])
    observe_print = getattr(s, 'print_log_observation', None)
    if observe_print is None:
        gaps['SV.print'] = ('BODY joins arguments with spaces and writes newline/flush to MSVC ostream global '
                            'off_141915EF0; need an actual retained stream/log observation of the marker.')
    else:
        expect(s, 'SV.print', printed, None, 'print official VOID', 'remaining-catalogue/static-v1/functions/SV_print_body.json')
        expect(s, 'SV.print', observe_print(marker), marker + '\n', 'exact print text/newline observed independently',
               'actual host ostream/log output', effect=True)

    for method in ('SV.getComputedPitchForGroup', 'SV.getComputedAttributesForGroup', 'SV.getPhonemesForGroup'):
        gaps[method] = ('Needs nonempty actual computed data and an independent native cache/official sampler oracle; '
                        'empty arrays, schemas or repeated generic calls are not business completion.')


def mixer(s, f):
    saved = first_track(s.fixture_data)
    expected = copy.deepcopy(saved['mixer'])
    expected['fxParams'] = f32_tree(expected['fxParams'])
    track = s.own(s.call('Track.clone', receiver=f['track']))
    handle = s.own(s.call('Track.getMixer', receiver=track))
    parent = s.own(s.call('TrackMixer.getParent', receiver=handle))
    expect(s, 'TrackMixer.getParent', s.call('Track.getName', receiver=parent), saved['name'],
           'Mixer parent is the file-derived owned Track copy', 'saved source Track name; verified nested Mixer parent relationship')
    expect(s, 'TrackMixer.getIndexInParent', s.call('TrackMixer.getIndexInParent', receiver=handle),
           1, 'embedded Mixer official base-one index', 'nested-bindings/static-v1; Track child type/index')
    expect(s, 'TrackMixer.isMemoryManaged', s.call('TrackMixer.isMemoryManaged', receiver=handle),
           False, 'embedded Mixer wrapper borrows the Track-owned child', 'nested ownership/Track copy static evidence')
    s.metadata_business('TrackMixer', handle)
    for getter, setter, field, changed in [('getGainDecibel', 'setGainDecibel', 'gainDecibel', 1.5),
                                          ('getPan', 'setPan', 'pan', .25),
                                          ('isMuted', 'setMuted', 'mute', True),
                                          ('isSolo', 'setSolo', 'solo', True)]:
        expect(s, 'TrackMixer.' + getter, s.call('TrackMixer.' + getter, receiver=handle), expected[field],
               'complete file mixer starting ' + field, 'saved mixer scalar fields; FX float32 projection is separate')
        expect(s, 'TrackMixer.' + setter, s.call('TrackMixer.' + setter, [changed], receiver=handle), None,
               setter + ' official VOID', 'explicit setter input; sdk/tests/test_sdk_scalars_live.py')
        expect(s, 'TrackMixer.' + setter, s.call('TrackMixer.' + getter, receiver=handle), changed,
               setter + ' exact changed scalar', 'explicit input and float32 normalization', effect=True)
        expect(s, 'TrackMixer.' + getter, s.call('TrackMixer.' + getter, receiver=handle), changed,
               getter + ' retrieves independently specified changed scalar', 'explicit input')
        s.call('TrackMixer.' + setter, [expected[field]], receiver=handle)

    original = expected['fxParams']
    expect(s, 'TrackMixer.getFxParams', s.read_result(handle, 'TrackMixer.getFxParams'), original,
           'complete cloned file FX normalized getter schema', FX + '; saved full fxParams/f32')
    changed = copy.deepcopy(original)
    changed['reverb'].update(enabled=True, type='hall', dryWetRatio=.25)
    result = s.call('TrackMixer.setFxParams', [{'reverb': {'enabled': True, 'type': 1, 'dryWet': .25}}], receiver=handle)
    expect(s, 'TrackMixer.setFxParams', result, None, 'sparse FX official VOID', FX)
    expect(s, 'TrackMixer.setFxParams', s.read_result(handle, 'TrackMixer.getFxParams'), changed,
           'full FX sparse effect, every omitted field preserved', FX + '; explicit reverb input', effect=True)
    expect(s, 'TrackMixer.getFxParams', s.read_result(handle, 'TrackMixer.getFxParams'), changed,
           'complete normalized changed FX', FX + '; independent saved/explicit dictionary projection')
    source = s.own(s.call('Track.getMixer', receiver=f['track']))
    expect(s, 'TrackMixer.setFxParams', s.read_result(source, 'TrackMixer.getFxParams'), original,
           'detached mixer FX change preserves complete original source', FX + '; source file full FX', effect=True)
    # Tokens may alias a previously published parent wrapper. Leave unique-owner
    # cleanup to the runner instead of freeing a possibly pre-existing token.
    return {'sourceTrackName': saved['name'], 'fxIndependentFileOracle': True}


def playback_start_seconds(seek_seconds, looping, loop_begin_blick, tempos):
    """Independent fixture oracle for the play start, before pause is observed."""
    return seconds_at(loop_begin_blick, tempos) if looping else seek_seconds


def playback(s, gaps):
    result = s.call('SV.getPlayback')
    handle = s.own(result)
    # stop rewinds to startHead, not unconditionally zero. Make that start
    # explicit and exercise an actual playing->stopped transition.
    s.call('PlaybackControl.seek', [0.0], receiver=handle)
    s.call('PlaybackControl.play', receiver=handle)
    stop = s.call('PlaybackControl.stop', receiver=handle)
    state = s.native_snapshot('business-playback-stopped')
    raw, transport = state['playbackRead'], state['playbackTransport']
    expect(s, 'SV.getPlayback', s.call('PlaybackControl.getStatus', receiver=handle),
           'stopped', 'current Playback matches independent stopped C receiver', PLAYBACK)
    expect(s, 'PlaybackControl.stop', stop, None, 'stop official VOID', PLAYBACK)
    expect(s, 'PlaybackControl.stop', {'status': raw['rawStatus'], 'head': bits_double(raw['sdkHeadBits'])},
           {'status': 4, 'head': 0.0}, 'stop independent raw status and zero head', PLAYBACK, effect=True)
    parent = s.own(s.call('PlaybackControl.getParent', receiver=handle))
    actual_parent = {'parent': s.call('NestedObject.getParent', receiver=parent),
                     'managed': s.call('NestedObject.isMemoryManaged', receiver=parent),
                     'rootMatchesDocument': transport['root'] == transport['document']}
    expect(s, 'PlaybackControl.getParent', actual_parent,
           {'parent': None, 'managed': False, 'rootMatchesDocument': True},
           'Playback parent is the current document root, not the Project child', PLAYBACK)
    expect(s, 'PlaybackControl.isMemoryManaged', s.call('PlaybackControl.isMemoryManaged', receiver=handle),
           False, 'document-owned Playback borrowed wrapper', PLAYBACK)
    expect(s, 'PlaybackControl.seek', s.call('PlaybackControl.seek', [.25], receiver=handle),
           None, 'seek official VOID', PLAYBACK)
    state = s.native_snapshot('business-playback-seek')
    expect(s, 'PlaybackControl.seek', bits_double(state['playbackRead']['pausedBits']), .25,
           'seek stores exact explicit seconds in native paused head', PLAYBACK, effect=True)
    expect(s, 'PlaybackControl.getPlayhead', s.call('PlaybackControl.getPlayhead', receiver=handle),
           .25, 'paused head matches explicit .25 and independent C bits', PLAYBACK)
    expect(s, 'PlaybackControl.getStatus', s.call('PlaybackControl.getStatus', receiver=handle),
           'stopped', 'seek preserves paused/stopped transport', PLAYBACK)
    expect(s, 'PlaybackControl.play', s.call('PlaybackControl.play', receiver=handle), None,
           'play official VOID', PLAYBACK)
    state = s.native_snapshot('business-playback-playing')
    looping = bool(s.baseline['playbackTransport']['loop'])
    expected_start = playback_start_seconds(
        .25, looping, s.baseline['businessState']['loopBeginBlick'],
        s.fixture_data['time']['tempo'])
    playing_start = bits_double(state['playbackRead']['startBits'])
    expect(s, 'PlaybackControl.play', playing_start, expected_start,
           'play startHead matches fixture loopBegin seconds or explicit nonloop seek',
           PLAYBACK + '; AB6D20/C07D00 fixture tempo integration', effect=True)
    expect(s, 'PlaybackControl.play', {'raw': state['playbackRead']['rawStatus'],
                                     'sdk': state['playbackRead']['sdkStatus']},
           {'raw': 3 if looping else 0, 'sdk': 3 if looping else 1},
           'play resumes the independently captured loop configuration', PLAYBACK, effect=True)
    expect(s, 'PlaybackControl.getStatus', s.call('PlaybackControl.getStatus', receiver=handle),
           'looping' if looping else 'playing', 'official status agrees with independent native play state', PLAYBACK)
    expect(s, 'PlaybackControl.pause', s.call('PlaybackControl.pause', receiver=handle), None,
           'pause official VOID', PLAYBACK)
    state = s.native_snapshot('business-playback-paused')
    expect(s, 'PlaybackControl.pause', state['playbackRead']['rawStatus'], 4,
           'pause enters native paused state', PLAYBACK, effect=True)
    paused = bits_double(state['playbackRead']['pausedBits'])
    if state['playbackTransport']['pauseBehavior'] == 0:
        expect(s, 'PlaybackControl.pause', paused, playing_start,
               'pauseBehavior0 rewinds to independently validated pre-pause startHead',
               PLAYBACK + '; AB7370 -> AB7260 copies +96 to +104', effect=True)
    expect(s, 'PlaybackControl.getPlayhead', s.call('PlaybackControl.getPlayhead', receiver=handle), paused,
           'paused getter matches independent native stored head', PLAYBACK)
    looped = s.call('PlaybackControl.loop', [0.0, .25], receiver=handle)
    state = s.native_snapshot('business-playback-looping')
    expect(s, 'PlaybackControl.loop', looped, None, 'loop official VOID', PLAYBACK)
    expect(s, 'PlaybackControl.getStatus', s.call('PlaybackControl.getStatus', receiver=handle),
           'looping', 'loop official status agrees with native raw3', PLAYBACK)
    business = state['businessState']
    expect(s, 'PlaybackControl.loop',
           {key: business[key] for key in ('loopEnabled', 'loopBeginBlick', 'loopEndBlick')},
           {'loopEnabled': 1, 'loopBeginBlick': 0, 'loopEndBlick': 705600000},
           'actual loop interval applies the official minimum one-quarter span',
           'B945C0..B948DD seconds-to-blick conversion at fixture160BPM; max(end,begin+705600000); raw C loop fields', effect=True)
    s.call('PlaybackControl.stop', receiver=handle)
    return {'handle': handle, 'loopEndRawOracleAvailable': 'PlaybackControl.loop' not in gaps}


def timeout_and_finish(s, gaps):
    callback = s.own(s.rpc('bridge.callback.create', {}))
    expect(s, 'SV.setTimeout', s.call('SV.setTimeout', [1, {'__handle__': callback}]), None,
           'native timeout scheduling VOID', 'docs/BRIDGE_JSON.md fixed event collector')
    deadline = time.monotonic() + 5.0
    events = []
    dropped = 0
    while time.monotonic() < deadline and not events:
        value = s.rpc('bridge.callback.poll', {'handle': callback, 'limit': 8})
        events.extend(value['events'])
        dropped += value['dropped']
        if not events:
            time.sleep(.02)
    expect(s, 'SV.setTimeout', {'events': events, 'dropped': dropped},
           {'events': [{'argc': 0}], 'dropped': 0}, 'exactly one actual zero-argument timer event',
           'explicit one-shot callback input; native event delivery', effect=True)
    expect(s, 'SV.setTimeout', s.rpc('bridge.callback.poll', {'handle': callback, 'limit': 8}),
           {'events': [], 'dropped': 0}, 'event acknowledged once', 'fixed collector queue contract', effect=True)
    # Release before finish: closing a collector evaluates native queue code
    # and may clear the environment's finished flag. No eval follows finish.
    s.release(callback)
    finished = s.call('SV.finish')
    observe_finish = getattr(s, 'finish_observation', None)
    if observe_finish is None:
        gaps['SV.finish'] = ('Native BODY calls env slot6 only; SDK active flag/epochs are separate. '
                             'Need immediate native env.finished/observer proof, not session.status or stale polling.')
    else:
        expect(s, 'SV.finish', finished, None, 'official finish VOID',
               'remaining-catalogue/static-v1/functions/SV_finish_body.json')
        expect(s, 'SV.finish', observe_finish(), {'finished': True},
               'immediate native finished flag before any later evaluation',
               'actual native environment flag/finish observer', effect=True)


def run(s, f):
    gaps = {}
    globals_read(s, f, gaps)
    mixer_state = mixer(s, f)
    playback_state = playback(s, gaps)
    timeout_and_finish(s, gaps)
    return {'gaps': gaps, 'mixer': mixer_state, 'playback': playback_state,
            'limits': ['No voice availability query.', 'Computed nonempty value oracles are not inferred from empty results.']}
