"""Design-time business contracts for the 59 Note-family catalogue methods.

``specified`` describes an expected case, never a completed live acceptance.
The matching producer is bridge_business_note.py. All indices below use the
official Lua base (one); serialized/C array ordinals remain zero-based.
"""
from copy import deepcopy

from bridge_business_contract_common import contract, parameter

NESTED = 'captures/revalidation-20261020/nested-bindings/static-v1/functions/'
REMAINING = 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/'
RETAKE = 'captures/revalidation-20261020/retake-core/static-v1/'
ATTRS = 'tools/probe_note_attributes_write.py:canonical, expected_file, basic matrix'
LANGUAGE = ('captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_setLanguageOverride_body.json: BBD510 writes B8/C0; '
            'captures/revalidation-20261021/native-business-contracts/note-normalization-static-v1/languagePhoneset.json: B28E20 english -> arpabet')
FIXTURE = ('Synthesizer V Studio 2 Pro - Sample Project.svp: first nonempty tracks[].groups[] '
           'resolved through library UUID, notes[0]')
NOTE_UNDO = ('Detached clone: no Project transaction is expected. Attached Note setters use '
             'C109B0 prepare / C104F0 commit and recorded before/after Note snapshots; '
             'an outer runner may test real C undo/redo after releasing temporary owners.')


def _read(business, expected, oracle, returns='int64'):
    return contract([], returns, business, expected, oracle)


def _write(name, kind, value, field, *, business, oracle, extra=None):
    effects = {field: value, 'otherNoteFields': 'unchanged', 'originalSourceNote': 'unchanged'}
    if extra:
        effects.update(extra)
    return contract([parameter(name, kind)], 'void', business, None, oracle,
                    args=[value], effects=effects, undo=NOTE_UNDO,
                    arrange='owned detached clone of the file-selected attached Note')


def _base(classname, method):
    retakes = classname == 'RetakeList'
    receiver = 'attached scratch RetakeList' if retakes else 'file-selected attached first Note'
    if method == 'getParent':
        expected = {'modelIdentity': 'scratch Note' if retakes else 'selected file NoteGroup UUID'}
        business = 'Return an owned parent wrapper; release it after identity readback. Detached Note parent is null.'
        returns = 'NestedObject' if retakes else 'NestedObject|null'
    elif method == 'getIndexInParent':
        expected, returns = 1, 'int64'
        business = ('Return selected embedded RetakeList index 1.' if retakes else
                    'Return first Note index 1, raw parent ordinal 0 plus environment base 1.')
    else:
        expected, returns = False, 'boolean'
        business = 'Attached receiver is borrowed by its model owner and reports false, not wrapper-reference ownership.'
    return contract([], returns, business, expected, NESTED + method + '_body.json', arrange=receiver)


def _metadata(classname, method):
    key = 'sv2.business.' + classname
    payload = {'enabled': True, 'number': 17, 'items': [1, None, '测试']}
    definitions = {
        'setScriptData': ([parameter('key', 'string'), parameter('value', 'json')], 'void', [key, payload], None,
                          {'keys': [key], 'value': payload}, 'Store an owned recursive value; empty keys are rejected.'),
        'getScriptData': ([parameter('key', 'string')], 'json', [key], payload, None,
                          'Return the complete explicit value; absent key returns null.'),
        'hasScriptData': ([parameter('key', 'string')], 'boolean', [key], True, None,
                          'Return key membership, including a key whose explicitly stored value is null.'),
        'getScriptDataKeys': ([], 'array:string', [], [key], None,
                              'Return every key; one test key makes order immaterial.'),
        'removeScriptData': ([parameter('key', 'string')], 'void', [key], None,
                             {'keys': [], 'value': None, 'hasKey': False}, 'Remove key; missing key removal is a no-op.'),
        'clearScriptData': ([], 'void', [], None, {'keys': [], 'hasKey': False}, 'Clear the entire script-data map.'),
    }
    params, returns, args, expected, effects, business = definitions[method]
    result = contract(params, returns, business, expected, NESTED + method + '_body.json',
                      args=args, effects=effects,
                      arrange='dedicated detached Note clone, or project-owned scratch RetakeList; clear before key test',
                      undo='Official metadata setter passes flag=true to its host map mutation. This case does not claim independent undo closure.')
    if method == 'hasScriptData':
        result['cases'].append({'id': 'present-null', 'arrange': 'set dedicated key to null', 'args': [key],
                                'expected': True, 'oracle': NESTED + 'hasScriptData_body.json',
                                'verifies': ['membership_not_value_truthiness']})
    return result


