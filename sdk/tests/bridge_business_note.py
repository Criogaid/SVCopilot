"""Explicit Note59 business expectations; transport and restoration belong to root.

Required runner additions: fixture_data (unmodified SVP dict), expect(method,
actual, expected, label, oracle), retake_state(label, f) (safe GUI raw reader).
Only owned detached Notes and the root's attached scratch Note are mutated.
"""
import copy
import math
import struct

from bridge_business_note_contracts import CONTRACTS, RETAKE_READ_RECIPE

NUMERIC = ('rTone', 'rIntonation', 'dF0VbrMod', 'expValueX', 'expValueY',
           'cTimeDispersion', 'cPhraseTailDispersion', 'cPitchDispersion')
PHONEME = ('leftOffset', 'position', 'activity', 'strength')


def _f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def canonical_attributes(note):
    attrs = note.get('attributes', {})
    result = {key: _f32(attrs[key]) for key in NUMERIC
              if key in attrs and math.isfinite(attrs[key])}
    result.update({key: bool(attrs.get(key, False)) for key in ('muted', 'evenSyllableDuration')})
    result.update({key: attrs.get(key, '') for key in ('languageOverride', 'phonesetOverride')})
    result['phonemes'] = []
    for row in attrs.get('phonemes', []):
        item = {key: _f32(row[key]) for key in PHONEME if key in row and math.isfinite(row[key])}
        if 'strength' not in row:
            item['strength'] = 0.0
        result['phonemes'].append(item)
    return result


def fixture_note(fixture):
    """Match Sweep.fixture: first nonempty EXTRA reference, then Note index 1."""
    library = {group['uuid']: group for group in fixture['library']}
    for ti, track in enumerate(fixture['tracks']):
        for extra, ref in enumerate(track['groups']):
            group = library[ref['groupID']]
            if group['notes']:
                return ti, extra + 1, group, group['notes'][0]
    raise AssertionError('business Note cases require a nonempty saved extra reference')


def expected_note(saved):
    attrs = canonical_attributes(saved)
    return {'getDetune': saved.get('detune', 0), 'getDuration': saved['duration'],
            'getEnd': saved['onset'] + saved['duration'],
            'getLanguageOverride': attrs['languageOverride'], 'getLyrics': saved['lyrics'],
            'getMusicalType': {'singing': 'sing', 'rap': 'rap'}[saved['musicalType']],
            'getOnset': saved['onset'], 'getPhonemes': saved.get('phonemes', ''),
            'getPitch': saved['pitch'], 'getPitchAutoMode': True,
            'getRapAccent': saved.get('accent', ''), 'getAttributes': attrs}


