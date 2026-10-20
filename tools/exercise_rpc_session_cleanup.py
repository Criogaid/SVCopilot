"""Representative RPC root/session cleanup using controller-owned native I/O."""
import copy
import json
import uuid


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    tracks = baseline['tracks']
    same('cleanup fixture main group is empty', tracks[0]['refs'][0]['notes'], [])
    same('cleanup starts at clean history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])

    def finish():
        if rpc('session.status')['active']:
            same('cleanup notifications finish', rpc('session.finish')['ok'], True)
        same('cleanup session inactive', rpc('session.status')['active'], False)

    def release():
        for token in reversed(handles):
            same('cleanup borrowed owner released', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.clear()
        finish()

    def model(label, state, expected, current_expected=None):
        same(label + ' complete tracks', state['tracks'], expected)
        for key in ('path', 'timeaxis'):
            same(label + ' ' + key, state[key], baseline[key])
        same(label + ' current track', state['current'],
             baseline['current'] if current_expected is None else current_expected)
        same(label + ' automation presence', 'automation' in state, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' observed automation', state['automation'], baseline['automation'])

    def history(label, state, cursor):
        same(label + ' actual history',
             [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [1, cursor, bool(cursor)])

    expected_singers = []
    seen = set()
    for track in tracks:
        for ref in track['refs']:
            database = ref['database']
            if not database['name'] or database['name'] in seen:
                continue
            seen.add(database['name'])
            expected_singers.append({'name': database['name'], 'vdbUri': database['name'],
                'version': database['version'], 'lang': database['language'], 'vendor': '', 'pitchRange': ''})
    singers = {'count': len(expected_singers), 'singers': expected_singers}
    check('project has actual nonempty bindings', bool(expected_singers))

    def raw(label, method, params, setup=1, capacity=4096, long_id=False,
            duplicate=None, code=None, result=None, active=False, mutates=False):
        identifier = 'i' * 80 if long_id else '列表 "\n🎵'
        wire = json.dumps({'jsonrpc': '2.0', 'id': identifier, 'method': method, 'params': params},
                          ensure_ascii=False, separators=(',', ':'))
        if duplicate:
            key, spelling = duplicate
            encoded = json.dumps(params[key], ensure_ascii=False)
            source = json.dumps(key) + ':' + encoded
            same(label + ' one duplicate source', wire.count(source), 1)
            wire = wire.replace(source, source + ',' + spelling + ':' + encoded, 1)
        step = native(label, 'rpc-dispatch', structured={
            'rawRpc': wire, 'rawRpcCapacity': capacity, 'rawRpcSetup': setup}, preserve_session=active)
        value = step['rawRpcC']
        same(label + ' exported C entry', step['rpcExported'], True)
        same(label + ' actual request', value['request'], wire)
        same(label + ' capacity and guards', [value['capacity'], value['guards']], [capacity, True])
        same(label + ' immediate session ownership', [value['activeBefore'], value['activeAfter']], [active, active])
        same(label + ' before environment', value['environmentBefore'], setup != 2)
        if long_id:
            same(label + ' unrepresentable response cleared', [value['status'], value['response']], [-1, ''])
        else:
            same(label + ' C terminal success', value['status'], 0)
            response = json.loads(value['response'])
            same(label + ' Unicode response identity', [response['jsonrpc'], response['id']], ['2.0', identifier])
            if code is None:
                same(label + ' actual result', response['result'], result)
            else:
                same(label + ' typed refusal code', response['error']['code'], code)
                if method in ('sv_add_notes', 'sv_batch_edit_notes'):
                    error = response['error']
                    same(label + ' zero partial batch and completed cleanup',
                         [error[key] for key in ('sdkCode', 'cleanupCode', 'added', 'notesCount')], [-4, 0, 0, 1])
        if not mutates:
            left, right = [copy.deepcopy(step[key]) for key in ('before', 'after')]
            left.pop('sessionActive', None)
            right.pop('sessionActive', None)
            same(label + ' complete model/history preserved', right, left)
        return step

    bad = {'trackIndex': 2147483647, 'timeUnit': 'blick', 'notes': [{}]}
    raw('cleanup-notes-cold-target', 'sv_add_notes', bad, setup=2, code=-32602)
    raw('cleanup-singers-cold', 'sv_list_singers', {}, setup=2, result=singers)
    raw('cleanup-singers-small', 'sv_list_singers', {}, capacity=128, code=-32006)
    raw('cleanup-singers-long', 'sv_list_singers', {}, capacity=128, long_id=True)
    raw('cleanup-track-duplicate-name', 'sv_add_track', {'name': 'must not appear'},
        duplicate=('name', '"name"'), code=-32602)
    raw('cleanup-track-duplicate-singer', 'sv_add_track', {'name': 'must not appear', 'singer': ''},
        duplicate=('singer', '"\\u0073inger"'), code=-32602)
    same('cleanup caller begins', rpc('session.begin')['active'], True)
    raw('cleanup-notes-caller-target', 'sv_batch_edit_notes', bad, setup=0, code=-32602, active=True)
    raw('cleanup-singers-caller', 'sv_list_singers', {}, setup=0, result=singers, active=True)
    same('both caller operations retain active session', rpc('session.status')['active'], True)
    finish()
    same('all refusal/read state remains baseline', native('cleanup-refused')['after'], baseline)

    # Every cold setup precedes creation of borrowed bridge handles.
    notes = [{'pitch': 60.75, 'onset': 10, 'duration': 3, 'lyrics': '冷态 "\n🎵', 'phonemes': 't a'},
             {'pitch': 62, 'onset': 20, 'duration': 4, 'lyrics': 'second', 'phonemes': ''}]
    params = {'trackIndex': 0, 'timeUnit': 'blick', 'notes': notes}
    expected = copy.deepcopy(tracks)
    expected[0]['refs'][0]['notes'] = [dict(note, pitch=int(note['pitch']), detune=0, language='') for note in notes]
    inserted = raw('cleanup-notes-cold-added', 'sv_add_notes', params, setup=2, mutates=True,
        result={'status': 'ok', 'diagStatus': 0, 'trackIndex': 0, 'added': 2, 'notesCount': 2,
                'durationBlick': 24, 'refreshed': True})['after']
    model('cold batch insertion', inserted, expected)
    history('cold batch insertion', inserted, 1)
    project = obj('getProject')
    track = obj('getTrack', project, [1])
    main = obj('getGroupReference', track, [1])
    group = obj('getTarget', main)
    same('official inserted note count', bridge('getNumNotes', group), 2)
    for index, note in enumerate(expected[0]['refs'][0]['notes']):
        handle = obj('getNote', group, [index + 1])
        for method, key in (('getPitch', 'pitch'), ('getOnset', 'onset'), ('getDuration', 'duration'),
                            ('getLyrics', 'lyrics'), ('getPhonemes', 'phonemes')):
            same('official cold batch ' + key, bridge(method, handle), note[key])
    release()
    for label, action, cursor in (('undo', 'undo', 0), ('redo', 'redo', 1), ('undo-final', 'undo', 0)):
        state = native('cleanup-notes-' + label, action)['after']
        model('batch ' + label, state, expected if cursor else tracks)
        history('batch ' + label, state, cursor)

    name = '新轨 "\n🎵'
    count = len(tracks)

    def selected_current(label, state, present):
        current = state['current']
        check(label + ' native selected Track exists', type(current) is int
              and 0 <= current < len(state['tracks']))
        if present:
            same(label + ' host selects new Track', current, count)
        # Each phase starts with released owners. Observe the actual view and
        # resolve its Track anew after history can reconstruct model objects.
        same(label + ' observation starts without held owners', handles, [])
        editor = obj('getMainEditor')
        selected = obj('MainEditorView.getCurrentTrack', editor)
        index = bridge('Track.getIndexInParent', selected)
        check(label + ' official one-based selection agrees with C',
              isinstance(index, (int, float)) and not isinstance(index, bool) and index == current + 1)
        release()
        return current

    same('normal add-track wire result', rpc('sv_add_track', {'name': name}, escape_name=True),
         {'status': 'ok', 'trackIndex': count, 'trackName': name})
    same('normal add-track implicit session closes', rpc('session.status')['active'], False)
    added = native('cleanup-track-added')['after']
    same('added Track leaves all existing data', added['tracks'][:count], tracks)
    same('exactly one attached Track', len(added['tracks']), count + 1)
    created = added['tracks'][-1]
    same('actual new Track name/index', [created['name'], created['index']], [name, count])
    same('one default main reference', len(created['refs']), 1)
    same('empty neutral main reference', [created['refs'][0][key] for key in ('offset', 'pitchOffset', 'notes')], [0, 0, []])
    selected_current('new Track selection', added, True)
    model('new Track complete surrounding state', added, added['tracks'], current_expected=count)
    history('new Track', added, 1)
    project = obj('getProject')
    same('official actual Track count', bridge('getNumTracks', project), count + 1)
    track = obj('getTrack', project, [count + 1])
    same('official actual new Track name', bridge('getName', track), name)
    same('official new Track main count', bridge('getNumGroups', track), 1)
    main = obj('getGroupReference', track, [1])
    group = obj('getTarget', main)
    same('official new main empty', bridge('getNumNotes', group), 0)
    same('official and C new main identity', bridge('getUUID', group), created['refs'][0]['uuid'])
    check('new main UUID is valid', uuid.UUID(created['refs'][0]['uuid']).int != 0
          and str(uuid.UUID(created['refs'][0]['uuid'])) == created['refs'][0]['uuid'])
    release()
    for label, action, cursor in (('undo', 'undo', 0), ('redo', 'redo', 1), ('undo-final', 'undo', 0)):
        state = native('cleanup-track-' + label, action)['after']
        wanted = tracks
        if cursor:
            # Track redo can reconstruct its embedded main group. Only this
            # newly created identity may change; every other field is exact.
            actual_uuid = state['tracks'][count]['refs'][0]['uuid']
            check('redo new main UUID is valid', uuid.UUID(actual_uuid).int != 0
                  and str(uuid.UUID(actual_uuid)) == actual_uuid)
            wanted = copy.deepcopy(added['tracks'])
            wanted[count]['refs'][0]['uuid'] = actual_uuid
        current = selected_current('Track ' + label + ' selection', state, bool(cursor))
        model('Track ' + label, state, wanted, current_expected=current)
        history('Track ' + label, state, cursor)
        if cursor:
            project = obj('getProject')
            track = obj('getTrack', project, [count + 1])
            main = obj('getGroupReference', track, [1])
            group = obj('getTarget', main)
            same('redo official and C new main identity', bridge('getUUID', group), actual_uuid)
            release()
    same('cleanup completes inactive', rpc('session.status')['active'], False)
    return {'projectBindings': len(expected_singers), 'coldBatch': 2, 'callerRetained': True,
            'trackDuplicateRefusals': 2, 'trackAdded': count}
