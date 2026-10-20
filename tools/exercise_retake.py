"""Exercise an existing Note's official retake generation, activation and delete."""
import copy
import json
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def fixture_projection(snapshot, fixture, check):
    """Compare every serialized take field; keep unpersisted aux observational."""
    value = copy.deepcopy(snapshot)
    library = {group['uuid']: group for group in fixture['library']}
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        for ri, ref in enumerate(track['refs']):
            group = saved['mainGroup'] if not ri else library[saved['groups'][ri - 1]['groupID']]
            check('retake file note count ' + str((ti, ri)), len(ref['notes']) == len(group['notes']))
            for ni, note in enumerate(ref['notes']):
                raw = note.pop('retakesRaw')
                saved_note = group['notes'][ni]
                label = 'retake file ' + str((ti, ri, ni))
                check(label + ' explicit saved takes', isinstance(saved_note.get('takes'), dict))
                check(label + ' exact raw list schema', set(raw) == {'count', 'activeTakeId', 'takes'})
                check(label + ' actual count and active types', type(raw['count']) is int
                      and type(raw['activeTakeId']) is int and raw['count'] == len(raw['takes']))
                for record in raw['takes']:
                    check(label + ' raw record schema', set(record) == {
                        'id', 'liked', 'seedDuration', 'seedPitch', 'seedTimbre', 'aux'})
                    check(label + ' persisted scalar types', type(record['liked']) is bool
                          and type(record['id']) is int and -(1 << 31) <= record['id'] < (1 << 31)
                          and all(type(record[key]) is int and 0 <= record[key] < (1 << 32)
                                  for key in ('seedDuration', 'seedPitch', 'seedTimbre')))
                    check(label + ' unpersisted signed aux', type(record['aux']) is int
                          and -(1 << 31) <= record['aux'] < (1 << 31))
                    record.pop('aux')
                check(label + ' complete persisted takes',
                      {'activeTakeId': raw['activeTakeId'], 'takes': raw['takes']} == saved_note['takes'])
    project_file_projection(value, fixture, check)


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    fixture = json.loads(Path(baseline['path']).read_bytes().rstrip(b'\0'))
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups']) if library[ref['groupID']]['notes']]
    check('retake saved existing nonempty library group', bool(candidates))
    ti, ri, group = candidates[0]
    saved = group['notes'][0]['takes']
    same('retake admitted saved base take', saved, {'activeTakeId': 0, 'takes': [
        {'id': 0, 'liked': False, 'seedDuration': 0, 'seedPitch': 0, 'seedTimbre': 0}]})
    selected = baseline['tracks'][ti]['refs'][ri]
    same('retake baseline saved group UUID', selected['uuid'], group['uuid'])
    original = copy.deepcopy(selected['notes'][0]['retakesRaw'])
    same('retake baseline clean history',
         [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    same('retake baseline one base record', original['count'], 1)
    active = next(record for record in original['takes'] if record['id'] == original['activeTakeId'])
    generated = {'id': original['takes'][-1]['id'] + 1, 'liked': False,
                 'seedDuration': max(record['seedDuration'] for record in original['takes']) + 1,
                 'seedPitch': active['seedPitch'],
                 'seedTimbre': max(record['seedTimbre'] for record in original['takes']) + 1,
                 'aux': max(0, max(record['aux'] + 1 for record in original['takes']))}
    same('retake admitted generated ID', generated['id'], 1)
    check('retake generated auxiliary value remains int32', generated['aux'] < (1 << 31))
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    target = obj('getTarget', ref)
    same('retake official group UUID', bridge('getUUID', target), group['uuid'])
    same('retake bounded official Note count', bridge('getNumNotes', target), len(group['notes']))
    note = obj('getNote', target, [1])
    retakes = obj('getRetakes', note)
    same('retake initial ordinary bridge count', bridge('getNumTakes', retakes), 1)

    def state(label, count, cursor, has_generated, active_id, action='read'):
        step = native(label, action, structured={'retakesRead': True})
        expected = semantic(baseline)
        for item in expected['tracks']:
            for entry in item['refs']:
                if entry['uuid'] == group['uuid']:
                    raw = entry['notes'][0]['retakesRaw']
                    raw['count'] = 2 if has_generated else 1
                    raw['activeTakeId'] = active_id
                    raw['takes'] = copy.deepcopy(original['takes']) + ([copy.deepcopy(generated)] if has_generated else [])
        actual = semantic(step['after'])
        expected.pop('history')
        actual.pop('history')
        same(label + ' complete captured model', actual, expected)
        same(label + ' real history',
             [step['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')],
             [count, cursor, bool(cursor)])
        if action == 'read':
            same(label + ' read capture preserves state', semantic(step['before']), semantic(step['after']))
        same(label + ' ordinary bridge count', bridge('getNumTakes', retakes), 2 if has_generated else 1)
        return step

    same('retake nonexistent active ID official no-op VOID',
         bridge('RetakeList.setActiveTake', retakes, [2147483647]), None)
    refused = state('retake-missing-id', 0, 0, False, 0)
    same('retake nonexistent ID preserves full model/history', semantic(refused['after']), semantic(baseline))
    same('retake generation boundary VOID', bridge('Project.newUndoRecord', project), None)
    same('retake generate actual scalar ID', bridge('RetakeList.generateTake', retakes, [True, False, True]), generated['id'])
    state('retake-generated', 1, 1, True, 0)
    same('retake activation boundary VOID', bridge('Project.newUndoRecord', project), None)
    same('retake set active actual VOID', bridge('RetakeList.setActiveTake', retakes, [generated['id']]), None)
    state('retake-active', 2, 2, True, generated['id'])
    same('retake deletion boundary VOID', bridge('Project.newUndoRecord', project), None)
    same('retake delete generated active take VOID', bridge('RetakeList.deleteTake', retakes, [generated['id']]), None)
    state('retake-deleted', 3, 3, False, 0)
    for label, action, cursor, has_generated, active_id in (
        ('retake-undo-delete', 'undo', 2, True, 1),
        ('retake-undo-active', 'undo', 1, True, 0),
        ('retake-undo-generate', 'undo', 0, False, 0),
        ('retake-redo-generate', 'redo', 1, True, 0),
        ('retake-redo-active', 'redo', 2, True, 1),
        ('retake-redo-delete', 'redo', 3, False, 0),
        ('retake-undo-delete-final', 'undo', 2, True, 1),
        ('retake-undo-active-final', 'undo', 1, True, 0),
        ('retake-undo-generate-final', 'undo', 0, False, 0),
    ):
        state(label, 3, cursor, has_generated, active_id, action)
    return {'track': ti, 'ref': ri, 'note': 0, 'groupUUID': group['uuid'],
            'generatedID': generated['id'], 'generationFlags': [True, False, True],
            'transactions': 3, 'deleteActiveActions': 2, 'baseTakeDeleted': False}
