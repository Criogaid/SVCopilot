"""Nonempty computed business recipe; import performs no host operation.

The serial outer runner supplies native_operation(label, action, **fields),
returning the COMPLETE admitted native report. It owns recovery/reopening and
forbids follow-up after unknown completion. The one Mai 2 descriptor is reused
from closed successful binding evidence, never discovered from a project donor,
catalogue, account or directory. No inventory query is made here.

Attributes/phonemes are projected from a stable GUI cache snapshot using full
original-byte BODY rules. Pitch is checked against the exported worker C sampler;
this proves route/typed-output parity, not a score-pitch or acoustic-quality oracle.
"""
import math
import hashlib
import json
from pathlib import Path
import struct
import time


QUARTER = 705600000
MAI2 = {'name': 'Mai 2', 'language': 'japanese', 'phoneset': 'romaji',
        'languageOverride': '', 'phonesetOverride': '', 'backendType': 'SVR3',
        'version': '201'}
DESCRIPTOR_EVIDENCE = 'captures/revalidation-20261020/installed-database-ready/live-v1/report.json'
DESCRIPTOR_SHA256 = '3e6cf198cb887b27676eb31853d0468314f0a090dcf30fc7838926ddd6e9bad8'
CACHE_EVIDENCE = 'captures/revalidation-20261021/native-business-contracts/computed-cache-static-v1'


def checked_bytes(value, length):
    raw = bytes.fromhex(value['rawHex'])
    if len(raw) != length or raw.hex() != value['readbackHex']:
        raise ValueError('Unstable or incomplete computed-cache record')
    return raw


def cache_string(value, key):
    raw = bytes.fromhex(value[key + 'Utf8Hex'])
    if not raw.endswith(b'\0') or b'\0' in raw[:-1]:
        raise ValueError('Malformed computed-cache UTF8 string')
    text = raw[:-1].decode('utf-8', errors='strict')
    if value[key] != text:
        raise ValueError('Cache text/bytes disagree')
    return text


def native_number(raw, offset, fmt):
    number = struct.unpack_from(fmt, raw, offset)[0]
    if math.isnan(number):
        return None  # Official BODY publishes VOID for NaN only.
    if not math.isfinite(number):
        raise ValueError('Infinite cache value has no strict JSON representation')
    return number


def project_cache(cache):
    """Independent expected arrays from raw bytes, not native bridge responses."""
    if cache.get('stable') is not True or cache.get('present') is not True:
        return None
    notes = cache['records']
    if not notes:
        return None
    attributes, phonemes = [], []
    for record in notes:
        raw = checked_bytes(record, 0xB0)
        prerequisite, pitch_state = struct.unpack_from('<ii', raw, 0xA8)
        if (prerequisite, pitch_state) != (record['prerequisiteState'], record['pitchState']):
            raise ValueError('State decoder disagrees with raw bytes')
        count = struct.unpack_from('<i', raw, 0x94)[0]
        if count != len(record['variants']):
            raise ValueError('Variant pointer-array count mismatch')
        if prerequisite != 1 or pitch_state != 1 or not count:
            return None
        variant = record['variants'][0]
        vr = checked_bytes(variant, 40)
        if struct.unpack_from('<i', vr, 0x24)[0] != len(variant['phonemes']):
            raise ValueError('Phoneme pointer-array count mismatch')
        phones = []
        for phone in variant['phonemes']:
            pr = checked_bytes(phone, 40)
            phones.append({'symbol': cache_string(phone, 'symbol'),
                           'language': cache_string(phone, 'language'),
                           'activity': native_number(pr, 0x18, '<d'),
                           'position': native_number(pr, 0x20, '<d')})
        if not phones:
            return None  # This recipe requires genuinely nonempty computed data.
        attributes.append({'accent': cache_string(variant, 'accent'),
                           'rapTone': native_number(raw, 0x80, '<f'),
                           'rapIntonation': native_number(raw, 0x84, '<f'),
                           'phonemes': phones})
        phonemes.append(' '.join(p['symbol'] for p in phones))
    return {'attributes': attributes, 'phonemes': phonemes}


