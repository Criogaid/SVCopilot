"""Independently replay nonempty Group clone ownership and library history."""
import argparse
import copy
import hashlib
import json
import uuid
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'group-clone-'
INDEX = ROOT / 'captures/revalidation-20261020/group-clone/static-v1/index.json'
INDEX_SHA = '8c1fd9d07c83f609e83f6772072bebd70a6e716df754219cebe1cedb7bca7b4b'
SPECIFICATIONS = (
    ('refused', 'read', 0, 0, False, False),
    ('appended', 'read', 1, 1, True, False),
    ('wrapper-released', 'read', 1, 1, True, False),
    ('pitch-changed', 'read', 2, 2, True, True),
    ('undo-pitch', 'undo', 2, 1, True, False),
    ('undo-add', 'undo', 2, 0, False, False),
    ('redo-add', 'redo', 2, 1, True, False),
    ('redo-pitch', 'redo', 2, 2, True, True),
    ('undo-pitch-final', 'undo', 2, 1, True, False),
    ('undo-add-final', 'undo', 2, 0, False, False),
)


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    for group in value['library']:
        group.pop('model')
        for note in group['notes']:
            note.pop('model')
    return value


def library_projection(fixture):
    return [{'uuid': group['uuid'], 'name': group.get('name', ''), 'notes': [
        {'pitch': note['pitch'], 'onset': note['onset'], 'duration': note['duration'],
         'lyrics': note.get('lyrics', ''), 'phonemes': note.get('phonemes', ''),
         'detune': note.get('detune', 0),
         'language': note.get('attributes', {}).get('languageOverride', '')}
        for note in group['notes']]} for group in fixture['library']]


def fixture_projection(snapshot, fixture, check):
    check('successful native library reader', snapshot['libraryReadStatus'] == 0)
    check('complete library independently matches original file', semantic(snapshot)['library'] == library_projection(fixture))
    project_file_projection(snapshot, fixture, check)


