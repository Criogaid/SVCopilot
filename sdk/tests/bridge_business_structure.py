"""Business-value/effect cases for Project, Track, Group, Ref and TimeAxis.

The root serial runner supplies an unchanged SVP dict and safe native snapshots.
No I/O, host operation, source execution or process management occurs here.
Scratch members installed by Sweep.fixture are included in collection oracles.
"""
import copy
import math
import sys

from bridge_business_note import expected_note, fixture_note, _f32

QUARTER = 705600000
FILE = 'Synthesizer V Studio 2 Pro - Sample Project.svp: saved structural fields; explicit fixture scratch setup'
AXIS = 'captures/revalidation-20261019/timeaxis-final/static; independent file tempo/meter integration'
REF = 'captures/revalidation-20261020/ref-time-range; captures/revalidation-20261019/ref-offsets/static/time.json'
OWN = 'captures/revalidation-20261020/nested-bindings/static-v1/functions; exact parent/index/ownership'


def seconds_at(blick, tempos):
    total = 0.0
    for index, mark in enumerate(tempos):
        end = min(blick, tempos[index + 1]['position']) if index + 1 < len(tempos) else blick
        if end > mark['position']:
            total += (end - mark['position']) * 60 / (mark['bpm'] * QUARTER)
        if end == blick:
            break
    return total


def blick_at(seconds, tempos):
    for index, mark in enumerate(tempos):
        begin = seconds_at(mark['position'], tempos)
        end = seconds_at(tempos[index + 1]['position'], tempos) if index + 1 < len(tempos) else math.inf
        if seconds < end:
            return mark['position'] + round((seconds - begin) * mark['bpm'] * QUARTER / 60)
    raise AssertionError('nonempty tempo list required')


def meter_marks(saved):
    result, position = [], 0
    for index, mark in enumerate(saved):
        if index:
            previous = saved[index - 1]
            position += (mark['index'] - previous['index']) * previous['numerator'] * QUARTER * 4 // previous['denominator']
        result.append({'position': mark['index'], 'positionBlick': position,
                       'numerator': mark['numerator'], 'denominator': mark['denominator']})
    return result


def tempo_marks(saved):
    return [dict(mark, positionSeconds=seconds_at(mark['position'], saved)) for mark in saved]


def voice(saved):
    """Local acoustic getter schema, independent of resolved database identity."""
    keys = ('paramLoudness', 'paramTension', 'paramBreathiness', 'paramGender', 'paramToneShift', 'consonantStrength')
    result = {key: _f32(saved[key]) for key in keys if key in saved}
    result['vocalModeParams'] = {key: {field: _f32(value) for field, value in fields.items()}
                                 for key, fields in saved.get('vocalModeParams', {}).items()}
    result.update(singers=saved.get('choirNumStems', 1), spacing=_f32(saved.get('choirSeatingSeparation', 0.7)))
    return result


def ref_fields(saved, group, tempos):
    begin = saved.get('blickAbsoluteBegin', 0)
    end = saved.get('blickAbsoluteEnd', -1)
    if end < 0:
        if saved.get('isInstrumental', False):
            end = blick_at(saved['audio']['duration'], tempos) + saved.get('blickOffset', 0)
        else:
            end = max(0, max((note['onset'] + note['duration'] for note in group['notes']), default=0)
                      + saved.get('blickOffset', 0))
    return {'getOnset': begin, 'getEnd': end, 'getDuration': end - begin,
            'getPitchOffset': saved.get('pitchOffset', 0), 'getTimeOffset': saved.get('blickOffset', 0),
            'isMuted': saved.get('mute', False), 'isMain': False,
            'isInstrumental': saved.get('isInstrumental', False), 'getVoice': voice(saved.get('voice', {}))}


