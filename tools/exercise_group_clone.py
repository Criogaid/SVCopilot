"""Clone an existing library Group, append it, and edit its independent Note."""
import copy
import json
import uuid
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    for group in value['library']:
        group.pop('model')
        for note in group['notes']:
            note.pop('model')
    return value


def fixture_projection(snapshot, fixture, check):
    value = semantic(snapshot)
    actual = value.pop('library')
    check('library native read status', value.pop('libraryReadStatus') == 0)
    expected = [{'uuid': group['uuid'], 'name': group.get('name', ''), 'notes': [
        {'pitch': note['pitch'], 'onset': note['onset'], 'duration': note['duration'],
         'lyrics': note.get('lyrics', ''), 'phonemes': note.get('phonemes', ''),
         'detune': note.get('detune', 0),
         'language': note.get('attributes', {}).get('languageOverride', '')}
        for note in group['notes']]} for group in fixture['library']]
    check('complete saved library order and seven Note fields', actual == expected)
    project_file_projection(value, fixture, check)


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    source = baseline['library'][0]
    same('fixed library source UUID', source['uuid'], '56a3c470-ed6b-4797-aa5c-ae21aa352877')
    same('fixed source count and library count', [len(source['notes']), len(baseline['library'])], [23, 28])
    same('initial clean history', [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    original_pitch = source['notes'][0]['pitch']
    changed_pitch = original_pitch + 1
    check('clone pitch remains valid', 0 <= original_pitch < changed_pitch <= 127)
    project = obj('getProject')
    original = obj('Project.getNoteGroup', project, [1])
    same('official original UUID', bridge('getUUID', original), source['uuid'])
    bridge('Project.addNoteGroup', project, [{'__handle__': original}], -32005)
    refused = native('group-clone-refused')
    same('attached original refusal atomic full state', semantic(refused['after']), semantic(baseline))
    same('attached original refusal capture read-only', semantic(refused['before']), semantic(refused['after']))

    clone = obj('NoteGroup.clone', original)
    clone_uuid = bridge('getUUID', clone)
    check('fresh native clone UUID', isinstance(clone_uuid, str)
          and str(uuid.UUID(clone_uuid)) == clone_uuid
          and clone_uuid not in [group['uuid'] for group in baseline['library']])
    same('new add transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('default append actual Lua index', bridge('Project.addNoteGroup', project, [{'__handle__': clone}]), 29)

    def free(token):
        same('release clone reader owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def state(label, count, cursor, present, edited=False, action='read'):
        step = native(label, action)
        expected = semantic(baseline)
        if present:
            added = copy.deepcopy(expected['library'][0])
            added['uuid'] = clone_uuid
            if edited:
                added['notes'][0]['pitch'] = changed_pitch
            expected['library'].append(added)
        actual = semantic(step['after'])
        expected.pop('history')
        actual.pop('history')
        same(label + ' complete library and other captured state', actual, expected)
        same(label + ' actual two-transaction history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        same(label + ' all original Group and Note addresses remain stable',
             [(group['model'], [note['model'] for note in group['notes']])
              for group in step['after']['library'][:28]],
             [(group['model'], [note['model'] for note in group['notes']])
              for group in baseline['library']])
        if action == 'read':
            same(label + ' capture read-only', semantic(step['before']), semantic(step['after']))
        if present:
            observed_source, observed_clone = step['after']['library'][0], step['after']['library'][28]
            check(label + ' independent native Group models',
                  type(observed_clone['model']) is int and observed_clone['model'] > 0
                  and observed_clone['model'] != observed_source['model'])
            source_models = {note['model'] for note in observed_source['notes']}
            clone_models = [note['model'] for note in observed_clone['notes']]
            check(label + ' all 23 independent native Note models',
                  len(clone_models) == len(set(clone_models)) == 23
                  and all(type(model) is int and model > 0 and model not in source_models for model in clone_models))
        return step

    appended = state('group-clone-appended', 1, 1, True)
    free(clone)
    released = state('group-clone-wrapper-released', 1, 1, True)
    before_release, after_release = copy.deepcopy(appended['after']), copy.deepcopy(released['after'])
    before_release.pop('sessionActive', None)
    after_release.pop('sessionActive', None)
    same('released clone wrapper preserves complete raw model and addresses', after_release, before_release)
    clone = obj('Project.getNoteGroup', project, [29])
    same('reacquired clone UUID after owner release', bridge('getUUID', clone), clone_uuid)
    note = obj('getNote', clone, [1])
    same('reacquired clone initial pitch', bridge('getPitch', note), original_pitch)
    same('new independent pitch transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('clone first Note pitch setter VOID', bridge('Note.setPitch', note, [changed_pitch]), None)
    same('actual clone first Note pitch', bridge('getPitch', note), changed_pitch)
    state('group-clone-pitch-changed', 2, 2, True, True)
    free(note)
    free(clone)

    for label, action, cursor, present, edited in (
            ('group-clone-undo-pitch', 'undo', 1, True, False),
            ('group-clone-undo-add', 'undo', 0, False, False),
            ('group-clone-redo-add', 'redo', 1, True, False),
            ('group-clone-redo-pitch', 'redo', 2, True, True),
            ('group-clone-undo-pitch-final', 'undo', 1, True, False),
            ('group-clone-undo-add-final', 'undo', 0, False, False)):
        state(label, 2, cursor, present, edited, action)
        same(label + ' actual official library count', bridge('Project.getNumNoteGroupsInLibrary', project), 29 if present else 28)
        if present:
            current = obj('Project.getNoteGroup', project, [29])
            same(label + ' fresh clone UUID', bridge('getUUID', current), clone_uuid)
            current_note = obj('getNote', current, [1])
            same(label + ' fresh clone pitch', bridge('getPitch', current_note), changed_pitch if edited else original_pitch)
            free(current_note)
            free(current)
    return {'sourceIndex': 0, 'sourceUUID': source['uuid'], 'cloneUUID': clone_uuid,
            'initialLibraryCount': 28, 'appendedIndex': 29, 'noteCount': 23,
            'originalPitch': original_pitch, 'changedPitch': changed_pitch, 'transactions': 2}
