"""Independently replay Track cloning, independent Mixer pan and two native transactions."""
import argparse
import copy
import hashlib
import json
import struct
import uuid
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'track-clone-'
SPECIFICATIONS = (
    ('refused', 'read', 0, 0, False, False),
    ('attached', 'read', 1, 1, True, False),
    ('wrapper-released', 'read', 1, 1, True, False),
    ('pan-changed', 'read', 2, 2, True, True),
    ('undo-pan', 'undo', 2, 1, True, False),
    ('undo-add', 'undo', 2, 0, False, False),
    ('redo-add', 'redo', 2, 1, True, False),
    ('redo-pan', 'redo', 2, 2, True, True),
    ('undo-pan-final', 'undo', 2, 1, True, False),
    ('undo-add-final', 'undo', 2, 0, False, False),
)
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/track-clone/static-v1/index.json'
STATIC_SHA = '96fbb64d1919ca489e9426dcf7e1ed081072625f1b2aa3ea4f85aa4946f07a8f'


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    for group in value['library']:
        group.pop('model')
        for note in group['notes']:
            note.pop('model')
    return value


def notes_projection(group):
    return [{'pitch': n['pitch'], 'onset': n['onset'], 'duration': n['duration'],
             'lyrics': n.get('lyrics', ''), 'phonemes': n.get('phonemes', ''),
             'detune': n.get('detune', 0),
             'language': n.get('attributes', {}).get('languageOverride', '')} for n in group['notes']]


def voice_projection(voice):
    fields = ('paramLoudness', 'paramTension', 'paramBreathiness', 'paramGender',
              'paramToneShift', 'consonantStrength')
    bits = lambda value: struct.unpack('<I', struct.pack('<f', value))[0]
    return {'floatBits': [bits(voice[k]) if k in voice else 0x7fc00000 for k in fields]
            + [bits(voice.get('choirSeatingSeparation', 0.7))],
            'singers': voice.get('choirNumStems', 1),
            'inherited': voice.get('vocalModeInherited', True),
            'preset': voice.get('vocalModePreset', '')}


def database_projection(track, index):
    local = ([track['mainRef']] + track['groups'])[index]['database']
    if index and not local['name']:
        value = copy.deepcopy(track['mainRef']['database'])
        if local['languageOverride']:
            for key in ('languageOverride', 'phonesetOverride'):
                value[key] = local[key]
        if local['version'] != '-2':
            value['version'] = local['version']
    else:
        value = copy.deepcopy(local)
    if value['version'] == '-2':
        value['version'] = '-1'
    return value


def fixture_projection(snapshot, fixture, check):
    value = semantic(snapshot)
    check('successful complete library read', value['libraryReadStatus'] == 0)
    check('all28 library Groups and Notes independently match file', value['library'] == [
        {'uuid': g['uuid'], 'name': g.get('name', ''), 'notes': notes_projection(g)} for g in fixture['library']])
    check('complete saved track count', len(value['tracks']) == len(fixture['tracks']))
    total = 0
    for ti, (track, saved) in enumerate(zip(value['tracks'], fixture['tracks'])):
        refs = [saved['mainRef'], *saved['groups']]
        total += len(refs)
        check('complete reference count ' + str(ti), len(track['refs']) == len(refs))
        for ri, (ref, origin) in enumerate(zip(track['refs'], refs)):
            raw = ref.pop('timeRangeRaw')
            check('independent exact signed raw range ' + str((ti, ri)), len(raw) == 2
                  and all(type(n) is int and -(1 << 63) <= n < (1 << 63) for n in raw)
                  and raw == [origin['blickAbsoluteBegin'], origin['blickAbsoluteEnd']])
            check('independent local voice bits ' + str((ti, ri)), ref['voiceState'] == voice_projection(origin['voice']))
            check('independent destination database inheritance ' + str((ti, ri)),
                  ref['database'] == database_projection(saved, ri))
    check('all42 or53 raw reference bounds checked', total in (42, 53))
    project_file_projection(value, fixture, check)