CONTRACTS = {
    'NestedObject.getIndexInParent': _base('NestedObject', 'getIndexInParent'),
    'NestedObject.getParent': _base('NestedObject', 'getParent'),
    'NestedObject.isMemoryManaged': _base('NestedObject', 'isMemoryManaged'),
    'Note.clearScriptData': _metadata('Note', 'clearScriptData'),
    'Note.clone': _read('Return a detached, independently owned Note payload copy; source remains attached and unchanged.',
        {'parent': None, 'index': 0, 'noteFields': 'file-selected Note canonical fields', 'independentMutation': True},
        REMAINING + 'Note_clone_body.json', 'Note'),
    'Note.getAttributes': _read('Return canonical Note overrides: float32 finite values, flags, language/phoneset strings and phoneme override records.',
        {'formula': 'canonical_attributes(selected file Note.attributes); no invented numeric defaults'}, ATTRS, 'json'),
    'Note.getDetune': _read('Return integer cents relative to MIDI pitch.', {'file': 'selected Note.detune', 'default': 0}, 'captures/revalidation-20261018/note-read-boundary-v1/static-v2/detune.json; selected SVP Note.detune'),
    'Note.getDuration': _read('Return positive group-local duration in blicks (705600000 per quarter).', {'file': 'selected Note.duration'}, 'selected SVP Note.duration; sdk/backend/live/sv_access.c'),
    'Note.getEnd': _read('Return group-local onset plus duration in blicks.', {'formula': 'file onset + file duration'}, 'selected SVP Note.onset,duration; sdk/backend/live/sv_access.c'),
    'Note.getIndexInParent': _base('Note', 'getIndexInParent'),
    'Note.getLanguageOverride': _read('Return explicit Note language override; empty string means no override.', {'file': 'Note.attributes.languageOverride', 'default': ''}, ATTRS, 'string'),
    'Note.getLyrics': _read('Return complete UTF-8 lyric text.', {'file': 'selected Note.lyrics'}, 'selected SVP Note.lyrics', 'string'),
    'Note.getMusicalType': _read('Return sing for serialized singing, otherwise rap for the admitted rap variant.', {'mapping': {'singing': 'sing', 'rap': 'rap'}}, REMAINING + 'Note_getMusicalType_body.json', 'string'),
    'Note.getOnset': _read('Return signed group-local onset in blicks; negative onset is not universally invalid.', {'file': 'selected Note.onset'}, 'selected SVP Note.onset; sdk/backend/live/sv_access.c'),
    'Note.getParent': _base('Note', 'getParent'),
    'Note.getPhonemes': _read('Return explicit phoneme text; empty string is a valid override value.', {'file': 'selected Note.phonemes'}, 'selected SVP Note.phonemes', 'string'),
    'Note.getPitch': _read('Return MIDI semitone integer, independent of cents detune.', {'file': 'selected Note.pitch'}, 'selected SVP Note.pitch; sdk/backend/live/sv_access.c'),
    'Note.getPitchAutoMode': _read('Valid Note receiver returns the official constant true; there is no setter in this catalogue.', True,
        'captures/revalidation-20261019/note-capabilities/static/pitchMode.json:0x140bbf2e0', 'boolean'),
    'Note.getRapAccent': _read('Return the stored accent string; do not infer an undocumented accent enum.', {'file': 'selected Note.accent', 'default': ''}, REMAINING + 'Note_setRapAccent_body.json', 'string'),
    'Note.getRetakes': _read('Return an owned wrapper for the embedded RetakeList belonging to this Note.',
        {'parentIdentity': 'selected Note', 'takeFields': 'file Note.takes'}, REMAINING + 'Note_getRetakes_body.json', 'RetakeList'),
    'Note.getScriptData': _metadata('Note', 'getScriptData'),
    'Note.getScriptDataKeys': _metadata('Note', 'getScriptDataKeys'),
    'Note.hasScriptData': _metadata('Note', 'hasScriptData'),
    'Note.isMemoryManaged': _base('Note', 'isMemoryManaged'),
    'Note.removeScriptData': _metadata('Note', 'removeScriptData'),
    'Note.setAttributes': _write('attributes', 'json', {'muted': True, 'rTone': 0.25, 'phonemes': []}, 'attributes',
        business='Sparse object updates named overrides and preserves omitted fields; explicit empty phonemes array clears phoneme overrides.',
        oracle=ATTRS, extra={'formula': 'deepcopy(file canonical attrs), update muted=true,rTone=float32(.25),phonemes=[]'}),
    'Note.setDetune': _write('cents', 'int64', 12, 'detune', business='Set admitted 12 cents, preserving pitch. Outside ±50 host can carry pitch; do not invent universal rejection.', oracle=REMAINING + 'Note_setDetune_body.json'),
    'Note.setDuration': _write('duration', 'int64', '$file.duration+1', 'duration', business='Set strictly positive duration in blicks; zero is rejected without changing onset/duration.', oracle=REMAINING + 'Note_setTimeRange_body.json'),
    'Note.setLanguageOverride': _write('language', 'string', 'english', 'languageOverride',
        business='Set language override and replace its associated phoneset using the official language mapping: english -> arpabet. Preserve lyric and explicit phoneme text.',
        oracle=LANGUAGE, extra={'phonesetOverride': 'arpabet'}),
    'Note.setLyrics': _write('lyrics', 'string', '业务\nNote', 'lyrics', business='Store exact UTF-8 lyric text, including newline.', oracle='sdk/backend/live/sv_access.c; selected file independent scalar fields'),
    'Note.setMusicalType': _write('type', 'string', 'rap', 'musicalType', business='Accept exactly sing or rap; rap changes musical type only.', oracle=REMAINING + 'Note_setMusicalType_body.json'),
    'Note.setOnset': _write('onset', 'int64', '$file.onset+1', 'onset', business='Set signed group-local onset in blicks; preserve duration and recompute end.', oracle='sdk/backend/live/sv_access.c'),
    'Note.setPhonemes': _write('phonemes', 'string', 'l a', 'phonemes', business='Set exact phoneme override text without changing lyrics.', oracle='sdk/backend/live/sv_access.c'),
    'Note.setPitch': _write('pitch', 'int64', '$file.pitch+1 if file.pitch<127 else file.pitch-1', 'pitch', business='Set an admitted integer MIDI pitch 0..127; preserve detune and timing.', oracle='sdk/backend/live/sv_access.c'),
    'Note.setRapAccent': _write('accent', 'string', '1', 'accent', business='Store the string 1; host BODY does not validate a documented accent enum.', oracle=REMAINING + 'Note_setRapAccent_body.json'),
    'Note.setScriptData': _metadata('Note', 'setScriptData'),
    'Note.setTimeRange': contract([parameter('onset', 'int64'), parameter('duration', 'int64')], 'void',
        'Atomically set group-local onset/duration in blicks; duration must be positive.', None,
        REMAINING + 'Note_setTimeRange_body.json', args=['$file.onset+2', '$file.duration+2'],
        effects={'onset': '$file.onset+2', 'duration': '$file.duration+2', 'end': '$file.onset+$file.duration+4'}, undo=NOTE_UNDO),
    'RetakeList.clearScriptData': _metadata('RetakeList', 'clearScriptData'),
    'RetakeList.deleteTake': contract([parameter('id', 'int64')], 'void',
        'Delete existing generated take by ID, not list index. Deleting active generated take selects base ID0. Missing ID is a no-op.', None,
        RETAKE + 'deleteTakeCore.json', args=['$generated.id'], effects={'activeTakeId': 0, 'takes': '$baseline.takes'},
        undo='Official delete and active change record Project actions; retake-core live-v2/replay-v2 independently exercise undo/redo.'),
    'RetakeList.generateTake': contract([parameter('duration', 'boolean'), parameter('pitch', 'boolean'), parameter('timbre', 'boolean')], 'int64',
        'Append take with ID last.id+1. True flags advance that seed to max(existing)+1; false flags copy active seed. New liked=false.',
        {'formula': 'last baseline take.id+1'}, RETAKE + 'generateTakeCore.json', args=[True, False, True],
        effects={'count': '$baseline.count+1', 'activeTakeId': '$baseline.activeTakeId', 'liked': False,
                 'seedDuration': 'max(baseline duration seeds)+1', 'seedPitch': 'baseline active seedPitch',
                 'seedTimbre': 'max(baseline timbre seeds)+1', 'aux': 'max(0,max(baseline aux+1))'},
        undo='Requires valid project-owned parent Note/Group; generated-list action is undoable. No empty-list or seed-overflow fuzz case.'),
    'RetakeList.getIndexInParent': _base('RetakeList', 'getIndexInParent'),
    'RetakeList.getNumTakes': _read('Return count of take records, not largest ID or active ID.', {'formula': 'len(file Note.takes.takes)'}, RETAKE + 'generateTakeCore.json'),
    'RetakeList.getParent': _base('RetakeList', 'getParent'),
    'RetakeList.getScriptData': _metadata('RetakeList', 'getScriptData'),
    'RetakeList.getScriptDataKeys': _metadata('RetakeList', 'getScriptDataKeys'),
    'RetakeList.hasScriptData': _metadata('RetakeList', 'hasScriptData'),
    'RetakeList.isMemoryManaged': _base('RetakeList', 'isMemoryManaged'),
    'RetakeList.removeScriptData': _metadata('RetakeList', 'removeScriptData'),
    'RetakeList.setActiveTake': contract([parameter('id', 'int64')], 'void',
        'Select an existing take by ID; same ID or missing ID is a no-op, not an invented refusal.', None,
        RETAKE + 'setActiveTakeCore.json', args=['$generated.id'],
        effects={'activeTakeId': '$generated.id', 'takes': 'unchanged'},
        undo='Changing active ID records its own host action; same/missing ID records no change.'),
    'RetakeList.setScriptData': _metadata('RetakeList', 'setScriptData'),
    'ScriptableNestedObject.clearScriptData': _metadata('ScriptableNestedObject', 'clearScriptData'),
    'ScriptableNestedObject.getIndexInParent': _base('ScriptableNestedObject', 'getIndexInParent'),
    'ScriptableNestedObject.getParent': _base('ScriptableNestedObject', 'getParent'),
    'ScriptableNestedObject.getScriptData': _metadata('ScriptableNestedObject', 'getScriptData'),
    'ScriptableNestedObject.getScriptDataKeys': _metadata('ScriptableNestedObject', 'getScriptDataKeys'),
    'ScriptableNestedObject.hasScriptData': _metadata('ScriptableNestedObject', 'hasScriptData'),
    'ScriptableNestedObject.isMemoryManaged': _base('ScriptableNestedObject', 'isMemoryManaged'),
    'ScriptableNestedObject.removeScriptData': _metadata('ScriptableNestedObject', 'removeScriptData'),
    'ScriptableNestedObject.setScriptData': _metadata('ScriptableNestedObject', 'setScriptData'),
}

