"""One existing empty Track and embedded child wrappers across removal/history."""
import copy
import uuid


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    tracks = baseline['tracks']
    ti = len(tracks) - 1
    original = tracks[ti]
    check('last Track is a noncurrent empty removable fixture', len(tracks) >= 2
          and ti != baseline['current'] and len(original['refs']) == 1
          and original['refs'][0]['notes'] == [])
    same('Track weak initial clean history',
         [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    project = obj('getProject')

    def acquire(label):
        track = obj('getTrack', project, [ti + 1])
        mixer = obj('getMixer', track)
        ref = obj('getGroupReference', track, [1])
        group = obj('getTarget', ref)
        identifier = bridge('getUUID', group)
        check(label + ' valid main group UUID', str(uuid.UUID(identifier)) == identifier and uuid.UUID(identifier).int != 0)
        for method, token, expected in (('getName', track, original['name']),
                                        ('getPan', mixer, original['mixer']['pan']),
                                        ('getTimeOffset', ref, original['refs'][0]['offset'])):
            same(label + ' official ' + method, bridge(method, token), expected)
        return track, mixer, ref, identifier

    old = acquire('original')
    same('original official UUID', old[3], original['refs'][0]['uuid'])

    def model(label, step, cursor, identifier=None):
        value = step['after']
        expected = copy.deepcopy(tracks[:ti] if cursor else tracks)
        if identifier is not None:
            expected[ti]['refs'][0]['uuid'] = identifier
        same(label + ' complete model', value['tracks'], expected)
        for key in ('path', 'timeaxis', 'current'):
            same(label + ' unchanged ' + key, value[key], baseline[key])
        same(label + ' automation presence', 'automation' in value, 'automation' in baseline)
        if 'automation' in baseline:
            same(label + ' unchanged automation', value['automation'], baseline['automation'])
        same(label + ' actual history',
             [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, cursor, bool(cursor)])
        return value

    def refuse(method, token, count):
        bridge(method, token, error=-32005)
        same('normal Project getter survives ' + method, bridge('getNumTracks', project), count)

    same('official remove Track VOID', bridge('Project.removeTrack', project, [ti + 1]), None)
    deleted = model('Track deleted', native('track-weak-deleted'), 1)
    for method, token in zip(('Track.getName', 'TrackMixer.getPan', 'NoteGroupReference.getTimeOffset'), old[:3]):
        refuse(method, token, ti)
    refused = model('deleted wrappers refused', native('track-weak-deleted-refused'), 1)
    same('three refusals preserve full model/history', refused, deleted)
    undone_step = native('track-weak-undo', 'undo')
    replacement = acquire('undo replacement')
    check('undo wrappers differ from deleted wrappers', all(a != b for a, b in zip(old[:3], replacement[:3])))
    check('undo main UUID is freshly constructed', replacement[3] != old[3])
    undone = model('undo replacement', undone_step, 0, replacement[3])
    refuse('Track.getName', old[0], len(tracks))
    refused = model('old Track after undo', native('track-weak-undo-refused'), 0, replacement[3])
    same('old Track refusal preserves full model/history', refused, undone)
    redone = model('Track redo', native('track-weak-redo', 'redo'), 1)
    refuse('TrackMixer.getPan', replacement[1], ti)
    refused = model('replacement Mixer after redo', native('track-weak-redo-refused'), 1)
    same('replacement refusal preserves full model/history', refused, redone)
    restored_step = native('track-weak-undo-final', 'undo')
    restored = acquire('final replacement')
    check('final wrappers never alias deleted wrappers', all(token not in old[:3] + replacement[:3] for token in restored[:3]))
    check('final UUID is freshly constructed', restored[3] not in (old[3], replacement[3]))
    model('final undo replacement', restored_step, 0, restored[3])
    model('final official reads preserve model', native('track-weak-restored'), 0, restored[3])
    return {'track': ti, 'refusals': 5, 'nativeInvalidCode': -32005,
            'originalUUID': old[3], 'replacementUUID': replacement[3], 'restoredUUID': restored[3]}