def run(s, f, native_operation):
    """Create one explicit Japanese vowel Note on one Mai 2 scratch Track.

    native_operation must record real before/after, loaded gates, exact PID/FT,
    raw driver terminal and hashes. It must not treat database mutation as read.
    No exception cleanup retry is attempted here: the admitted outer runner owns
    safe model-owner release and final fixture restoration.
    """
    if not callable(native_operation):
        raise TypeError('An admitted, recording native operation hook is required')
    evidence = (Path(__file__).resolve().parents[2] / DESCRIPTOR_EVIDENCE).read_bytes()
    if hashlib.sha256(evidence).hexdigest() != DESCRIPTOR_SHA256:
        raise ValueError('Closed Mai 2 evidence changed')
    closed = json.loads(evidence)
    if (closed['status'] != 'passed_installed_database_ready' or not closed['restored'] or
            closed['pending_remote_completion'] or
            closed['installed_database_ready']['expectedDescriptors'].count(MAI2) != 1):
        raise ValueError('Closed descriptor evidence does not establish this exact Mai 2 binding')
    own = lambda name, args=(): s.own(s.call('SV.create', [name, *args]))
    group, track, reference, note = (own('NoteGroup'), own('Track'),
                                   own('NoteGroupReference'), own('Note'))
    for method, args in [('setTimeRange', [QUARTER, 2 * QUARTER]), ('setPitch', [60]),
                         ('setLyrics', ['a']), ('setPhonemes', ['a']),
                         ('setLanguageOverride', ['japanese'])]:
        s.call('Note.' + method, args, receiver=note)
    s.call('NoteGroup.setName', ['Native nonempty computed business'], receiver=group)
    s.call('NoteGroup.addNote', [{'__handle__': note}], receiver=group)
    s.call('Project.addNoteGroup', [{'__handle__': group}], receiver=f['project'])
    s.call('NoteGroupReference.setTarget', [{'__handle__': group}], receiver=reference)
    ti = s.call('Project.getNumTracks', receiver=f['project'])
    inserted = s.call('Project.addTrack', [{'__handle__': track}], receiver=f['project'])
    s.check(inserted == ti + 1, 'computed scratch Track appended at known C index')
    fields = [MAI2[k] for k in ('name', 'language', 'phoneset', 'languageOverride',
                               'phonesetOverride', 'backendType', 'version')]
    binding = native_operation('computed-bind-mai2', 'database',
                               databaseWrite={'target': 'track', 'track': ti,
                                              'ref': 0, 'fields': fields})
    s.check(binding['status'] == 0 and binding['databaseWrite']['readStatus'] == 0,
            'known single Mai 2 descriptor C setter/getter completed')
    s.check(binding['databaseWrite']['afterSdk'] == MAI2,
            'bound descriptor equals closed seven-field Mai 2 evidence')
    added = s.call('Track.addGroupReference', [{'__handle__': reference}], receiver=track)
    s.check(added == 2, 'computed scratch extra Ref is Lua2/C1')
    # These are project coordinates. Sample safely inside the explicit two-quarter Note.
    step = QUARTER // 16
    voiced = {'track': ti, 'ref': 1, 'begin': QUARTER + QUARTER // 2,
              'end': QUARTER + QUARTER // 2 + 16 * step, 'step': step, 'capacity': 17}
    void = {'track': ti, 'ref': 1, 'begin': 4 * QUARTER,
            'end': 4 * QUARTER + 2 * step, 'step': step, 'capacity': 3}
    start, polls = time.monotonic(), []
    s.report['computed_business'] = {'descriptor': MAI2, 'descriptor_evidence': DESCRIPTOR_EVIDENCE,
                                     'track': ti, 'ref': 1, 'polls': polls}
    oracle = None
    while time.monotonic() - start < 120:
        index = len(polls)
        observed = native_operation('computed-cache-poll-' + str(index), 'f0-readiness',
                                    businessCache={'track': ti, 'ref': 1})
        cache = observed['computedCache']
        oracle = project_cache(cache)
        polls.append({'elapsed': time.monotonic() - start, 'native_label': 'computed-cache-poll-' + str(index),
                      'ready': oracle is not None})
        s.save()
        if time.monotonic() - start >= 120:
            raise TimeoutError('Computation-cache observation exceeded the 120-second deadline')
        if oracle is not None:
            break
        time.sleep(min(.25, max(0, 120 - (time.monotonic() - start))))
    if oracle is None:
        raise TimeoutError('Nonempty computed cache did not complete within 120 seconds')
    s.check(len(oracle['attributes']) == len(oracle['phonemes']) == 1,
            'one explicitly constructed Note has nonempty cache oracle')
    for method, key in [('SV.getComputedAttributesForGroup', 'attributes'),
                        ('SV.getPhonemesForGroup', 'phonemes')]:
        actual = s.read_result(None, method, [{'__handle__': reference}])
        s.expect(method, actual, oracle[key], 'nonempty raw-cache BODY projection', CACHE_EVIDENCE)
    after = native_operation('computed-cache-after-bridge', 'f0-readiness',
                             businessCache={'track': ti, 'ref': 1})
    s.check(after['computedCache'] == cache, 'complete computation cache unchanged across both bridge reads')
    for kind, query in [('voiced', voiced), ('void', void)]:
        sampled = native_operation('computed-c-sampler-' + kind, 'f0', f0=query)['f0']
        s.check(sampled['status'] == 0 and sampled['count'] == query['capacity'],
                'actual worker C sampler complete ' + kind)
        points = sampled['samples']
        s.check([p['blick'] for p in points] == [query['begin'] + i * query['step'] for i in range(query['capacity'])],
                'sampler exact independent project coordinates ' + kind)
        s.check(all(p['hasVoice'] is (kind == 'voiced') for p in points),
                'sampler nonempty voiced/VOID contract ' + kind)
        expected = [p['pitch'] if p['hasVoice'] else None for p in points]
        actual = s.call('SV.getComputedPitchForGroup',
                        [{'__handle__': reference}, query['begin'], query['step'], query['capacity']])
        # The exported sampler intentionally narrows native double pitch to float32.
        actual32 = [None if p is None else struct.unpack('<f', struct.pack('<f', p))[0] for p in actual]
        s.expect('SV.getComputedPitchForGroup', actual32, expected,
                 'actual C semitone/VOID outputs ' + kind,
                 'exported sv_acoustics_sample_f0 worker output; raw coordinates; no score-pitch fallback')
    for token in (note, reference, group, track):
        s.release(token)
    s.report['computed_business']['completed'] = True
    s.save()
    return {'completed': True, 'track': ti, 'ref': 1, 'notes': 1,
            'phonemes': oracle['phonemes'], 'voiced': 17, 'void': 3,
            'closes': ['SV.getComputedAttributesForGroup', 'SV.getPhonemesForGroup', 'SV.getComputedPitchForGroup']}