def run(s, f):
    data = s.fixture_data
    ti, ri, saved_group, saved_note = fixture_note(data)
    saved_track = data['tracks'][ti]
    saved_ref = saved_track['groups'][ri - 1]
    library = {group['uuid']: group for group in data['library']}
    tempos, meters = data['time']['tempo'], data['time']['meter']
    ntracks = len(data['tracks']) + int('scratch_track' in f)
    ngroups = len(data['library']) + int('scratch_group' in f)
    source_ref = ref_fields(saved_ref, saved_group, tempos)
    source_note = expected_note(saved_note)
    display_shift = int('scratch_track' in f)  # fresh default raw display order0 inserts before originals
    local, permanent = set(), {value for value in f.values() if type(value) is int}
    exercised = set()

    def call(cls, name, handle, *args):
        exercised.add(cls + '.' + name)
        return s.call(cls + '.' + name, args=list(args), receiver=handle)

    def expect(cls, name, actual, wanted, label, oracle=FILE, effect=False):
        s.expect(cls + '.' + name, actual, wanted, label, oracle,
                 **({'dimension': 'effect'} if effect else {}))

    def own(result):
        handle = s.own(result)
        if handle not in permanent:
            local.add(handle)
        return handle

    def release(handle):
        if handle in local:
            s.release(handle)
            local.remove(handle)

    def obj(cls, name, handle, *args):
        return own(call(cls, name, handle, *args))

    def create(cls):
        return own(s.call('SV.create', args=[cls]))

    def checked(cls, name, handle, wanted, *args, oracle=FILE):
        actual = call(cls, name, handle, *args)
        expect(cls, name, actual, wanted, 'independent ' + cls + '.' + name, oracle)
        return actual

    def uuid(handle):
        return call('NoteGroup', 'getUUID', handle)

    def parent_identity(cls, handle, parent_kind, index=None):
        checked(cls, 'isMemoryManaged', handle, False, oracle=OWN)
        if index is not None:
            checked(cls, 'getIndexInParent', handle, index, oracle=OWN)
        result = call(cls, 'getParent', handle)
        if parent_kind is None:
            expect(cls, 'getParent', result, None, 'root Project parent null', OWN)
        else:
            parent = own(result)
            actual = (call('Project', 'getFileName', parent) if parent_kind == 'Project'
                      else call('Track', 'getName', parent))
            wanted = s.baseline['path'] if parent_kind == 'Project' else saved_track['name']
            expect(cls, 'getParent', actual, wanted, 'actual parent concrete identity', OWN)
            release(parent)
        s.metadata_business(cls, handle)
        exercised.update(cls + '.' + name for name in ('clearScriptData', 'getScriptData', 'getScriptDataKeys',
                                                       'hasScriptData', 'removeScriptData', 'setScriptData'))

    def note_fields(handle):
        return {name: (s.read_result(handle, 'Note.' + name) if name == 'getAttributes'
                       else call('Note', name, handle)) for name in source_note}

    def read_ref(handle):
        result = {name: call('NoteGroupReference', name, handle) for name in source_ref}
        target = obj('NoteGroupReference', 'getTarget', handle)
        result['targetUUID'] = uuid(target)
        release(target)
        return result

    def check_ref(method, handle, wanted):
        expect('NoteGroupReference', method, read_ref(handle), wanted,
               'all Ref fields and shared target identity', REF, effect=True)

    def read_group_notes(handle, expected_group):
        notes = []
        for index in range(len(expected_group['notes'])):
            child = obj('NoteGroup', 'getNote', handle, index + 1)
            row = {name: call('Note', name, child) for name in ('getOnset', 'getDuration', 'getPitch', 'getLyrics', 'getPhonemes', 'getDetune')}
            notes.append(row)
            release(child)
        return notes

    expected_group_notes = [{name: expected_note(note)[name] for name in
                             ('getOnset', 'getDuration', 'getPitch', 'getLyrics', 'getPhonemes', 'getDetune')}
                            for note in saved_group['notes']]

    def track_duration(track):
        pairs = [(track['mainRef'], track['mainGroup'])] + [(ref, library[ref['groupID']]) for ref in track['groups']]
        return max([0] + [ref_fields(ref, group, tempos)['getEnd'] for ref, group in pairs])

    def library_uuids(count):
        result = []
        for index in range(count):
            item = obj('Project', 'getNoteGroup', f['project'], index + 1)
            result.append(uuid(item))
            release(item)
        return result

    duration = max(track_duration(track) for track in data['tracks'])
    track_expected = {'getName': saved_track['name'], 'getDuration': track_duration(saved_track),
                      'getDisplayColor': saved_track['dispColor'].lower(),
                      'getDisplayOrder': saved_track['dispOrder'] + display_shift + 1,
                      'isBounced': saved_track.get('bounced', False), 'getNumGroups': len(saved_track['groups']) + 1}
    scale = copy.deepcopy(saved_group.get('scale', {'type': 'Major', 'root': 'C'}))
    reference_expected = dict(source_ref, targetUUID=saved_group['uuid'])
    try:
        for cls, handle, parent, index in [('Project', f['project'], None, None),
                ('Track', f['track'], 'Project', ti + 1),
                ('NoteGroup', f['group'], 'Project', data['library'].index(saved_group) + 1),
                ('NoteGroupReference', f['ref'], 'Track', ri + 1), ('TimeAxis', f['axis'], 'Project', None)]:
            parent_identity(cls, handle, parent, index)

        checked('Project', 'getFileName', f['project'], s.baseline['path'])
        checked('Project', 'getNumTracks', f['project'], ntracks)
        checked('Project', 'getNumNoteGroupsInLibrary', f['project'], ngroups)
        checked('Project', 'getDuration', f['project'], duration)
        lookup = obj('Project', 'getTrack', f['project'], ti + 1)
        expect('Project', 'getTrack', call('Track', 'getName', lookup), saved_track['name'], 'file Track by exact index')
        release(lookup)
        lookup = obj('Project', 'getNoteGroup', f['project'], data['library'].index(saved_group) + 1)
        expect('Project', 'getNoteGroup', uuid(lookup), saved_group['uuid'], 'exact library Group UUID')
        release(lookup)
        lookup = obj('Project', 'getTimeAxis', f['project'])
        expect('Project', 'getTimeAxis', s.read_result(lookup, 'TimeAxis.getAllTempoMarks'), tempo_marks(tempos), 'Project actual axis marker values', AXIS)
        release(lookup)

        before = s.native_snapshot('business-structure-before-add')
        expected_library = [group['uuid'] for group in data['library']]
        if 'scratch_group' in f:
            expected_library.append(uuid(f['scratch_group']))
        checked('Project', 'newUndoRecord', f['project'], None)
        empty_library = create('NoteGroup')
        empty_uuid = uuid(empty_library)
        checked('Project', 'addNoteGroup', f['project'], ngroups + 1, {'__handle__': empty_library})
        expect('Project', 'addNoteGroup', call('Project', 'getNumNoteGroupsInLibrary', f['project']), ngroups + 1, 'library count increases exactly1', effect=True)
        lookup = obj('Project', 'getNoteGroup', f['project'], ngroups + 1)
        expect('Project', 'addNoteGroup', uuid(lookup), empty_uuid, 'appended same Group model UUID', effect=True)
        release(lookup)
        expect('Project', 'addNoteGroup', library_uuids(ngroups + 1), expected_library + [empty_uuid],
               'complete ordered library identity after append', effect=True)
        release(empty_library)
        after = s.native_snapshot('business-structure-after-add')
        expect('Project', 'newUndoRecord', after['history']['cursor'], before['history']['cursor'] + 1,
               'next library mutation opens exactly1 transaction', effect=True)
        checked('Project', 'removeNoteGroup', f['project'], None, ngroups + 1)
        expect('Project', 'removeNoteGroup', call('Project', 'getNumNoteGroupsInLibrary', f['project']), ngroups, 'remove only fresh library entry', effect=True)
        expect('Project', 'removeNoteGroup', library_uuids(ngroups), expected_library,
               'complete original ordered library identities preserved', effect=True)

        temporary_track = create('Track')
        checked('Track', 'setName', temporary_track, None, 'business temporary Track')
        checked('Project', 'addTrack', f['project'], ntracks + 1, {'__handle__': temporary_track})
        expect('Project', 'addTrack', call('Project', 'getNumTracks', f['project']), ntracks + 1, 'appended exact count', effect=True)
        lookup = obj('Project', 'getTrack', f['project'], ntracks + 1)
        expect('Project', 'addTrack', call('Track', 'getName', lookup), 'business temporary Track',
               'returned appended index resolves independently named Track', effect=True)
        release(lookup)
        temporary_ref = create('NoteGroupReference')
        checked('NoteGroupReference', 'setTarget', temporary_ref, None, {'__handle__': f['group']})
        target = obj('NoteGroupReference', 'getTarget', temporary_ref)
        expect('NoteGroupReference', 'setTarget', uuid(target), saved_group['uuid'], 'first binding exact existing library UUID', effect=True)
        release(target)
        checked('Track', 'addGroupReference', temporary_track, 2, {'__handle__': temporary_ref})
        expect('Track', 'addGroupReference', call('Track', 'getNumGroups', temporary_track), 2, 'main plus only added extra', effect=True)
        lookup = obj('Track', 'getGroupReference', temporary_track, 2)
        target = obj('NoteGroupReference', 'getTarget', lookup)
        expect('Track', 'getGroupReference', uuid(target), saved_group['uuid'], 'Lua2 is first extra target')
        release(target)
        release(lookup)
        release(temporary_ref)
        checked('Track', 'removeGroupReference', temporary_track, None, 2)
        expect('Track', 'removeGroupReference', call('Track', 'getNumGroups', temporary_track), 1, 'main alone preserved', effect=True)
        release(temporary_track)
        checked('Project', 'removeTrack', f['project'], None, ntracks + 1)
        expect('Project', 'removeTrack', call('Project', 'getNumTracks', f['project']), ntracks, 'temporary Track removed', effect=True)

        for name, wanted in track_expected.items():
            checked('Track', name, f['track'], wanted)
        mixer = obj('Track', 'getMixer', f['track'])
        mixer_value = {name: call('TrackMixer', name, mixer) for name in ('getGainDecibel', 'getPan', 'isMuted', 'isSolo')}
        expect('Track', 'getMixer', mixer_value, {name: saved_track['mixer'][field] for name, field in
               [('getGainDecibel', 'gainDecibel'), ('getPan', 'pan'), ('isMuted', 'mute'), ('isSolo', 'solo')]}, 'actual embedded mixer complete scalar values')
        release(mixer)
        clone = obj('Track', 'clone', f['track'])
        expect('Track', 'clone', {name: call('Track', name, clone) for name in track_expected}, track_expected, 'copied Track fields/order/duration/count')
        for name, getter, value in [('setName', 'getName', '业务测试\nTrack'), ('setDisplayColor', 'getDisplayColor', 'ff123456'), ('setBounced', 'isBounced', True)]:
            checked('Track', name, clone, None, value)
            expect('Track', name, call('Track', getter, clone), value, 'explicit clone setter effect', effect=True)
            expect('Track', name, call('Track', getter, f['track']), track_expected[getter], 'original source unchanged', effect=True)
        expect('Track', 'clone', {name: call('Track', name, f['track']) for name in track_expected},
               track_expected, 'complete original Track fields preserved after copy mutations', effect=True)
        release(clone)

        for name, wanted in [('getName', saved_group['name']), ('getUUID', saved_group['uuid']),
                             ('getNumNotes', len(saved_group['notes'])), ('getNumPitchControls', len(saved_group.get('pitchControls', []))), ('getScale', scale)]:
            checked('NoteGroup', name, f['group'], wanted)
        child = obj('NoteGroup', 'getNote', f['group'], 1)
        expect('NoteGroup', 'getNote', note_fields(child), source_note, 'complete first file Note')
        release(child)
        parameter = obj('NoteGroup', 'getParameter', f['group'], 'pitchDelta')
        expect('NoteGroup', 'getParameter', call('Automation', 'getType', parameter), 'pitchDelta', 'explicit keyed automation identity')
        points = saved_group.get('parameters', {}).get('pitchDelta', {}).get('points', [])
        expect('NoteGroup', 'getParameter', s.read_result(parameter, 'Automation.getAllPoints'),
               [[points[index], _f32(points[index + 1])] for index in range(0, len(points), 2)],
               'complete file-backed parameter contents', effect=True)
        release(parameter)
        group_clone = obj('NoteGroup', 'clone', f['group'])
        expect('NoteGroup', 'clone', read_group_notes(group_clone, saved_group), expected_group_notes, 'every copied Note scalar/text field')
        checked('NoteGroup', 'setName', group_clone, None, '业务测试\nGroup')
        expect('NoteGroup', 'setName', call('NoteGroup', 'getName', group_clone), '业务测试\nGroup', 'copy name explicit input', effect=True)
        checked('NoteGroup', 'setScale', group_clone, None, {'type': 'Dorian', 'root': 'F#'})
        expect('NoteGroup', 'setScale', call('NoteGroup', 'getScale', group_clone), {'type': 'Dorian', 'root': 'F#'}, 'explicit normalized scale', effect=True)
        expect('NoteGroup', 'setScale', call('NoteGroup', 'getScale', f['group']), scale, 'original scale unchanged', effect=True)
        expect('NoteGroup', 'clone', read_group_notes(f['group'], saved_group), expected_group_notes,
               'all original Note fields preserved after Group copy mutations', effect=True)
        release(group_clone)

        empty = create('NoteGroup')
        note_copy = obj('Note', 'clone', f['note'])
        checked('NoteGroup', 'addNote', empty, 1, {'__handle__': note_copy})
        expect('NoteGroup', 'addNote', call('NoteGroup', 'getNumNotes', empty), 1, 'single child added', effect=True)
        child = obj('NoteGroup', 'getNote', empty, 1)
        expect('NoteGroup', 'addNote', note_fields(child), source_note, 'attached copied Note exact fields', effect=True)
        release(child)
        release(note_copy)
        checked('NoteGroup', 'removeNote', empty, None, 1)
        expect('NoteGroup', 'removeNote', call('NoteGroup', 'getNumNotes', empty), 0, 'only Note removed', effect=True)
        point = obj('PitchControlPoint', 'clone', f['point'])
        checked('NoteGroup', 'addPitchControl', empty, 1, {'__handle__': point})
        child = obj('NoteGroup', 'getPitchControl', empty, 1)
        source_point = next(control for track in data['tracks'] for ref in track['groups']
                            for control in library[ref['groupID']].get('pitchControls', []) if control['type'] == 'point')
        expect('NoteGroup', 'getPitchControl', {name: call('PitchControlPoint', name, child) for name in ('getPosition', 'getPitch')},
               {'getPosition': source_point['pos'], 'getPitch': _f32(source_point['pitch'])}, 'actual Point child scalar values')
        expect('NoteGroup', 'addPitchControl', call('NoteGroup', 'getNumPitchControls', empty), 1, 'only Point added', effect=True)
        release(child)
        release(point)
        checked('NoteGroup', 'removePitchControl', empty, None, 1)
        expect('NoteGroup', 'removePitchControl', call('NoteGroup', 'getNumPitchControls', empty), 0, 'only Point removed', effect=True)
        release(empty)

        for name, wanted in source_ref.items():
            checked('NoteGroupReference', name, f['ref'], wanted)
        target = obj('NoteGroupReference', 'getTarget', f['ref'])
        expect('NoteGroupReference', 'getTarget', uuid(target), saved_group['uuid'], 'saved target UUID')
        release(target)
        ref_clone = obj('NoteGroupReference', 'clone', f['ref'])
        expect('NoteGroupReference', 'clone', read_ref(ref_clone), reference_expected, 'copied independent parameters and shared target')
        mutated = copy.deepcopy(saved_ref)
        for setter, field, value in [('setPitchOffset', 'pitchOffset', saved_ref.get('pitchOffset', 0) + 1),
                                     ('setTimeOffset', 'blickOffset', saved_ref.get('blickOffset', 0) + 1),
                                     ('setMuted', 'mute', not saved_ref.get('mute', False))]:
            checked('NoteGroupReference', setter, ref_clone, None, value)
            mutated[field] = value
            check_ref(setter, ref_clone, dict(ref_fields(mutated, saved_group, tempos), targetUUID=saved_group['uuid']))
        checked('NoteGroupReference', 'setTimeRange', ref_clone, None, 1, QUARTER)
        mutated.update(blickAbsoluteBegin=1, blickAbsoluteEnd=QUARTER + 1)
        check_ref('setTimeRange', ref_clone, dict(ref_fields(mutated, saved_group, tempos), targetUUID=saved_group['uuid']))
        checked('NoteGroupReference', 'setVoice', ref_clone, None, {'paramBreathiness': 0.25})
        mutated.setdefault('voice', {})['paramBreathiness'] = 0.25
        check_ref('setVoice', ref_clone, dict(ref_fields(mutated, saved_group, tempos), targetUUID=saved_group['uuid']))
        expect('NoteGroupReference', 'clone', read_ref(f['ref']), reference_expected, 'original Ref entirely unchanged', effect=True)
        release(ref_clone)

        axis = obj('TimeAxis', 'clone', f['axis'])
        expected_meters, expected_tempos = meter_marks(meters), tempo_marks(tempos)
        expect('TimeAxis', 'clone', {'meter': s.read_result(axis, 'TimeAxis.getAllMeasureMarks'),
                                    'tempo': s.read_result(axis, 'TimeAxis.getAllTempoMarks')},
               {'meter': expected_meters, 'tempo': expected_tempos}, 'all cloned marker values and integrals', AXIS)
        for name, wanted in [('getAllMeasureMarks', expected_meters), ('getAllTempoMarks', expected_tempos)]:
            exercised.add('TimeAxis.' + name)
            expect('TimeAxis', name, s.read_result(axis, 'TimeAxis.' + name), wanted, 'complete file marker integral', AXIS)
        checked('TimeAxis', 'getSecondsFromBlick', axis, seconds_at(QUARTER, tempos), QUARTER, oracle=AXIS)
        checked('TimeAxis', 'getBlickFromSeconds', axis, QUARTER, seconds_at(QUARTER, tempos), oracle=AXIS)
        bar = meters[0]['numerator'] * QUARTER * 4 // meters[0]['denominator']
        s.check(len(meters) == 1 and meters[0]['index'] == 0, 'admitted single initial meter for measure1 probe')
        checked('TimeAxis', 'getMeasureAt', axis, 1, bar, oracle=AXIS)
        checked('TimeAxis', 'getMeasureMarkAt', axis, expected_meters[0], 1, oracle=AXIS)
        checked('TimeAxis', 'getMeasureMarkAtBlick', axis, expected_meters[0], bar, oracle=AXIS)
        checked('TimeAxis', 'getTempoMarkAt', axis, expected_tempos[0], QUARTER, oracle=AXIS)
        measure = meters[-1]['index'] + 1000
        checked('TimeAxis', 'addMeasureMark', axis, None, measure, 3, 4, oracle=AXIS)
        new_meters = meters + [{'index': measure, 'numerator': 3, 'denominator': 4}]
        expect('TimeAxis', 'addMeasureMark', s.read_result(axis, 'TimeAxis.getAllMeasureMarks'), meter_marks(new_meters), 'added meter complete list and integrated position', AXIS, True)
        checked('TimeAxis', 'removeMeasureMark', axis, True, measure, oracle=AXIS)
        expect('TimeAxis', 'removeMeasureMark', s.read_result(axis, 'TimeAxis.getAllMeasureMarks'), expected_meters, 'original meter list restored', AXIS, True)
        position = tempos[-1]['position'] + QUARTER * 128
        checked('TimeAxis', 'addTempoMark', axis, None, position, 123.0, oracle=AXIS)
        new_tempos = tempos + [{'position': position, 'bpm': 123.0}]
        expect('TimeAxis', 'addTempoMark', s.read_result(axis, 'TimeAxis.getAllTempoMarks'), tempo_marks(new_tempos), 'added tempo complete list and seconds integral', AXIS, True)
        checked('TimeAxis', 'removeTempoMark', axis, True, position, oracle=AXIS)
        expect('TimeAxis', 'removeTempoMark', s.read_result(axis, 'TimeAxis.getAllTempoMarks'), expected_tempos, 'original tempo list restored', AXIS, True)
        expect('TimeAxis', 'clone', s.read_result(f['axis'], 'TimeAxis.getAllTempoMarks'), expected_tempos, 'original tempo unchanged by clone mutations', AXIS, True)
        release(axis)
        return {'methods': sorted(exercised), 'scope': '114 structural business cases; isolated clones and temporary Project members; file-based integrations'}
    finally:
        if sys.exc_info()[0] is None:
            for handle in tuple(local):
                s.release(handle)
