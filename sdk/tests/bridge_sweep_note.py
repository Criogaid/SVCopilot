"""Native bridge request sweep for Note and inherited/RetakeList methods.

Only temporary detached Notes and the controller-provided attached scratch Note
are mutated. No host transport, project loading, source execution or history
operation is implemented here. The shared runner records actual method errors;
this module never converts a refusal into a functional success.
"""
import copy

METHODS = ('NestedObject.getIndexInParent', 'NestedObject.getParent', 'NestedObject.isMemoryManaged', 'Note.clearScriptData', 'Note.clone', 'Note.getAttributes', 'Note.getDetune', 'Note.getDuration', 'Note.getEnd', 'Note.getIndexInParent', 'Note.getLanguageOverride', 'Note.getLyrics', 'Note.getMusicalType', 'Note.getOnset', 'Note.getParent', 'Note.getPhonemes', 'Note.getPitch', 'Note.getPitchAutoMode', 'Note.getRapAccent', 'Note.getRetakes', 'Note.getScriptData', 'Note.getScriptDataKeys', 'Note.hasScriptData', 'Note.isMemoryManaged', 'Note.removeScriptData', 'Note.setAttributes', 'Note.setDetune', 'Note.setDuration', 'Note.setLanguageOverride', 'Note.setLyrics', 'Note.setMusicalType', 'Note.setOnset', 'Note.setPhonemes', 'Note.setPitch', 'Note.setRapAccent', 'Note.setScriptData', 'Note.setTimeRange', 'RetakeList.clearScriptData', 'RetakeList.deleteTake', 'RetakeList.generateTake', 'RetakeList.getIndexInParent', 'RetakeList.getNumTakes', 'RetakeList.getParent', 'RetakeList.getScriptData', 'RetakeList.getScriptDataKeys', 'RetakeList.hasScriptData', 'RetakeList.isMemoryManaged', 'RetakeList.removeScriptData', 'RetakeList.setActiveTake', 'RetakeList.setScriptData', 'ScriptableNestedObject.clearScriptData', 'ScriptableNestedObject.getIndexInParent', 'ScriptableNestedObject.getParent', 'ScriptableNestedObject.getScriptData', 'ScriptableNestedObject.getScriptDataKeys', 'ScriptableNestedObject.hasScriptData', 'ScriptableNestedObject.isMemoryManaged', 'ScriptableNestedObject.removeScriptData', 'ScriptableNestedObject.setScriptData')


