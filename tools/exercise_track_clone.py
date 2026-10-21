"""Clone a populated Track, release its owner, and edit only its Mixer pan."""
import copy
import json
from pathlib import Path
import uuid

from probe_factory_arities import file_projection as project_file_projection
from probe_voice_state import canonical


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
    library = value.pop('library')
    check('Track clone native library read', value.pop('libraryReadStatus') == 0)
    expected = []
    for group in fixture['library']:
        notes = [{'pitch': n['pitch'], 'onset': n['onset'], 'duration': n['duration'],
                  'lyrics': n.get('lyrics', ''), 'phonemes': n.get('phonemes', ''),
                  'detune': n.get('detune', 0),
                  'language': n.get('attributes', {}).get('languageOverride', '')}
                 for n in group['notes']]
        expected.append({'uuid': group['uuid'], 'name': group.get('name', ''), 'notes': notes})
    check('Track clone complete saved library', library == expected)
    check('Track clone complete saved Track count', len(value['tracks']) == len(fixture['tracks']))
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        refs = [saved['mainRef'], *saved['groups']]
        check('Track clone saved Ref count ' + str(ti), len(track['refs']) == len(refs))
        for ri, ref in enumerate(track['refs']):
            check('Track clone saved raw bounds ' + str((ti, ri)),
                  ref.pop('timeRangeRaw') == [refs[ri]['blickAbsoluteBegin'], refs[ri]['blickAbsoluteEnd']])
            check('Track clone saved local voice ' + str((ti, ri)),
                  ref['voiceState'] == canonical(refs[ri]['voice']))
    project_file_projection(value, fixture, check)