def verify_static(read, check, image):
    check('exact frozen Track clone static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    expected_counts = {'functions': 4, 'tables': 3, 'reused_evidence': 44, 'reused_table_evidence': 5}
    check('complete bounded Track static scope', all(len(index[k]) == n for k, n in expected_counts.items()))
    checkpoint = read(STATIC_INDEX.parent / 'checkpoint.json')
    read(STATIC_INDEX.parent / 'annotations.json')
    check('saved Track static annotation checkpoint', checkpoint['status'] == 'passed_static_track_clone_original_bytes_and_annotations'
          and checkpoint['counts'] == expected_counts and checkpoint['idb_saved'] is True
          and checkpoint['post_save_annotation_readback_equal'] is True
          and checkpoint['index_sha256'] == STATIC_SHA
          and checkpoint['annotations_sha256'] == sha(STATIC_INDEX.parent / 'annotations.json'))
    required = {}

    def function(body, row, label):
        address, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('complete original function ' + label, body['va'] == row['va'] and body['end_va'] == row['end_va']
              and len(raw) == end - address and raw == image[address - 0x140000000:end - 0x140000000])
        required[address] = raw.hex()
        return raw

    def table(body, row, label):
        address, raw = int(body['va'], 16), bytes.fromhex(body['bytes_hex'])
        check('complete original bounded table ' + label, len(raw) == row['size']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
        required[address] = raw.hex()

    for row in index['functions']:
        body = read(STATIC_INDEX.parent / (row['label'] + '.json'))
        raw = function(body, row, row['label'])
        check('indexed new function digest ' + row['label'], hashlib.sha256(raw).hexdigest() == row['sha256'])
    for row in index['reused_evidence']:
        path = ROOT / row['path']
        check('frozen reused function ' + row['path'], sha(path) == row['sha256'])
        function(read(path), row, row['path'])
    for row in index['tables']:
        table(row, row, row['label'])
    for row in index['reused_table_evidence']:
        path = ROOT / row['path']
        check('frozen reused table file', sha(path) == row['file_sha256'])
        matches = [item for item in read(path)['tables'] if item['va'] == row['va']]
        check('one exact reused table prefix', len(matches) == 1)
        table(matches[0], row, row['va'])
    for directory, names in (
        ('c-getters-static-v1', ('libraryCount', 'libraryGroup')),
        ('c-getters-static-v2', ('libraryCountBody', 'libraryGroupBody')),
    ):
        for name in names:
            body = read(ROOT / 'captures/revalidation-20261018/object-creation-v1' / directory / (name + '.json'))
            function(body, body, name)
    check('bounded nonempty Track clone static gates', 0 < len(required) <= 64)
    return required


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    source = fixture['tracks'][6]
    check('fixed original11Tracks and empty main/ten extras source', len(fixture['tracks']) == 11
          and not source['mainGroup']['notes'] and len(source['groups']) == 10
          and source['mixer']['pan'] == 0 and source['dispOrder'] == 1 and len(fixture['library']) == 28)
    check('exact ordered native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    observed = replay_calls(run, steps, calls, baseline, fixture, check)
    check('summary independently recomputed from raw calls and original file', run['track_clone'] == {
        'sourceTrack': 6, 'destinationTrack': 11, 'returnedIndex': 12,
        'originalPan': 0, 'changedPan': 0.375, 'transactions': 2, 'observations': observed})
    generations = []
    forbidden = {g['uuid'] for g in fixture['library']} | {t['mainGroup']['uuid'] for t in fixture['tracks']}
    for label, step in steps.items():
        query = queries[label]
        check(label + ' actual library/range readers and sample path', query.get('libraryRead') is True
              and query.get('refRangesRead') is True and query['expectedPath'] == baseline['path'])
        check(label + ' no unrelated diagnostic reader', not query.get('retakesRead')
              and not query.get('pitchControlsRead') and not query.get('playbackRead'))
        for phase in ('before', 'after'):
            state = step[phase]
            check(label + phase + ' successful library read', state['libraryReadStatus'] == 0)
            check(label + phase + ' positive library models', all(type(g['model']) is int and g['model'] > 0
                  and all(type(n['model']) is int and n['model'] > 0 for n in g['notes']) for g in state['library']))
            if label != PREFIX + 'final':
                check(label + phase + ' complete library raw content/models stay unchanged', state['library'] == baseline['library'])
    for suffix, action, count, cursor, present, edited in SPECIFICATIONS:
        label = PREFIX + suffix
        actual_state = steps[label]['after']
        current = actual_state['current']
        check(label + ' bounded actual C current', type(current) is int and 0 <= current < (12 if present else 11)
              and (not present or current == 11))
        expected_file = copy.deepcopy(fixture)
        expected = semantic(baseline)
        expected['current'] = current
        if present:
            identifier = actual_state['tracks'][11]['refs'][0]['uuid']
            check(label + ' valid independent main Group UUID', str(uuid.UUID(identifier)) == identifier
                  and uuid.UUID(identifier).int != 0 and identifier not in forbidden)
            if suffix in ('attached', 'redo-add'):
                check(label + ' newly constructed generation UUID', identifier not in generations)
                generations.append(identifier)
            else:
                check(label + ' main UUID stable within one generation', generations and identifier == generations[-1])
            copied_file = copy.deepcopy(source)
            copied_file['dispOrder'] = 1
            copied_file['mainGroup']['uuid'] = identifier
            copied_file['mainRef']['groupID'] = identifier
            copied_file['mixer']['pan'] = 0.375 if edited else 0
            for track in expected_file['tracks']:
                if track['dispOrder'] >= 1:
                    track['dispOrder'] += 1
            expected_file['tracks'].append(copied_file)
            copied_state = copy.deepcopy(baseline['tracks'][6])
            copied_state['index'] = 11
            copied_state['refs'][0]['uuid'] = identifier
            copied_state['mixer']['pan'] = 0.375 if edited else 0
            expected['tracks'].append(copied_state)
        fixture_projection(actual_state, expected_file, lambda name, ok: check(label + ' ' + name, ok))
        actual = semantic(actual_state)
        expected.pop('history')
        actual.pop('history')
        check(label + ' full original and copied Track captured content', actual == expected)
        check(label + ' actual action/two-transaction history', queries[label]['action'] == action
              and [actual_state['history'][k] for k in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' capture itself read-only', semantic(steps[label]['before']) == semantic(actual_state))
    check('attached original refusal preserves initial full model/history',
          semantic(steps[PREFIX + 'refused']['after']) == semantic(baseline))
    released = [copy.deepcopy(steps[PREFIX + name]['after']) for name in ('attached', 'wrapper-released')]
    for value in released:
        value.pop('sessionActive', None)
    check('clone owner release preserves complete raw Track/library state', released[0] == released[1])
    for previous, current in zip(('pan-changed', 'undo-pan', 'undo-add', 'redo-add', 'redo-pan', 'undo-pan-final'),
                                 ('undo-pan', 'undo-add', 'redo-add', 'redo-pan', 'undo-pan-final', 'undo-add-final')):
        check(current + ' actual complete prior state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' read action preserves full state', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))


def replay_calls(run, steps, calls, baseline, fixture, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position, last_id = 0, 0
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}

    def call(method, args=None, handle=None, error=None):
        nonlocal position, last_id
        check('next actual business call ' + method, position < len(official))
        query, response = official[position]
        position += 1
        last_id = query['id']
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact business request ' + str(position), query['params'] == params)
        check('actual business result ' + str(position), ('result' in response and 'error' not in response)
              if error is None else ('result' not in response and response.get('error', {}).get('code') == error))
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        result = call(method, args, handle)
        check('typed published owner ' + str(position), isinstance(result, dict) and result.get('__type__') == kind
              and type(result.get('__handle__')) is int and result['__handle__'] > 0)
        return result['__handle__']

    def free_after(token):
        following = [(q, v) for q, v in calls if q['id'] > last_id]
        check('immediate observation owner release ' + str(last_id), following
              and following[0][0]['method'] == 'bridge.free'
              and following[0][0]['params'] == {'handle': token}
              and following[0][1].get('result') == {'freed': True})

    observations = []

    def observe(label, present, edited):
        anchor = official[position][0]['id'] - 1
        check(label + ' observation follows actual native cursor', cursors[label] <= anchor
              and all(q['method'] in ('session.status', 'session.finish')
                      for q, v in calls if cursors[label] < q['id'] <= anchor))
        state = steps[label]['after']
        native_current = state['current']
        check(label + ' current is valid captured Track', type(native_current) is int
              and 0 <= native_current < (12 if present else 11) and (not present or native_current == 11))
        editor = obj('getMainEditor', kind='MainEditorView')
        selected = obj('MainEditorView.getCurrentTrack', handle=editor, kind='Track')
        actual_index = call('Track.getIndexInParent', handle=selected)
        check(label + ' official/C current index agrees', type(actual_index) is int and actual_index == native_current + 1)
        following = [(q, v) for q, v in calls if q['id'] > last_id][:2]
        check(label + ' selected Track and Editor immediately released', len(following) == 2
              and [(q['method'], q['params'], v.get('result')) for q, v in following]
              == [('bridge.free', {'handle': selected}, {'freed': True}),
                  ('bridge.free', {'handle': editor}, {'freed': True})])
        observer_project = obj('getProject', kind='Project')
        orders = []
        expected_orders = [t['dispOrder'] + int(present and t['dispOrder'] >= 1) + 1 for t in fixture['tracks']]
        if present:
            expected_orders.append(2)
        for index in range(12 if present else 11):
            track = obj('getTrack', [index + 1], observer_project, 'Track')
            order = call('Track.getDisplayOrder', handle=track)
            check(label + ' independent official display order ' + str(index), type(order) is int and order == expected_orders[index])
            orders.append(order)
            free_after(track)
        # The last Track's release is followed by release of the temporary Project.
        following = [(q, v) for q, v in calls if q['id'] > last_id][:2]
        check(label + ' display observation Project released', len(following) == 2
              and following[1][0]['method'] == 'bridge.free'
              and following[1][0]['params'] == {'handle': observer_project}
              and following[1][1].get('result') == {'freed': True})
        if label not in (PREFIX + 'initial', PREFIX + 'final'):
            check(label + ' original source name unchanged', call('Track.getName', handle=source) == fixture['tracks'][6]['name'])
            check(label + ' original Mixer remains independent', call('TrackMixer.getPan', handle=source_mixer) == 0)
        identifier = None
        if present:
            track = obj('getTrack', [12], project, 'Track')
            mixer = obj('getMixer', handle=track, kind='TrackMixer')
            check(label + ' actual copy pan', call('TrackMixer.getPan', handle=mixer) == (0.375 if edited else 0))
            ref = obj('getGroupReference', [1], track, 'NoteGroupReference')
            group = obj('getTarget', handle=ref, kind='NoteGroup')
            identifier = call('NoteGroup.getUUID', handle=group)
            check(label + ' independent official/C main Group UUID', identifier == state['tracks'][11]['refs'][0]['uuid'])
            following = [(q, v) for q, v in calls if q['id'] > last_id][:4]
            check(label + ' all copy observation wrappers released immediately', len(following) == 4
                  and [(q['method'], q['params'], v.get('result')) for q, v in following]
                  == [('bridge.free', {'handle': token}, {'freed': True}) for token in (group, ref, mixer, track)])
        observations.append({'label': label, 'rpc_cursor': anchor, 'currentIndex': native_current,
                             'displayOrders': orders, 'mainUUID': identifier})

    observe(PREFIX + 'initial', False, False)
    project = obj('getProject', kind='Project')
    source = obj('getTrack', [7], project, 'Track')
    source_mixer = obj('getMixer', handle=source, kind='TrackMixer')
    call('Project.addTrack', [{'__handle__': source}], project, -32005)
    observe(PREFIX + 'refused', False, False)
    check('normal Track count after refusal', call('Project.getNumTracks', handle=project) == 11)
    clone = obj('Track.clone', handle=source, kind='Track')
    check('add transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('native append Lua12', call('Project.addTrack', [{'__handle__': clone}], project) == 12)
    observe(PREFIX + 'attached', True, False)
    observe(PREFIX + 'wrapper-released', True, False)
    setter_track = obj('getTrack', [12], project, 'Track')
    setter_mixer = obj('getMixer', handle=setter_track, kind='TrackMixer')
    check('pan transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('exact copy pan setter VOID', call('TrackMixer.setPan', [0.375], setter_mixer) is None)
    observe(PREFIX + 'pan-changed', True, True)
    for suffix, present, edited in (('undo-pan', True, False), ('undo-add', False, False),
                                    ('redo-add', True, False), ('redo-pan', True, True),
                                    ('undo-pan-final', True, False), ('undo-add-final', False, False)):
        observe(PREFIX + suffix, present, edited)
    final_business = last_id
    final_observation_start = official[position][0]['id']
    observe(PREFIX + 'final', False, False)
    check('all actual bridge business calls consumed', position == len(official))
    permanent = {project, source, source_mixer}
    check('three distinct retained original owners', len(permanent) == 3)
    active, states, errors = set(), {0: set()}, []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('receiver published and alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:
                    check('nested owner alive', arg['__handle__'] in active)
            result = response.get('result')
            if isinstance(result, dict) and '__handle__' in result:
                token = result['__handle__']
                check('new live wrapper publication', token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('successful explicit wrapper release', token in active and response.get('result') == {'freed': True})
            if token in permanent:
                check('original owners survive all business history', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful fixture/session support', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('host notifications finish', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
        states[query['id']] = set(active)
    check('all wrappers explicitly freed', not active)
    check('only attached Track native rejection', errors == [('bridge.call', -32005)])
    check('ordered actual native RPC cursors', all(type(n) is int and 0 <= n <= len(calls) for n in cursors.values())
          and list(cursors.values()) == sorted(cursors.values()))
    check('initial native capture has no model wrapper owner', states[cursors[PREFIX + 'initial']] == set())
    check('final native reopen has no model wrapper owner', states[cursors[PREFIX + 'final']] == set())
    check('clone owning wrapper still held at initial attachment capture', states[cursors[PREFIX + 'attached']] == permanent | {clone})
    check('clone owner released before release snapshot', states[cursors[PREFIX + 'wrapper-released']] == permanent)
    check('setter Track and Mixer held during actual pan capture', states[cursors[PREFIX + 'pan-changed']]
          == permanent | {setter_track, setter_mixer})
    for suffix, action, *_ in SPECIFICATIONS:
        if action in ('undo', 'redo'):
            check(suffix + ' every copy/observation wrapper released before native history', states[cursors[PREFIX + suffix]] == permanent)
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one exact clean sample reopen after business', len(opens) == 1 and opens[0][0]['id'] > final_business
          and opens[0][0]['id'] < final_observation_start and not states[opens[0][0]['id']]
          and opens[0][0]['params'] == {'path': baseline['path']} and opens[0][1]['result'].get('status') == 'ok')
    return observations

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_track_clone.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing Track with empty main Group and ten library Refs cloned, then independent Mixer pan in two real transactions.',
        'Independent file expectations cover copied captured Track/Mixer/Ref fields, fresh main Group UUIDs, display order and current selection. No nonempty main-Note, arbitrary metadata, stale-wrapper, audio or every clone topology claim.']}

    def read(path):
        path = Path(path)
        data = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return json.loads(data.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build_report)
        check('complete successful frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0
                  and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category, all(sha(args.build_report.parent / category / row['path'])
                  == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored workflow', run['status'] == 'passed_track_clone'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict)
                  and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict) and 'features' in value and 'outputs' in value]
        check('one actual deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL from frozen product build', sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll')
              == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        projected = 'diagnostic_layout' in run
        if projected:
            verify_diagnostic_layout(run['diagnostic_layout'], build, helper, run, check)
        check('executed product sources match frozen build', bool(product) and all(
            compiled.get(path) == digest for path, digest in product.items()
            if not (projected and path == 'sdk/backend/live/sv_layout.h')))
        for row in build['sources']:
            path = row['path']
            if path.startswith(('sdk/', 'adapter/')) and not path.startswith(('sdk/tests/', 'adapter/tests/')):
                if projected and path == 'sdk/backend/live/sv_layout.h':
                    continue
                check('complete unchanged product source ' + path, sha(ROOT / path) == row['sha256'])
        check('four unchanged product artifacts', {row['path'] for row in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
            and all(sha(ROOT / row['path']) == row['sha256'] for row in build['outputs']))
        tools = {'tools/probe_sdk_product.py': 'tool.py',
                 'tools/exercise_track_clone.py': 'exercise_track_clone.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py',
                 'tools/probe_track_retention.py': 'probe_track_retention.py',
                 'tools/probe_voice_state.py': 'probe_voice_state.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and {'timeaxis', 'library-read', 'ref-ranges-read'} <= set(helper['features']) and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                  for row in helper['sources'] + helper['outputs']))
        check('original and test-copy files unchanged', all(
            sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        required = verify_static(read, check, image)
        queries = {}
        check('unique native labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        for row in run['steps']:
            label = row['label']
            check(label + ' actual request/output hashes', sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            query = queries[label] = read(row['request'])
            observed = {item['address']: item['hex'] for item in query['ranges']}
            check(label + ' whole selected static gates are loaded', all(
                observed.get(address) == raw for address, raw in required.items()))
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps[PREFIX + 'initial']['after'], steps[PREFIX + 'final']['after']
        check('exact sample test-copy path', baseline['path'] == owner['fixture']['copy'])
        fixture_projection(baseline, fixture, check)
        fixture_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'}
                   for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('entire captured model restored and final inactive', content(semantic(baseline))
              == content(semantic(final)) and final['sessionActive'] is False
              and all([state['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
                  == [0, 0, False] for state in (baseline, final)))
        calls = []
        for index, row in enumerate(run['calls'], 1):
            query, response = row['request'], json.loads(row['response'])
            check('actual raw RPC envelope ' + str(index), row['http_status'] == 200
                  and query['id'] == response['id'] == index and response.get('jsonrpc') == '2.0'
                  and (('result' in response) != ('error' in response)))
            calls.append((query, response))
        statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
        check('actual final session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(run, steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_track_clone_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
