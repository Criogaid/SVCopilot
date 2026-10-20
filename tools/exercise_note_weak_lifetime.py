"""One attached Note's weak wrapper across native deletion and undo/redo."""
import copy


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    tracks = baseline['tracks']
    candidates = [(ti, ri, ref) for ti, track in enumerate(tracks)
                  for ri, ref in enumerate(track['refs']) if ri and ref['notes']]
    check('weak fixture contains an existing nonempty extra reference', bool(candidates))
    ti, ri, selected = candidates[0]
    original = selected['notes'][0]
    same('weak initial clean history',
         [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')
    track = obj('getTrack', project, [ti + 1])
    ref = obj('getGroupReference', track, [ri + 1])
    group = obj('getTarget', ref)
    same('weak selected group identity', bridge('getUUID', group), selected['uuid'])
    old = obj('getNote', group, [1])

    def read_note(label, token):
        for method, key in (('getPitch', 'pitch'), ('getOnset', 'onset'),
                            ('getDuration', 'duration'), ('getLyrics', 'lyrics'),
                            ('getPhonemes', 'phonemes')):
            same(label + ' official ' + key, bridge(method, token), original[key])

    deleted = copy.deepcopy(tracks)
    for item in deleted:
        for entry in item['refs']:
            if entry['uuid'] == selected['uuid']:
                entry['notes'].pop(0)

    def state(label, cursor, action='read'):
        step = native(label, action)
        value = step['after']
        same(label + ' complete tracks', value['tracks'], deleted if cursor else tracks)
        for key in ('path', 'timeaxis', 'current'):
            same(label + ' unchanged ' + key, value[key], baseline[key])
        same(label + ' automation presence', 'automation' in value, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' unchanged automation', value['automation'], baseline['automation'])
        same(label + ' actual history',
             [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, cursor, bool(cursor)])
        return value

    def refuse(label, token, argument=False, cursor=1):
        before = state(label + '-before', cursor)
        if argument:
            bridge('NoteGroup.addNote', group, [{'__handle__': token}], -32005)
        else:
            bridge('Note.getPitch', token, error=-32005)
        same(label + ' normal getter survives', bridge('getNumNotes', group),
             len(selected['notes']) - cursor)
        after = state(label + '-after', cursor)
        same(label + ' refusal preserves complete model and history', after, before)

    read_note('original', old)
    same('official Note removal returns VOID', bridge('NoteGroup.removeNote', group, [1]), None)
    state('note-weak-deleted', 1)
    refuse('note-weak-old-receiver', old)
    refuse('note-weak-old-argument', old, argument=True)
    state('note-weak-undo', 0, 'undo')
    same('undo official group count', bridge('getNumNotes', group), len(selected['notes']))
    replacement = obj('getNote', group, [1])
    check('replacement has a distinct published wrapper token', replacement != old)
    read_note('replacement', replacement)
    refuse('note-weak-old-after-undo', old, cursor=0)
    state('note-weak-redo', 1, 'redo')
    refuse('note-weak-replacement-after-redo', replacement)
    state('note-weak-undo-final', 0, 'undo')
    restored = obj('getNote', group, [1])
    check('final restored token differs from deleted wrappers', restored not in (old, replacement))
    read_note('restored', restored)
    same('final official group count', bridge('getNumNotes', group), len(selected['notes']))
    state('note-weak-restored', 0)
    return {'track': ti, 'ref': ri, 'groupUUID': selected['uuid'], 'noteIndex': 0,
            'originalToken': old, 'replacementToken': replacement, 'restoredToken': restored,
            'nativeInvalidCode': -32005, 'refusals': 4}