def observe(bridge, obj, rpc, same, check, handles, snapshot, label, orders, cursor):
    def free(token):
        same(label + ' release observation owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)
    current = snapshot['current']
    check(label + ' native selected Track valid', type(current) is int and 0 <= current < len(snapshot['tracks']))
    editor = obj('getMainEditor')
    selected = obj('MainEditorView.getCurrentTrack', editor)
    same(label + ' official selected Track index', bridge('Track.getIndexInParent', selected), current + 1)
    free(selected); free(editor)
    project = obj('getProject')
    actual = []
    for index in range(len(snapshot['tracks'])):
        track = obj('getTrack', project, [index + 1])
        actual.append(bridge('Track.getDisplayOrder', track))
        free(track)
    free(project)
    same(label + ' independent display order array', actual, orders)
    return {'label': label, 'rpc_cursor': cursor, 'currentIndex': current,
            'displayOrders': actual, 'mainUUID': None}


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    baseline = dict(baseline)
    initial_cursor = baseline.pop('_initial_rpc_cursor')
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    source_index, clone_index = 6, 11
    saved = fixture['tracks'][source_index]
    same('Track clone original Track count', len(baseline['tracks']), clone_index)
    same('Track clone source extra Ref count', len(saved['groups']), 10)
    same('Track clone source empty main Notes', saved['mainGroup']['notes'], [])
    same('Track clone initial pan', saved['mixer']['pan'], 0)
    same('Track clone initial clean history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    observations = []
    generation = None
    previous_uuids = {t['refs'][0]['uuid'] for t in baseline['tracks']} | {g['uuid'] for g in baseline['library']}

    def free(token):
        same('Track clone release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def state(label, count, history_cursor, present, edited=False, action='read', step=None):
        nonlocal generation
        step = step or native(label, action)
        value = step['after']
        orders = [t['dispOrder'] + int(present and t['dispOrder'] >= saved['dispOrder']) + 1
                  for t in fixture['tracks']]
        if present:orders.append(saved['dispOrder'] + 1)
        observation = observe(bridge, obj, rpc, same, check, handles, value, label,
                              orders, step['rpc_cursor_after'])
        if label != 'track-clone-initial':
            same(label + ' original source name', bridge('Track.getName', source), saved['name'])
            same(label + ' original Mixer remains independent', bridge('TrackMixer.getPan', source_mixer), 0)
        if label in ('track-clone-initial', 'track-clone-refused'):
            same(label + ' unchanged selection', value['current'], baseline['current'])
        expected_file = copy.deepcopy(fixture)
        if present:
            same(label + ' host selects attached clone', value['current'], clone_index)
            track = obj('getTrack', project, [clone_index + 1])
            mixer = obj('getMixer', track)
            same(label + ' copy official pan', bridge('TrackMixer.getPan', mixer), 0.375 if edited else 0)
            ref = obj('getGroupReference', track, [1])
            group = obj('getTarget', ref)
            identifier = bridge('NoteGroup.getUUID', group)
            check(label + ' canonical nonzero main UUID', str(uuid.UUID(identifier)) == identifier and uuid.UUID(identifier).int != 0)
            same(label + ' official main UUID matches C', identifier, value['tracks'][clone_index]['refs'][0]['uuid'])
            if generation is None:
                check(label + ' regenerated main UUID', identifier not in previous_uuids)
                previous_uuids.add(identifier); generation = identifier
            else:same(label + ' current generation UUID stable', identifier, generation)
            observation['mainUUID'] = identifier
            for token in (group, ref, mixer, track):free(token)
            copied = copy.deepcopy(saved)
            copied['mainGroup']['uuid'] = identifier
            copied['mainRef']['groupID'] = identifier
            copied['mixer']['pan'] = 0.375 if edited else 0
            expected_file['tracks'].append(copied)
        else:generation = None
        observations.append(observation)
        fixture_projection(value, expected_file, check)
        expected = semantic(baseline)
        if present:
            copied = copy.deepcopy(baseline['tracks'][source_index])
            copied['index'] = clone_index
            copied['refs'][0]['uuid'] = observation['mainUUID']
            copied['mixer']['pan'] = 0.375 if edited else 0
            expected['tracks'].append(copied)
        expected.pop('current'); expected.pop('history')
        actual = semantic(value); actual.pop('current'); actual.pop('history')
        same(label + ' complete captured content', actual, expected)
        same(label + ' library raw models unchanged', value['library'], baseline['library'])
        same(label + ' history', [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [count, history_cursor, bool(history_cursor)])
        if action == 'read' and label != 'track-clone-initial':
            same(label + ' capture read-only', semantic(step['before']), semantic(value))
        return step

    # The initial observation cursor is supplied by the initial native capture.
    state('track-clone-initial', 0, 0, False,
          step={'before': baseline, 'after': baseline, 'rpc_cursor_after': initial_cursor})
    project = obj('getProject')
    source = obj('getTrack', project, [source_index + 1])
    source_mixer = obj('getMixer', source)
    bridge('Project.addTrack', project, [{'__handle__': source}], -32005)
    state('track-clone-refused', 0, 0, False)
    same('Track clone getter after refusal', bridge('Project.getNumTracks', project), clone_index)
    clone = obj('Track.clone', source)
    same('Track clone attach transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Track clone append Lua index', bridge('Project.addTrack', project, [{'__handle__': clone}]), clone_index + 1)
    attached = state('track-clone-attached', 1, 1, True)
    free(clone)
    released = state('track-clone-wrapper-released', 1, 1, True)
    before, after = copy.deepcopy(attached['after']), copy.deepcopy(released['after'])
    before.pop('sessionActive', None); after.pop('sessionActive', None)
    same('Track clone release preserves complete raw model', after, before)
    track = obj('getTrack', project, [clone_index + 1])
    mixer = obj('getMixer', track)
    same('Track clone pan transaction VOID', bridge('Project.newUndoRecord', project), None)
    same('Track clone pan setter VOID', bridge('TrackMixer.setPan', mixer, [0.375]), None)
    state('track-clone-pan-changed', 2, 2, True, True)
    free(mixer); free(track)
    for label, action, cursor, present, edited in (
            ('track-clone-undo-pan', 'undo', 1, True, False),
            ('track-clone-undo-add', 'undo', 0, False, False),
            ('track-clone-redo-add', 'redo', 1, True, False),
            ('track-clone-redo-pan', 'redo', 2, True, True),
            ('track-clone-undo-pan-final', 'undo', 1, True, False),
            ('track-clone-undo-add-final', 'undo', 0, False, False)):
        state(label, 2, cursor, present, edited, action)
    return {'sourceTrack': source_index, 'destinationTrack': clone_index,
            'returnedIndex': clone_index + 1, 'originalPan': 0, 'changedPan': 0.375,
            'transactions': 2, 'observations': observations}
