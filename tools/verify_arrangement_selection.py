"""Independently replay Arrangement fragment selection and owned result wrappers."""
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
PREFIX = 'arrangement-selection-'
STATIC_INDEX = ROOT / 'captures/revalidation-20261020/arrangement-selection/static-v1/index.json'
STATIC_SHA = '0f05ed5b192797da2dc7c60465c9e0b7d77d223f8614fd9ecd725346ecbbaade'


def verify_static(read, check, image):
    check('exact frozen Arrangement selection static index', sha(STATIC_INDEX) == STATIC_SHA)
    index = read(STATIC_INDEX)
    expected_counts = {'functions': 9, 'tables': 12, 'reused_evidence': 24, 'reused_table_evidence': 0}
    check('complete bounded Arrangement selection static scope', all(len(index[k]) == n for k, n in expected_counts.items()))
    checkpoint_path = STATIC_INDEX.parent / 'checkpoint.json'
    check('frozen static checkpoint', sha(checkpoint_path) == 'b3bd9db77a12678ec9db1931428697e36ab57d899d01b2f43d5b02e99d8ba051')
    checkpoint = read(checkpoint_path)
    read(STATIC_INDEX.parent / 'annotations.json')
    read(STATIC_INDEX.parent / 'annotation-readback.json')
    check('saved Arrangement selection static annotation checkpoint', checkpoint['status'] == 'passed_static_extraction_checkpoint'
          and checkpoint['ida_save_result']['returned_success'] is True
          and checkpoint['checks']['comments_saved_then_exact_readback'] is True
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
    check('exact complete Arrangement selection loaded gates', len(required) == 45)
    cols = index['rtti_evidence']
    check('two bounded non-callable RTTI records', len(cols) == 2)
    for row in cols:
        raw, address = bytes.fromhex(row['bytes_hex']), int(row['va'], 16)
        check('complete original RTTI data ' + row['label'], row['size'] == len(raw) == 24
              and row['encoding'] == 'MSVC_COMPLETE_OBJECT_LOCATOR_RVA32'
              and list(struct.unpack('<6I', raw)) == row['fields_u32']
              and hashlib.sha256(raw).hexdigest() == row['sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + 24]
              and address not in required)
    check('primary and secondary refer to same concrete Arrangement class',
          [row['fields_u32'][1] for row in cols] == [0, 56]
          and cols[0]['fields_u32'][3:5] == cols[1]['fields_u32'][3:5])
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
    result = copy.deepcopy(snapshot)
    result.pop('sessionActive', None)
    return result


STAGES = ('initial', 'cleared', 'selected-two', 'unselected-one', 'main-ref-refused',
          'cleared-final', 'restored', 'final')


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    check('exact ordered Arrangement native stages', list(steps) == [PREFIX + s for s in STAGES])
    for label, step in steps.items():
        query = queries[label]
        check(label + ' actual read-only original sample request', query['action'] == 'read'
              and query['expectedPath'] == baseline['path'])
        check(label + ' no unrelated optional reader', not any(query.get(key) for key in
              ('retakesRead', 'refRangesRead', 'pitchControlsRead', 'libraryRead', 'playbackRead')))
        for phase in ('before', 'after'):
            value = step[phase]
            project_file_projection(value, fixture, lambda name, ok: check(label + phase + ' ' + name, ok))
            check(label + phase + ' entire model history TimeAxis current unchanged', semantic(value) == semantic(baseline))
            check(label + phase + ' clean history without invented transaction',
                  [value['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
    replay_calls(run, calls, baseline, fixture, check)


def replay_calls(run, calls, baseline, fixture, check):
    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    cursors = {row['label']: row['rpc_cursor'] for row in run['steps']}
    offset, last_id = 0, 0
    release_cursor = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal offset, last_id
        check('next official Arrangement request ' + method, offset < len(official))
        query, response = official[offset]
        offset += 1
        last_id = query['id']
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact official request ' + str(offset), query['params'] == params)
        check('actual official result ' + str(offset), ('result' in response and 'error' not in response)
              if error is None else ('result' not in response and response.get('error', {}).get('code') == error))
        return response.get('result')

    def owned(result, kind=None):
        check('published owned Arrangement result ' + str(offset), isinstance(result, dict)
              and type(result.get('__handle__')) is int and result['__handle__'] > 0
              and isinstance(result.get('__type__'), str) and (kind is None or result['__type__'] == kind))
        return result['__handle__']

    def obj(method, args=None, handle=None, kind=None):
        return owned(call(method, args, handle), kind)

    def free_next(token):
        nonlocal release_cursor
        following = [(q, v) for q, v in calls if q['id'] > max(last_id, release_cursor)]
        check('temporary getter owner released immediately ' + str(last_id), bool(following)
              and following[0][0]['method'] == 'bridge.free'
              and following[0][0]['params'] == {'handle': token}
              and following[0][1].get('result') == {'freed': True})
        release_cursor = following[0][0]['id']

    def index(method, token):
        value = call(method, handle=token)
        check('actual integral base1 index ' + str(offset), type(value) in (int, float)
              and int(value) == value and value >= 1)
        return int(value) - 1

    def identity(token):
        parent = obj('NoteGroupReference.getParent', handle=token)
        ti = index('Track.getIndexInParent', parent)
        free_next(parent)
        ri = index('NoteGroupReference.getIndexInParent', token)
        check('actual Ref lies in independent file', 0 <= ti < len(fixture['tracks'])
              and 0 <= ri <= len(fixture['tracks'][ti]['groups']))
        group = obj('NoteGroupReference.getTarget', handle=token, kind='NoteGroup')
        identifier = call('NoteGroup.getUUID', handle=group)
        free_next(group)
        expected = (baseline['tracks'][ti]['refs'][0]['uuid'] if ri == 0
                    else fixture['tracks'][ti]['groups'][ri - 1]['groupID'])
        check('independently resolve Ref track/index/target UUID ' + str(offset), identifier == expected)
        return {'track': ti, 'ref': ri, 'groupUUID': identifier}

    def ordered(values):
        return sorted(values, key=lambda item: (item['track'], item['ref'], item['groupUUID']))

    project = obj('getProject', kind='Project')
    arrangement = obj('SV.getArrangement', kind='ArrangementView')
    selection = obj('ArrangementView.getSelection', handle=arrangement, kind='ArrangementSelectionState')
    editor = obj('getMainEditor', kind='MainEditorView')

    def clean():
        value = call('ArrangementSelectionState.hasUnfinishedEdits', handle=selection)
        check('actual clean pending flag ' + str(offset), value is False)

    def selected(keep=False):
        values = call('ArrangementSelectionState.getSelectedGroups', handle=selection)
        check('actual nested object array', isinstance(values, list))
        # Array elements reach bridge_result_value with ret_class=NULL:
        # model handles retain an internal Unknown class but omit wire __type__.
        check('exact nested handle-only model owner schema', all(
            isinstance(value, dict) and set(value) == {'__handle__'}
            and type(value['__handle__']) is int and value['__handle__'] > 0 for value in values))
        tokens = [value['__handle__'] for value in values]
        check('nested owner tokens independently published', len(set(tokens)) == len(tokens))
        result = ordered([identity(token) for token in tokens])
        check('unique actual selected fragment identities', len({(r['track'], r['ref'], r['groupUUID']) for r in result}) == len(result)
              and all(row['ref'] > 0 for row in result))
        if not keep:
            following = [(q, v) for q, v in calls if q['id'] > max(last_id, release_cursor)]
            check('all nested result owners explicitly released after navigation', len(following) >= len(tokens)
                  and all(q['method'] == 'bridge.free' and q['params'] == {'handle': token}
                          and v.get('result') == {'freed': True}
                          for (q, v), token in zip(following, tokens)))
        return result, tokens

    def context():
        value = call('MainEditorView.getCurrentTrack', handle=editor)
        ti = None
        if value is not None:
            token = owned(value, 'Track')
            ti = index('Track.getIndexInParent', token)
            free_next(token)
        check('official current Track matches captured native current', ti == baseline['current'])
        value = call('MainEditorView.getCurrentGroup', handle=editor)
        group = None
        if value is not None:
            token = owned(value, 'NoteGroupReference')
            group = identity(token)
            free_next(token)
        return {'trackIndex': ti, 'currentGroup': group}

    clean()
    original_context = context()
    original, original_owners = selected(True)
    tracks, refs, selected_refs = [], [], []
    for ti, ri in ((0, 1), (6, 1)):
        track = obj('getTrack', [ti + 1], project, 'Track')
        ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
        tracks.append(track)
        refs.append(ref)
        actual = identity(ref)
        check('exact independent chosen fragment', (actual['track'], actual['ref']) == (ti, ri))
        selected_refs.append(actual)
    main = obj('getGroupReference', [1], tracks[0], 'NoteGroupReference')
    check('independent main Ref is vocal', fixture['tracks'][0]['mainRef']['isInstrumental'] is False)
    observations = []
    permanent = {project, arrangement, selection, editor, *tracks, *refs, main, *original_owners}

    def observe(suffix, expected):
        if suffix != 'initial':
            check(suffix + ' capture cursor before official selection readback',
                  last_id <= cursors[PREFIX + suffix] < official[offset][0]['id'])
        clean()
        actual, _ = selected()
        check(suffix + ' actual membership set', actual == ordered(expected))
        flag = call('ArrangementSelectionState.hasSelectedGroups', handle=selection)
        check(suffix + ' actual selected BOOL', type(flag) is bool and flag == bool(expected))
        actual_context = context()
        check(suffix + ' original MainEditor context retained', actual_context == original_context)
        observations.append({'label': PREFIX + suffix, 'selectedGroups': actual,
                             'hasSelectedGroups': flag, 'hasUnfinishedEdits': False, 'context': actual_context})

    def clear():
        clean()
        check('clean clearGroups returns no pending commit', call('ArrangementSelectionState.clearGroups', handle=selection) is False)

    observe('initial', original)
    clear()
    observe('cleared', [])
    for ref in refs:
        check('selectGroup actual VOID', call('ArrangementSelectionState.selectGroup', [{'__handle__': ref}], selection) is None)
        clean()
    observe('selected-two', selected_refs)
    clean()
    check('clean unselectGroup returns no pending commit', call('ArrangementSelectionState.unselectGroup', [{'__handle__': refs[0]}], selection) is False)
    observe('unselected-one', selected_refs[1:])
    call('ArrangementSelectionState.selectGroup', [{'__handle__': main}], selection, -32005)
    observe('main-ref-refused', selected_refs[1:])
    clear()
    observe('cleared-final', [])
    clear()
    for token in original_owners:
        check('restore selectedGroup actual VOID', call('ArrangementSelectionState.selectGroup', [{'__handle__': token}], selection) is None)
        clean()
    restored, _ = selected()
    check('original selection restored through held owners', restored == original)
    check('original MainEditor restored without reopen', context() == original_context)
    clean()
    observe('restored', original)
    check('all actual Arrangement business calls consumed', offset == len(official))
    check('summary independently reconstructed from raw calls', run['arrangement_selection'] == {
        'selectedRefs': ordered(selected_refs), 'initialSelection': original,
        'observations': observations, 'selectionOnly': True})
    final_business = last_id
    active, states, errors = set(), {0: set()}, []

    def published(value):
        if isinstance(value, list):
            for item in value:
                yield from published(item)
        elif isinstance(value, dict):
            if '__handle__' in value:
                yield value['__handle__']
            else:
                for item in value.values():
                    yield from published(item)

    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('actual receiver owner alive ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            check('all nested input owners alive', all(token in active for token in published(params['args'])))
            for token in published(response.get('result')):
                check('every nested result acquires fresh wrapper token', type(token) is int and token > 0 and token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('actual owner release exactly once', token in active and response.get('result') == {'freed': True})
            if token in permanent:
                check('initial selection and permanent owners retained through restore', query['id'] > final_business)
            active.remove(token)
        else:
            check('only successful read/session support RPC, no reopen or undo', method in {
                'session.status', 'session.finish', 'sv_get_project_info'} and 'error' not in response)
            if method == 'session.finish':
                check('actual notification finish succeeds', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
        states[query['id']] = set(active)
    check('all nested and permanent owners released', not active)
    check('only vocal main Ref selection rejection', errors == [('bridge.call', -32005)])
    check('bounded ordered native RPC cursors', all(type(n) is int and 0 <= n <= len(calls) for n in cursors.values())
          and list(cursors.values()) == sorted(cursors.values()))
    for suffix in ('initial', 'final'):
        check(suffix + ' native has no outstanding owner', states[cursors[PREFIX + suffix]] == set())
    for suffix in STAGES[1:-1]:
        check(suffix + ' no temporary result wrapper during native capture', states[cursors[PREFIX + suffix]] == permanent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_arrangement_selection.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Arrangement fragment selection only; no NoteSelection, model mutation, undo transaction or callback claim.',
        'Nested selected model owners use exact handle-only wire objects; qualified Ref methods establish identity. Top-level returned model owners retain their typed schema.']}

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
        check('completed restored workflow', run['status'] == 'passed_arrangement_selection'
              and run['restored'] and not run['pending_remote_completion']
              and run['arrangement_restoration'] == {'restored': True})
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
                 'tools/exercise_arrangement_selection.py': 'exercise_arrangement_selection.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py',
                 'tools/probe_track_retention.py': 'probe_track_retention.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and set(helper['features']) == {'automation', 'timeaxis', 'pitch-controls-read'} and all(sha(row.get('snapshot', row['path'])) == row['sha256']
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
        report['status'] = 'passed_arrangement_selection_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