def run(s, f):
    """Exercise59 catalogue entries using the runner's already-owned fixture."""
    source = f['note']
    scratch = f['scratch_note']
    protected = {value for value in f.values() if type(value) is int}
    observations = {'scope': 'Note59: detached scalar/text/attributes writes; attached scratch Retakes',
                    'methods': list(METHODS), 'source': {}, 'base': {}, 'retakes': {}}

    def check(condition, label):
        s.check(bool(condition), label)

    def call(method, receiver, args=()):
        return s.call(method, args=args, receiver=receiver)

    def release_if_temporary(token):
        if token not in protected:
            s.release(token)

    # Attached-source reads establish that later detached writes are independent.
    getters = ('getDetune', 'getDuration', 'getEnd', 'getLanguageOverride',
               'getLyrics', 'getMusicalType', 'getOnset', 'getPhonemes',
               'getPitch', 'getPitchAutoMode', 'getRapAccent')
    for name in getters:
        observations['source'][name] = call('Note.' + name, source)
    observations['source']['getAttributes'] = copy.deepcopy(s.read_result(source, 'Note.getAttributes'))
    check(observations['source']['getPitchAutoMode'] is True,
          'Note.getPitchAutoMode official valid-Note constant true')
    check(observations['source']['getEnd'] == observations['source']['getOnset'] +
          observations['source']['getDuration'], 'Note end equals onset plus duration')
    check(observations['source']['getMusicalType'] in ('sing', 'rap'), 'Note musical type domain')

    # The concrete Note is valid for both inherited interface qualifications.
    # Parent results are real owned wrappers and are released after identity use.
    expected_group = s.call('NoteGroup.getUUID', receiver=f['group'])
    for classname in ('Note', 'NestedObject', 'ScriptableNestedObject'):
        index = call(classname + '.getIndexInParent', source)
        managed = call(classname + '.isMemoryManaged', source)
        parent = s.own(call(classname + '.getParent', source))
        uuid = s.call('NoteGroup.getUUID', receiver=parent)
        check(type(index) is int and index >= 1, classname + ' attached Note index')
        check(type(managed) is bool, classname + ' memory ownership result is boolean')
        check(uuid == expected_group, classname + ' parent actual Group identity')
        observations['base'][classname] = {'index': index, 'managed': managed, 'parentUUID': uuid}
        release_if_temporary(parent)

    clone = s.own(call('Note.clone', source))
    check(clone != source, 'Note.clone has independent owned wrapper')
    for name in getters:
        check(call('Note.' + name, clone) == observations['source'][name],
              'Note clone initial ' + name)
    check(s.read_result(clone, 'Note.getAttributes') == observations['source']['getAttributes'],
          'Note clone initial attributes')
    s.metadata('Note', clone)
    s.metadata('ScriptableNestedObject', clone)

    def scalar(setter, getter, value):
        result = call('Note.' + setter, clone, [value])
        check(result is None, 'Note.' + setter + ' native VOID')
        check(call('Note.' + getter, clone) == value, 'Note.' + setter + ' actual readback')

    original = observations['source']
    pitch = original['getPitch'] + (1 if original['getPitch'] < 127 else -1)
    scalar('setPitch', 'getPitch', pitch)
    scalar('setDetune', 'getDetune', 12)  # within the official unchanged-pitch cents range
    scalar('setOnset', 'getOnset', original['getOnset'] + 1)
    scalar('setDuration', 'getDuration', original['getDuration'] + 1)
    begin, duration = original['getOnset'] + 2, original['getDuration'] + 2
    check(call('Note.setTimeRange', clone, [begin, duration]) is None, 'Note.setTimeRange native VOID')
    check(call('Note.getOnset', clone) == begin and call('Note.getDuration', clone) == duration and
          call('Note.getEnd', clone) == begin + duration, 'Note.setTimeRange complete readback')
    scalar('setLyrics', 'getLyrics', '覆盖\nNote')
    scalar('setPhonemes', 'getPhonemes', 'l a')
    scalar('setLanguageOverride', 'getLanguageOverride', 'english')
    scalar('setMusicalType', 'getMusicalType', 'rap')
    scalar('setRapAccent', 'getRapAccent', '1')
    attributes = {'muted': True, 'rTone': 0.25, 'phonemes': []}
    check(call('Note.setAttributes', clone, [attributes]) is None, 'Note.setAttributes native VOID')
    changed = s.read_result(clone, 'Note.getAttributes')
    check(isinstance(changed, dict) and changed.get('muted') is True and
          changed.get('rTone') == 0.25 and changed.get('phonemes') == [],
          'Note.setAttributes valid sparse dictionary readback')
    observations['detached_note'] = {'pitch': pitch, 'detune': 12, 'onset': begin,
                                      'duration': duration, 'attributes': changed}

    # Retake mutations need a valid Note->Group->Project action path. The root
    # supplies an attached, referenced scratch Note; never mutate f['note'].
    retakes = s.own(call('Note.getRetakes', scratch))
    retake_count = call('RetakeList.getNumTakes', retakes)
    check(type(retake_count) is int and retake_count >= 1, 'RetakeList nonempty base take admission')
    retake_parent = s.own(call('RetakeList.getParent', retakes))
    check(s.call('Note.getPitch', receiver=retake_parent) == s.call('Note.getPitch', receiver=scratch),
          'RetakeList parent actual scratch Note pitch')
    release_if_temporary(retake_parent)
    index = call('RetakeList.getIndexInParent', retakes)
    managed = call('RetakeList.isMemoryManaged', retakes)
    check(type(index) is int and type(managed) is bool, 'RetakeList inherited scalar results')
    s.metadata('RetakeList', retakes)
    generated = call('RetakeList.generateTake', retakes, [True, False, True])
    check(type(generated) is int and generated > 0, 'RetakeList.generateTake actual nonbase take ID')
    check(call('RetakeList.getNumTakes', retakes) == retake_count + 1,
          'RetakeList generation increases count by one')
    check(call('RetakeList.setActiveTake', retakes, [generated]) is None,
          'RetakeList.setActiveTake generated take native VOID')
    check(call('RetakeList.getNumTakes', retakes) == retake_count + 1,
          'RetakeList activation preserves take count')
    check(call('RetakeList.deleteTake', retakes, [generated]) is None,
          'RetakeList.deleteTake generated active take native VOID')
    check(call('RetakeList.getNumTakes', retakes) == retake_count,
          'RetakeList deletes generated active take without deleting base')
    observations['retakes'] = {'baseCount': retake_count, 'generatedID': generated,
                              'generationFlags': [True, False, True], 'index': index,
                              'managed': managed, 'finalCount': retake_count}
    release_if_temporary(retakes)

    for name in getters:
        check(call('Note.' + name, source) == original[name], 'original Note preserved ' + name)
    check(s.read_result(source, 'Note.getAttributes') == original['getAttributes'],
          'original Note attributes preserved')
    release_if_temporary(clone)
    return observations
