"""Independently replay an existing Ref's clip-range write and native history."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'ref-time-range-'
SPECIFICATIONS = (
    ('refused', 'read', 0, 0, False),
    ('changed', 'read', 1, 1, True),
    ('undo', 'undo', 1, 0, False),
    ('redo', 'redo', 1, 1, True),
    ('undo-final', 'undo', 1, 0, False),
)
STATIC = {
    'revalidation-20261020/remaining-catalogue/static-v1/functions': tuple(
        'NoteGroupReference_' + method + suffix
        for method in ('setTimeRange', 'getOnset', 'getDuration', 'getEnd')
        for suffix in ('_body', '_invoker')),
    'revalidation-20261019/ref-offsets/static': ('refIndex', 'prepare', 'dirty', 'commit'),
    'revalidation-20261018/root-reads-v1/reference-time-static-v1': ('referenceOnset', 'referenceDuration'),
    'revalidation-20261018/root-reads-v1/reference-end-static-v1': ('referenceEnd',),
    'revalidation-20261018/root-reads-v1/reference-default-end-static-v1': ('referenceDefaultEnd',),
}


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def fixture_projection(snapshot, fixture, check):
    value = copy.deepcopy(snapshot)
    check('independent complete saved track count', len(value['tracks']) == len(fixture['tracks']))
    expected_count = 0
    for ti, (track, saved) in enumerate(zip(value['tracks'], fixture['tracks'])):
        refs = [saved['mainRef'], *saved['groups']]
        expected_count += len(refs)
        check('independent saved reference count ' + str(ti), len(track['refs']) == len(refs))
        for ri, (ref, origin) in enumerate(zip(track['refs'], refs)):
            raw = ref.pop('timeRangeRaw')
            check('complete signed raw file range ' + str((ti, ri)), isinstance(raw, list) and len(raw) == 2
                  and all(type(item) is int and -(1 << 63) <= item < (1 << 63) for item in raw)
                  and raw == [origin['blickAbsoluteBegin'], origin['blickAbsoluteEnd']])
    check('all42 sample reference raw ranges independently checked', expected_count == 42)
    project_file_projection(value, fixture, check)


def replay_scenarios(run, steps, queries, calls, baseline, fixture, check):
    ti, ri = 6, 5
    track_file = fixture['tracks'][ti]
    saved = track_file['groups'][ri - 1]
    original = [saved['blickAbsoluteBegin'], saved['blickAbsoluteEnd']]
    check('original clip bounds are independent exact signed integers', all(
        type(value) is int and -(1 << 63) <= value < (1 << 63) for value in original))
    delta = (original[1] - original[0]) // 96
    changed = [original[0] + delta, original[1] - delta]
    check('selected explicit positive clip narrows without overflow',
          0 <= original[0] < changed[0] < changed[1] < original[1] < (1 << 53)
          and saved['blickOffset'] != 0)
    check('changed clip preserves source reference order',
          track_file['groups'][ri - 2]['blickAbsoluteBegin'] < changed[0]
          < track_file['groups'][ri]['blickAbsoluteBegin'])
    check('independent original reference identity and time offset',
          baseline['tracks'][ti]['refs'][ri]['uuid'] == saved['groupID']
          and baseline['tracks'][ti]['refs'][ri]['offset'] == saved['blickOffset']
          and baseline['tracks'][ti]['refs'][ri]['timeRangeRaw'] == original)
    check('summary agrees with independently computed business fields', run['ref_time_range'] == {
        'track': ti, 'ref': ri, 'referenceUUID': saved['uuid'], 'groupUUID': saved['groupID'],
        'offset': saved['blickOffset'], 'original': original, 'changed': changed, 'transactions': 1})
    check('exact ordered native stages', list(steps) == [PREFIX + 'initial']
          + [PREFIX + row[0] for row in SPECIFICATIONS] + [PREFIX + 'final'])
    for label in steps:
        check(label + ' actual raw range reader and exact fixture path',
              queries[label].get('refRangesRead') is True and queries[label]['expectedPath'] == baseline['path'])
        check(label + ' no unrelated model diagnostic reader', not queries[label].get('retakesRead')
              and not queries[label].get('pitchControlsRead') and not queries[label].get('playbackRead'))
    for suffix, action, count, cursor, is_changed in SPECIFICATIONS:
        label = PREFIX + suffix
        check(label + ' actual native action', queries[label]['action'] == action)
        expected = semantic(baseline)
        if is_changed:
            expected['tracks'][ti]['refs'][ri]['timeRangeRaw'] = changed
        actual = semantic(steps[label]['after'])
        expected.pop('history')
        actual.pop('history')
        check(label + ' only selected raw clip fields change; all Notes and offsets preserved', actual == expected)
        check(label + ' actual transaction count/cursor/stamp',
              [steps[label]['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' read capture itself changes nothing',
                  semantic(steps[label]['before']) == semantic(steps[label]['after']))
    for suffix in ('initial', 'final'):
        label = PREFIX + suffix
        check(label + ' actual read preserves complete state', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    check('duration-zero native refusal preserves whole model/history',
          semantic(steps[PREFIX + 'refused']['after']) == semantic(baseline))
    for previous, current in zip(('changed', 'undo', 'redo'), ('undo', 'redo', 'undo-final')):
        check(current + ' observed complete prior state', semantic(steps[PREFIX + current]['before'])
              == semantic(steps[PREFIX + previous]['after']))

    official = [(q, v) for q, v in calls if q['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None, error=None):
        nonlocal position
        check('next actual bridge request exists ' + method, position < len(official))
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact actual bridge request ' + str(position), query['params'] == params)
        if error is None:
            check('actual bridge success ' + str(position), 'result' in response and 'error' not in response)
        else:
            check('actual native error ' + str(position), 'result' not in response
                  and response.get('error', {}).get('code') == error)
        return response.get('result')

    def obj(method, args=None, handle=None, kind=None):
        value = call(method, args, handle)
        check('typed owner ' + str(position), isinstance(value, dict)
              and value.get('__type__') == kind and type(value.get('__handle__')) is int and value['__handle__'] > 0)
        return value['__handle__']

    def values(receiver, bounds):
        expected = [bounds[0], bounds[1] - bounds[0], bounds[1], saved['blickOffset']]
        for method, want in zip(('getOnset', 'getDuration', 'getEnd', 'getTimeOffset'), expected):
            value = call(method, handle=receiver)
            check('official independently expected ' + method + ' ' + str(position),
                  type(value) is int and value == want)

    project = obj('getProject', kind='Project')
    track = obj('getTrack', [ti + 1], project, 'Track')
    receiver = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    target = obj('getTarget', handle=receiver, kind='NoteGroup')
    check('official target UUID matches independently saved group', call('getUUID', handle=target) == saved['groupID'])
    values(receiver, original)
    call('NoteGroupReference.setTimeRange', [original[0] + 17, 0], receiver, -32005)
    values(receiver, original)
    check('one explicit transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('two exact integer clip setter returns VOID', call('NoteGroupReference.setTimeRange',
          [changed[0], changed[1] - changed[0]], receiver) is None)
    reacquired = []
    for bounds in (changed, original, changed, original):
        fresh = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
        reacquired.append(fresh)
        values(fresh, bounds)
    check('fresh independently published Ref for each history readback', len(set([receiver, *reacquired])) == 5)
    check('every actual bridge business request consumed', position == len(official))
    active, errors = set(), []
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('live published receiver owner ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            value = response.get('result')
            if isinstance(value, dict) and '__handle__' in value:
                token = value['__handle__']
                check('unique published wrapper ' + str(query['id']), token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('one actual successful owner release ' + str(query['id']), token in active
                  and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only successful fixture/session support RPC', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'} and 'error' not in response)
            if method == 'session.finish':
                check('actual session notification finish', response['result'].get('ok') is True)
        if 'error' in response:
            errors.append((method, response['error']['code']))
    check('all wrappers explicitly released', not active)
    check('only native duration-zero rejection', errors == [('bridge.call', -32005)])
    opens = [(q, v) for q, v in calls if q['method'] == 'ui.open_project']
    check('one exact clean native sample reopen', len(opens) == 1
          and opens[0][0]['params'] == {'path': baseline['path']}
          and opens[0][1]['result'].get('status') == 'ok')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_ref_time_range.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py', 'verify_retake.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing extra Ref clip range, actual native duration-zero refusal, unchanged time offset and one real transaction.',
        'Raw signed clip limits for all42 sample refs use file values, including negative default end; effective getters are checked only on the selected explicit positive range. No overflow/coercion matrix, unfinished-edit injection, audio or arbitrary stale-wrapper lifetime proof.']}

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
        check('completed restored workflow', run['status'] == 'passed_ref_time_range'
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
        check('raw Ref reader has the explicit additional diagnostic guard proof', projected
              and run['diagnostic_layout'].get('additional_blocks') == [{
                  'macro': 'SV_PROBE_REF_RANGES', 'begin': '/* SV_PROBE_REF_RANGES_LAYOUT_BEGIN */',
                  'end': '/* SV_PROBE_REF_RANGES_LAYOUT_END */'}])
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
                 'tools/exercise_ref_time_range.py': 'exercise_ref_time_range.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(tools))
        for path, snapshot in tools.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful frozen native helper with timeaxis', helper['status'] == 'passed'
              and {'timeaxis', 'ref-ranges-read'} <= set(helper['features']) and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                  for row in helper['sources'] + helper['outputs']))
        check('original and test-copy files unchanged', all(
            sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        required = {}
        for relative, names in STATIC.items():
            for name in names:
                body = read(ROOT / 'captures' / relative / (name + '.json'))
                address, end = int(body['va'], 16), int(body['end_va'], 16)
                check('complete original static function ' + name, body['bytes_hex']
                      == image[address - 0x140000000:end - 0x140000000].hex())
                required[address] = body['bytes_hex']
        check('sixteen complete method and transaction gates', len(required) == 16)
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
        report['status'] = 'passed_ref_time_range_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
