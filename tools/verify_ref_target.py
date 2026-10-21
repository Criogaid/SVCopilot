"""Independently replay initial empty-Ref target binding, attachment and history."""
import argparse
import copy
import hashlib
import json
import struct
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'ref-target-'
SPECIFICATIONS = (
    ('bound-detached', 'read', 0, 0, False),
    ('attached', 'read', 1, 1, True),
    ('wrapper-released', 'read', 1, 1, True),
    ('refused-retarget', 'read', 1, 1, True),
    ('undo', 'undo', 1, 0, False),
    ('redo', 'redo', 1, 1, True),
    ('undo-final', 'undo', 1, 0, False),
)
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/ref-target/static-v1/index.json'
STATIC_SHA = 'd2b7193b5cdeac7b49a8754ade613caa6e7c978f9e0c3b3957f824d36b73663c'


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
    check('all42 or43 raw reference bounds checked', total in (42, 43))
    project_file_projection(value, fixture, check)



def verify_static(read, check, image):
    check('exact frozen Ref target static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    expected_counts = {'functions': 1, 'tables': 4, 'reused_evidence': 49, 'reused_table_evidence': 4}
    check('complete bounded Ref target static scope', all(len(index[k]) == n for k, n in expected_counts.items()))
    checkpoint = read(STATIC_INDEX.parent / 'checkpoint.json')
    read(STATIC_INDEX.parent / 'annotations.json')
    check('saved Ref target static annotation checkpoint', checkpoint['status'] == 'passed_static_ref_target_original_bytes_and_annotations'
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
    check('bounded nonempty Ref target static gates', 0 < len(required) <= 64)
    return required



def default_reference(identifier):
    # Only captured constructor fields enter this in-memory file oracle.
    return {'groupID': identifier, 'blickAbsoluteBegin': 0, 'blickAbsoluteEnd': -1,
            'blickOffset': 0, 'pitchOffset': 0,
            'database': {key: '-2' if key == 'version' else '' for key in (
                'name', 'language', 'phoneset', 'languageOverride', 'phonesetOverride', 'backendType', 'version')},
            'voice': {}}


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    group = fixture['library'][0]
    check('independent fixed library source and original reference inventory', len(fixture['library']) == 28
          and len(group['notes']) == 23 and sum(1 + len(t['groups']) for t in fixture['tracks']) == 42)
    end = max(n['onset'] + n['duration'] for n in group['notes'])
    check('independent positive last Note end and unique front insertion', end == 22579200000
          and all(ref['blickAbsoluteBegin'] > 0 for ref in fixture['tracks'][0]['groups']))
    check('summary independently recomputed', run['ref_target'] == {
        'libraryGroup': 0, 'destinationTrack': 0, 'destinationRef': 1, 'returnedIndex': 2,
        'groupUUID': group['uuid'], 'notes': 23, 'transactions': 1})
    check('exact ordered nine native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    for label, step in steps.items():
        query = queries[label]
        check(label + ' real library/raw bounds readers and exact sample', query.get('libraryRead') is True
              and query.get('refRangesRead') is True and query['expectedPath'] == baseline['path'])
        check(label + ' no unrelated diagnostics', not query.get('retakesRead')
              and not query.get('pitchControlsRead') and not query.get('playbackRead'))
        for phase in ('before', 'after'):
            value = step[phase]
            check(label + phase + ' library read and positive model addresses', value['libraryReadStatus'] == 0
                  and all(type(g['model']) is int and g['model'] > 0
                          and all(type(n['model']) is int and n['model'] > 0 for n in g['notes']) for g in value['library']))
            if label != PREFIX + 'final':
                check(label + phase + ' entire original library raw models/Notes preserved', value['library'] == baseline['library'])
    for suffix, action, count, cursor, present in SPECIFICATIONS:
        label = PREFIX + suffix
        expected_file = copy.deepcopy(fixture)
        expected = semantic(baseline)
        if present:
            defaults = default_reference(group['uuid'])
            expected_file['tracks'][0]['groups'].insert(0, defaults)
            expected['tracks'][0]['refs'].insert(1, {
                'uuid': group['uuid'], 'name': group.get('name', ''), 'offset': 0, 'pitchOffset': 0,
                'timeRangeRaw': [0, -1], 'localDatabase': copy.deepcopy(defaults['database']),
                'database': database_projection(expected_file['tracks'][0], 1),
                'voiceState': voice_projection({}), 'notes': notes_projection(group)})
        value = steps[label]['after']
        fixture_projection(value, expected_file, lambda name, ok: check(label + ' ' + name, ok))
        actual = semantic(value)
        expected.pop('history')
        actual.pop('history')
        check(label + ' entire project matches independent defaults/target/file', actual == expected)
        check(label + ' actual single-transaction native history', queries[label]['action'] == action
              and [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' capture read-only', semantic(steps[label]['before']) == semantic(value))
    check('detached first binding changes no Project model or history',
          semantic(steps[PREFIX + 'bound-detached']['after']) == semantic(baseline))
    attached, released = [copy.deepcopy(steps[PREFIX + suffix]['after']) for suffix in ('attached', 'wrapper-released')]
    attached.pop('sessionActive', None)
    released.pop('sessionActive', None)
    check('Project retains exact bound Ref after factory wrapper release', attached == released)
    check('second target refusal preserves all captured model/history', semantic(steps[PREFIX + 'refused-retarget']['after'])
          == semantic(steps[PREFIX + 'wrapper-released']['after']))
    for previous, current in (('refused-retarget', 'undo'), ('undo', 'redo'), ('redo', 'undo-final')):
        check(current + ' real complete prior state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' native capture only reads', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    replay_calls(run, steps, calls, baseline, fixture, group, end, check)


def replay_calls(run, steps, calls, baseline, fixture, saved_group, target_end, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position, last_id = 0, 0
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}

    def call(method, args=None, handle=None, error=None):
        nonlocal position, last_id
        check('next actual bridge request ' + method, position < len(official))
        query, response = official[position]
        position += 1
        last_id = query['id']
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact actual bridge request ' + str(position), query['params'] == params)
        check('actual native bridge result ' + str(position), ('result' in response and 'error' not in response)
              if error is None else ('result' not in response and response.get('error', {}).get('code') == error))
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        result = call(method, args, handle)
        check('typed owning wrapper ' + str(position), isinstance(result, dict) and result.get('__type__') == kind
              and type(result.get('__handle__')) is int and result['__handle__'] > 0)
        return result['__handle__']

    def immediate_free(token):
        following = [(q, v) for q, v in calls if q['id'] > last_id]
        check('immediate temporary owner release ' + str(last_id), bool(following)
              and following[0][0]['method'] == 'bridge.free'
              and following[0][0]['params'] == {'handle': token}
              and following[0][1].get('result') == {'freed': True})

    def readback(receiver):
        first = official[position][0]['id']
        for name, expected in (('getTimeOffset', 0), ('getPitchOffset', 0), ('getOnset', 0), ('getEnd', target_end)):
            value = call('NoteGroupReference.' + name, handle=receiver)
            check('independent bound Ref official ' + name + ' ' + str(position), type(value) is int and value == expected)
        target = obj('NoteGroupReference.getTarget', handle=receiver, kind='NoteGroup')
        check('bound target UUID from original file', call('NoteGroup.getUUID', handle=target) == saved_group['uuid'])
        check('bound target23Note count from original file', call('NoteGroup.getNumNotes', handle=target) == len(saved_group['notes']))
        immediate_free(target)
        return first

    project = obj('getProject', kind='Project')
    track = obj('getTrack', [1], project, 'Track')
    factory = obj('SV.create', ['NoteGroupReference'], kind='Unknown')
    first_target = obj('Project.getNoteGroup', [1], project, 'NoteGroup')
    check('first qualified target binding returns VOID',
          call('NoteGroupReference.setTarget', [{'__handle__': first_target}], factory) is None)
    binding_id = last_id
    immediate_free(first_target)
    detached_read = readback(factory)
    bound_cursor = cursors[PREFIX + 'bound-detached']
    statuses = [(q, v) for q, v in calls if q['id'] in (bound_cursor, bound_cursor + 1)]
    check('factory Ref survives detached native capture with public session inactive',
          binding_id < bound_cursor < bound_cursor + 1 < detached_read and len(statuses) == 2
          and all(q['method'] == 'session.status' and v.get('result', {}).get('active') is False
                  for q, v in statuses)
          and all(steps[PREFIX + 'bound-detached'][phase]['sessionActive'] is False
                  for phase in ('before', 'after')))
    check('only attach starts explicit transaction VOID', call('Project.newUndoRecord', handle=project) is None)
    check('sorted first-extra insertion returns Lua2', call('Track.addGroupReference', [{'__handle__': factory}], track) == 2)
    current = obj('Track.getGroupReference', [2], track, 'NoteGroupReference')
    readback(current)
    other = obj('Project.getNoteGroup', [2], project, 'NoteGroup')
    second_uuid = fixture['library'][1]['uuid']
    check('second target is independently distinct real library Group', second_uuid != saved_group['uuid']
          and call('NoteGroup.getUUID', handle=other) == second_uuid)
    call('NoteGroupReference.setTarget', [{'__handle__': other}], current, -32005)
    immediate_free(other)
    readback(current)
    refused_owner = current
    restored = obj('Track.getGroupReference', [2], track, 'NoteGroupReference')
    redo_read = readback(restored)
    check('fresh Ref readback after real redo', redo_read > cursors[PREFIX + 'redo'])
    check('all actual business bridge requests consumed', position == len(official))
    final_business = last_id
    permanent = {project, track}
    check('two distinct persistent receiver owners', len(permanent) == 2)
    active, errors, states = set(), [], {0: set()}
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('actual receiver owner alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:
                    check('actual nested target owner alive', arg['__handle__'] in active)
            result = response.get('result')
            if isinstance(result, dict) and '__handle__' in result:
                token = result['__handle__']
                check('new owned wrapper publication', token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('successful explicit release', token in active and response.get('result') == {'freed': True})
            if token in permanent:
                check('Project/Track owners retained through real history', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful fixture/session support RPC', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('actual host notification finish succeeds', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
        states[query['id']] = set(active)
    check('all wrapper owners released', not active)
    check('only second binding native refusal', errors == [('bridge.call', -32005)])
    check('ordered native RPC cursor evidence', all(type(n) is int and 0 <= n <= len(calls) for n in cursors.values())
          and list(cursors.values()) == sorted(cursors.values()))
    for suffix in ('initial', 'final'):
        check(suffix + ' native capture holds no bridge model owner', states[cursors[PREFIX + suffix]] == set())
    for suffix in ('bound-detached', 'attached'):
        check(suffix + ' factory owner alive and initial target owner freed', states[cursors[PREFIX + suffix]] == permanent | {factory})
    check('wrapper release occurs before corresponding native snapshot', states[cursors[PREFIX + 'wrapper-released']] == permanent)
    check('retarget refusal capture retains only Ref and original receiver owners',
          states[cursors[PREFIX + 'refused-retarget']] == permanent | {refused_owner})
    for suffix in ('undo', 'redo', 'undo-final'):
        check(suffix + ' all Ref and temporary target wrappers freed before native history', states[cursors[PREFIX + suffix]] == permanent)
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one exact clean native sample reopen after business', len(opens) == 1 and opens[0][0]['id'] > final_business
          and opens[0][0]['params'] == {'path': baseline['path']} and opens[0][1]['result'].get('status') == 'ok'
          and not states[opens[0][0]['id']])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_ref_target.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One empty Ref first binds an existing library Group, attaches in one transaction and refuses a second target.',
        'Independent constructor defaults, stored/effective database, local voice and raw clip bounds for one vocal library target. No arbitrary factory types, target topology, stale-wrapper, fresh Ref UUID or audio claim.']}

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
        check('completed restored workflow', run['status'] == 'passed_ref_target'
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
                 'tools/exercise_ref_target.py': 'exercise_ref_target.py',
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
        report['status'] = 'passed_ref_target_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
