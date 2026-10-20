"""One shared C/bridge/legacy transaction sequence and C-end callback boundary."""
import copy
import time

C_NAME = '混合 C "\n🎵'
LEGACY_NAME = '混合 legacy "\n🎵'


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    tracks = baseline['tracks']
    candidates = [(ti, ri, ref) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ri and ref['notes']]
    check('mixed fixture has existing nonempty group', bool(candidates))
    ti, ri, selected = candidates[0]
    original = selected['notes'][0]
    check('mixed pitch increment is in native range', original['pitch'] < 127)
    same('mixed clean initial history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    group = obj('getTarget', ref)
    same('mixed official saved group identity', bridge('getUUID', group), selected['uuid'])
    note = obj('getNote', group, [1])
    same('mixed official original pitch', bridge('getPitch', note), original['pitch'])

    def expected(name, changed):
        result = copy.deepcopy(tracks)
        result[ti]['name'] = name
        if changed:
            for item in result:
                for entry in item['refs']:
                    if entry['uuid'] == selected['uuid']:
                        entry['notes'][0]['pitch'] = original['pitch'] + 1
        return result

    def state(label, count, cursor, name, changed, action='read', preserve=False, structured=None):
        step = native(label, action, structured=structured, preserve_session=preserve)
        value = step['after']
        same(label + ' full captured tracks', value['tracks'], expected(name, changed))
        for key in ('path', 'timeaxis', 'current'):
            same(label + ' unchanged ' + key, value[key], baseline[key])
        same(label + ' automation presence', 'automation' in value, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' automation unchanged', value['automation'], baseline['automation'])
        same(label + ' actual history',
             [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        return step

    def collector():
        value = rpc('bridge.callback.create')
        same('mixed native callback type', value['__type__'], 'ScriptCallback')
        handles.append(value['__handle__'])
        return value['__handle__']

    def free(token):
        same('mixed callback release', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def alive(label, token):
        same(label + ' caller remains active', rpc('session.status')['active'], True)
        same(label + ' callback remains usable', rpc('bridge.callback.poll', {'handle': token}),
             {'events': [], 'dropped': 0})

    same('mixed explicit caller begins', rpc('session.begin')['active'], True)
    callback = collector()
    c_step = state('mixed-c-name', 1, 1, C_NAME, False, 'name', True,
                   {'nameWrite': {'kind': 'track', 'track': ti, 'ref': ri, 'value': C_NAME}})
    row = c_step['nameWrite']
    same('mixed actual C setter preserves caller bracket', row['activeAfterCall'], True)
    same('mixed actual C name readback', row['afterSdk'], C_NAME)
    same('mixed C input bytes', row['callerBeforeHex'], (C_NAME.encode('utf8') + b'\0').hex())
    same('mixed C caller storage overwritten', row['callerAfterHex'], 'dd' * (len(C_NAME.encode('utf8')) + 1))
    alive('mixed C entry', callback)
    same('mixed generic Note setter VOID', bridge('Note.setPitch', note, [original['pitch'] + 1]), None)
    state('mixed-bridge-pitch', 1, 1, C_NAME, True, preserve=True)
    alive('mixed generic bridge entry', callback)
    same('mixed legacy name result', rpc('sv_set_track_name', {'trackIndex': ti, 'name': LEGACY_NAME}),
         {'status': 'ok', 'name': LEGACY_NAME})
    before = state('mixed-legacy-name', 2, 2, LEGACY_NAME, True, preserve=True)['after']
    alive('mixed legacy entry', callback)
    bridge('Project.getTrack', project, [0], -32005)
    same('mixed getter survives official native error', bridge('getName', track), LEGACY_NAME)
    alive('mixed native error', callback)
    after = state('mixed-error-after', 2, 2, LEGACY_NAME, True, preserve=True)['after']
    same('mixed native error changes no model/history', after, before)
    same('mixed caller finishes', rpc('session.finish')['ok'], True)
    rpc('bridge.callback.poll', {'handle': callback}, -32004)
    free(callback)
    for label, action, cursor in (
        ('undo-one', 'undo', 1), ('undo-two', 'undo', 0),
        ('redo-one', 'redo', 1), ('redo-two', 'redo', 2),
        ('undo-three', 'undo', 1), ('undo-four', 'undo', 0),
    ):
        name = LEGACY_NAME if cursor == 2 else C_NAME if cursor else tracks[ti]['name']
        state('mixed-' + label, 2, cursor, name, bool(cursor), action)

    same('mixed second explicit caller begins', rpc('session.begin')['active'], True)
    old = collector()
    ended = state('mixed-end', 2, 0, tracks[ti]['name'], False, 'end', True)
    end = ended['sessionEndC']
    same('mixed C end immediate status and ownership',
         [end[key] for key in ('status', 'environmentBefore', 'environmentAfter', 'activeBefore', 'activeAfter')],
         [0, True, False, True, False])
    same('mixed C end actual worker', end['worker'], ended['worker'])
    rpc('bridge.callback.poll', {'handle': old}, -32004)
    same('mixed ordinary model token survives C end', bridge('getName', track), tracks[ti]['name'])
    fresh = collector()
    same('mixed new timer scheduling VOID', bridge('setTimeout', values=[1, {'__handle__': fresh}]), None)
    events = []
    deadline = time.monotonic() + 5
    while not events and time.monotonic() < deadline:
        page = rpc('bridge.callback.poll', {'handle': fresh})
        same('mixed fresh timer no lost events', page['dropped'], 0)
        events.extend(page['events'])
        if not events:
            time.sleep(0.05)
    same('mixed fresh environment timer runs once', events, [{'argc': 0}])
    same('mixed timer event consumed once', rpc('bridge.callback.poll', {'handle': fresh}),
         {'events': [], 'dropped': 0})
    state('mixed-end-recovered', 2, 0, tracks[ti]['name'], False, preserve=True)
    free(old)
    free(fresh)
    same('mixed fresh caller finishes', rpc('session.finish')['ok'], True)
    return {'track': ti, 'ref': ri, 'groupUUID': selected['uuid'], 'noteIndex': 0,
            'transactions': 2, 'nativeErrors': 1, 'staleCallbacks': 2,
            'timerEvents': events}
