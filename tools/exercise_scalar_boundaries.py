"""Bounded scalar/name live cases; the product controller owns all I/O."""
import copy
import json


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    scalar = 'sv_set_group_ref_pitch_offset'
    name_set = 'sv_set_track_name'
    tracks = baseline['tracks']
    ti, ri = next((ti, ri) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ref['notes'])
    indices = {'trackIndex': ti, 'refIndex': ri}
    check('populated scalar reference and second name target', ri > 0 and len(tracks) > 1)
    check('pitch requests really change the reference', tracks[ti]['refs'][ri]['pitchOffset'] not in (2, -3))
    same('scalar boundary history starts empty',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])

    def finish():
        if rpc('session.status')['active']:
            same('scalar notifications finish', rpc('session.finish')['ok'], True)
        same('scalar session finished', rpc('session.status')['active'], False)

    def model(label, state, expected=None):
        same(label + ' complete tracks', state['tracks'], tracks if expected is None else expected)
        for key in ('timeaxis', 'path'):
            same(label + ' ' + key, state[key], baseline[key])
        same(label + ' automation presence', 'automation' in state, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' automation', state['automation'], baseline['automation'])
        same(label + ' selection', state['current'], baseline['current'])

    def unchanged(label, step):
        left, right = copy.deepcopy(step['before']), copy.deepcopy(step['after'])
        # A deliberately cold setup destroys only the script environment.
        # Model/history content remains independently observable afterwards.
        left.pop('sessionActive', None)
        right.pop('sessionActive', None)
        same(label + ' complete state unchanged', right, left)

    def typed_error(label, method, response, code, sdk, attempted=False):
        error = response['error']
        field = 'mutationMayHaveOccurred' if method in (name_set, 'sv_get_track_name', 'sv_track_add_main_ref') else 'attempted'
        same(label + ' typed error',
             [error['code'], error['sdkCode'], error['cleanupCode'], error[field]],
             [code, sdk, 0, attempted])

    def raw(label, method, params, setup=1, capacity=4096, long_id=False, duplicate=None,
            code=None, sdk=None, active=False, attempted=False):
        identifier = 'i' * 80 if long_id else 55
        wire = json.dumps({'jsonrpc': '2.0', 'id': identifier, 'method': method, 'params': params},
                          ensure_ascii=False, separators=(',', ':'))
        if duplicate:
            key, encoded_key = duplicate
            original = json.dumps(key) + ':' + json.dumps(params[key], ensure_ascii=False, separators=(',', ':'))
            inserted = original + ',' + encoded_key + ':' + json.dumps(params[key], ensure_ascii=False, separators=(',', ':'))
            same(label + ' one source duplicate key', wire.count(original), 1)
            wire = wire.replace(original, inserted, 1)
        step = native(label, 'rpc-dispatch', structured={
            'rawRpc': wire, 'rawRpcCapacity': capacity, 'rawRpcSetup': setup}, preserve_session=active)
        result = step['rawRpcC']
        same(label + ' actual deployed C export', step['rpcExported'], True)
        same(label + ' exact C request', result['request'], wire)
        same(label + ' C capacity', result['capacity'], capacity)
        same(label + ' guarded C output', result['guards'], True)
        same(label + ' before session', result['activeBefore'], active)
        same(label + ' after session', result['activeAfter'], active)
        same(label + ' starting environment', result['environmentBefore'], setup != 2)
        if capacity < 4096:
            same(label + ' unrepresentable response cleared', [result['status'], result['response']], [-1, ''])
            same(label + ' preflight preserves environment', result['sameEnvironment'], True)
        else:
            same(label + ' complete C dispatch', result['status'], 0)
            response = json.loads(result['response'])
            same(label + ' response identity', [response['jsonrpc'], response['id']], ['2.0', identifier])
            typed_error(label, method, response, code, sdk, attempted)
        unchanged(label, step)
        return step

    # Cold failures run before creating any bridge handles. The actual C call
    # records session state before snapshot getters can initialize it again.
    raw('scalar-cold-target', scalar, {**indices, 'trackIndex': len(tracks), 'value': 2.75},
        setup=2, code=-32000, sdk=-4)
    raw('name-cold-target', name_set, {'trackIndex': len(tracks), 'name': 'unused'},
        setup=2, code=-32004, sdk=-4)
    raw('main-ref-attached', 'sv_track_add_main_ref', {'trackIndex': ti},
        setup=2, code=-32602, sdk=-3, attempted=True)

    for label, method, params, key, spelling in (
        ('scalar-duplicate-value', scalar, {**indices, 'value': 2.75}, 'value', '"value"'),
        ('scalar-duplicate-track', scalar, {**indices, 'value': 2.75}, 'trackIndex', '"trackIndex"'),
        ('scalar-duplicate-escaped-ref', scalar, {**indices, 'value': 2.75}, 'refIndex', '"\\u0072efIndex"'),
        ('name-duplicate-name', name_set, {'trackIndex': 1, 'name': 'unused'}, 'name', '"name"'),
        ('name-duplicate-track', name_set, {'trackIndex': 1, 'name': 'unused'}, 'trackIndex', '"trackIndex"'),
        ('name-read-duplicate-track', 'sv_get_track_name', {'trackIndex': 1}, 'trackIndex', '"\\u0074rackIndex"'),
    ):
        raw(label, method, params, duplicate=(key, spelling), code=-32602, sdk=-3)

    name = '边界 " 🎵\n声部'
    for prefix, method, params in (
        ('scalar', scalar, {**indices, 'value': 2.75}),
        ('name', name_set, {'trackIndex': 1, 'name': name}),
    ):
        for long_id in (False, True):
            raw(prefix + '-capacity-' + ('long' if long_id else 'small'), method, params,
                capacity=128 if long_id else 64, long_id=long_id)

    for method, params in (
        (scalar, {**indices, 'value': True}),
        (scalar, {**indices, 'refIndex': float(ri), 'value': 2.75}),
        (scalar, {**indices, 'shadow': {'value': 2.75}}),
        ('sv_set_group_ref_time_offset', {**indices, 'value': 2.0}),
        ('sv_set_track_muted', {'trackIndex': ti, 'value': 0}),
        ('sv_set_note_lyrics', {**indices, 'noteIndex': 0, 'value': False}),
        (name_set, {'trackIndex': False, 'name': name}),
        (name_set, {'trackIndex': 1, 'shadow': {'name': name}}),
        (name_set, {'trackIndex': 1, 'name': 'a\0b'}),
        (name_set, {'trackIndex': 1, 'name': 'a' * 256}),
    ):
        error = rpc(method, params, -32602)
        typed_error('invalid ' + method, method, {'error': error}, -32602, -3)
    same('all scalar/name refusals remain inactive', rpc('session.status')['active'], False)
    same('all preliminary refusals preserve complete state', native('scalar-refused')['after'], baseline)

    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    reference = obj('getGroupReference', track, [ri + 1])
    target = obj('getTarget', reference)
    note = obj('getNote', target, [1])
    named_track = obj('getTrack', project, [2])
    finish()

    def state(label, expected, cursor):
        value = native(label)['after']
        model(label, value, expected)
        same(label + ' one official record',
             [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [1, cursor, bool(cursor)])
        return value

    def history(label, changed, full=True):
        for action, suffix in ((('undo', 'undo'), ('redo', 'redo'), ('undo', 'undo-final')) if full else (('undo', 'undo'),)):
            same(label + ' actual ' + suffix, rpc('sv_' + action),
                 {'status': 'ok', 'undone' if action == 'undo' else 'redone': True})
            state(label + '-' + suffix, changed if action == 'redo' else tracks, int(action == 'redo'))
    changed = copy.deepcopy(tracks)
    changed[ti]['refs'][ri]['pitchOffset'] = 2
    same('inactive scalar returns stored integer', rpc(scalar, {**indices, 'value': 2.75}), {'value': 2})
    same('inactive scalar closes root-created session', rpc('session.status')['active'], False)
    same('official scalar readback', bridge('getPitchOffset', reference), 2)
    finish()
    state('scalar-inactive-changed', changed, 1)
    history('scalar-inactive', changed)

    renamed = copy.deepcopy(tracks)
    renamed[1]['name'] = name
    same('inactive name returns actual text', rpc(name_set, {'trackIndex': 1, 'name': name}, escape_name=True),
         {'status': 'ok', 'name': name})
    same('inactive name closes root-created session', rpc('session.status')['active'], False)
    same('official name readback', bridge('getName', named_track), name)
    same('name RPC exact text readback', rpc('sv_get_track_name', {'trackIndex': 1}), {'status': 'ok', 'name': name})
    finish()
    state('name-inactive-changed', renamed, 1)
    history('name-inactive', renamed)

    for prefix, method, bad, sdk, code, params, result, read_method, handle, actual in (
        ('scalar', scalar, {**indices, 'trackIndex': len(tracks), 'value': -3.75}, -4, -32000,
         {**indices, 'value': -3.75}, {'value': -3}, 'getPitchOffset', reference, -3),
        ('name', name_set, {'trackIndex': len(tracks), 'name': 'unused'}, -4, -32004,
         {'trackIndex': 1, 'name': name + ' caller'}, {'status': 'ok', 'name': name + ' caller'},
         'getName', named_track, name + ' caller'),
    ):
        expected = copy.deepcopy(tracks)
        if prefix == 'scalar':
            expected[ti]['refs'][ri]['pitchOffset'] = -3
        else:
            expected[1]['name'] = actual
        same(prefix + ' caller begins', rpc('session.begin')['active'], True)
        raw(prefix + '-caller-target', method, bad, setup=0, code=code, sdk=sdk, active=True)
        same(prefix + ' caller successful write', rpc(method, params), result)
        same(prefix + ' successful write retains caller', rpc('session.status')['active'], True)
        same(prefix + ' caller official readback', bridge(read_method, handle), actual)
        finish()
        state(prefix + '-caller-changed', expected, 1)
        history(prefix + '-caller', expected, full=False)

    lyrics = '原文 " 🎵\\\n次行'
    changed = copy.deepcopy(tracks)
    uuid = tracks[ti]['refs'][ri]['uuid']
    for changed_track in changed:
        for ref in changed_track['refs']:
            if ref['uuid'] == uuid:
                ref['notes'][0]['lyrics'] = lyrics
    check('lyrics is a real text mutation', tracks[ti]['refs'][ri]['notes'][0]['lyrics'] != lyrics)
    same('lyrics caller begins', rpc('session.begin')['active'], True)
    same('lyrics returned borrowed text copied exactly',
         rpc('sv_set_note_lyrics', {**indices, 'noteIndex': 0, 'value': lyrics}, escape_key='value'), {'value': lyrics})
    same('lyrics retains caller session', rpc('session.status')['active'], True)
    same('official lyrics readback', bridge('getLyrics', note), lyrics)
    finish()
    state('lyrics-caller-changed', changed, 1)
    history('lyrics-caller', changed, full=False)
    same('all scalar/name sessions finished', rpc('session.status')['active'], False)
    return {'reference': {'track': ti, 'ref': ri}, 'trackName': 1,
            'coldFailures': True, 'capacityFailures': 4, 'duplicateFailures': 6,
            'inactiveAndCallerWrites': True, 'callerText': True}
