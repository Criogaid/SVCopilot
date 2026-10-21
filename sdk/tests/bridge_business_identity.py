"""Five focused identity/deep-copy corrections to the native business ledger.

Expected values come from the saved fixture or explicit mutation input. Original
objects are read while copies still differ. The serial runner owns transport,
all exceptional cleanup and final same-process fixture restoration.
"""
import copy
import sys

from bridge_business_note import expected_note, fixture_note
from bridge_business_structure import QUARTER, meter_marks, tempo_marks, ref_fields

FILE = 'Synthesizer V Studio 2 Pro - Sample Project.svp; extras-only fixture traversal and explicit independent input'
CLONE = 'captures/revalidation-20261020/group-clone/static-v1; track-clone/static-v1; native owned clone/child contracts'
PARENT = 'captures/revalidation-20261020/nested-bindings/static-v1/functions/getParent_body.json; actual scratch ownership graph'
AXIS = 'captures/revalidation-20261019/timeaxis-final/static; independent file meter/tempo integration'


def run(s, f):
    data = s.fixture_data
    ti, ri, saved_group, saved_note = fixture_note(data)
    saved_track = data['tracks'][ti]
    saved_ref = saved_track['groups'][ri - 1]
    library = {group['uuid']: group for group in data['library']}
    expected_first = expected_note(saved_note)
    tempos, meters = data['time']['tempo'], data['time']['meter']
    permanent = {value for value in f.values() if type(value) is int}
    owners = set()
    cases = []

    def call(method, receiver, args=()):
        return s.call(method, args=args, receiver=receiver)

    def own(value):
        token = s.own(value)
        if token not in permanent:
            owners.add(token)
        return token

    def release(token):
        if token in owners:
            s.release(token)
            owners.remove(token)

    def expect(method, actual, expected, label, oracle, effect=False):
        s.expect(method, actual, expected, label, oracle,
                 dimension='effect' if effect else 'return_value')

    def read_note(token):
        return {name: (s.read_result(token, 'Note.' + name) if name == 'getAttributes'
                       else call('Note.' + name, token)) for name in expected_first}

    def target_uuid(reference):
        target = own(call('NoteGroupReference.getTarget', reference))
        value = call('NoteGroup.getUUID', target)
        release(target)
        return value

    def read_ref(reference):
        names = ('getOnset', 'getEnd', 'getDuration', 'getPitchOffset', 'getTimeOffset',
                 'isMuted', 'isMain', 'isInstrumental', 'getVoice')
        result = {name: call('NoteGroupReference.' + name, reference) for name in names}
        result['targetUUID'] = target_uuid(reference)
        return result

    def expected_ref(saved):
        return dict(ref_fields(saved, library[saved['groupID']], tempos), targetUUID=saved['groupID'])

    def axis_projection(axis):
        return {'meter': s.read_result(axis, 'TimeAxis.getAllMeasureMarks'),
                'tempo': s.read_result(axis, 'TimeAxis.getAllTempoMarks')}

    try:
        # A source check after add/remove restoration cannot detect shared
        # marker storage. Read it at each genuinely different copy state.
        axis_result = call('TimeAxis.clone', f['axis'])
        axis = own(axis_result)
        original_axis = {'meter': meter_marks(meters), 'tempo': tempo_marks(tempos)}
        expect('TimeAxis.clone', {'type': axis_result.get('__type__'), **axis_projection(axis)},
               {'type': 'TimeAxis', **original_axis}, 'full initial copied marker values', AXIS)
        measure = max(mark['index'] for mark in meters) + 1000
        expect('TimeAxis.addMeasureMark', call('TimeAxis.addMeasureMark', axis, [measure, 3, 4]),
               None, 'copy-only added meter VOID', AXIS)
        meter_copy = {'meter': meter_marks(meters + [{'index': measure, 'numerator': 3, 'denominator': 4}]),
                      'tempo': original_axis['tempo']}
        expect('TimeAxis.clone', axis_projection(axis), meter_copy,
               'copy has the extra meter while source is tested', AXIS, True)
        expect('TimeAxis.clone', axis_projection(f['axis']), original_axis,
               'original full meter and tempo unchanged DURING copied meter addition', AXIS, True)
        expect('TimeAxis.removeMeasureMark', call('TimeAxis.removeMeasureMark', axis, [measure]),
               True, 'remove only copied meter', AXIS)
        position = max(mark['position'] for mark in tempos) + 128 * QUARTER
        expect('TimeAxis.addTempoMark', call('TimeAxis.addTempoMark', axis, [position, 123.0]),
               None, 'copy-only added tempo VOID', AXIS)
        tempo_copy = {'meter': original_axis['meter'],
                      'tempo': tempo_marks(tempos + [{'position': position, 'bpm': 123.0}])}
        expect('TimeAxis.clone', axis_projection(axis), tempo_copy,
               'copy has the extra tempo while source is tested', AXIS, True)
        expect('TimeAxis.clone', axis_projection(f['axis']), original_axis,
               'original full meter and tempo unchanged DURING copied tempo addition', AXIS, True)
        expect('TimeAxis.removeTempoMark', call('TimeAxis.removeTempoMark', axis, [position]),
               True, 'remove only copied tempo', AXIS)
        release(axis)
        cases.append({'method': 'TimeAxis.clone', 'case': 'source-before-copy-restoration',
                      'fields': ['all meter markers', 'all tempo markers', 'integrated coordinates']})

        # The original Note and scratch Note intentionally have identical values.
        # Their different parent Group UUIDs provide the necessary identity key.
        scratch_uuid = call('NoteGroup.getUUID', f['scratch_group'])
        s.check(scratch_uuid != saved_group['uuid'], 'scratch/source Groups have distinct actual UUIDs')
        retakes = own(call('Note.getRetakes', f['scratch_note']))
        parent = own(call('RetakeList.getParent', retakes))
        parent_group = own(call('Note.getParent', parent))
        expect('RetakeList.getParent',
               {'groupUUID': call('NoteGroup.getUUID', parent_group),
                'noteIndex': call('Note.getIndexInParent', parent), 'note': read_note(parent)},
               {'groupUUID': scratch_uuid, 'noteIndex': 1, 'note': expected_first},
               'returned Note belongs to scratch Group, not identical original Note', PARENT)
        release(parent_group)
        release(parent)
        release(retakes)
        cases.append({'method': 'RetakeList.getParent', 'case': 'scratch-group-identity',
                      'fields': ['parent Group UUID', 'Note index1', 'file Note values']})

        # A parent Track name copied from the source is not a distinguishing key.
        # Change the owned copy first, then resolve the Mixer parent anew.
        track = own(call('Track.clone', f['track']))
        unique_name = 'SV2 business Mixer parent identity witness'
        s.check(unique_name != saved_track['name'], 'explicit copy name differs from original source name')
        expect('Track.setName', call('Track.setName', track, [unique_name]), None,
               'name only the detached copy before parent lookup', FILE)
        mixer = own(call('Track.getMixer', track))
        parent = own(call('TrackMixer.getParent', mixer))
        expect('TrackMixer.getParent',
               {'name': call('Track.getName', parent), 'index': call('Track.getIndexInParent', parent)},
               {'name': unique_name, 'index': 0},
               'returned parent is the distinctly named detached Track', PARENT)
        expect('TrackMixer.getParent', call('Track.getName', f['track']), saved_track['name'],
               'parent identity setup leaves original source name unchanged', FILE, True)
        release(parent)
        release(mixer)
        release(track)
        cases.append({'method': 'TrackMixer.getParent', 'case': 'distinguish-original-and-copy',
                      'fields': ['explicit unique copy name', 'detached parent index0', 'source name unchanged']})

        # Copying Note pointers would preserve initial values and counts. A pitch
        # write is safe on either model and distinguishes real independent data.
        group_result = call('NoteGroup.clone', f['group'])
        group = own(group_result)
        note = own(call('NoteGroup.getNote', group, [1]))
        scale = copy.deepcopy(saved_group.get('scale', {'type': 'Major', 'root': 'C'}))
        expect('NoteGroup.clone',
               {'type': group_result.get('__type__'), 'name': call('NoteGroup.getName', group),
                'count': call('NoteGroup.getNumNotes', group), 'scale': call('NoteGroup.getScale', group),
                'firstNote': read_note(note), 'parent': call('NoteGroup.getParent', group)},
               {'type': 'NoteGroup', 'name': saved_group['name'], 'count': len(saved_group['notes']),
                'scale': scale, 'firstNote': expected_first, 'parent': None},
               'copied selected Group/first-Note business projection', FILE + '; ' + CLONE)
        pitch = saved_note['pitch'] + (1 if saved_note['pitch'] < 127 else -1)
        expect('Note.setPitch', call('Note.setPitch', note, [pitch]), None,
               'change first Note owned by copied Group', FILE)
        changed_note = dict(expected_first, getPitch=pitch)
        expect('NoteGroup.clone', read_note(note), changed_note,
               'copied first Note has explicit pitch change and other fields preserved', FILE, True)
        expect('NoteGroup.clone', read_note(f['note']), expected_first,
               'complete original first Note unchanged while copied Note differs', FILE, True)
        release(note)
        release(group)
        cases.append({'method': 'NoteGroup.clone', 'case': 'first-copied-Note-independence',
                      'fields': list(expected_first), 'scope': 'first selected Note, not all possible child kinds'})

        # Track extra Refs are separate parameter objects sharing existing library
        # targets. Do not confuse target-Group sharing with Ref-object sharing.
        track_result = call('Track.clone', f['track'])
        track = own(track_result)
        copied_refs = []
        for index in range(len(saved_track['groups'])):
            child = own(call('Track.getGroupReference', track, [index + 2]))
            copied_refs.append(read_ref(child))
            release(child)
        expect('Track.clone',
               {'type': track_result.get('__type__'), 'name': call('Track.getName', track),
                'count': call('Track.getNumGroups', track), 'extras': copied_refs},
               {'type': 'Track', 'name': saved_track['name'], 'count': len(saved_track['groups']) + 1,
                'extras': [expected_ref(ref) for ref in saved_track['groups']]},
               'every copied extra Ref parameter and existing library target', FILE + '; ' + CLONE)
        child = own(call('Track.getGroupReference', track, [ri + 1]))
        pitch_offset = saved_ref.get('pitchOffset', 0) + 1
        expect('NoteGroupReference.setPitchOffset', call('NoteGroupReference.setPitchOffset', child, [pitch_offset]),
               None, 'change only copied Track extra Ref pitch offset', FILE)
        changed_ref = expected_ref(saved_ref)
        changed_ref['getPitchOffset'] = pitch_offset
        expect('Track.clone', read_ref(child), changed_ref,
               'copied Ref explicit offset with all other selected parameters preserved', FILE, True)
        expect('Track.clone', read_ref(f['ref']), expected_ref(saved_ref),
               'complete original selected Ref unchanged while copied Ref differs', FILE, True)
        release(child)
        release(track)
        cases.append({'method': 'Track.clone', 'case': 'copied-extra-Ref-independence',
                      'fields': list(changed_ref), 'scope': 'all initial extra values; first selected extra mutation'})
        return {'closes': [case['method'] for case in cases], 'cases': cases,
                'scope': 'five focused identity/alias cases; no attached member deletion or new lifetime matrix'}
    finally:
        # Unknown completion or an exception belongs to the single outer owner;
        # do not obscure the first failure with follow-up cleanup requests.
        if sys.exc_info()[0] is None:
            for token in tuple(owners):
                s.release(token)
