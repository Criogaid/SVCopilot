"""Independently replay selection callback registration and environment cleanup."""
import argparse
from collections import Counter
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
PREFIX = 'selection-callbacks-'
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/selection-callback/static-v1/index.json'
STATIC_SHA = 'e38f23cd1bc04278d34540aebdd9e530ca025b65c372fdf80c5cf9e2e21d42e6'


def verify_static(read, check, image):
    check('exact frozen Selection callback static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    expected_counts = {'functions': 18, 'tables': 6, 'reused_evidence': 18, 'reused_table_evidence': 0}
    check('complete bounded Selection callback static scope', all(len(index[k]) == n for k, n in expected_counts.items()))
    checkpoint_path = STATIC_INDEX.parent / 'checkpoint.json'
    check('frozen static checkpoint', sha(checkpoint_path) == '57db3028470a985c729688e64b7b0c1a0a6f705695978353ad8b51f29a235689')
    checkpoint = read(checkpoint_path)
    read(STATIC_INDEX.parent / 'annotations.json')
    read(STATIC_INDEX.parent / 'annotation-readback.json')
    check('saved Selection callback static annotation checkpoint', checkpoint['status'] == 'passed_static_extraction_checkpoint'
          and checkpoint['ida_save_result']['returned_success'] is True
          and checkpoint['checks']['all_comments_saved_then_exact_readback'] is True
          and checkpoint['index_sha256'] == STATIC_SHA
          and checkpoint['annotations_sha256'] == sha(STATIC_INDEX.parent / 'annotations.json')
          and checkpoint['annotation_readback_sha256'] == sha(STATIC_INDEX.parent / 'annotation-readback.json'))
    for row in checkpoint['files']:
        check('frozen complete static source ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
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
    check('exact complete Selection callback loaded gates', len(required) == 42)
    rtti = index['rtti_evidence']
    check('three original bounded RTTI records', len(rtti) == 3)
    for row in rtti:
        raw, address = bytes.fromhex(row['bytes_hex']), int(row['va'], 16)
        check('complete original RTTI data ' + row['label'], row['size'] == len(raw)
              and row['size'] in (16, 20, 28)
              and row['encoding'] in ('MSVC_CLASS_HIERARCHY_DESCRIPTOR_RVA32',
                                      'MSVC_BASE_CLASS_ARRAY_RVA32', 'MSVC_BASE_CLASS_DESCRIPTOR_RVA32')
              and list(struct.unpack('<' + str(len(raw) // 4) + 'I', raw)) == row['fields_u32']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)]
              and address not in required)
    for row in index['shared_closed_evidence']:
        check('frozen shared selection evidence', sha(ROOT / row['path']) == row['sha256'])
        read(ROOT / row['path'])
    # These previously closed identity conversions are not new loaded gates.
    # Ref uses base + (main ? 0 : extraIndex + 1); Track uses base + childIndex.
    # Track.getGroupReference also includes main: Lua1 main, Lua2 first extra.
    # The manifest's ambiguous fixture official_ref_index is not an oracle.
    identity_sources = (
        ('captures/revalidation-20261018/navigation-v1/static-v2/ref.json',
         'ff283caa5b7d0edb98a7e64093a3d4f197af21ae22b5ad4b4af8ba4e6e4a239c'),
        ('captures/revalidation-20261020/nested-bindings/static-v1/functions/refIndex_body.json',
         'd1c558c47e233492bbd1f59de21368c0ccf546edd57b4843e0de78a5972b4323'),
        ('captures/revalidation-20261020/nested-bindings/static-v1/functions/getIndexInParent_body.json',
         '267647a2ae024ded72669394ea53dcdf889b6f06f8a4016a7ffdebad2793363f'),
        ('captures/revalidation-20261018/object-creation-v1/ownership-static-v1/env_index_base.json',
         '80663c024c92eef1c700d196000c29b9d25affd53a1e5ee2b85b47d3a6cbd388'))
    for path, digest in identity_sources:
        check('frozen independent official index conversion ' + path, sha(ROOT / path) == digest)
        body = read(ROOT / path)
        address, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('complete original index conversion ' + path, len(raw) == end - address
              and raw == image[address - 0x140000000:end - 0x140000000])
    return required


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def records(snapshot):
    return Counter((row['selection'], row['kind'], row['tag'], row['value'], row['environment'])
                   for row in snapshot['records'])


def validate_diagnostic(step, query, check, label):
    value = step['selectionCallbacks']
    mode = query['selectionCallbacks']['mode']
    keys = {'mode', 'thread', 'watchedEnvironment', 'before', 'after'}
    if mode == 'end':
        keys |= {'endStatus', 'environmentAfterEnd', 'activeAfterEnd'}
    check(label + ' actual atomic diagnostic mode/schema/thread', mode in ('read', 'end')
          and set(value) == keys and value['mode'] == mode
          and value['thread'] == step['guiAfter'] and value['thread'] != step['worker'])
    watched = value['watchedEnvironment']
    check(label + ' watched original environment is an opaque pointer value', type(watched) is int and watched >= 0)
    for phase in ('before', 'after'):
        snapshot = value[phase]
        check(label + phase + ' complete logical registry observation', set(snapshot) == {
            'manager', 'window', 'arrangement', 'selection', 'environment', 'finished', 'records',
            'bucketCount', 'entryCount', 'matchingEnvironment', 'matchingSelectionEnvironment'})
        for key in ('manager', 'window', 'arrangement', 'selection', 'environment'):
            check(label + phase + ' opaque pointer ' + key, type(snapshot[key]) is int and snapshot[key] >= 0)
        check(label + phase + ' valid Arrangement selection offset', snapshot['window'] > 0
              and snapshot['arrangement'] > 0 and snapshot['selection'] == snapshot['arrangement'] + 0xf8)
        check(label + phase + ' finished flag meaningful only with live current environment',
              type(snapshot['finished']) is bool if snapshot['environment'] else snapshot['finished'] is None)
        check(label + phase + ' bounded current containers', type(snapshot['bucketCount']) is int
              and 0 <= snapshot['bucketCount'] <= 4096 and type(snapshot['entryCount']) is int
              and 0 <= snapshot['entryCount'] <= 512 and isinstance(snapshot['records'], list)
              and len(snapshot['records']) <= 4096)
        if not snapshot['manager']:
            check(label + phase + ' absent manager has no container contents', snapshot['bucketCount'] == snapshot['entryCount'] == 0
                  and not snapshot['records'])
        for row in snapshot['records']:
            check(label + phase + ' complete logical registration record', set(row) == {'selection', 'kind', 'tag', 'value', 'environment'}
                  and row['kind'] in ('selection', 'clear') and all(type(row[key]) is int and row[key] > 0
                      for key in ('selection', 'tag', 'value', 'environment')))
        matching = [row for row in snapshot['records'] if row['environment'] == watched]
        check(label + phase + ' independently counted watched registrations', snapshot['matchingEnvironment'] == len(matching)
              and snapshot['matchingSelectionEnvironment'] == sum(row['selection'] == snapshot['selection'] for row in matching))
    check(label + ' watched environment captured before action', value['before']['environment'] == watched)
    before, after = value['before'], value['after']
    if mode == 'read':
        check(label + ' actual read has no effect on registry or live environment', before == after)
    else:
        check(label + ' real C end immediately destroys environment', value['endStatus'] == 0
              and value['environmentAfterEnd'] == 0 and value['activeAfterEnd'] is False
              and after['environment'] == 0 and after['finished'] is None)
        expected = Counter({key: count for key, count in records(before).items() if key[-1] != watched})
        check(label + ' removes watched registrations preserving every foreign registration', records(after) == expected
              and after['matchingEnvironment'] == after['matchingSelectionEnvironment'] == 0)
        check(label + ' selection owner preserved through end', all(before[key] == after[key] for key in
              ('window', 'arrangement', 'selection'))
              and (not before['manager'] or before['manager'] == after['manager']))
    return value


DIAGNOSTIC_STAGES = ('initial-end', 'registered', 'finished', 'ended', 'fresh-registered', 'fresh-ended')


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    check('exact ordered callback native captures', list(steps) == [PREFIX + 'initial']
          + [PREFIX + label for label in DIAGNOSTIC_STAGES] + [PREFIX + 'final'])
    diagnostics = {}
    for label, step in steps.items():
        query = queries[label]
        check(label + ' same sample and no unrelated readers', query['expectedPath'] == baseline['path']
              and not any(query.get(key) for key in ('retakesRead', 'refRangesRead', 'pitchControlsRead', 'libraryRead', 'playbackRead')))
        for phase in ('before', 'after'):
            value = step[phase]
            project_file_projection(value, fixture, lambda name, ok: check(label + phase + name, ok))
            check(label + phase + ' complete model TimeAxis current and history unchanged', semantic(value) == semantic(baseline)
                  and [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
        if label in (PREFIX + 'initial', PREFIX + 'final'):
            check(label + ' ordinary read', query['action'] == 'read' and not query.get('selectionCallbacks'))
        else:
            check(label + ' genuine diagnostic action', query['action'] == 'selection-callbacks')
            diagnostics[label.removeprefix(PREFIX)] = validate_diagnostic(step, query, check, label)
    initial, registered, finished, ended, fresh, fresh_end = [diagnostics[k] for k in DIAGNOSTIC_STAGES]
    check('exact read/end diagnostic modes', [diagnostics[k]['mode'] for k in DIAGNOSTIC_STAGES]
          == ['end', 'read', 'read', 'end', 'read', 'end'])
    check('initial environment has no registration', initial['before']['matchingEnvironment'] == 0)
    base = records(initial['after'])
    for label, value in (('old', registered), ('fresh', fresh)):
        snapshot = value['before']
        difference = records(snapshot) - base
        check(label + ' one actual registration appended preserving all foreign records',
              not (base - records(snapshot)) and sum(difference.values()) == 1
              and snapshot['matchingEnvironment'] == snapshot['matchingSelectionEnvironment'] == 1
              and value['watchedEnvironment'] > 0 and snapshot['finished'] is False)
        key = next(iter(difference))
        check(label + ' added function belongs to actual selection and watched environment',
              key[0] == snapshot['selection'] and key[1] == 'selection'
              and key[2] == 0x1415c38b0 and key[-1] == value['watchedEnvironment'])
    check('finish retains original environment and exact logical registration collection',
          finished['watchedEnvironment'] == registered['watchedEnvironment']
          and finished['before']['finished'] is True
          and records(finished['before']) == records(registered['before']))
    check('end removes old registration after suppressed finish without re-evaluation',
          ended['watchedEnvironment'] == registered['watchedEnvironment']
          and ended['before']['finished'] is True
          and records(ended['before']) == records(finished['after']) and records(ended['after']) == base)
    check('fresh environment end removes its registration with foreign baseline intact',
          fresh_end['watchedEnvironment'] == fresh['watchedEnvironment']
          and records(fresh_end['before']) == records(fresh['before']) and records(fresh_end['after']) == base)
    # The observed zero-registration boundary separates generations even when
    # allocator reuse gives fresh env/function storage the same numeric address.
    replay_calls(run, calls, steps, diagnostics, baseline, fixture, check)


def replay_calls(run, calls, steps, diagnostics, baseline, fixture, check):
    business = [(q, v) for q, v in calls if q['method'] in ('bridge.call', 'bridge.callback.create', 'bridge.callback.poll')]
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}
    offset, last_id = 0, 0
    models, expected_states = [], {}

    def rpc(method, params):
        nonlocal offset, last_id
        check('next actual callback business request', offset < len(business))
        q, v = business[offset]
        offset += 1
        last_id = q['id']
        check('exact callback request ' + str(offset), q['method'] == method and q['params'] == params)
        check('successful callback response ' + str(offset), 'result' in v and 'error' not in v)
        return v['result']

    def call(method, receiver=None, args=None):
        params = {'method': method, 'args': args or []}
        if receiver is not None:params['handle'] = receiver
        return rpc('bridge.call', params)

    def owner(value, kind=None):
        check('published typed model owner ' + str(offset), isinstance(value, dict)
              and type(value.get('__handle__')) is int and value['__handle__'] > 0
              and isinstance(value.get('__type__'), str) and (kind is None or value['__type__'] == kind))
        if value['__handle__'] not in models:
            models.append(value['__handle__'])
        return value['__handle__']

    def model(method, receiver=None, args=None, kind=None):return owner(call(method, receiver, args), kind)

    def index(method, token):
        value = call(method, token)
        check('actual base1 model index', type(value) in (int, float) and value >= 1 and int(value) == value)
        return int(value) - 1

    def identity(token):
        parent = model('NoteGroupReference.getParent', token)
        ti = index('Track.getIndexInParent', parent)
        ri = index('NoteGroupReference.getIndexInParent', token)
        check('independent Ref index bounds', 0 <= ti < len(fixture['tracks']) and 0 <= ri <= len(fixture['tracks'][ti]['groups']))
        target = model('NoteGroupReference.getTarget', token, kind='NoteGroup')
        identifier = call('NoteGroup.getUUID', target)
        expected = baseline['tracks'][ti]['refs'][0]['uuid'] if not ri else fixture['tracks'][ti]['groups'][ri - 1]['groupID']
        check('qualified Ref track/index/UUID matches independent source', identifier == expected)
        return {'track': ti, 'ref': ri, 'groupUUID': identifier}

    def context(editor):
        track = model('MainEditorView.getCurrentTrack', editor, kind='Track')
        ref = model('MainEditorView.getCurrentGroup', editor, kind='NoteGroupReference')
        return {'track': index('Track.getIndexInParent', track), 'group': identity(ref)}

    def empty(selection):
        check('no pending edits', call('ArrangementSelectionState.hasUnfinishedEdits', selection) is False)
        check('actual original/restored selection empty', call('ArrangementSelectionState.getSelectedGroups', selection) == [])
        check('empty selection BOOL', call('ArrangementSelectionState.hasSelectedGroups', selection) is False)

    selected_ref = {'track': 0, 'ref': 1, 'groupUUID': fixture['tracks'][0]['groups'][0]['groupID']}

    def setup():
        project = model('getProject', kind='Project')
        arrangement = model('SV.getArrangement', kind='ArrangementView')
        selection = model('ArrangementView.getSelection', arrangement, kind='ArrangementSelectionState')
        editor = model('getMainEditor', kind='MainEditorView')
        track = model('getTrack', project, [1], 'Track')
        ref = model('getGroupReference', track, [2], 'NoteGroupReference')
        check('independent chosen extra Ref identity', identity(ref) == selected_ref)
        empty(selection)
        return selection, editor, ref

    def release_models():
        following = [(q, v) for q, v in calls if q['id'] > last_id]
        check('all temporary model owners released in actual reverse order before end', len(following) >= len(models)
              and all(q['method'] == 'bridge.free' and q['params'] == {'handle': token} and v.get('result') == {'freed': True}
                      for (q, v), token in zip(following, reversed(models))))
        models.clear()

    def create():
        value = rpc('bridge.callback.create', {})
        check('real fixed collector typed owner', isinstance(value, dict) and value.get('__type__') == 'ScriptCallback'
              and type(value.get('__handle__')) is int and value['__handle__'] > 0)
        return value['__handle__']

    def poll(token):
        page = rpc('bridge.callback.poll', {'handle': token})
        check('complete callback poll with no drops', isinstance(page, dict) and set(page) == {'events', 'dropped'}
              and page['dropped'] == 0 and isinstance(page['events'], list))
        return page['events']

    def capture_before_readback(suffix, owners):
        check(suffix + ' actual native cursor before subsequent business', last_id <= cursors[PREFIX + suffix]
              and (offset == len(business) or cursors[PREFIX + suffix] < business[offset][0]['id']))
        expected_states[suffix] = set(owners)

    events = []
    def trigger(token, selection, editor, ref, phase, original_context):
        check(phase + ' initial collector empty', poll(token) == [])
        check(phase + ' actual select VOID', call('ArrangementSelectionState.selectGroup', selection, [{'__handle__': ref}]) is None)
        check(phase + ' official membership flag', call('ArrangementSelectionState.hasSelectedGroups', selection) is True)
        check(phase + ' no pending edit', call('ArrangementSelectionState.hasUnfinishedEdits', selection) is False)
        values = call('ArrangementSelectionState.getSelectedGroups', selection)
        check(phase + ' exact nested handle-only selected owner', isinstance(values, list) and len(values) == 1
              and isinstance(values[0], dict) and set(values[0]) == {'__handle__'}
              and type(values[0]['__handle__']) is int and values[0]['__handle__'] > 0)
        selected = values[0]['__handle__']
        if selected not in models:models.append(selected)
        check(phase + ' actual selected fragment independent identity', identity(selected) == selected_ref)
        received = []
        pages = 0
        while not received:
            check(phase + ' bounded callback delivery polling', pages < 101)
            received.extend(poll(token));pages += 1
        check(phase + ' native selection event exact arguments', received == [{'argc': 2, 'arg1': 'group', 'arg2': True}])
        check(phase + ' actual event acknowledged once', poll(token) == [])
        events.append({'phase': phase, 'events': received})
        check(phase + ' clean clear is not a pending commit', call('ArrangementSelectionState.clearGroups', selection) is False)
        empty(selection)
        check(phase + ' restores original MainEditor context', context(editor) == original_context)

    selection, editor, _ = setup()
    original_context = context(editor)
    check('official original current Track agrees with C', original_context['track'] == baseline['current'])
    release_models()
    capture_before_readback('initial-end', [])
    old = create()
    selection, editor, ref = setup()
    check('old register returns VOID', call('ArrangementSelectionState.registerSelectionCallback', selection, [{'__handle__': old}]) is None)
    capture_before_readback('registered', [old, *models])
    trigger(old, selection, editor, ref, 'old', original_context)
    release_models()
    old_last = last_id
    capture_before_readback('finished', [old])
    capture_before_readback('ended', [old])
    fresh = create()
    selection, editor, ref = setup()
    check('fresh register returns VOID', call('ArrangementSelectionState.registerSelectionCallback', selection, [{'__handle__': fresh}]) is None)
    capture_before_readback('fresh-registered', [fresh, *models])
    trigger(fresh, selection, editor, ref, 'fresh', original_context)
    release_models()
    capture_before_readback('fresh-ended', [fresh])
    check('all actual callback business calls consumed', offset == len(business))
    check('summary independently reconstructed from raw calls and diagnostics', run['selection_callbacks'] == {
        'initialSelection': [], 'initialContext': original_context, 'selectedRef': selected_ref,
        'events': events, 'observations': [{'label': k, 'mode': diagnostics[k]['mode']} for k in DIAGNOSTIC_STAGES],
        'oldEnvironment': diagnostics['registered']['watchedEnvironment'],
        'freshEnvironment': diagnostics['fresh-registered']['watchedEnvironment']})
    finishes = [(q, v) for q, v in calls if q['method'] == 'session.finish'
                and old_last < q['id'] <= cursors[PREFIX + 'finished']]
    check('one actual explicit finish before suppressed capture', len(finishes) == 1 and finishes[0][1]['result'].get('ok') is True)
    check('no bridge evaluation/poll/create between finish and actual C end', not any(
        q['method'].startswith('bridge.') for q, _ in calls
        if finishes[0][0]['id'] < q['id'] <= cursors[PREFIX + 'ended']))
    active, states = set(), {0: set()}
    for q, v in calls:
        method, params = q['method'], q['params']
        check('no unexpected RPC error', 'error' not in v)
        if method == 'bridge.call':
            check('receiver owner alive', 'handle' not in params or params['handle'] in active)
            for arg in params['args']:
                if isinstance(arg, dict) and '__handle__' in arg:check('callback/model argument alive', arg['__handle__'] in active)
        elif method == 'bridge.free':
            token = params['handle']
            check('actual release of still owned wrapper even after environment end', token in active and v['result'] == {'freed': True})
            active.remove(token)
        else:
            check('only callback/session/read support, no reload or model mutation RPC', method in {
                'bridge.callback.create', 'bridge.callback.poll', 'session.status', 'session.finish', 'sv_get_project_info'})
        value = v['result']
        owners = value if isinstance(value, list) else [value]
        for item in owners:
            if isinstance(item, dict) and '__handle__' in item:
                token = item['__handle__']
                check('each published model/function token is a valid live owner identity', type(token) is int and token > 0)
                # bridge_handle_new reuses a token for the same live wrapper.
                active.add(token)
        states[q['id']] = set(active)
    check('all callback and model wrappers explicitly released', not active)
    check('actual native cursors bounded and ordered', all(type(n) is int and 0 <= n <= len(calls) for n in cursors.values())
          and list(cursors.values()) == sorted(cursors.values()))
    for suffix, owners in expected_states.items():check(suffix + ' exact live owner set at native capture', states[cursors[PREFIX + suffix]] == owners)
    for suffix in ('initial', 'final'):check(suffix + ' native has no bridge owner', states[cursors[PREFIX + suffix]] == set())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_selection_callbacks.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One clean Arrangement selection callback registration; finish suppression and environment-end deregistration, not a general callback or quiescence guarantee.',
        'Actual callback events and tracker registrations are distinct oracles; stale poll refusal alone does not establish deregistration.']}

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
        check('completed restored workflow', run['status'] == 'passed_selection_callbacks'
              and run['restored'] and not run['pending_remote_completion']
              and run['selection_callback_restoration'] == {'restored': True})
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
                 'tools/exercise_selection_callbacks.py': 'exercise_selection_callbacks.py',
                 'tools/exercise_arrangement_selection.py': 'exercise_arrangement_selection.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py',
                 'tools/probe_track_retention.py': 'probe_track_retention.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and {'automation', 'timeaxis', 'selection-callbacks-read'} <= set(helper['features']) and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                  for row in helper['sources'] + helper['outputs']))
        check('reused helper frozen sources equal current diagnostic inputs', all(
            sha(ROOT / row['path']) == row['sha256'] for row in helper['sources']))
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
        project_file_projection(baseline, fixture, check)
        project_file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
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
        report['status'] = 'passed_selection_callbacks_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
