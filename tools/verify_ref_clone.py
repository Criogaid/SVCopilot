"""Independently replay cross-Track Ref cloning, stored parameters and history."""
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
PREFIX = 'ref-clone-'
SPECIFICATIONS = (
    ('refused', 'read', 0, 0, False, False),
    ('attached', 'read', 1, 1, True, False),
    ('wrapper-released', 'read', 1, 1, True, False),
    ('pitch-changed', 'read', 2, 2, True, True),
    ('undo-pitch', 'undo', 2, 1, True, False),
    ('undo-add', 'undo', 2, 0, False, False),
    ('redo-add', 'redo', 2, 1, True, False),
    ('redo-pitch', 'redo', 2, 2, True, True),
    ('undo-pitch-final', 'undo', 2, 1, True, False),
    ('undo-add-final', 'undo', 2, 0, False, False),
)
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/ref-clone/static-v1/index.json'
STATIC_SHA = 'f51cabd9130947c02e069cbce34d9f91eb879bf021d9eee38ebe5d0e0e26f30e'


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
    check('exact frozen Ref clone static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    check('bounded complete Ref static scope', len(index['functions']) == 11 and len(index['tables']) == 3
          and len(index['reused_evidence']) == 41 and len(index['reused_table_evidence']) == 4)
    checkpoint = read(STATIC_INDEX.parent / 'checkpoint.json')
    read(STATIC_INDEX.parent / 'annotations.json')
    check('saved static annotation checkpoint', checkpoint['status'] == 'passed_static_ref_clone_original_bytes_and_annotations'
          and checkpoint['ida_save_succeeded'] is True and checkpoint['saved_comments_exact_readback'] is True
          and checkpoint['index_sha256'] == STATIC_SHA
          and checkpoint['annotations_sha256'] == sha(STATIC_INDEX.parent / 'annotations.json'))
    required = {}

    def function(body, row, label, load=True):
        address, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('complete original static function ' + label, body['va'] == row['va']
              and body['end_va'] == row['end_va'] and len(raw) == end - address
              and raw == image[address - 0x140000000:end - 0x140000000])
        if load:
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
        raw = function(body, row, row['label'], row['label'] not in {
            'refAddActionDestroy', 'refOffsetActionDestroy', 'refDestroy'})
        check('indexed new function digest ' + row['label'], hashlib.sha256(raw).hexdigest() == row['sha256'])
    for row in index['reused_evidence']:
        path = ROOT / row['path']
        check('retained indexed reused function ' + row['path'], sha(path) == row['sha256'])
        function(read(path), row, row['path'], path.stem not in {
            'ref_scalar_dtor', 'voiceDictionaryBuilder', 'voiceBody', 'retakeRecordsCopy',
            'metadataAssign', 'retakeListDestroy', 'retakeRecordsClear'})
    for row in index['tables']:
        table(row, row, row['label'])
    for row in index['reused_table_evidence']:
        path = ROOT / row['path']
        check('retained indexed reused table file', sha(path) == row['file_sha256'])
        source = read(path)
        matches = [item for item in source['tables'] if item['va'] == row['va']]
        check('one exact reused table prefix', len(matches) == 1)
        table(matches[0], row, row['va'])
    for directory, names in (
        ('c-getters-static-v1', ('libraryCount', 'libraryGroup')),
        ('c-getters-static-v2', ('libraryCountBody', 'libraryGroupBody')),
    ):
        for name in names:
            body = read(ROOT / 'captures/revalidation-20261018/object-creation-v1' / directory / (name + '.json'))
            function(body, body, name)
    check('bounded nonempty Ref clone loaded gates', 0 < len(required) <= 64)
    return required


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    saved = fixture['tracks'][6]['groups'][4]
    group = next(g for g in fixture['library'] if g['uuid'] == saved['groupID'])
    check('independent fixed nonzero-offset positive-range source', saved['blickOffset'] != 0
          and 0 < saved['blickAbsoluteBegin'] < saved['blickAbsoluteEnd'] < (1 << 53)
          and saved['pitchOffset'] == 0 and len(fixture['library']) == 28)
    destination = fixture['tracks'][0]['groups']
    check('unique sorted middle insertion from file bounds', destination[1]['blickAbsoluteBegin']
          < saved['blickAbsoluteBegin'] < destination[2]['blickAbsoluteBegin'])
    check('summary recomputed from original file', run['ref_clone'] == {
        'sourceTrack': 6, 'sourceRef': 5, 'destinationTrack': 0, 'destinationRef': 3,
        'returnedIndex': 4, 'groupUUID': saved['groupID'], 'originalPitchOffset': 0,
        'changedPitchOffset': 1, 'transactions': 2})
    check('exact ordered native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    for label, step in steps.items():
        query = queries[label]
        check(label + ' exact library/raw-range reader and sample', query.get('libraryRead') is True
              and query.get('refRangesRead') is True and query['expectedPath'] == baseline['path'])
        check(label + ' no unrelated model readers', not query.get('retakesRead')
              and not query.get('pitchControlsRead') and not query.get('playbackRead'))
        for phase in ('before', 'after'):
            state = step[phase]
            check(label + phase + ' all library addresses positive', state['libraryReadStatus'] == 0
                  and all(type(g['model']) is int and g['model'] > 0
                          and all(type(n['model']) is int and n['model'] > 0 for n in g['notes'])
                          for g in state['library']))
            if label != PREFIX + 'final':
                check(label + phase + ' entire original library raw content and addresses stable',
                      state['library'] == baseline['library'])
    for suffix, action, count, cursor, present, edited in SPECIFICATIONS:
        label = PREFIX + suffix
        expected_file = copy.deepcopy(fixture)
        expected = semantic(baseline)
        if present:
            copied = copy.deepcopy(saved)
            copied['pitchOffset'] = int(edited)
            expected_file['tracks'][0]['groups'].insert(2, copied)
            ref = {'uuid': saved['groupID'], 'name': group.get('name', ''),
                   'offset': saved['blickOffset'], 'pitchOffset': int(edited),
                   'timeRangeRaw': [saved['blickAbsoluteBegin'], saved['blickAbsoluteEnd']],
                   'database': database_projection(expected_file['tracks'][0], 3),
                   'localDatabase': copy.deepcopy(saved['database']),
                   'voiceState': voice_projection(saved['voice']), 'notes': notes_projection(group)}
            expected['tracks'][0]['refs'].insert(3, ref)
        actual = semantic(steps[label]['after'])
        fixture_projection(steps[label]['after'], expected_file,
                           lambda name, ok: check(label + ' ' + name, ok))
        expected.pop('history')
        actual.pop('history')
        check(label + ' complete independent model expectation', actual == expected)
        check(label + ' actual action and two-transaction native history', queries[label]['action'] == action
              and [steps[label]['after']['history'][k] for k in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' reader changes no model/history', semantic(steps[label]['before'])
                  == semantic(steps[label]['after']))
    check('attached original native refusal atomic', semantic(steps[PREFIX + 'refused']['after']) == semantic(baseline))
    left, right = [copy.deepcopy(steps[PREFIX + suffix]['after']) for suffix in ('attached', 'wrapper-released')]
    left.pop('sessionActive', None)
    right.pop('sessionActive', None)
    check('wrapper release preserves raw complete library/Ref state', left == right)
    for previous, current in zip(('pitch-changed', 'undo-pitch', 'undo-add', 'redo-add', 'redo-pitch', 'undo-pitch-final'),
                                 ('undo-pitch', 'undo-add', 'redo-add', 'redo-pitch', 'undo-pitch-final', 'undo-add-final')):
        check(current + ' actual complete prior state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' native reader only', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    replay_calls(run, calls, saved, len(group['notes']), baseline['path'], check)


def replay_calls(run, calls, saved, note_count, baseline_path, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position, last_id = 0, 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position, last_id
        check('next actual bridge request ' + method, position < len(official))
        query, response = official[position]
        position += 1
        last_id = query['id']
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact business request ' + str(position), query['params'] == params)
        check('actual native result ' + str(position), ('result' in response and 'error' not in response)
              if error is None else ('result' not in response and response.get('error', {}).get('code') == error))
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        value = call(method, args, handle)
        check('typed owner ' + str(position), isinstance(value, dict) and value.get('__type__') == kind
              and type(value.get('__handle__')) is int and value['__handle__'] > 0)
        return value['__handle__']

    def readback(receiver, pitch):
        for method, expected in (('getTimeOffset', saved['blickOffset']), ('getPitchOffset', pitch),
                                 ('getOnset', saved['blickAbsoluteBegin']), ('getEnd', saved['blickAbsoluteEnd'])):
            value = call(method, handle=receiver)
            check('independent official ' + method + ' ' + str(position), type(value) is int and value == expected)
        group = obj('getTarget', handle=receiver, kind='NoteGroup')
        check('shared target Group UUID', call('getUUID', handle=group) == saved['groupID'])
        check('shared target Note count', call('getNumNotes', handle=group) == note_count)
        following = [(q, v) for q, v in calls if q['id'] > last_id]
        check('temporary target owner immediately released after readback ' + str(last_id), bool(following)
              and following[0][0]['method'] == 'bridge.free'
              and following[0][0]['params'] == {'handle': group}
              and following[0][1].get('result') == {'freed': True})
        return group

    project = obj('getProject', kind='Project')
    source = obj('getTrack', [7], project, 'Track')
    target = obj('getTrack', [1], project, 'Track')
    original = obj('getGroupReference', [6], source, 'NoteGroupReference')
    readback(original, 0)
    call('Track.addGroupReference', [{'__handle__': original}], target, -32005)
    check('destination count after attached refusal', call('getNumGroups', handle=target) == 4)
    clone = obj('NoteGroupReference.clone', handle=original, kind='NoteGroupReference')
    check('attach transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('native sorted Lua4 result', call('Track.addGroupReference', [{'__handle__': clone}], target) == 4)
    current = obj('getGroupReference', [4], target, 'NoteGroupReference')
    readback(current, 0)
    check('pitch transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('copy-only offset setter VOID', call('NoteGroupReference.setPitchOffset', [1], current) is None)
    readback(current, 1)
    readback(original, 0)
    for present, edited in ((True, False), (False, False), (True, False), (True, True), (True, False), (False, False)):
        check('official target Track reference count', call('getNumGroups', handle=target) == (5 if present else 4))
        if present:
            current = obj('getGroupReference', [4], target, 'NoteGroupReference')
            readback(current, int(edited))
    check('all bridge business requests consumed', position == len(official))
    final_business = last_id
    permanent = {project, source, target, original}
    check('four distinct long-lived receiver owners', len(permanent) == 4)
    active, errors, states = set(), [], {0: set()}
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('published receiver alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:
                    check('published nested argument alive', arg['__handle__'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('new live owned wrapper', token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('successful explicit owner release', token in active and response.get('result') == {'freed': True})
            if token in permanent:
                check('original receiver owners retained through all history', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful session/fixture support', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('actual notifications finish', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
        states[query['id']] = set(active)
    check('all owned wrappers released', not active)
    check('only attached Ref native refusal', errors == [('bridge.call', -32005)])
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}
    check('native checkpoints retain ordered actual RPC cursors', all(type(n) is int and 0 <= n <= len(calls)
          for n in cursors.values()) and list(cursors.values()) == sorted(cursors.values()))
    check('clone owner exists at actual attach snapshot', states[cursors[PREFIX + 'attached']] == permanent | {clone})
    check('clone wrapper released before actual release snapshot', states[cursors[PREFIX + 'wrapper-released']] == permanent)
    for suffix, action, *_ in SPECIFICATIONS:
        if action in ('undo', 'redo'):
            check(suffix + ' clone and target wrappers freed before native history', states[cursors[PREFIX + suffix]] == permanent)
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one clean sample reopen after all business', len(opens) == 1 and opens[0][0]['id'] > final_business
          and opens[0][0]['params'] == {'path': baseline_path} and opens[0][1]['result'].get('status') == 'ok')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_ref_clone.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing extra Ref cloned across vocal Tracks, independent copy pitch offset and two real transactions.',
        'Copied stored reference fields and destination-resolved database, shared library Groups/Notes and exact raw clip ranges. No live fresh Ref UUID, audio, arbitrary pending/stale-wrapper or all metadata copy claim.']}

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
        check('completed restored workflow', run['status'] == 'passed_ref_clone'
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
                 'tools/exercise_ref_clone.py': 'exercise_ref_clone.py',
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
        report['status'] = 'passed_ref_clone_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