def verify_static(read, check, image):
    check('exact frozen Group clone static index', sha(INDEX) == INDEX_SHA)
    index = read(INDEX)
    check('bounded complete static capture scope', len(index['functions']) == 38
          and len(index['tables']) == 8 and len(index['reused_evidence']) == 10)
    required = {}

    def function(body, label):
        address, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('whole original static function ' + label,
              len(raw) == end - address and raw == image[address - 0x140000000:end - 0x140000000])
        return raw

    for row in index['functions']:
        body = read(INDEX.parent / (row['label'] + '.json'))
        raw = function(body, row['label'])
        check('frozen indexed body identity ' + row['label'], row['va'] == body['va']
              and row['end_va'] == body['end_va'] and hashlib.sha256(raw).hexdigest() == row['sha256'])
    for row in index['tables']:
        address, raw = int(row['va'], 16), bytes.fromhex(row['bytes_hex'])
        check('exact indexed bounded vtable prefix ' + row['label'], len(raw) == row['size']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
    for row in index['reused_evidence']:
        path = ROOT / row['path']
        check('retained reused static evidence ' + row['path'], sha(path) == row['sha256'])
        body = read(path)
        function(body, row['path'])
        check('indexed reused function boundary', row['va'] == body['va'] and row['end_va'] == body['end_va'])
    history_path = INDEX.parent.parent / 'history-link-static-v1/index.json'
    check('frozen independent history index', sha(history_path) == '6fc7a53552102d4cd92e23b7b720dfcf39a34c37fe136abaf4d10794ee7d21b0')
    history = read(history_path)
    for directory, status, readback_key in (
        (INDEX.parent, 'passed_static_bytes_reuse_and_annotation_checkpoint', 'saved_annotations_readback_equal'),
        (history_path.parent, 'passed_static_history_link_bytes_and_annotations', 'saved_annotation_exact_readback'),
    ):
        checkpoint = read(directory / 'checkpoint.json')
        read(directory / 'annotations.json')
        check('saved static annotation checkpoint ' + directory.name, checkpoint['status'] == status
              and checkpoint['ida_save_succeeded'] is True and checkpoint[readback_key] is True
              and checkpoint['index_sha256'] == sha(directory / 'index.json')
              and checkpoint['annotations_sha256'] == sha(directory / 'annotations.json'))
    check('bounded complete history scope', len(history['functions']) == 9 and len(history['tables']) == 2
          and len(history['reused_evidence']) == 6)
    for row in history['functions']:
        body = read(history_path.parent / (row['label'] + '.json'))
        raw = function(body, row['label'])
        check('indexed history body ' + row['label'], body['va'] == row['va'] and body['end_va'] == row['end_va']
              and hashlib.sha256(raw).hexdigest() == row['sha256'])
    for row in history['reused_evidence']:
        path = ROOT / row['path']
        check('frozen reused history body', sha(path) == row['sha256'])
        body = read(path)
        function(body, row['path'])
        check('reused history boundary', body['va'] == row['va'] and body['end_va'] == row['end_va'])
    for row in history['tables']:
        address, raw = int(row['va'], 16), bytes.fromhex(row['bytes_hex'])
        check('complete selected history vtable prefix ' + row['label'], len(raw) == row['size']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
        required[address] = raw.hex()
    for relative, names in (
        ('revalidation-20261020/remaining-catalogue/static-v1/functions',
         ('NoteGroup_clone_body', 'NoteGroup_clone_invoker', 'Project_addNoteGroup_body', 'Project_addNoteGroup_invoker')),
        ('revalidation-20261019/library-parent-current/static', ('nestedParent', 'nestedDetached')),
        ('revalidation-20261018/object-creation-v1/c-getters-static-v1', ('libraryCount', 'libraryGroup')),
        ('revalidation-20261018/object-creation-v1/c-getters-static-v2', ('libraryCountBody', 'libraryGroupBody')),
        ('revalidation-20261020/group-clone/static-v1', ('groupCopyConstruct', 'groupCopyContents', 'noteConstruct',
         'noteCopyContents', 'addLibraryCore', 'libraryAddActionCtor', 'libraryActionInsert', 'libraryActionRemove',
         'removeLibraryCore', 'uuidGenerate', 'uuidFormat')),
        ('revalidation-20261018/note-numeric-setters-v1/static-v1', ('set_pitch',)),
        ('revalidation-20261018/note-numeric-setters-v1/static-v2', ('pitch_invoker',)),
        ('revalidation-20261018/note-read-boundary-v1/static-v2', ('prepare', 'commit')),
        ('revalidation-20261018/notification-chain-v1/static-v1', ('nestedDirty',)),
        ('revalidation-20261020/group-clone/history-link-static-v1', ('pathResolveRoot', 'pathResolveChild',
         'noteActionUndo', 'noteActionRedo', 'projectChildIndex', 'projectChildType', 'projectChildAt')),
        ('revalidation-20261018/notification-chain-v1/dispatch-static-v1', ('nestedPath',)),
        ('revalidation-20261018/note-collection-setters-v1/static-v3', ('actionFirstPerform',)),
    ):
        for name in names:
            body = read(ROOT / 'captures' / relative / (name + '.json'))
            required[int(body['va'], 16)] = function(body, name).hex()
    return required


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    source = fixture['library'][0]
    original_pitch = source['notes'][0]['pitch']
    changed_pitch = original_pitch + 1
    check('independent nonempty23Note source and28Group library', len(fixture['library']) == 28
          and len(source['notes']) == 23 and 0 <= original_pitch < changed_pitch <= 127)
    clone_uuid = run['group_clone']['cloneUUID']
    check('fresh clone UUID independent of all saved Groups', isinstance(clone_uuid, str)
          and str(uuid.UUID(clone_uuid)) == clone_uuid
          and clone_uuid not in {group['uuid'] for group in fixture['library']})
    check('business summary independently recomputed', run['group_clone'] == {
        'sourceIndex': 0, 'sourceUUID': source['uuid'], 'cloneUUID': clone_uuid,
        'initialLibraryCount': 28, 'appendedIndex': 29, 'noteCount': 23,
        'originalPitch': original_pitch, 'changedPitch': changed_pitch, 'transactions': 2})
    check('exact ordered native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    original_source = baseline['library'][0]
    source_note_models = [note['model'] for note in original_source['notes']]
    check('independent source Group and23Note addresses', type(original_source['model']) is int
          and original_source['model'] > 0 and len(set(source_note_models)) == 23
          and all(type(value) is int and value > 0 for value in source_note_models))
    for label, step in steps.items():
        check(label + ' actual library reader and fixture path', queries[label].get('libraryRead') is True
              and queries[label]['expectedPath'] == baseline['path'])
        check(label + ' no unrelated diagnostic readers', not queries[label].get('retakesRead')
              and not queries[label].get('pitchControlsRead') and not queries[label].get('refRangesRead')
              and not queries[label].get('playbackRead'))
        for phase in ('before', 'after'):
            state = step[phase]
            check(label + ' ' + phase + ' successful complete library read', state['libraryReadStatus'] == 0)
            for group in state['library']:
                check(label + ' ' + phase + ' positive native Group/Note models',
                      type(group['model']) is int and group['model'] > 0
                      and all(type(note['model']) is int and note['model'] > 0 for note in group['notes']))
            if label != PREFIX + 'final':
                check(label + ' ' + phase + ' original Group and every Note address remains stable',
                      [(g['model'], [n['model'] for n in g['notes']]) for g in state['library'][:28]]
                      == [(g['model'], [n['model'] for n in g['notes']]) for g in baseline['library']])
    first = steps[PREFIX + 'appended']['after']['library'][-1]
    copied_note_models = [note['model'] for note in first['notes']]
    check('initial actual clone Group is separately allocated', first['model'] != original_source['model'])
    check('initial every cloned Note has independent storage from every source Note',
          len(copied_note_models) == len(set(copied_note_models)) == 23
          and set(copied_note_models).isdisjoint(source_note_models))
    for suffix, action, count, cursor, present, changed in SPECIFICATIONS:
        label = PREFIX + suffix
        expected = semantic(baseline)
        if present:
            native_clone = steps[label]['after']['library'][28]
            note_models = [n['model'] for n in native_clone['notes']]
            check(label + ' current clone and every Note have distinct source storage',
                  native_clone['model'] != original_source['model'] and len(set(note_models)) == 23
                  and set(note_models).isdisjoint(source_note_models))
            clone = copy.deepcopy(expected['library'][0])
            clone['uuid'] = clone_uuid
            if changed:
                clone['notes'][0]['pitch'] = changed_pitch
            expected['library'].append(clone)
        actual = semantic(steps[label]['after'])
        expected.pop('history')
        actual.pop('history')
        check(label + ' entire library order/content and all attached model fields', actual == expected)
        check(label + ' exact native action/history', queries[label]['action'] == action
              and [steps[label]['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' read itself changes no semantic state',
                  semantic(steps[label]['before']) == semantic(steps[label]['after']))
    check('attached add refusal preserves all captured model/history',
          semantic(steps[PREFIX + 'refused']['after']) == semantic(baseline))
    raw_appended = copy.deepcopy(steps[PREFIX + 'appended']['after'])
    raw_released = copy.deepcopy(steps[PREFIX + 'wrapper-released']['after'])
    raw_appended.pop('sessionActive', None)
    raw_released.pop('sessionActive', None)
    check('library retains exact raw clone after bridge owner release', raw_appended == raw_released)
    for previous, current in zip(('pitch-changed', 'undo-pitch', 'undo-add', 'redo-add', 'redo-pitch', 'undo-pitch-final'),
                                 ('undo-pitch', 'undo-add', 'redo-add', 'redo-pitch', 'undo-pitch-final', 'undo-add-final')):
        check(current + ' observed actual prior complete state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' only read action and no mutation', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    replay_calls(calls, source, clone_uuid, original_pitch, changed_pitch, baseline['path'], check)


def replay_calls(calls, source, clone_uuid, original_pitch, changed_pitch, baseline_path, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position = 0
    last_id = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position, last_id
        check('next bridge request ' + method, position < len(official))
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
        value = call(method, args, handle)
        check('typed published owner ' + str(position), isinstance(value, dict)
              and value.get('__type__') == kind and type(value.get('__handle__')) is int and value['__handle__'] > 0)
        return value['__handle__']

    def releases(after, before, tokens):
        actual = [q['params']['handle'] for q, v in calls
                  if q['method'] == 'bridge.free' and after < q['id'] < before]
        check('exact owner release before reacquisition/history ' + str(before), actual == tokens)

    project = obj('getProject', kind='Project')
    original = obj('Project.getNoteGroup', [1], project, 'NoteGroup')
    check('saved source UUID getter', call('getUUID', handle=original) == source['uuid'])
    call('Project.addNoteGroup', [{'__handle__': original}], project, -32005)
    clone = obj('NoteGroup.clone', handle=original, kind='NoteGroup')
    check('actual clone UUID getter', call('getUUID', handle=clone) == clone_uuid)
    check('add boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('append Lua index29', call('Project.addNoteGroup', [{'__handle__': clone}], project) == 29)
    added_id = last_id
    current = obj('Project.getNoteGroup', [29], project, 'NoteGroup')
    releases(added_id, last_id, [clone])
    check('owner-released clone reacquired UUID', call('getUUID', handle=current) == clone_uuid)
    note = obj('getNote', [1], current, 'Note')
    check('copy original pitch', call('getPitch', handle=note) == original_pitch)
    check('pitch boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('copy setter VOID', call('Note.setPitch', [changed_pitch], note) is None)
    check('copy actual changed pitch', call('getPitch', handle=note) == changed_pitch)
    pending = (last_id, [note, current])
    for present, edited in ((True, False), (False, False), (True, False), (True, True), (True, False), (False, False)):
        check('official history library count', call('Project.getNumNoteGroupsInLibrary', handle=project) == (29 if present else 28))
        if pending:
            releases(pending[0], last_id, pending[1])
            pending = None
        if present:
            current = obj('Project.getNoteGroup', [29], project, 'NoteGroup')
            check('rebuilt library clone UUID', call('getUUID', handle=current) == clone_uuid)
            note = obj('getNote', [1], current, 'Note')
            check('fresh history Note pitch', call('getPitch', handle=note) == (changed_pitch if edited else original_pitch))
            pending = (last_id, [note, current])
    check('all business requests independently consumed', position == len(official) and pending is None)
    final_business = last_id
    active, errors = set(), []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('receiver owner alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:
                    check('argument owner alive', arg['__handle__'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('new live wrapper owner', token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('successful exact owner release', token in active and response.get('result') == {'freed': True})
            if token in (project, original):
                check('source and Project retained through business history', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful fixture/session support', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('session notifications finished', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
    check('all owners explicitly released', not active)
    check('only attached Group native refusal', errors == [('bridge.call', -32005)])
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one clean sample reopen after business', len(opens) == 1 and opens[0][0]['id'] > final_business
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
    for name in ('verify_group_clone.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One nonempty saved23Note Group clone, append-only library transfer, independent first Note pitch and two real transactions.',
        'Live scope is Group name/UUID and seven Note fields, initial pointer independence and source pointer stability. Static copy findings do not imply runtime validation of every metadata/automation/control payload, audio or arbitrary stale-wrapper lifetime.']}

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
        check('completed restored workflow', run['status'] == 'passed_group_clone'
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
                 'tools/exercise_group_clone.py': 'exercise_group_clone.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and {'timeaxis', 'library-read'} <= set(helper['features']) and all(sha(row.get('snapshot', row['path'])) == row['sha256']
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
        report['status'] = 'passed_group_clone_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
