"""Exercise an Arrangement listener and observe genuine environment removal."""
import time

from exercise_arrangement_selection import semantic, fixture_projection


def exercise(bridge, obj, native, rpc, same, check, handles, baseline, pending,
             restoration):
    callbacks = []
    models = []
    selection = None
    editor = None
    original_context = None
    completed = False
    observations = []
    events = []

    def free(token):
        same('selection callback release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def model(method, receiver=None, values=None):
        token = obj(method, receiver, values)
        if token in handles[:-1]:handles.pop()
        else:models.append(token)
        return token

    def release_models():
        nonlocal selection, editor
        for token in reversed(models):free(token)
        models.clear()
        selection = editor = None

    def identity(token):
        parent = model('NoteGroupReference.getParent', token)
        ti = int(bridge('Track.getIndexInParent', parent)) - 1
        ri = int(bridge('NoteGroupReference.getIndexInParent', token)) - 1
        target = model('NoteGroupReference.getTarget', token)
        identifier = bridge('NoteGroup.getUUID', target)
        check('selection callback Ref indices', 0 <= ti < len(baseline['tracks'])
              and 0 <= ri < len(baseline['tracks'][ti]['refs']))
        same('selection callback Ref file identity', identifier, baseline['tracks'][ti]['refs'][ri]['uuid'])
        return {'track': ti, 'ref': ri, 'groupUUID': identifier}

    def context():
        track = model('MainEditorView.getCurrentTrack', editor)
        ref = model('MainEditorView.getCurrentGroup', editor)
        return {'track': int(bridge('Track.getIndexInParent', track)) - 1,
                'group': identity(ref)}

    def empty():
        same('selection callback no unfinished edits', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
        values = bridge('ArrangementSelectionState.getSelectedGroups', selection)
        # Register every published nested owner before validating the array.
        if isinstance(values, list):
            for value in values:
                if isinstance(value, dict) and type(value.get('__handle__')) is int:
                    token = value['__handle__']
                    if token not in handles:handles.append(token); models.append(token)
        same('selection callback original selection is empty', values, [])
        same('selection callback empty flag', bridge('ArrangementSelectionState.hasSelectedGroups', selection), False)

    def setup():
        nonlocal selection, editor
        project = model('getProject')
        arrangement = model('SV.getArrangement')
        selection = model('ArrangementView.getSelection', arrangement)
        editor = model('getMainEditor')
        track = model('getTrack', project, [1])
        ref = model('getGroupReference', track, [2])
        same('selection callback extra Ref identity', identity(ref),
             {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']})
        empty()
        return ref

    def create():
        value = rpc('bridge.callback.create')
        token = value['__handle__']
        handles.append(token); callbacks.append(token)
        same('selection callback collector type', value['__type__'], 'ScriptCallback')
        return token

    def state(label, mode, count):
        step = native('selection-callbacks-' + label, 'selection-callbacks',
                      structured={'selectionCallbacks': {'mode': mode}}, preserve_session=True)
        for key in ('before', 'after'):
            same(label + ' complete native model/history/context ' + key,
                 semantic(step[key]), semantic(baseline))
        diag = step['selectionCallbacks']
        same(label + ' GUI registry observation', diag['thread'], step['guiAfter'])
        if count is not None:
            same(label + ' registered environment count', diag['before']['matchingEnvironment'], count)
            same(label + ' registered selection count', diag['before']['matchingSelectionEnvironment'], count)
        if mode == 'end':
            same(label + ' real C end', [diag['endStatus'], diag['environmentAfterEnd'], diag['activeAfterEnd']], [0, 0, False])
            same(label + ' native registrations removed',
                 [diag['after']['matchingEnvironment'], diag['after']['matchingSelectionEnvironment']], [0, 0])
        else:
            same(label + ' read-only registry', diag['before'], diag['after'])
        observations.append({'label': label, 'mode': mode})
        return diag

    def trigger(collector, ref, phase):
        same(phase + ' initial queue empty', rpc('bridge.callback.poll', {'handle': collector}), {'events': [], 'dropped': 0})
        restoration['restored'] = False
        same(phase + ' select VOID', bridge('ArrangementSelectionState.selectGroup', selection, [{'__handle__': ref}]), None)
        same(phase + ' selected flag', bridge('ArrangementSelectionState.hasSelectedGroups', selection), True)
        same(phase + ' no pending edits', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
        values = bridge('ArrangementSelectionState.getSelectedGroups', selection)
        if isinstance(values, list):
            for value in values:
                if isinstance(value, dict) and type(value.get('__handle__')) is int:
                    token = value['__handle__']
                    if token not in handles:handles.append(token); models.append(token)
        check(phase + ' selected owner array', isinstance(values, list) and len(values) == 1
              and isinstance(values[0], dict) and set(values[0]) == {'__handle__'})
        same(phase + ' actual selected Ref', identity(values[0]['__handle__']),
             {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']})
        received = []
        deadline = time.monotonic() + 5
        while not received and time.monotonic() < deadline:
            page = rpc('bridge.callback.poll', {'handle': collector})
            same(phase + ' dropped none', page['dropped'], 0)
            received.extend(page['events'])
            if not received:time.sleep(0.05)
        same(phase + ' actual selection event', received, [{'argc': 2, 'arg1': 'group', 'arg2': True}])
        same(phase + ' event acknowledged once', rpc('bridge.callback.poll', {'handle': collector}), {'events': [], 'dropped': 0})
        events.append({'phase': phase, 'events': received})
        same(phase + ' clean clear result', bridge('ArrangementSelectionState.clearGroups', selection), False)
        empty()
        same(phase + ' current context preserved', context(), original_context)

    try:
        setup()
        original_context = context()
        same('selection callback native current Track', original_context['track'], baseline['current'])
        release_models()
        state('initial-end', 'end', 0)

        old = create()
        ref = setup()
        same('selection callback register VOID', bridge('ArrangementSelectionState.registerSelectionCallback', selection, [{'__handle__': old}]), None)
        registered = state('registered', 'read', 1)
        same('selection callback active native environment', registered['before']['finished'], False)
        trigger(old, ref, 'old')
        release_models()
        same('selection callback explicit finish', rpc('session.finish')['ok'], True)
        # No Lua evaluation, collector poll or new collector between finish/end.
        finished = state('finished', 'read', 1)
        same('selection callback finish retains env', finished['watchedEnvironment'], registered['watchedEnvironment'])
        same('selection callback finish native suppression flag', finished['before']['finished'], True)
        same('selection callback finish retains exact registrations', finished['before']['records'], registered['before']['records'])
        ended = state('ended', 'end', 1)
        same('selection callback end follows same old env', ended['watchedEnvironment'], registered['watchedEnvironment'])
        free(old); callbacks.remove(old)

        fresh = create()
        ref = setup()
        same('selection callback fresh register VOID', bridge('ArrangementSelectionState.registerSelectionCallback', selection, [{'__handle__': fresh}]), None)
        fresh_registered = state('fresh-registered', 'read', 1)
        trigger(fresh, ref, 'fresh')
        release_models()
        state('fresh-ended', 'end', 1)
        free(fresh); callbacks.remove(fresh)
        restoration['restored'] = True
        completed = True
    finally:
        if not completed and not pending():
            if selection is not None and not restoration['restored']:
                same('selection callback recovery clear', bridge('ArrangementSelectionState.clearGroups', selection), False)
                empty()
                if original_context is not None:same('selection callback recovery context', context(), original_context)
            release_models()
            state('recovery-end', 'end', None)
            for token in list(callbacks):free(token); callbacks.remove(token)
            restoration['restored'] = True
    return {'initialSelection': [], 'initialContext': original_context,
            'selectedRef': {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']},
            'events': events, 'observations': observations,
            'oldEnvironment': registered['watchedEnvironment'],
            'freshEnvironment': fresh_registered['watchedEnvironment']}
