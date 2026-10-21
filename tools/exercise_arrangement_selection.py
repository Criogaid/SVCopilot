"""Select two Arrangement clips and restore the original selection and context."""
import copy
import json
from pathlib import Path

from probe_factory_arities import file_projection as fixture_projection


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def exercise(bridge, obj, native, rpc, same, check, handles, baseline, pending=lambda: False,
             restoration=None):
    restoration = restoration if restoration is not None else {'restored': True}
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    fixture_projection(baseline, fixture, check)
    same('Arrangement selection initial clean history',
         [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')
    arrangement = obj('SV.getArrangement')
    selection = obj('ArrangementView.getSelection', arrangement)
    editor = obj('getMainEditor')
    observations = []

    def free(token):
        same('Arrangement selection release owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        handles.remove(token)

    def owned(result, register=True):
        # Nested result encoding supplies a handle without a class label.
        # Retain cleanup responsibility before checking optional metadata.
        if register and isinstance(result, dict) and type(result.get('__handle__')) is int:
            handles.append(result['__handle__'])
        check('Arrangement returned model owner', isinstance(result, dict)
              and type(result.get('__handle__')) is int
              and set(result) <= {'__handle__', '__type__'}
              and ('__type__' not in result or isinstance(result['__type__'], str)))
        return result['__handle__']

    def index(method, token):
        result = bridge(method, token)
        check('Arrangement official one-based index', type(result) in (int, float)
              and int(result) == result and result >= 1)
        return int(result) - 1

    def identity(token):
        parent = obj('NoteGroupReference.getParent', token)
        ti = index('Track.getIndexInParent', parent)
        free(parent)
        ri = index('NoteGroupReference.getIndexInParent', token)
        check('Arrangement Ref indices within fixture', 0 <= ti < len(fixture['tracks'])
              and 0 <= ri <= len(fixture['tracks'][ti]['groups']))
        target = obj('NoteGroupReference.getTarget', token)
        identifier = bridge('NoteGroup.getUUID', target)
        free(target)
        saved = fixture['tracks'][ti]
        expected_uuid = baseline['tracks'][ti]['refs'][0]['uuid'] if ri == 0 else saved['groups'][ri - 1]['groupID']
        same('Arrangement returned Ref independently matches file', identifier, expected_uuid)
        return {'track': ti, 'ref': ri, 'groupUUID': identifier}

    def ordered(values):
        return sorted(values, key=lambda item: (item['track'], item['ref'], item['groupUUID']))

    def selected(keep=False):
        values = bridge('ArrangementSelectionState.getSelectedGroups', selection)
        # Register the entire published array before any element validation.
        if isinstance(values, list):
            for value in values:
                if isinstance(value, dict) and type(value.get('__handle__')) is int:
                    handles.append(value['__handle__'])
        check('Arrangement selection result array', isinstance(values, list))
        tokens = [owned(value, False) for value in values]
        result = ordered([identity(token) for token in tokens])
        check('Arrangement selected Ref identities unique',
              len({(item['track'], item['ref'], item['groupUUID']) for item in result}) == len(result))
        if not keep:
            for token in tokens:free(token)
        return result, tokens

    def context():
        current = bridge('MainEditorView.getCurrentTrack', editor)
        ti = None
        if current is not None:
            token = owned(current)
            ti = index('Track.getIndexInParent', token)
            free(token)
        current = bridge('MainEditorView.getCurrentGroup', editor)
        group = None
        if current is not None:
            token = owned(current)
            group = identity(token)
            free(token)
        return {'trackIndex': ti, 'currentGroup': group}

    def clean():
        same('Arrangement has no unfinished edits',
             bridge('ArrangementSelectionState.hasUnfinishedEdits', selection), False)

    clean()
    original_context = context()
    original, original_owners = selected(True)
    tracks, refs, selected_refs = [], [], []
    for ti, ri in ((0, 1), (6, 1)):
        track = obj('getTrack', project, [ti + 1])
        ref = obj('getGroupReference', track, [ri + 1])
        tracks.append(track); refs.append(ref)
        actual = identity(ref)
        same('Arrangement selected sample Ref index', [actual['track'], actual['ref']], [ti, ri])
        selected_refs.append(actual)
    main = obj('getGroupReference', tracks[0], [1])
    same('Arrangement rejected vocal main Ref fixture', fixture['tracks'][0]['mainRef']['isInstrumental'], False)

    def observe(label, expected):
        clean()
        actual, _ = selected()
        same(label + ' selected Ref identity set', actual, ordered(expected))
        has_groups = bridge('ArrangementSelectionState.hasSelectedGroups', selection)
        same(label + ' selected flag', has_groups, bool(expected))
        actual_context = context()
        same(label + ' MainEditor context unchanged', actual_context, original_context)
        observations.append({'label': label, 'selectedGroups': actual,
                             'hasSelectedGroups': has_groups, 'hasUnfinishedEdits': False,
                             'context': actual_context})

    def state(label, expected):
        step = native(label)
        for key in ('before', 'after'):
            fixture_projection(step[key], fixture, check)
            same(label + ' complete model/history/context ' + key, semantic(step[key]), semantic(baseline))
        observe(label, expected)

    def clear():
        clean()
        same('Arrangement clear clean pending-commit result',
             bridge('ArrangementSelectionState.clearGroups', selection), False)

    def restore():
        clear()
        for token in original_owners:
            same('Arrangement restore selected Ref VOID',
                 bridge('ArrangementSelectionState.selectGroup', selection, [{'__handle__': token}]), None)
            clean()
        actual, _ = selected()
        same('Arrangement original selection restored', actual, original)
        same('Arrangement original MainEditor context restored', context(), original_context)
        clean()
        restoration['restored'] = True

    changed = False
    try:
        observe('arrangement-selection-initial', original)
        changed = True
        restoration['restored'] = False
        clear()
        state('arrangement-selection-cleared', [])
        for token in refs:
            same('Arrangement select extra Ref VOID',
                 bridge('ArrangementSelectionState.selectGroup', selection, [{'__handle__': token}]), None)
            clean()
        state('arrangement-selection-selected-two', selected_refs)
        clean()
        same('Arrangement unselect clean pending-commit result',
             bridge('ArrangementSelectionState.unselectGroup', selection, [{'__handle__': refs[0]}]), False)
        state('arrangement-selection-unselected-one', selected_refs[1:])
        bridge('ArrangementSelectionState.selectGroup', selection, [{'__handle__': main}], -32005)
        state('arrangement-selection-main-ref-refused', selected_refs[1:])
        clear()
        state('arrangement-selection-cleared-final', [])
        restore()
        state('arrangement-selection-restored', original)
        changed = False
    finally:
        # A native timeout with unknown completion forbids further GUI work.
        if changed and not pending():restore()
    for token in original_owners:free(token)
    return {'selectedRefs': ordered(selected_refs), 'initialSelection': original,
            'observations': observations, 'selectionOnly': True}
