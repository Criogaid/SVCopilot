"""Retained nested/model callback values and a queued event/timer at reload."""
import time


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    tracks = baseline['tracks']
    candidates = [(ti, ri, ref) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ri and ref['notes']]
    check('callback fixture has nonempty extra group', bool(candidates))
    ti, ri, selected = candidates[0]

    def create():
        value = rpc('bridge.callback.create')
        same('lifetime callback type', value['__type__'], 'ScriptCallback')
        handles.append(value['__handle__'])
        return value['__handle__']

    def free(token):
        same('lifetime release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def state(label, mode=None):
        options = {'callbackLifetime': mode} if mode else None
        step = native(label, 'structured-oracle' if mode else 'read',
                      structured=options, preserve_session=True)
        value = step['after']
        for key in ('path', 'tracks', 'timeaxis', 'current'):
            same(label + ' unchanged ' + key, value[key], baseline[key])
        same(label + ' clean history',
             [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
        return step

    collector = create()
    emitted = state('callback-nested-emitted', {'mode': 'emit', 'track': ti, 'ref': ri})
    same('callback emit actual GUI eval', emitted['callbackLifetimeEvalStatus'], 0)
    same('callback emit GUI identity', emitted['callbackLifetimeThread'], emitted['guiAfter'])
    page = rpc('bridge.callback.poll', {'handle': collector})
    same('callback nested single event', len(page['events']), 1)
    event = page['events'][0]
    note = event['arg2']['__handle__']
    nested_note = event['arg1']['items'][1]['note']['__handle__']
    track = event['arg1']['track']['__handle__']
    owners = list(dict.fromkeys((note, nested_note, track)))
    handles.extend(owners)
    same('callback nested tree and nil arity', page,
         {'events': [{'argc': 3, 'arg1': {'title': '回调持有',
                      'items': [False, {'note': {'__handle__': nested_note}}],
                      'track': {'__handle__': track}}, 'arg2': {'__handle__': note}}], 'dropped': 0})
    check('callback and distinct model types have separate owners', collector not in owners and track not in (note, nested_note))
    same('callback event acknowledged once', rpc('bridge.callback.poll', {'handle': collector}),
         {'events': [], 'dropped': 0})
    free(collector)
    for token in dict.fromkeys((note, nested_note)):
        same('Note survives queue acknowledgement and collector release', bridge('Note.getPitch', token), selected['notes'][0]['pitch'])
        same('callback Note is first saved note', bridge('Note.getIndexInParent', token), 1)
        parent = obj('Note.getParent', token)
        same('callback Note belongs to saved group', bridge('NoteGroup.getUUID', parent), selected['uuid'])
        free(parent)
    same('Track survives queue acknowledgement and collector release', bridge('Track.getName', track), tracks[ti]['name'])
    state('callback-models-retained')

    old = create()
    reloaded = state('callback-pending-reloaded', {'mode': 'reload'})
    same('pending timer and reload on GUI', reloaded['callbackLifetimeThread'], reloaded['guiAfter'])
    same('callback reload exported dispatcher', reloaded['callbackReloadDispatchStatus'], 0)
    check('reload completes while timer is pending', reloaded['callbackReloadElapsedMs'] < 2500)
    rpc('bridge.callback.poll', {'handle': old}, -32004)
    bridge('Note.getPitch', note, error=-32004)
    if nested_note != note:
        bridge('Note.getPitch', nested_note, error=-32004)
    bridge('Track.getName', track, error=-32004)
    for token in [old] + owners:
        free(token)  # reset already released native owners; stale wire free is harmless

    fresh = create()
    same('fresh timer scheduling VOID', bridge('setTimeout', values=[1, {'__handle__': fresh}]), None)
    events = []
    deadline = time.monotonic() + 5
    while not events and time.monotonic() < deadline:
        page = rpc('bridge.callback.poll', {'handle': fresh})
        same('fresh timer has no dropped events', page['dropped'], 0)
        events.extend(page['events'])
        if not events:
            time.sleep(0.05)
    same('fresh timer single event', events, [{'argc': 0}])
    time.sleep(2.6)
    observed = state('callback-fresh-observed', {'mode': 'observe'})
    check('old timer due according to host clock', observed['callbackLifetimeTicks'] - reloaded['callbackLifetimeTicks'] >= 2500)
    same('old queue and timer do not enter fresh collector', rpc('bridge.callback.poll', {'handle': fresh}),
         {'events': [], 'dropped': 0})
    free(fresh)
    same('callback caller finishes', rpc('session.finish')['ok'], True)
    return {'track': ti, 'ref': ri, 'noteTokens': [note,nested_note], 'nestedTrackToken': track,
            'timerDelayMs': 2500, 'freshEvents': events}
