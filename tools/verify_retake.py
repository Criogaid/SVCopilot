"""Independently replay ordinary bridge retake CRUD and three transactions."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from probe_factory_arities import file_projection as project_file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261020'
STATIC = {
    'remaining-catalogue/static-v1/functions': tuple(
        name + suffix for name in ('Note_getRetakes', 'RetakeList_getNumTakes',
            'RetakeList_generateTake', 'RetakeList_setActiveTake',
            'RetakeList_deleteTake', 'Project_newUndoRecord') for suffix in ('_body', '_invoker')),
    'retake-core/static-v1': ('generateTakeCore', 'setActiveTakeCore', 'deleteTakeCore'),
    'retake-core/static-v2': ('insertTakeCore', 'insertDeleteActionCtor', 'activeUndo', 'activeRedo',
        'actionFirstPerform', 'insertDeleteUndo', 'insertDeleteRedo', 'actionInsertRecord', 'actionRemoveRecord'),
    'retake-core/static-v3': ('serializeTakeList',),
}
SPECIFICATIONS = (
    ('retake-missing-id', 'read', 0, 0, False, 0),
    ('retake-generated', 'read', 1, 1, True, 0),
    ('retake-active', 'read', 2, 2, True, 1),
    ('retake-deleted', 'read', 3, 3, False, 0),
    ('retake-undo-delete', 'undo', 3, 2, True, 1),
    ('retake-undo-active', 'undo', 3, 1, True, 0),
    ('retake-undo-generate', 'undo', 3, 0, False, 0),
    ('retake-redo-generate', 'redo', 3, 1, True, 0),
    ('retake-redo-active', 'redo', 3, 2, True, 1),
    ('retake-redo-delete', 'redo', 3, 3, False, 0),
    ('retake-undo-delete-final', 'undo', 3, 2, True, 1),
    ('retake-undo-active-final', 'undo', 3, 1, True, 0),
    ('retake-undo-generate-final', 'undo', 3, 0, False, 0),
)


def semantic(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive', None)
    return value


def validate_raw(raw, label, check):
    check(label + ' exact raw list schema', set(raw) == {'count', 'activeTakeId', 'takes'})
    check(label + ' native count and active types', type(raw['count']) is int
          and type(raw['activeTakeId']) is int and raw['count'] == len(raw['takes']))
    for record in raw['takes']:
        check(label + ' complete raw record schema', set(record) == {
            'id', 'liked', 'seedDuration', 'seedPitch', 'seedTimbre', 'aux'})
        check(label + ' actual record scalar types', type(record['liked']) is bool
              and type(record['id']) is int and -(1 << 31) <= record['id'] < (1 << 31)
              and all(type(record[key]) is int and 0 <= record[key] < (1 << 32)
                      for key in ('seedDuration', 'seedPitch', 'seedTimbre'))
              and type(record['aux']) is int and -(1 << 31) <= record['aux'] < (1 << 31))
    check(label + ' unique IDs and existing active ID',
          len({record['id'] for record in raw['takes']}) == raw['count']
          and raw['activeTakeId'] in {record['id'] for record in raw['takes']})


def fixture_projection(snapshot, fixture, check):
    value = copy.deepcopy(snapshot)
    library = {group['uuid']: group for group in fixture['library']}
    for ti, track in enumerate(value['tracks']):
        saved = fixture['tracks'][ti]
        for ri, ref in enumerate(track['refs']):
            group = saved['mainGroup'] if ri == 0 else library[saved['groups'][ri - 1]['groupID']]
            check('independent file note count ' + str((ti, ri)), len(ref['notes']) == len(group['notes']))
            for ni, note in enumerate(ref['notes']):
                raw = note.pop('retakesRaw')
                label = 'independent saved retakes ' + str((ti, ri, ni))
                validate_raw(raw, label, check)
                saved_note = group['notes'][ni]
                check(label + ' explicit saved list', isinstance(saved_note.get('takes'), dict))
                serialized = {'activeTakeId': raw['activeTakeId'], 'takes': [
                    {key: record[key] for key in ('id', 'liked', 'seedDuration', 'seedPitch', 'seedTimbre')}
                    for record in raw['takes']]}
                check(label + ' every serialized field', serialized == saved_note['takes'])
    project_file_projection(value, fixture, check)


def verify_diagnostic_layout(proof, baseline_build, helper, run, check):
    import re

    check('one explicitly guarded diagnostic layout', proof['macro'] == 'SV_PROBE_RETAKES'
          and proof['begin'] == '/* SV_PROBE_RETAKES_LAYOUT_BEGIN */'
          and proof['end'] == '/* SV_PROBE_RETAKES_LAYOUT_END */')
    ref_block = {'macro': 'SV_PROBE_REF_RANGES',
                 'begin': '/* SV_PROBE_REF_RANGES_LAYOUT_BEGIN */',
                 'end': '/* SV_PROBE_REF_RANGES_LAYOUT_END */'}
    selection_block = {'macro': 'SV_PROBE_SELECTION_CALLBACKS',
                       'begin': '/* SV_PROBE_SELECTION_CALLBACKS_LAYOUT_BEGIN */',
                       'end': '/* SV_PROBE_SELECTION_CALLBACKS_LAYOUT_END */'}
    version_block = {'macro': 'SV_PROBE_INSTALLED_SINGERS',
                     'begin': '/* SV_PROBE_VERSION_DATABASE_LAYOUT_BEGIN */',
                     'end': '/* SV_PROBE_VERSION_DATABASE_LAYOUT_END */'}
    additional = proof.get('additional_blocks', [])
    allowed = ([], [ref_block], [selection_block], [ref_block, selection_block])
    check('only the explicit optional reference, selection and version diagnostic blocks',
          additional in allowed + tuple(blocks + [version_block] for blocks in allowed))
    blocks = [{key: proof[key] for key in ('macro', 'begin', 'end')}] + additional
    guarded_macros = (b'SV_PROBE_RETAKES', b'SV_PROBE_REF_RANGES',
                      b'SV_PROBE_SELECTION_CALLBACKS', b'SV_PROBE_INSTALLED_SINGERS')
    baseline = Path(proof['baseline_path'])
    current = Path(proof['current_path'])
    check('retained diagnostic layout hashes', sha(baseline) == proof['baseline_sha256']
          and sha(current) == proof['current_sha256'])
    old = baseline.read_bytes().replace(b'\r\n', b'\n')
    new = current.read_bytes().replace(b'\r\n', b'\n')
    ranges = []
    for spec in blocks:
        macro = spec['macro'].encode('ascii')
        begin, end = spec['begin'].encode('ascii'), spec['end'].encode('ascii')
        check('exactly one new marked block and no old marker ' + spec['macro'],
              new.count(begin) == new.count(end) == 1 and begin not in old and end not in old)
        start = new.index(begin)
        stop = new.index(end) + len(end)
        trailing = 2 if spec['macro'] == 'SV_PROBE_REF_RANGES' else 1
        check('diagnostic block has trailing newline ' + spec['macro'],
              start < stop and new[stop:stop + trailing] == b'\n' * trailing
              and (trailing == 1 or new[stop + trailing:stop + trailing + 1] != b'\n'))
        lines = new[start:stop].splitlines()
        check('diagnostic block has exact outer guard ' + spec['macro'],
              len(lines) >= 4 and lines[0] == begin and lines[-1] == end
              and lines[1].strip() == b'#ifdef ' + macro and lines[-2].strip() == b'#endif'
              and len(re.findall(rb'(?m)^\s*#\s*endif\b', new[start:stop])) == 1)
        ranges.append((start, stop + trailing))
    for macro in guarded_macros:
        check('diagnostic macro is never defined in header ' + macro.decode('ascii'),
              re.search(rb'(?m)^\s*#\s*define\s+' + macro + rb'\b', new) is None)
    projected = new
    previous = len(new)
    for start, stop in sorted(ranges, reverse=True):
        check('diagnostic blocks do not overlap', stop <= previous)
        projected = projected[:start] + projected[stop:]
        previous = start
    check('complete header projection equals frozen baseline', projected == old)
    compiled = {row['path']: row['sha256'] for row in baseline_build['sources']}
    check('diagnostic baseline is exact product header', compiled['sdk/backend/live/sv_layout.h'] == proof['baseline_sha256'])
    check('executed diagnostic header hash', run['sources']['sdk/backend/live/sv_layout.h'] == proof['current_sha256'])
    check('helper retained the diagnostic header', any(
        Path(row.get('snapshot', row['path'])).resolve() == current.resolve()
        and row['sha256'] == proof['current_sha256'] for row in helper['sources']))
    for row in baseline_build['sources']:
        source = row['path']
        if (not source.startswith(('sdk/', 'adapter/'))
                or source.startswith(('sdk/tests/', 'adapter/tests/'))
                or source == 'sdk/backend/live/sv_layout.h'):
            continue
        data = (ROOT / source).read_bytes()
        check('diagnostic guards absent from maintained product source ' + source,
              all(macro not in data for macro in guarded_macros))
    preprocessed = proof['preprocessed']
    check('both C and C++ product projections', len(preprocessed) == 2
          and {row['compiler'] for row in preprocessed} == {'gcc', 'g++'})
    for row in preprocessed:
        check('successful product preprocessing ' + row['compiler'],
              row['exit_before'] == row['exit_after'] == 0
              and all(macro.decode('ascii') not in arg for macro in guarded_macros
                      for arg in row['argv_before'] + row['argv_after']))
        check('retained preprocess hashes ' + row['compiler'], sha(row['before']) == row['sha256_before']
              and sha(row['after']) == row['sha256_after'])
        check('identical complete preprocessed product header ' + row['compiler'],
              Path(row['before']).read_bytes() == Path(row['after']).read_bytes())


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    library = {group['uuid']: group for group in fixture['library']}
    candidates = [(ti, ri + 1, library[ref['groupID']])
                  for ti, track in enumerate(fixture['tracks'])
                  for ri, ref in enumerate(track['groups']) if library[ref['groupID']]['notes']]
    check('independent saved nonempty library target', bool(candidates))
    ti, ri, group = candidates[0]
    saved = group['notes'][0]['takes']
    check('independent admitted base ID and seeds', saved == {'activeTakeId': 0, 'takes': [
        {'id': 0, 'liked': False, 'seedDuration': 0, 'seedPitch': 0, 'seedTimbre': 0}]})
    check('independent target UUID', baseline['tracks'][ti]['refs'][ri]['uuid'] == group['uuid'])
    raw = baseline['tracks'][ti]['refs'][ri]['notes'][0]['retakesRaw']
    check('one complete baseline raw record', raw['count'] == 1 and raw['activeTakeId'] == 0)
    # aux has no serialized field. Its initial value is an observation, and
    # the complete generate core supplies max(0, previous aux + 1).
    base = raw['takes'][0]
    generated = {'id': 1, 'liked': False, 'seedDuration': 1, 'seedPitch': 0,
                 'seedTimbre': 1, 'aux': max(0, base['aux'] + 1)}
    check('admitted nonoverflowing auxiliary increment', generated['aux'] < (1 << 31))
    check('exact native business stages', list(steps) == ['retake-initial']
          + [row[0] for row in SPECIFICATIONS] + ['retake-final'])
    for label, step in steps.items():
        check(label + ' retake reader actually requested', queries[label]['retakesRead'] is True)
        check(label + ' exact test-copy path', queries[label]['expectedPath'] == baseline['path'])
        for phase in ('before', 'after'):
            for track in step[phase]['tracks']:
                for ref in track['refs']:
                    for note in ref['notes']:
                        validate_raw(note['retakesRaw'], label + ' ' + phase, check)
    for label, action, count, cursor, present, active_id in SPECIFICATIONS:
        check(label + ' exact native action', queries[label]['action'] == action)
        expected = semantic(baseline)
        for track in expected['tracks']:
            for ref in track['refs']:
                if ref['uuid'] == group['uuid']:
                    ref['notes'][0]['retakesRaw'] = {
                        'count': 2 if present else 1, 'activeTakeId': active_id,
                        'takes': copy.deepcopy(raw['takes']) + ([copy.deepcopy(generated)] if present else [])}
        observed = semantic(steps[label]['after'])
        expected.pop('history')
        observed.pop('history')
        check(label + ' exact complete captured model including all auxiliary fields', observed == expected)
        check(label + ' actual history count/cursor/stamp',
              [steps[label]['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, bool(cursor)])
        if action == 'read':
            check(label + ' snapshot performs no mutation',
                  semantic(steps[label]['before']) == semantic(steps[label]['after']))
    for label in ('retake-initial', 'retake-final'):
        check(label + ' actual read action', queries[label]['action'] == 'read'
              and semantic(steps[label]['before']) == semantic(steps[label]['after']))
    check('missing active ID changes no model or history',
          semantic(steps['retake-missing-id']['after']) == semantic(baseline))
    labels = [row[0] for row in SPECIFICATIONS[3:]]
    for previous, label in zip(labels, labels[1:]):
        check(label + ' observed prior model/history',
              semantic(steps[label]['before']) == semantic(steps[previous]['after']))

    official = [(query, response) for query, response in calls if query['method'] == 'bridge.call']
    position = 0

    def call(method, args=None, handle=None):
        nonlocal position
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact actual bridge request ' + str(position), query['params'] == params)
        check('actual bridge success ' + str(position), 'result' in response and 'error' not in response)
        return response['result']

    def obj(method, args=None, handle=None, kind=None):
        result = call(method, args, handle)
        check('typed published owner ' + str(position), result['__type__'] == kind
              and type(result['__handle__']) is int and result['__handle__'] > 0)
        return result['__handle__']

    project = obj('getProject', kind='Project')
    track = obj('getTrack', [ti + 1], project, 'Track')
    ref = obj('getGroupReference', [ri + 1], track, 'NoteGroupReference')
    target = obj('getTarget', handle=ref, kind='NoteGroup')
    check('actual bridge saved UUID', call('getUUID', handle=target) == group['uuid'])
    check('actual bounded saved Note count', call('getNumNotes', handle=target) == len(group['notes']))
    note = obj('getNote', [1], target, 'Note')
    retakes = obj('getRetakes', handle=note, kind='RetakeList')
    check('initial actual saved take count', call('getNumTakes', handle=retakes) == 1)
    check('nonexistent ID is official VOID no-op', call('RetakeList.setActiveTake', [2147483647], retakes) is None)
    check('normal count after nonexistent active ID', call('getNumTakes', handle=retakes) == 1)
    check('generation transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    result = call('RetakeList.generateTake', [True, False, True], retakes)
    check('generated return is actual scalar ID1', type(result) is int and result == 1)
    check('generated ordinary count', call('getNumTakes', handle=retakes) == 2)
    check('activation transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('set active returns VOID', call('RetakeList.setActiveTake', [1], retakes) is None)
    check('active ordinary count', call('getNumTakes', handle=retakes) == 2)
    check('deletion transaction boundary VOID', call('Project.newUndoRecord', handle=project) is None)
    check('delete only generated active ID1 VOID', call('RetakeList.deleteTake', [1], retakes) is None)
    check('deleted ordinary count', call('getNumTakes', handle=retakes) == 1)
    for label, _, _, _, present, _ in SPECIFICATIONS[4:]:
        check(label + ' ordinary bridge count', call('getNumTakes', handle=retakes) == (2 if present else 1))
    check('every actual bridge call consumed', position == len(official))
    active = set()
    for query, response in calls:
        method, params = query['method'], query['params']
        if method == 'bridge.call':
            check('actual receiver published ' + str(query['id']), 'handle' not in params or params['handle'] in active)
            result = response.get('result')
            if isinstance(result, dict) and '__handle__' in result:
                token = result['__handle__']
                check('unique published owner ' + str(query['id']), token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('one successful owner release ' + str(query['id']),
                  token in active and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only fixture/session support methods', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'})
        check('no unexpected RPC error ' + str(query['id']), 'error' not in response)
    check('all published owners released', not active)


def replay_read_control(steps, queries, calls, baseline, fixture, check):
    check('exact two read-control native stages', list(steps) == ['retake-initial', 'retake-final'])
    for label, step in steps.items():
        query = queries[label]
        check(label + ' actual read-only retake request', query['action'] == 'read'
              and query['retakesRead'] is True and query['expectedPath'] == baseline['path'])
        check(label + ' read control performs no model/history mutation',
              semantic(step['before']) == semantic(step['after']))
        for phase in ('before', 'after'):
            check(label + ' ' + phase + ' clean native history',
                  [step[phase]['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
            fixture_projection(step[phase], fixture,
                               lambda name, ok: check(label + ' ' + phase + ' ' + name, ok))
    group_id = fixture['tracks'][0]['groups'][0]['groupID']
    group = next(group for group in fixture['library'] if group['uuid'] == group_id)
    check('independent bounded first Note exists', bool(group['notes']))
    official = [(query, response) for query, response in calls if query['method'] == 'bridge.call']
    position, chains = 0, []

    def call(method, args=None, handle=None, kind=None):
        nonlocal position
        query, response = official[position]
        position += 1
        params = {'method': method, 'args': args or []}
        if handle is not None:
            params['handle'] = handle
        check('exact controlled bridge request ' + str(position), query['params'] == params)
        check('controlled bridge success ' + str(position), 'result' in response and 'error' not in response)
        result = response['result']
        if kind is not None:
            check('controlled typed owner ' + str(position), result['__type__'] == kind
                  and type(result['__handle__']) is int and result['__handle__'] > 0)
            result = result['__handle__']
        return query, result

    for label in ('before-native', 'after-native'):
        first, project = call('getProject', kind='Project')
        _, track = call('getTrack', [1], project, 'Track')
        _, ref = call('getGroupReference', [2], track, 'NoteGroupReference')
        _, target = call('getTarget', handle=ref, kind='NoteGroup')
        check(label + ' independent saved UUID', call('getUUID', handle=target)[1] == group_id)
        check(label + ' bounded actual Note count', call('getNumNotes', handle=target)[1] == len(group['notes']))
        _, note = call('getNote', [1], target, 'Note')
        last, pitch = call('getPitch', handle=note)
        check(label + ' independent saved first Note pitch', pitch == group['notes'][0]['pitch'])
        chains.append((first['id'], last['id'], [note, target, ref, track, project]))
    check('only the two bounded getter chains', position == len(official))
    opens = [(query, response) for query, response in calls if query['method'] == 'ui.open_project']
    check('one exact native fixture reload', len(opens) == 1
          and opens[0][0]['params'] == {'path': baseline['path']}
          and opens[0][1].get('result', {}).get('status') == 'ok')
    for index, (first, last, owners) in enumerate(chains):
        limit = chains[index + 1][0] if index == 0 else opens[0][0]['id']
        support = [(query, response) for query, response in calls if last < query['id'] < limit]
        releases = [(query, response) for query, response in support if query['method'] == 'bridge.free']
        check('five exact reverse-order control owner releases ' + str(index),
              [query['params'] for query, _ in releases] == [{'handle': token} for token in owners]
              and all(response.get('result') == {'freed': True} for _, response in releases))
        check('controlled chain finishes inactive before next operation ' + str(index),
              any(query['method'] == 'session.status' and response.get('result', {}).get('active') is False
                  and query['id'] > releases[-1][0]['id'] for query, response in support))
    active = set()
    for query, response in calls:
        method, params = query['method'], query['params']
        check('no controlled RPC error ' + str(query['id']), 'error' not in response)
        if method == 'bridge.call':
            check('controlled receiver is published ' + str(query['id']),
                  'handle' not in params or params['handle'] in active)
            result = response.get('result')
            if isinstance(result, dict) and '__handle__' in result:
                token = result['__handle__']
                check('new controlled owner ' + str(query['id']), token not in active)
                active.add(token)
        elif method == 'bridge.free':
            token = params['handle']
            check('one controlled release ' + str(query['id']),
                  token in active and response.get('result') == {'freed': True})
            active.remove(token)
        else:
            check('only controlled fixture/session support', method in {
                'session.status', 'session.finish', 'sv_get_project_info', 'ui.open_project'})
            if method == 'session.finish':
                check('actual successful controlled notification finish', response.get('result', {}).get('ok') is True)
    check('every controlled owner released', not active)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--read-control', action='store_true',
                        help='Replay only the two bounded Note getter chains around a read-only retake snapshot')
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_retake.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One existing attached Note, generate(true,false,true), activate ID1 and delete that active generated take; three transactions.',
        'Nonexistent active ID is an official no-op; no base take deletion, other flags, arbitrary malformed IDs, audio, new public C API or weak-lifetime guarantee.',
        'Persisted retake fields use the source fixture; unpersisted aux starts from native baseline and follows the complete generate core.']}
    if args.read_control:
        report['limits'] = [
            'The same bounded Note getter chain before and after one read-only retake snapshot, with native fixture reload and complete clean restoration.',
            'No getRetakes, Retake mutation, transaction, prior heap-corruption root-cause exclusion or general lifetime claim.']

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
              and len(build['commands']) == 2
              and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category,
                  all(sha(args.build_report.parent / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        expected_status = 'passed_retake_read_control' if args.read_control else 'passed_retake'
        check('completed restored retake workflow', run['status'] == expected_status
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict)
                  and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict)
                   and 'features' in value and 'outputs' in value and 'sources' in value]
        check('one actual owned deployment and diagnostic helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached host identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL remains frozen product build',
              sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        proofs = [value['diagnostic_layout'] for value in retained
                  if isinstance(value, dict) and 'diagnostic_layout' in value]
        if 'diagnostic_layout' in run:
            proofs.append(run['diagnostic_layout'])
        check('one diagnostic layout proof', len(proofs) == 1)
        verify_diagnostic_layout(proofs[0], build, helper, run, check)
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('all other actual product sources match frozen build', bool(product)
              and all(compiled.get(path) == digest for path, digest in product.items()
                      if path != 'sdk/backend/live/sv_layout.h'))
        for row in build['sources']:
            source = row['path']
            if not source.startswith(('sdk/', 'adapter/')) or source.startswith(('adapter/tests/', 'sdk/tests/')):
                continue
            if source == 'sdk/backend/live/sv_layout.h':
                continue
            check('complete unchanged product source ' + source, sha(ROOT / source) == row['sha256'])
            check('diagnostic guard absent from product source ' + source,
                  b'SV_PROBE_RETAKES' not in (ROOT / source).read_bytes())
        check('four unchanged product artifacts', {row['path'] for row in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
            and all(sha(ROOT / row['path']) == row['sha256'] for row in build['outputs']))
        producer_tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_retake.py': 'exercise_retake.py',
                          'tools/probe_factory_arities.py': 'probe_factory_arities.py'}
        check('all producer source roles explicit', set(run['sources']) == set(product) | set(producer_tools))
        for source, snapshot in producer_tools.items():
            check('executed producer snapshot ' + source, sha(args.live / snapshot) == run['sources'][source])
        check('compiled diagnostic helper inputs', helper['status'] == 'passed'
              and {'structured-bridge', 'timeaxis', 'retakes-read'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('source and test-copy bytes preserved',
              all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        required = {}
        static = dict(STATIC)
        if args.read_control:
            static['retake-core/fault-static-v1'] = ('noteGetNoteBody', 'noteGetNoteClosure', 'envWrap')
        for relative, names in static.items():
            for name in names:
                body = read(BATCH / relative / (name + '.json'))
                address, end = int(body['va'], 16), int(body['end_va'], 16)
                check('complete original static body ' + name,
                      body['bytes_hex'] == image[address - 0x140000000:end - 0x140000000].hex())
                required[address] = body['bytes_hex']
        tables = read(BATCH / 'retake-core/static-v2/index.json')['tables']
        check('two exact retake action vtables', {int(table['va'], 16) for table in tables}
              == {0x14159D218, 0x14159D258})
        for table in tables:
            address, raw = int(table['va'], 16), table['bytes_hex']
            check('complete original action vtable ' + table['va'],
                  image[address - 0x140000000:address - 0x140000000 + len(bytes.fromhex(raw))].hex() == raw)
            required[address] = raw
        check('unique native stage labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request/output hashes ' + row['label'],
                  sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
            query = queries[row['label']] = read(row['request'])
            observed = {item['address']: item['hex'] for item in query['ranges']}
            check('complete selected retake ABI gates loaded ' + row['label'],
                  all(observed.get(address) == raw for address, raw in required.items()))
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['retake-initial']['after'], steps['retake-final']['after']
        fixture_projection(baseline, fixture, check)
        fixture_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{key: value for key, value in row.items() if key != 'positionBlick'}
                   for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        check('complete restored captured model and clean history',
              content(semantic(final)) == content(semantic(baseline)) and not final['sessionActive']
              and all([state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False]
                      for state in (baseline, final)))
        calls = []
        for row in run['calls']:
            query, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(query['id']), row['http_status'] == 200
                  and response.get('jsonrpc') == '2.0' and response['id'] == query['id']
                  and (('result' in response) != ('error' in response)))
            calls.append((query, response))
        check('sequential actual wire IDs', [query['id'] for query, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [response['result'] for query, response in calls if query['method'] == 'session.status']
        check('final actual session inactive', statuses and statuses[-1]['active'] is False)
        if args.read_control:
            replay_read_control(steps, queries, calls, baseline, fixture, check)
            report['status'] = 'passed_retake_read_control_raw_evidence_replay'
        else:
            replay_scenarios(steps, queries, calls, baseline, fixture, check)
            report['status'] = 'passed_retake_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