RETAKE_READ_RECIPE = {
    'builder': 'tools/build_automation_probe.py --retakes (SV_PROBE_RETAKES)',
    'request': {'retakesRead': True},
    'reader': 'adapter/tests/probe_retake_reads.h',
    'location': 'snapshot.tracks[ti].refs[ri].notes[ni].retakesRaw',
    'keys': ['count', 'activeTakeId', 'takes'],
    'takeKeys': ['id', 'liked', 'seedDuration', 'seedPitch', 'seedTimbre', 'aux'],
    'oracle': 'file cloned Note.takes for persisted fields; independently captured baseline aux for unpersisted aux',
    'priorBusinessEvidence': ['captures/revalidation-20261020/retake-core/live-v2/report.json',
                              'captures/revalidation-20261020/retake-core/replay-v2/report.json'],
}

# Attach the concrete independent observation recipe to all hidden-state cases.
for _name in ('RetakeList.generateTake', 'RetakeList.setActiveTake', 'RetakeList.deleteTake', 'Note.getRetakes'):
    CONTRACTS[_name]['raw_read_recipe'] = deepcopy(RETAKE_READ_RECIPE)

CONTRACTS['Note.setTimeRange']['cases'].append({
    'id': 'duration-zero-atomic-refusal', 'arrange': 'valid Note; retain complete before state',
    'args': ['$file.onset+17', 0],
    'expected': {'errorCode': -32005, 'onset': '$before.onset', 'duration': '$before.duration',
                 'modelAndHistory': 'unchanged'},
    'oracle': 'tools/exercise_note_time_range.py: duration0 rejection; captures/revalidation-20261020/note-time-range/live-v1/report.json',
    'verifies': ['actual_refusal_distinct_from_success', 'atomic_state', 'history_unchanged'],
})

# Every file formula identifies the actual serialized source and navigation.
for _spec in CONTRACTS.values():
    _spec['evidence'].append(FIXTURE)

assert len(CONTRACTS) == 59