def run(s, f):
    """Return a per-method claims ledger; s.expect owns actual pass/fail recording."""
    _, _, group, saved = fixture_note(s.fixture_data)
    original = expected_note(saved)
    claims = {name: [] for name in CONTRACTS}
    permanent = {value for value in f.values() if type(value) is int}
    temporaries = set()

    def call(method, receiver, args=()):
        return s.call(method, args=args, receiver=receiver)

    def expect(method, actual, wanted, label, *, effect=False):
        oracle = CONTRACTS[method]['cases'][0]['oracle']
        s.expect(method, actual, wanted, label, oracle,
                 dimension='effect' if effect else 'return_value')
        claims[method].append(label)

    def own(result):
        token = s.own(result)
        if token not in permanent:
            temporaries.add(token)
        return token

    def release(token):
        if token in temporaries:
            s.release(token)
            temporaries.remove(token)

    def read_note(receiver):
        return {name: (s.read_result(receiver, 'Note.' + name) if name == 'getAttributes'
                       else call('Note.' + name, receiver)) for name in original}

    def base(classname, receiver, parent_kind):
        for name, wanted in [('getIndexInParent', 1), ('isMemoryManaged', False)]:
            method = classname + '.' + name
            expect(method, call(method, receiver), wanted, 'attached ' + parent_kind + ' ' + name)
        method = classname + '.getParent'
        parent = own(call(method, receiver))
        if parent_kind == 'group':
            actual = call('NoteGroup.getUUID', parent)
            wanted = group['uuid']
        else:
            actual, wanted = read_note(parent), original
        expect(method, actual, wanted, 'parent concrete model identity/readback')
        release(parent)


    try:
        actual = read_note(f['note'])
        for name, wanted in original.items():
            expect('Note.' + name, actual[name], wanted, 'independent saved Note value')
        for classname in ('Note', 'NestedObject', 'ScriptableNestedObject'):
            base(classname, f['note'], 'group')

        clone = own(call('Note.clone', f['note']))
        expect('Note.clone', read_note(clone), original, 'complete copied Note fields')
        clone_parent = call('Note.getParent', clone)
        if clone_parent is not None:
            own(clone_parent)  # Register an unexpected published owner before failing.
        expect('Note.clone', clone_parent, None, 'copy detached parent')
        expect('Note.clone', call('Note.getIndexInParent', clone), 0, 'copy detached index')
        wanted = copy.deepcopy(original)

        def change(setter, args, updates):
            method = 'Note.' + setter
            expect(method, call(method, clone, args), None, 'official setter VOID')
            wanted.update(copy.deepcopy(updates))
            expect(method, read_note(clone), wanted, 'complete independent Note effect and preserved fields', effect=True)
            expect(method, read_note(f['note']), original, 'source unchanged after copy mutation', effect=True)

        pitch = saved['pitch'] + (1 if saved['pitch'] < 127 else -1)
        change('setPitch', [pitch], {'getPitch': pitch})
        change('setDetune', [12], {'getDetune': 12})
        onset, duration = saved['onset'] + 1, saved['duration'] + 1
        change('setOnset', [onset], {'getOnset': onset, 'getEnd': onset + saved['duration']})
        change('setDuration', [duration], {'getDuration': duration, 'getEnd': onset + duration})
        onset, duration = saved['onset'] + 2, saved['duration'] + 2
        change('setTimeRange', [onset, duration], {'getOnset': onset, 'getDuration': duration, 'getEnd': onset + duration})
        change('setLyrics', ['业务\nNote'], {'getLyrics': '业务\nNote'})
        change('setPhonemes', ['l a'], {'getPhonemes': 'l a'})
        attrs = copy.deepcopy(wanted['getAttributes'])
        attrs['languageOverride'] = 'english'
        # BBD510 replaces both fields; B28E20 maps english to arpabet.
        attrs['phonesetOverride'] = 'arpabet'
        change('setLanguageOverride', ['english'], {'getLanguageOverride': 'english', 'getAttributes': attrs})
        change('setMusicalType', ['rap'], {'getMusicalType': 'rap'})
        change('setRapAccent', ['1'], {'getRapAccent': '1'})
        attrs = copy.deepcopy(wanted['getAttributes'])
        attrs.update(muted=True, rTone=0.25, phonemes=[])
        change('setAttributes', [{'muted': True, 'rTone': 0.25, 'phonemes': []}], {'getAttributes': attrs})
        s.metadata_business('Note', clone)
        s.metadata_business('ScriptableNestedObject', clone)
        for cls in ('Note', 'ScriptableNestedObject'):
            for name in ('clearScriptData', 'getScriptData', 'getScriptDataKeys', 'hasScriptData', 'removeScriptData', 'setScriptData'):
                claims[cls + '.' + name].append('shared exact metadata input/effect cases')
        expect('Note.clone', read_note(f['note']), original, 'source independent after all clone writes')
        release(clone)

        source_list = own(call('Note.getRetakes', f['note']))
        expect('Note.getRetakes', call('RetakeList.getNumTakes', source_list), len(saved['takes']['takes']), 'embedded list count from saved Note')
        release(source_list)
        retakes = own(call('Note.getRetakes', f['scratch_note']))
        base('RetakeList', retakes, 'note')
        baseline = copy.deepcopy(s.retake_state('business-retakes-baseline', f))
        persisted = {key: copy.deepcopy(baseline[key]) for key in ('activeTakeId', 'takes')}
        for record in persisted['takes']:
            record.pop('aux')
        expect('Note.getRetakes', persisted, saved['takes'], 'scratch cloned persisted retakes independently file-backed')
        expect('RetakeList.getNumTakes', call('RetakeList.getNumTakes', retakes), len(saved['takes']['takes']), 'saved list record count')
        s.check(baseline['count'] == len(baseline['takes']) > 0, 'Retake admitted nonempty raw list')
        s.check(baseline['activeTakeId'] == 0, 'Retake delete restoration admits original active base0 before mutation')
        active = next(record for record in baseline['takes'] if record['id'] == baseline['activeTakeId'])
        generated = {'id': baseline['takes'][-1]['id'] + 1, 'liked': False,
                     'seedDuration': max(r['seedDuration'] for r in baseline['takes']) + 1,
                     'seedPitch': active['seedPitch'],
                     'seedTimbre': max(r['seedTimbre'] for r in baseline['takes']) + 1,
                     'aux': max(0, max(r['aux'] + 1 for r in baseline['takes']))}
        s.check(all(generated[k] < 2**32 for k in ('seedDuration', 'seedPitch', 'seedTimbre'))
                and 0 < generated['id'] < 2**31 and generated['aux'] < 2**31,
                'Retake generated fields admitted without overflow')
        expect('RetakeList.generateTake', call('RetakeList.generateTake', retakes, [True, False, True]), generated['id'], 'new ID from last raw record')
        after = copy.deepcopy(baseline)
        after['count'] += 1
        after['takes'].append(generated)
        expect('RetakeList.generateTake', s.retake_state('business-retakes-generated', f), after, 'all seeds/liked/aux/active and original records', effect=True)
        expect('RetakeList.getNumTakes', call('RetakeList.getNumTakes', retakes), after['count'], 'generated exact record count')
        expect('RetakeList.setActiveTake', call('RetakeList.setActiveTake', retakes, [generated['id']]), None, 'activate returns VOID')
        after['activeTakeId'] = generated['id']
        expect('RetakeList.setActiveTake', s.retake_state('business-retakes-active', f), after, 'active ID changes, records unchanged', effect=True)
        expect('RetakeList.deleteTake', call('RetakeList.deleteTake', retakes, [generated['id']]), None, 'delete returns VOID')
        # This admitted sample begins with active ID0; deleting the generated
        # active take restores it. Never delete the base take or an empty list.
        expect('RetakeList.deleteTake', s.retake_state('business-retakes-deleted', f), baseline, 'delete active reselects base0 and restores full list', effect=True)
        s.metadata_business('RetakeList', retakes)
        for name in ('clearScriptData', 'getScriptData', 'getScriptDataKeys', 'hasScriptData', 'removeScriptData', 'setScriptData'):
            claims['RetakeList.' + name].append('shared exact metadata input/effect cases')
        release(retakes)
        expect('Note.getPitch', read_note(f['note']), original, 'original source complete final preservation', effect=True)
        s.check(all(claims.values()), 'every Note59 method has explicit business expectations')
        return {'methods': claims, 'retake_read_recipe': RETAKE_READ_RECIPE,
                'scope': 'file-selected Note; detached scalar/metadata copy; attached referenced scratch Retakes; no universal undo claim'}
    finally:
        # Shared runner must itself suppress requests if a prior call has an
        # unresolved remote completion; never retry a failed mutation here.
        for token in tuple(temporaries):
            s.release(token)
