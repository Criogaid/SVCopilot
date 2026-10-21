"""Clone one extra Ref into another Track and edit its independent pitch offset."""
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
    check('Ref clone successful native library read', value.pop('libraryReadStatus') == 0)
    check('Ref clone complete saved library order and Notes', library == [
        {'uuid': group['uuid'], 'name': group.get('name', ''), 'notes': saved_notes(group)}
        for group in fixture['library']])
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        refs = [saved['mainRef'], *saved['groups']]
        check('Ref clone complete reference count ' + str(ti), len(track['refs']) == len(refs))
        for ri, ref in enumerate(track['refs']):
            check('Ref clone file raw clip bounds ' + str((ti, ri)),
                  ref.pop('timeRangeRaw') == [refs[ri]['blickAbsoluteBegin'], refs[ri]['blickAbsoluteEnd']])
            check('Ref clone independently saved local voice ' + str((ti, ri)),
                  ref['voiceState'] == canonical(refs[ri]['voice']))
    project_file_projection(value, fixture, check)


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    source_track, source_ref, destination_track, destination_ref = 6, 5, 0, 3
    saved = fixture['tracks'][source_track]['groups'][source_ref - 1]
    group = next(item for item in fixture['library'] if item['uuid'] == saved['groupID'])
    same('Ref clone fixed target Group', group['uuid'], '6824f696-94cf-4647-8f48-b811a7935241')
    same('Ref clone original pitch offset', saved['pitchOffset'], 0)
    same('Ref clone original library count', len(baseline['library']), 28)
    same('Ref clone initial clean history', [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    destination = fixture['tracks'][destination_track]['groups']
    check('Ref clone unique sorted middle insertion',
          destination[1]['blickAbsoluteBegin'] < saved['blickAbsoluteBegin'] < destination[2]['blickAbsoluteBegin'])
    project = obj('getProject')
    source = obj('getTrack', project, [source_track + 1])
    target = obj('getTrack', project, [destination_track + 1])
    original = obj('getGroupReference', source, [source_ref + 1])

    def free(token):
        same('release Ref clone owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def readback(label, token, pitch):
        same(label + ' time offset', bridge('getTimeOffset', token), saved['blickOffset'])
        same(label + ' pitch offset', bridge('getPitchOffset', token), pitch)
        same(label + ' clip onset', bridge('getOnset', token), saved['blickAbsoluteBegin'])
        same(label + ' clip end', bridge('getEnd', token), saved['blickAbsoluteEnd'])
        model = obj('getTarget', token)
        same(label + ' shared target UUID', bridge('getUUID', model), saved['groupID'])
        same(label + ' shared target Note count', bridge('getNumNotes', model), len(group['notes']))
        free(model)

    readback('Ref clone original', original, 0)
    bridge('Track.addGroupReference', target, [{'__handle__': original}], -32005)
    refused = native('ref-clone-refused')
    same('Ref clone attached original refusal atomic', semantic(refused['after']), semantic(baseline))
    same('Ref clone refusal capture read-only', semantic(refused['before']), semantic(refused['after']))
    same('Ref clone normal getter after native refusal', bridge('getNumGroups', target), 4)
    clone = obj('NoteGroupReference.clone', original)
    same('Ref clone attach transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Ref clone sorted Lua insertion index', bridge('Track.addGroupReference', target, [{'__handle__': clone}]), 4)

    def expected_fixture(present, edited):
        expected = copy.deepcopy(fixture)
        if present:
            copied = copy.deepcopy(saved)
            copied['pitchOffset'] = 1 if edited else 0
            expected['tracks'][destination_track]['groups'].insert(destination_ref - 1, copied)
        return expected

    def state(label, count, cursor, present, edited=False, action='read'):
        step = native(label, action)
        expected_file = expected_fixture(present, edited)
        fixture_projection(step['after'], expected_file, check)
        expected = semantic(baseline)
        if present:
            copied = {'uuid': saved['groupID'], 'name': group.get('name', ''),
                      'offset': saved['blickOffset'], 'pitchOffset': 1 if edited else 0,
                      'timeRangeRaw': [saved['blickAbsoluteBegin'], saved['blickAbsoluteEnd']],
                      'database': resolved_database(expected_file['tracks'][destination_track], destination_ref),
                      'localDatabase': copy.deepcopy(saved['database']),
                      'voiceState': canonical(saved['voice']), 'notes': saved_notes(group)}
            expected['tracks'][destination_track]['refs'].insert(destination_ref, copied)
        actual = semantic(step['after'])
        expected.pop('history'); actual.pop('history')
        same(label + ' full captured content from independent file expectation', actual, expected)
        same(label + ' library models and Notes remain identical', step['after']['library'], baseline['library'])
        same(label + ' actual two-transaction history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [count, cursor, bool(cursor)])
        if action == 'read':
            same(label + ' capture read-only', semantic(step['before']), semantic(step['after']))
        return step

    attached = state('ref-clone-attached', 1, 1, True)
    free(clone)
    released = state('ref-clone-wrapper-released', 1, 1, True)
    before, after = copy.deepcopy(attached['after']), copy.deepcopy(released['after'])
    before.pop('sessionActive', None); after.pop('sessionActive', None)
    same('Ref clone releasing wrapper preserves raw full snapshot', after, before)
    current = obj('getGroupReference', target, [4])
    readback('Ref clone reacquired after owner release', current, 0)
    same('Ref clone pitch transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Ref clone pitch setter VOID', bridge('NoteGroupReference.setPitchOffset', current, [1]), None)
    readback('Ref clone changed copy', current, 1)
    readback('Ref clone original remains independent', original, 0)
    state('ref-clone-pitch-changed', 2, 2, True, True)
    free(current)
    for label, action, cursor, present, edited in (
            ('ref-clone-undo-pitch', 'undo', 1, True, False),
            ('ref-clone-undo-add', 'undo', 0, False, False),
            ('ref-clone-redo-add', 'redo', 1, True, False),
            ('ref-clone-redo-pitch', 'redo', 2, True, True),
            ('ref-clone-undo-pitch-final', 'undo', 1, True, False),
            ('ref-clone-undo-add-final', 'undo', 0, False, False)):
        state(label, 2, cursor, present, edited, action)
        same(label + ' current Track reference count', bridge('getNumGroups', target), 5 if present else 4)
        if present:
            current = obj('getGroupReference', target, [4])
            readback(label + ' fresh copy', current, 1 if edited else 0)
            free(current)
    return {'sourceTrack': source_track, 'sourceRef': source_ref,
            'destinationTrack': destination_track, 'destinationRef': destination_ref,
            'returnedIndex': 4, 'groupUUID': saved['groupID'],
            'originalPitchOffset': 0, 'changedPitchOffset': 1, 'transactions': 2}
