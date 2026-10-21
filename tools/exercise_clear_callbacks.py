"""Exercise a clear listener after a witnessed Arrangement selection dispatch."""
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
        same('clear callback release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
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
        check('clear callback Ref indices', 0 <= ti < len(baseline['tracks'])
              and 0 <= ri < len(baseline['tracks'][ti]['refs']))
        same('clear callback Ref file identity', identifier, baseline['tracks'][ti]['refs'][ri]['uuid'])
        return {'track': ti, 'ref': ri, 'groupUUID': identifier}

    def context():
        track = model('MainEditorView.getCurrentTrack', editor)
        ref = model('MainEditorView.getCurrentGroup', editor)
        return {'track': int(bridge('Track.getIndexInParent', track)) - 1,
                'group': identity(ref)}

    def empty():
        same('clear callback no unfinished edits', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
        values = bridge('ArrangementSelectionState.getSelectedGroups', selection)
        # Register every published nested owner before validating the array.
        if isinstance(values, list):
            for value in values:
                if isinstance(value, dict) and type(value.get('__handle__')) is int:
                    token = value['__handle__']
                    if token not in handles:handles.append(token); models.append(token)
        same('clear callback original selection is empty', values, [])
        same('clear callback empty flag', bridge('ArrangementSelectionState.hasSelectedGroups', selection), False)

    def setup():
        nonlocal selection, editor
        project = model('getProject')
        arrangement = model('SV.getArrangement')
        selection = model('ArrangementView.getSelection', arrangement)
        editor = model('getMainEditor')
        track = model('getTrack', project, [1])
        ref = model('getGroupReference', track, [2])
        same('clear callback extra Ref identity', identity(ref),
             {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']})
        empty()
        return ref

    def create():
        value = rpc('bridge.callback.create')
        token = value['__handle__']
        handles.append(token); callbacks.append(token)
        same('clear callback collector type', value['__type__'], 'ScriptCallback')
        return token

    def state(label, mode, count):
        step = native('clear-callbacks-' + label, 'selection-callbacks',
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

    def poll(collector):
        return rpc('bridge.callback.poll', {'handle': collector})

    def receive(collector, expected, label):
        received = []
        deadline = time.monotonic() + 5
        while not received and time.monotonic() < deadline:
            page = poll(collector)
            same(label + ' dropped none', page['dropped'], 0)
            received.extend(page['events'])
            if not received:time.sleep(0.05)
        same(label + ' actual event', received, expected)
        same(label + ' acknowledged once', poll(collector), {'events': [], 'dropped': 0})
        events.append({'phase': label, 'events': received})

    try:
        setup()
        original_context = context()
        same('clear callback native current Track', original_context['track'], baseline['current'])
        release_models()
        state('initial-end', 'end', 0)
        clear = create()
        witness = create()
        ref = setup()
        same('clear callback register VOID', bridge('ArrangementSelectionState.registerClearCallback', selection, [{'__handle__': clear}]), None)
        same('clear callback witness register VOID', bridge('ArrangementSelectionState.registerSelectionCallback', selection, [{'__handle__': witness}]), None)
        registered = state('registered', 'read', 2)
        same('clear callback active environment', registered['before']['finished'], False)
        own = [row for row in registered['before']['records']
               if row['environment'] == registered['watchedEnvironment']
               and row['selection'] == registered['before']['selection']]
        same('clear callback distinct logical registration kinds', sorted(row['kind'] for row in own), ['clear', 'selection'])
        same('clear callback initial queue', poll(clear), {'events': [], 'dropped': 0})
        same('clear callback witness initial queue', poll(witness), {'events': [], 'dropped': 0})
        restoration['restored'] = False
        same('clear callback select VOID', bridge('ArrangementSelectionState.selectGroup', selection, [{'__handle__': ref}]), None)
        same('clear callback selected flag', bridge('ArrangementSelectionState.hasSelectedGroups', selection), True)
        same('clear callback selected no pending', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
        values = bridge('ArrangementSelectionState.getSelectedGroups', selection)
        if isinstance(values, list):
            for value in values:
                if isinstance(value, dict) and type(value.get('__handle__')) is int:
                    token = value['__handle__']
                    if token not in handles:handles.append(token); models.append(token)
        check('clear callback selected owner array', isinstance(values, list) and len(values) == 1
              and isinstance(values[0], dict) and set(values[0]) == {'__handle__'})
        same('clear callback selected actual identity', identity(values[0]['__handle__']),
             {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']})
        # The same GUI dispatcher handles clear before selection and returns
        # without yielding. This positive witness excludes an unprocessed select.
        receive(witness, [{'argc': 2, 'arg1': 'group', 'arg2': True}], 'selection-witness')
        same('clear callback absent after witnessed select', poll(clear), {'events': [], 'dropped': 0})
        same('clear callback before clear no pending', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
        same('clear callback clean clear result', bridge('ArrangementSelectionState.clearGroups', selection), False)
        empty()
        receive(clear, [{'argc': 1, 'arg1': 'groups'}], 'clear')
        same('clear callback current context preserved', context(), original_context)
        release_models()
        ended = state('ended', 'end', 2)
        same('clear callback end same environment', ended['watchedEnvironment'], registered['watchedEnvironment'])
        for token in list(callbacks):free(token); callbacks.remove(token)
        restoration['restored'] = True
        completed = True
    finally:
        if not completed and not pending():
            if selection is not None and not restoration['restored']:
                same('clear callback recovery no pending', bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)
                same('clear callback recovery clear', bridge('ArrangementSelectionState.clearGroups', selection), False)
                empty()
                if original_context is not None:same('clear callback recovery context', context(), original_context)
            release_models()
            state('recovery-end', 'end', None)
            for token in list(callbacks):free(token); callbacks.remove(token)
            restoration['restored'] = True
    return {'initialSelection': [], 'initialContext': original_context,
            'selectedRef': {'track': 0, 'ref': 1, 'groupUUID': baseline['tracks'][0]['refs'][1]['uuid']},
            'events': events, 'observations': observations,
            'environment': registered['watchedEnvironment']}
