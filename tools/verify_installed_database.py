"""Independently replay installed database NOT_READY evidence without a host."""
import argparse
import hashlib
import json
from pathlib import Path

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    expected_labels = {'installed-db-initial', 'installed-db-final'}

    def observed(label, field, setup, active):
        expected_labels.add(label)
        step = steps[label]
        value = step[field]
        check(label + ' full model/history preserved',
              {key: value for key, value in step['before'].items() if key != 'sessionActive'}
              == {key: value for key, value in step['after'].items() if key != 'sessionActive'})
        check(label + ' exact immediate environment',
              [value[key] for key in ('environmentBefore', 'environmentAfter', 'sameEnvironment')]
              == [setup != 2, setup != 2, True])
        check(label + ' exact immediate ownership',
              [value['activeBefore'], value['activeAfter']] == [active, active])
        check(label + ' real buffer guards', value['guards'] is True)
        return step, value, queries[label]

    def query(label, name='__sv2_query_missing__', version='opaque-version', setup=2,
              active=False, status=-5, **flags):
        step, value, request = observed(label, 'installedDatabaseC', setup, active)
        check(label + ' exact native request', request['action'] == 'rpc-dispatch'
              and request['installedDatabaseQuery'] == dict(name=name, version=version, setup=setup, **flags))
        check(label + ' exact public arguments and worker', step['installedDatabaseExported'] is True
              and value['name'] == name and value['version'] == version
              and value['nullOutput'] == flags.get('nullOutput', False)
              and value['worker'] == step['worker'] != step['guiBefore']
              and value['nameHex'] == name.encode('utf8').hex())
        check(label + ' exact actual API status', value['status'] == status)
        check(label + ' complete guarded descriptor bytes', value['bytes'] == 256
              and value['beforeHex'] == value['afterHex'] == 'a5' * 256
              and value['guardedBeforeHex'] == value['guardedAfterHex'] == 'a5' * 272)
        check(label + ' no fabricated descriptor on refusal', 'database' not in value)

    def raw(label, method, params, setup=2, active=False, invalid=False, duplicate=False):
        step, value, request = observed(label, 'rawRpcC', setup, active)
        expected = dict(jsonrpc='2.0', id='查询 "\n🎵', method=method, params=params)
        wire = json.dumps(expected, ensure_ascii=False, separators=(',', ':'))
        if duplicate:
            source = '"name":' + json.dumps(params['name'], ensure_ascii=False)
            wire = wire.replace(source, source + ',"\\u006eame":' + json.dumps(params['name']), 1)
        check(label + ' exact original raw request', request['action'] == 'rpc-dispatch'
              and request['rawRpc'] == value['request'] == wire
              and request['rawRpcCapacity'] == value['capacity'] == 4096
              and request['rawRpcSetup'] == setup)
        pairs = json.loads(wire, object_pairs_hook=lambda entries: entries)
        direct = next(item for key, item in pairs if key == 'params')
        check(label + ' independently retained duplicate meaning',
              [key for key, _ in direct].count('name') == (2 if duplicate else 1))
        response = json.loads(value['response'])
        check(label + ' actual exported C response', step['rpcExported'] is True and value['status'] == 0
              and response['jsonrpc'] == '2.0' and response['id'] == expected['id'] and 'result' not in response)
        check(label + ' query refusal before attempted setter',
              [response['error'][key] for key in ('code', 'sdkCode', 'cleanupCode', 'attempted')]
              == [-32602 if invalid else -32000, -3 if invalid else -5, 0, False])

    query('installed-db-query-cold')
    query('installed-db-null-output', 'x', 'v', status=-2, nullOutput=True)
    query('installed-db-empty-name', '', 'v', status=-3)
    keys = {'name': '__sv2_query_missing__', 'version': 'opaque-version'}
    raw('installed-db-rpc-cold', 'sv_get_installed_database', keys)
    raw('installed-db-bind-cold', 'sv_bind_installed_singer', dict(keys, trackIndex=2147483647))
    raw('installed-db-duplicate', 'sv_get_installed_database', keys, invalid=True, duplicate=True)
    raw('installed-db-nul', 'sv_get_installed_database', dict(keys, name='x\0y'), invalid=True)
    query('installed-db-query-caller', setup=0, active=True)
    raw('installed-db-bind-caller', 'sv_bind_installed_singer', dict(keys, trackIndex=2147483647), setup=0, active=True)
    check('only independently specified native observations', set(steps) == expected_labels)
    check('unchanged full baseline and final', steps['installed-db-final']['after'] == baseline)
    check('baseline clean history', [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')]
          == [0, 0, False])
    check('no project navigation or mutation HTTP route',
          all(query['method'] in {'sv_get_project_info', 'session.begin', 'session.finish', 'session.status'}
              for query, _ in calls))
    check('all HTTP calls succeed', all('error' not in response for _, response in calls))
    begins = [(query, response) for query, response in calls if query['method'] == 'session.begin']
    finishes = [(query, response) for query, response in calls if query['method'] == 'session.finish']
    # Cold after-snapshots may create an implicit session that the controller
    # then finishes. The explicit caller bracket is the final begin/finish.
    check('one actual caller-owned bracket', len(begins) == 1 and bool(finishes)
          and begins[0][0]['id'] < finishes[-1][0]['id']
          and begins[0][1]['result']['active'] is True
          and all(response['result']['ok'] is True for _, response in finishes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_installed_database.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Actual public C and raw C-dispatch refusals on an unavailable registry, including cold/caller ownership and full model/history preservation.',
        'No installed inventory, descriptor success, native binding, undo/redo or synthesis success is established by NOT_READY refusals.',
        'No registry refresh or account/cache operation is used; ready-registry positive checks remain outstanding.']}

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
        check('complete successful frozen build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category,
                  all(sha(args.build_report.parent / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed read-only registry-not-ready observation', run['status'] == 'observed_installed_database_registry_not_ready' and run['positive_completed'] is False
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer input bytes ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict) and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict) and 'features' in value and 'outputs' in value and 'sources' in value]
        check('one deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('retained deployed DLL from this build', sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product_sources = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('product sources match frozen build', bool(product_sources)
              and all(compiled.get(path) == digest for path, digest in product_sources.items()))
        source_tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_installed_database.py': 'exercise_installed_database.py'}
        check('all producer source roles accounted for', set(run['sources']) == set(product_sources) | set(source_tools))
        for source, snapshot in source_tools.items():
            path = args.live / snapshot
            check('independent executed tool snapshot ' + source, sha(path) == run['sources'][source])
            report['inputs'][str(path.resolve())] = sha(path)
        check('native helper compiled sources and outputs', helper['status'] == 'passed'
              and {'timeaxis', 'rpc-dispatch'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('independent source and test-copy bytes',
              all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image',
              hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('unique native step labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request/output hashes ' + row['label'], sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            queries[row['label']] = read(row['request'])
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['installed-db-initial']['after'], steps['installed-db-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{key: value for key, value in row.items() if key != 'positionBlick'} for row in baseline['timeaxis']['meter']]
              == fixture['time']['meter'])
        check('complete model/history restored', content(final) == content(baseline) and not final['sessionActive']
              and [final['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
        calls = []
        for row in run['calls']:
            request, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(request['id']), row['http_status'] == 200 and response.get('jsonrpc') == '2.0'
                  and response['id'] == request['id'] and (('result' in response) != ('error' in response)))
            if 'wire_json' in row:
                check('retained escaped wire meaning', json.loads(row['wire_json']) == request)
            calls.append((request, response))
        check('unique sequential wire IDs', [query['id'] for query, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [value['result'] for query, value in calls if query['method'] == 'session.status']
        check('final caller session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(steps, queries, calls, baseline, fixture, check)
        report.update(status='observed_installed_database_registry_not_ready_raw_evidence_replay', positive_completed=False)
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
