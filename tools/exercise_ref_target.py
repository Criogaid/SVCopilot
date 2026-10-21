"""Bind an empty Ref once, attach it, and reject replacing its target."""
import copy
import json
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from probe_track_retention import resolved_database
from probe_voice_state import canonical


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    for group in value['library']:
        group.pop('model')
        for note in group['notes']:
            note.pop('model')
    return value


def saved_notes(group):
    return [{'pitch': note['pitch'], 'onset': note['onset'], 'duration': note['duration'],
             'lyrics': note.get('lyrics', ''), 'phonemes': note.get('phonemes', ''),
             'detune': note.get('detune', 0),
             'language': note.get('attributes', {}).get('languageOverride', '')}
            for note in group['notes']]


def fixture_projection(snapshot, fixture, check):
    value = semantic(snapshot)
    library = value.pop('library')
    check('Ref target successful native library read', value.pop('libraryReadStatus') == 0)
    check('Ref target complete saved library order and Notes', library == [
        {'uuid': group['uuid'], 'name': group.get('name', ''), 'notes': saved_notes(group)}
        for group in fixture['library']])
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        refs = [saved['mainRef'], *saved['groups']]
        check('Ref target complete reference count ' + str(ti), len(track['refs']) == len(refs))
        for ri, ref in enumerate(track['refs']):
            check('Ref target file raw clip bounds ' + str((ti, ri)),
                  ref.pop('timeRangeRaw') == [refs[ri]['blickAbsoluteBegin'], refs[ri]['blickAbsoluteEnd']])
            check('Ref target independently saved local voice ' + str((ti, ri)),
                  ref['voiceState'] == canonical(refs[ri]['voice']))
    project_file_projection(value, fixture, check)


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    saved_group = fixture['library'][0]
    same('Ref target fixed library Group', saved_group['uuid'], '56a3c470-ed6b-4797-aa5c-ae21aa352877')
    same('Ref target fixed Note count', len(saved_group['notes']), 23)
    target_end = max(0, max(note['onset'] + note['duration'] for note in saved_group['notes']))
    check('Ref target distinct second library Group', fixture['library'][1]['uuid'] != saved_group['uuid'])
    same('Ref target initial clean history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    # C0D2F0 initializes the local descriptor with six empty strings and -2;
    # C18EE0 initializes the local acoustic overrides. These are not copied
    # from an existing Ref or from the new Ref's captured state.
    default = {'groupID': saved_group['uuid'], 'blickAbsoluteBegin': 0,
               'blickAbsoluteEnd': -1, 'blickOffset': 0, 'pitchOffset': 0,
               'voice': {}, 'database': {key: '' for key in
               ('name', 'language', 'phoneset', 'languageOverride', 'phonesetOverride', 'backendType')}}
    default['database']['version'] = '-2'
    check('Ref target unique first sorted insertion',
          fixture['tracks'][0]['groups'][0]['blickAbsoluteBegin'] > 0)
    project = obj('getProject')
    track = obj('getTrack', project, [1])

    def free(token):
        same('Ref target release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def readback(label, token):
        for method, expected in (('getTimeOffset', 0), ('getPitchOffset', 0),
                                 ('getOnset', 0), ('getEnd', target_end)):
            same(label + ' official ' + method, bridge('NoteGroupReference.' + method, token), expected)
        group = obj('NoteGroupReference.getTarget', token)
        same(label + ' target UUID', bridge('NoteGroup.getUUID', group), saved_group['uuid'])
        same(label + ' target Note count', bridge('NoteGroup.getNumNotes', group), len(saved_group['notes']))
        free(group)

    def state(label, count, cursor, present, action='read'):
        step = native(label, action)
        expected_file = copy.deepcopy(fixture)
        if present:expected_file['tracks'][0]['groups'].insert(0, copy.deepcopy(default))
        fixture_projection(step['after'], expected_file, check)
        expected = semantic(baseline)
        if present:
            copied = {'uuid': saved_group['uuid'], 'name': saved_group.get('name', ''),
                      'offset': 0, 'pitchOffset': 0, 'timeRangeRaw': [0, -1],
                      'database': resolved_database(expected_file['tracks'][0], 1),
                      'localDatabase': copy.deepcopy(default['database']),
                      'voiceState': canonical({}), 'notes': saved_notes(saved_group)}
            expected['tracks'][0]['refs'].insert(1, copied)
        actual = semantic(step['after'])
        expected.pop('history'); actual.pop('history')
        same(label + ' complete independently expected content', actual, expected)
        same(label + ' raw library models unchanged', step['after']['library'], baseline['library'])
        same(label + ' actual attachment history',
             [step['after']['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [count, cursor, bool(cursor)])
        if action == 'read':same(label + ' capture read-only', semantic(step['before']), semantic(step['after']))
        return step

    reference = obj('SV.create', values=['NoteGroupReference'])
    group = obj('Project.getNoteGroup', project, [1])
    same('Ref target first binding VOID', bridge('NoteGroupReference.setTarget', reference, [{'__handle__': group}]), None)
    free(group)
    state('ref-target-bound-detached', 0, 0, False)
    readback('Ref target detached owner after native finish', reference)
    same('Ref target attach transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Ref target sorted Lua insertion index', bridge('Track.addGroupReference', track, [{'__handle__': reference}]), 2)
    attached = state('ref-target-attached', 1, 1, True)
    free(reference)
    released = state('ref-target-wrapper-released', 1, 1, True)
    before, after = copy.deepcopy(attached['after']), copy.deepcopy(released['after'])
    before.pop('sessionActive', None); after.pop('sessionActive', None)
    same('Ref target release preserves complete raw snapshot', after, before)
    reference = obj('Track.getGroupReference', track, [2])
    readback('Ref target attached reacquired', reference)
    other = obj('Project.getNoteGroup', project, [2])
    same('Ref target different real Group', bridge('NoteGroup.getUUID', other), fixture['library'][1]['uuid'])
    bridge('NoteGroupReference.setTarget', reference, [{'__handle__': other}], -32005)
    free(other)
    readback('Ref target refusal keeps first binding', reference)
    state('ref-target-refused-retarget', 1, 1, True)
    free(reference)
    state('ref-target-undo', 1, 0, False, 'undo')
    state('ref-target-redo', 1, 1, True, 'redo')
    reference = obj('Track.getGroupReference', track, [2])
    readback('Ref target redo fresh owner', reference)
    free(reference)
    state('ref-target-undo-final', 1, 0, False, 'undo')
    return {'libraryGroup': 0, 'destinationTrack': 0, 'destinationRef': 1,
            'returnedIndex': 2, 'groupUUID': saved_group['uuid'], 'notes': 23, 'transactions': 1}
