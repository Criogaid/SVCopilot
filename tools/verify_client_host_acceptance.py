"""Replay both real-host clients' 275 chosen positive and selected negative cases.

This is an evidence verifier, not a second implementation of all native APIs.
No HTTP, subprocess, injection, deployment or host lifecycle operation occurs.
"""
import argparse
import base64
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import sys

from verify_bridge_business_evidence import Verifier, ROOT, decode, equal, load, sha


def strict_session(value):
    return (isinstance(value, dict) and type(value.get('active')) is bool
            and type(value.get('commits')) is int)


def verify_wire_journals(v, run, role):
    """Compare declared durable wire records to final calls, without forwarding."""
    if 'wire_journals' not in run:
        return {'format': 'legacy_without_wire_journal'}

    def require(condition, label):
        v.check(condition, 'wire journal ' + role + ': ' + label)
        if not condition:
            raise ValueError('wire journal ' + role + ': ' + label)

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate journal JSON key: ' + key)
            result[key] = value
        return result

    journals, calls = run['wire_journals'], run['calls']
    require(isinstance(journals, list) and bool(journals), 'nonempty manifest list')
    next_call, seen_paths, reviews = 0, set(), []
    for manifest in journals:
        require(isinstance(manifest, dict), 'manifest object')
        path = Path(manifest['path'])
        require(path.is_absolute() and str(path.resolve()) not in seen_paths, 'unique absolute path')
        seen_paths.add(str(path.resolve()))
        require(manifest.get('closed') is True and manifest.get('write_failed') is False,
                'closed journal without write failure')
        for key in ('record_count', 'byte_count', 'call_start_index', 'call_count'):
            require(type(manifest.get(key)) is int and manifest[key] >= 0, 'nonnegative integer ' + key)
        start, count = manifest['call_start_index'], manifest['call_count']
        require(start == next_call and start + count <= len(calls), 'contiguous final-call range')
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == manifest['sha256'], 'file SHA256: ' + str(path))
        v.files[str(path.resolve())] = digest
        require(len(raw) == manifest['byte_count'], 'exact byte count')
        require(not raw or raw.endswith(b'\n'), 'complete newline-terminated records')
        lines = raw.splitlines()
        require(len(lines) == manifest['record_count'], 'exact record count')
        events = [json.loads(line.decode('utf-8'), object_pairs_hook=unique_object) for line in lines]
        groups = [[] for _ in range(count)]
        previous = -1
        for event in events:
            require(isinstance(event, dict) and type(event.get('schema_version')) is int
                    and event['schema_version'] == 1, 'event schema1')
            index = event.get('call_index')
            require(type(index) is int and start <= index < start + count, 'event call index in range')
            local = index - start
            require(local >= previous, 'event call order')
            previous = local
            require(type(event.get('exchange')) is int and event['exchange'] == local + 1,
                    'exchange matches absolute call index')
            request_id = calls[index]['request']['id']
            require(type(event.get('request_id')) is type(request_id)
                    and event['request_id'] == request_id, 'exact request ID')
            require(isinstance(event.get('utc'), str) and bool(event['utc']), 'event timestamp retained')
            require(event.get('event') in ('REQUEST', 'ATTEMPT', 'RESPONSE'), 'recognized event')
            groups[local].append(event)
        attempted, forwarded, responded = [], [], []
        for local, group in enumerate(groups):
            index, row = start + local, calls[start + local]
            require(group and group[0]['event'] == 'REQUEST', 'one request per final call')
            require(type(row.get('forwarding_attempted')) is bool, 'final forwarding marker is boolean')
            expected = ['REQUEST']
            # ATTEMPT is durable intent before connection creation, not proof
            # that forwarding or host acceptance happened. A local failure can
            # leave this intent with forwarding_attempted still false.
            has_attempt = any(e['event'] == 'ATTEMPT' for e in group)
            if has_attempt:
                expected.append('ATTEMPT')
                attempted.append(index)
            if row['forwarding_attempted']:
                require(has_attempt, 'forwarding follows durable attempt intent')
                forwarded.append(index)
            if isinstance(row.get('response'), str):
                require(row['forwarding_attempted'], 'response follows forwarding attempt')
                expected.append('RESPONSE')
                responded.append(index)
            require([e['event'] for e in group] == expected, 'exactly-once request/attempt/response order')
            if expected != ['REQUEST', 'ATTEMPT', 'RESPONSE']:
                require(index == len(calls) - 1, 'incomplete exchange is terminal')
            for event in group:
                if event['event'] == 'ATTEMPT':
                    continue
                response = event['event'] == 'RESPONSE'
                key = 'response_text' if response else 'request_text'
                text = row.get('response' if response else 'request_text')
                require(isinstance(text, str) and event.get(key) == text, 'exact raw ' + key)
                body = text.encode('utf-8')
                require(type(event.get('body_bytes')) is int and event['body_bytes'] == len(body),
                        'exact body byte count')
                require(event.get('body_sha256') == hashlib.sha256(body).hexdigest(), 'exact body SHA256')
                require(base64.b64decode(event['body_base64'], validate=True) == body, 'exact body base64')
                if response:
                    require(type(event.get('http_status')) is int and type(row.get('http_status')) is int
                            and event['http_status'] == row['http_status'], 'exact HTTP status')
                else:
                    require(equal(decode(text), row['request']), 'raw request matches final request object')
        reviews.append(dict(manifest, attempt_intent_call_indices=attempted,
                            forwarding_attempted_call_indices=forwarded, responded_call_indices=responded))
        next_call += count
    require(next_call == len(calls), 'journals cover every final call exactly once')
    if run.get('status') == 'completed_business_cases':
        require(all(isinstance(row.get('response'), str) and row.get('forwarding_attempted') is True
                    for row in calls), 'completed run has no unanswered or unattempted calls')
    return {'format': 'wire_journal_schema1', 'journals': reviews}


def verify_language(v, role, path, manifest):
    # Preserve completed prefix evidence when the process exits during a request.
    # Never fabricate a response, drop a failed run, or reindex its earlier rows.
    path = Path(path).resolve()
    run = v.file({'path': str(path), 'sha256': sha(path)})
    v.sources(path, run)
    v.runs[role], v.paths[role] = run, path
    run['_wire_journal_review'] = verify_wire_journals(v, run, role)
    v.natives[role] = v.native(run)
    unanswered = [i for i, row in enumerate(run['calls']) if not isinstance(row.get('response'), str)]
    first = unanswered[0] if unanswered else len(run['calls'])
    v.check(not unanswered, 'all requested frames have actual responses: ' + role)
    v.check(not unanswered or first == len(run['calls']) - 1, 'no follow-up after unknown completion: ' + role)
    replay = dict(run, calls=run['calls'][:first])
    run['_records'] = v.rpc(replay)
    run['_unanswered_rows'] = unanswered
    v.check(run.get('client_language') == role, 'real language selected: ' + role)
    v.check(run.get('status') == 'completed_business_cases', 'terminal complete host business run: ' + role)
    v.check(run.get('negative_checks_requested') is True, 'selected negatives requested: ' + role)
    v.check(run.get('owners_released') is True and run.get('native_reopened') is True
            and run.get('pending_remote_completion') is False, 'client owner cleanup and same-host reopen: ' + role)
    v.check(run.get('alive') is True and run.get('exit_code') is None, 'owned host survived: ' + role)
    required_phases = {'note', 'curves', 'structure', 'globals', 'computed', 'identity', 'finish', 'print'}
    phases = run.get('phases', [])
    v.check({p['phase'] for p in phases} == required_phases
            and all(p.get('status') == 'completed' for p in phases), 'all real-host business phases complete: ' + role)
    # Runtime metadata was added after the first Python source freeze. Both
    # versions identify the actual client through their frozen harness/imports.
    sources = {Path(p).name for p in run['sources']}
    v.check({'test_bridge_business_live.py', 'client.py'} <= sources, 'frozen actual client and harness: ' + role)
    if role == 'typescript':
        v.check({'bridge_typescript_client.py', 'bridge_worker.mjs', 'index.js', 'json.js', 'native-methods.js'} <= sources,
                'actual TypeScript facade, Node worker and delivered runtime frozen')
        runtime = run.get('client_runtime', {})
        v.check(runtime.get('language') == role and type(runtime.get('worker_pid')) is int
                and runtime['worker_pid'] != run['pid'] and '--url' in runtime.get('worker_argv', []),
                'actual separate TypeScript worker admitted')
        argv = runtime.get('worker_argv', [])
        v.check(len(argv) > 1 and Path(argv[1]).name == 'bridge_worker.mjs'
                and runtime.get('recording_proxy_url') in argv
                and runtime.get('host_url') == 'http://127.0.0.1:28765/', 'TypeScript worker forwards to exact host through recording proxy')
    elif 'client_runtime' in run:
        v.check(run['client_runtime'].get('language') == role, 'Python runtime provenance')
    negatives = defaultdict(list)
    for assertion in run.get('negative_assertions', []):
        negatives[assertion['method']].append(assertion)
    dimensions, invalid = defaultdict(set), set()
    assertions = defaultdict(list)
    for i, assertion in enumerate(run.get('business_assertions', [])):
        name = assertion['method']
        valid = assertion.get('passed') is True and equal(assertion['actual'], assertion['expected'])
        v.check(valid, 'frozen positive literal actual/expected: ' + role + ':' + name + ':' + str(i))
        if valid:
            dimensions[name].add(assertion['dimension'])
        else:
            invalid.add(name)
        assertions[name].append(i)
    records = defaultdict(list)
    for record in run['_records']:
        records[record['method']].append(record)
    names = set(manifest['methods'])
    v.check(set(records) == names, 'exact275 actual successful native methods: ' + role)
    v.check(set(negatives) == names, 'exact275 actual selected negative methods: ' + role)
    table = {}
    for name, spec in manifest['methods'].items():
        required = {'return_value'} | ({'effect'} if spec['cases'][0].get('effects') is not None else set())
        positive = (name not in invalid and required <= dimensions[name]
                    and bool(records[name]) and all(r['complete'] for r in records[name]))
        v.check(positive, 'chosen positive return/effect coverage: ' + role + ':' + name)
        negative = False
        rows = negatives[name]
        if len(rows) == 1:
            item = rows[0]
            index = item['call']
            calls = run['calls']
            if type(index) is int and 0 < index < len(calls) - 1:
                previous, current, following = calls[index - 1:index + 2]
                q, response = current['request'], decode(current['response'])
                before = decode(previous['response']).get('result')
                after = decode(following['response']).get('result')
                expected_code = -32602 if name == 'SV.print' else -32002
                expected_args = ['invalid\0print'] if name == 'SV.print' else [None] * (spec['arity_max'] + 1)
                negative = (q['method'] == 'bridge.call' and q['params'].get('method') == name
                            and q['params'].get('args') == expected_args and 'result' not in response
                            and response.get('error', {}).get('code') == expected_code
                            and type(response['error']['code']) is int
                            and previous['request']['method'] == following['request']['method'] == 'session.status'
                            and strict_session(before) and strict_session(after) and equal(before, after)
                            and equal(item['before_session'], before) and equal(item['after_session'], after)
                            and item['actual_code'] == item['expected_code'] == expected_code
                            and item['owners_unchanged'] is True and item['passed'] is True
                            and (not records[name] or index < min(r['row'] for r in records[name])))
                # The rejecting envelope publishes no model/cursor. The adjacent
                # raw session reads cannot create an owner; ownership remains as
                # before the rejected request, independently of ledger wording.
                negative = negative and set(response) == {'jsonrpc', 'id', 'error'}
        v.check(negative, 'actual selected rejection/frame/session/owner preservation: ' + role + ':' + name)
        table[name] = {'positive': positive, 'negative': negative,
                       'positive_status': 'passed' if positive else 'failed' if name in invalid else 'incomplete' if records[name] else 'not_run',
                       'negative_status': 'passed' if negative else 'failed' if rows else 'not_run',
                       'required_dimensions': sorted(required), 'observed_dimensions': sorted(dimensions[name]),
                       'positive_call_rows': [r['row'] for r in records[name]], 'assertion_rows': assertions[name],
                       'negative_call_row': rows[0]['call'] if len(rows) == 1 else None,
                       'negative_code': -32602 if name == 'SV.print' else -32002}
    # Reuse the already independent raw-cache/metadata oracles; no producer
    # expected-value function or live runner is imported or called.
    v.natives['full'] = v.natives[role]
    if any(label.startswith('computed-cache-poll-') for label in v.natives[role]):
        v.cache_oracle(run)
    else:
        v.check(False, 'computed-cache phase not completed: ' + role)
    v.metadata_oracle(run)
    if any(p['phase'] == 'finish' and p.get('status') == 'completed' for p in phases):
        v.completion_data_oracle(role)
        finish = [n for label, n in v.natives[role].items() if label.startswith('business-immediate-finish')][-1]
        before = v.natives[role]['focused-finish-before']['before']['businessState']
        after = finish['before']['businessState']
        v.check(after['environment'] == before['environment'] and before['sdkActive'] is True
                and after['finished'] is True and after['sdkActive'] is False
                and after['commitCount'] == before['commitCount'] + 1, 'actual native finish observer effect: ' + role)
    else:
        v.check(False, 'focused finish/completion-word phase not completed: ' + role)
    if run.get('print_business', {}).get('completed'):
        v.natives['print-live'] = v.natives[role]
        printed = dict(run)
        marker = run['print_business']['marker']
        printed['_records'] = [r for r in run['_records'] if r['method'] != 'SV.print' or r['args'] == [marker]]
        v.print_oracle(printed)
    else:
        v.check(False, 'print effect phase not completed: ' + role)
    return run, table


def render_doc(path, output, inputs, rows, status, mock, completion):
    def link(target):
        import os
        return os.path.relpath(Path(target).resolve(), path.parent.resolve()).replace('\\', '/')
    summaries = {role: {'positive': sum(row[role]['positive'] for row in rows.values()),
                        'negative': sum(row[role]['negative'] for row in rows.values())}
                 for role in ('python', 'typescript')}
    state_labels = {'passed': '通过', 'failed': '未通过', 'incomplete': '未完成', 'not_run': '未执行'}
    evidence_links = ' · '.join(f'[{label}]({link(inputs[role])})' if inputs.get(role) else label + '：未提供'
                              for role, label in [('python', 'Python 实机记录'), ('typescript', 'TypeScript 实机记录'),
                                                  ('native-final', '最终原生恢复')])
    lines = ['# Python 与 TypeScript 客户端宿主验收', '',
             '由 `tools/verify_client_host_acceptance.py` 根据冻结的真实宿主请求、响应和业务断言生成。', '',
             f'复核状态：**{status}**。[汇总证据]({link(output / "report.json")})。', '',
             '目标是两个客户端在同一受控宿主上执行同套 275 项原生方法业务。模拟 HTTP 测试仅验证客户端传输机制，不计入宿主验收。', '',
             f'当前可认可的已完成项：Python 正例 **{summaries["python"]["positive"]}/275**、选定反例 **{summaries["python"]["negative"]}/275**；TypeScript 正例 **{summaries["typescript"]["positive"]}/275**、选定反例 **{summaries["typescript"]["negative"]}/275**。', '',
             f'当前宿主存活状态：`{completion["host_alive"]}`；退出码：`{hex(completion["host_exit_code"]) if completion["host_exit_code"] is not None else "无"}`；未决远端完成状态：`{completion["pending_remote_completion"]}`；最终恢复已验证：`{completion["final_restoration_verified"]}`。', '',
             '最终原生恢复只核对工程、TimeAxis、current、history 四域及会话结束状态，不表示全部全局播放配置逐字节恢复。本次播放配置的清理结果和残留范围见[会话状态首节](SESSION_STATE.md)。', '',
             *(['**本轮验收未完成或失败，不能作为两客户端全部通过的证据。未提供 TypeScript 记录时，该客户端标为未执行；未提供最终原生恢复记录时，不声称已恢复。历史代表性 TypeScript 记录不补作本轮 275 项实机验收。**', '']
               if status != 'passed_client_host_acceptance' else []),
             ('TypeScript 通过冻结的 Node worker 使用交付客户端；Python 外层仅统一业务驱动，不替代 TypeScript 的实际 HTTP 调用。'
              if inputs.get('typescript') else 'TypeScript 路径设计为冻结的 Node worker 使用交付客户端；本轮尚未执行，不计入验收。'), '',
             '正例通过要求存在真实成功的原生请求、完整结果读取，以及选定业务的返回值和效果断言。另行复算原始计算缓存、F0、元数据、finish 和控制台输出效果；本工具不独立模拟全部 275 项方法。', '',
             '完整反例方案为 274 项方法使用过量参数（`-32002`），`SV.print` 使用内嵌 NUL（`-32602`）；本轮实际完成项以下表为准。每项只复核一次选定拒绝的原始错误响应、相邻会话状态不变及未发布新所有者，不据此宣称其他业务边界、类型和生命周期均已验收。', '',
             evidence_links + '。', '',
             f'Mock 是独立且受限的后端：目录列出 **{mock["supported"]}/275** 项，另 **{mock["unsupported"]}** 项不支持。保留结果、工厂和宽整数的实际差异见 [Mock 缺口审计]({link(mock["path"])})，该记录不构成宿主行为一致性验收通过。', '',
             '| 方法 | Python 业务正例 | Python 选定反例 | TypeScript 业务正例 | TypeScript 选定反例 |',
             '| --- | --- | --- | --- | --- |']
    for name in sorted(rows):
        cells = []
        for role in ('python', 'typescript'):
            row = rows[name][role]
            positive = state_labels[row['positive_status']]
            negative = state_labels[row['negative_status']] + (f' {row["negative_code"]}' if row['negative_status'] != 'not_run' else '')
            cells += [f'[{positive}]({link(inputs[role])})', f'[{negative}]({link(inputs[role])})'] if inputs.get(role) else [positive, negative]
        lines.append('| `' + name + '` | ' + ' | '.join(cells) + ' |')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python-report', type=Path, required=True)
    parser.add_argument('--typescript-report', type=Path)
    parser.add_argument('--native-final', type=Path)
    parser.add_argument('--mock-report', type=Path,
                        default=ROOT / 'captures/revalidation-20261021/client-host-acceptance/mock-gap-audit-v1/report.json',
                        help='Offline Mock gap audit to freeze and verify against current source/DLL hashes')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--doc', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(__file__, args.out / Path(__file__).name)
    dependency = Path(__file__).with_name('verify_bridge_business_evidence.py')
    shutil.copyfile(dependency, args.out / dependency.name)
    v, result = Verifier(), {'status': 'incomplete', 'scope': 'Real host, each client275 chosen positives and275 selected rejections; not exhaustive API simulation',
                             'verifier_sources': [{'path': str(Path(p).resolve()), 'sha256': sha(p),
                                                   'snapshot': str((args.out / Path(p).name).resolve())}
                                                  for p in (__file__, dependency)]}
    try:
        manifest_path = ROOT / 'sdk/contracts/native_methods.json'
        shutil.copyfile(manifest_path, args.out / 'native_methods.json')
        manifest = v.file({'path': str(manifest_path), 'sha256': sha(manifest_path)})
        v.check(len(manifest['methods']) == 275, 'canonical native-only275 catalogue')
        mock_path = args.mock_report.resolve()
        mock_digest = sha(mock_path)
        mock_snapshot = (args.out / 'mock-gap-report.json').resolve()
        shutil.copyfile(mock_path, mock_snapshot)
        result['mock_input'] = {'path': str(mock_path), 'sha256': mock_digest,
                                'snapshot': str(mock_snapshot)}
        mock = v.file({'path': str(mock_snapshot), 'sha256': mock_digest})
        python, py_rows = verify_language(v, 'python', args.python_report, manifest)
        executed = [python]
        ts_rows = {name: {'positive': False, 'negative': False, 'positive_status': 'not_run', 'negative_status': 'not_run',
                          'negative_code': -32602 if name == 'SV.print' else -32002,
                          'positive_call_rows': [], 'assertion_rows': [], 'negative_call_row': None}
                   for name in manifest['methods']}
        if args.typescript_report:
            typescript, ts_rows = verify_language(v, 'typescript', args.typescript_report, manifest)
            executed.append(typescript)
        v.check(len({(r['pid'], r['creation_filetime'], r['adapter_sha256']) for r in executed}) == 1,
                'both real clients and final restoration use same exact host and adapter')
        if args.native_final:
            final = v.run('native-final', args.native_final)
            v.check((final['pid'], final['creation_filetime'], final['adapter_sha256'])
                    == (python['pid'], python['creation_filetime'], python['adapter_sha256']), 'native final exact original host')
            baseline = v.file(final['baseline'])
            base_native = v.file(baseline['native'])
            for side in ('before', 'after'):
                v.check(equal(final[side], v.natives['native-final']['final'][side]), 'final retained fields match hashed native artifact')
                v.check(all(equal(final[side][key], base_native['before'][key]) for key in ('path', 'tracks', 'timeaxis', 'current')),
                        'full native original four-field restoration: ' + side)
                history = final[side]['history']
                v.check(history['count'] == history['cursor'] == 0 and history['stampMismatch'] is False, 'native final history clean')
            v.check(final['restored'] is True and final['final_session']['active'] is False, 'final restored and inactive')
        for source, digest in mock.get('sources', {}).items():
            v.check(sha(source) == digest, 'actual mock audit source/DLL hash: ' + source)
        supported, unsupported = set(mock['canonical_supported_names']), set(mock['canonical_unsupported'])
        v.check(len(supported) == 32 and len(unsupported) == 243 and not supported & unsupported
                and supported | unsupported == set(manifest['methods']), 'mock exact32/243 scope retained without parity promotion')
        mock_calls = [(decode(x['request_text']), decode(x['response_text'])) for x in mock['calls']]
        v.check(any(q['params'].get('retainResult') is True and '__handle__' in r.get('result', {})
                    and '__result__' not in r['result'] for q, r in mock_calls), 'actual mock retained-result difference')
        v.check(any(q['params'].get('method') == 'SV.create' and q['params'].get('args') == ['NoteGroup']
                    and r.get('error', {}).get('code') == -32601 for q, r in mock_calls), 'actual mock factory difference')
        v.check(any(q['params'].get('method') == 'Note.getOnset' and r.get('result') == 9007199254740992 for q, r in mock_calls)
                and any(q['params'].get('method') == 'Note.setOnset' and q['params'].get('args') == [9007199254740993] for q, r in mock_calls),
                'actual mock wide-integer precision difference')
        result['methods'] = {name: {'python': py_rows[name], 'typescript': ts_rows[name]} for name in manifest['methods']}
        result['inputs'] = {role: {'path': str(path.resolve()), 'sha256': sha(path)} for role, path in
                            [('python', args.python_report), ('typescript', args.typescript_report), ('native-final', args.native_final)] if path is not None}
        result['inputs']['mock'] = dict(result['mock_input'])
        result['mock'] = {'path': str(mock_snapshot), 'sha256': mock_digest,
                          'source_path': str(mock_path), 'supported': 32, 'unsupported': 243,
                          'sources': mock.get('sources', {}), 'differences': mock.get('differences', [])}
        result['completion'] = {'python_executed': True, 'typescript_executed': args.typescript_report is not None,
                                'native_final_available': args.native_final is not None,
                                'pending_remote_completion': any(r.get('pending_remote_completion') for r in executed),
                                'host_alive': python.get('alive'), 'host_exit_code': python.get('exit_code'),
                                'unanswered_python_rows': python['_unanswered_rows'],
                                'unanswered_python_requests': [{'row': i, 'request': python['calls'][i]['request'],
                                                                 'failure': python['calls'][i].get('failure')}
                                                                for i in python['_unanswered_rows']],
                                'final_restoration_verified': args.native_final is not None and final.get('restored') is True}
        result['counts'] = {role: {'positive': sum(row[role]['positive'] for row in result['methods'].values()),
                                   'negative': sum(row[role]['negative'] for row in result['methods'].values())}
                            for role in ('python', 'typescript')}
        result['status'] = ('failed_client_host_acceptance' if any(not c['passed'] for c in v.checks)
                            else 'incomplete_client_host_acceptance' if args.typescript_report is None or args.native_final is None
                            else 'passed_client_host_acceptance')
    except Exception as error:
        result.update(status='failed_client_host_acceptance', error=repr(error))
    result.update(checks=v.checks, files=v.files, secondary_semantic_oracles=v.secondary,
                  wire_journals={role: run['_wire_journal_review'] for role, run in v.runs.items()
                                 if '_wire_journal_review' in run})
    (args.out / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.doc and 'methods' in result:
        render_doc(args.doc, args.out, {k: row['path'] for k, row in result['inputs'].items()}, result['methods'], result['status'], result['mock'], result['completion'])
    print(json.dumps({'status': result['status'], 'checks': len(v.checks), 'failed_checks': sum(not c['passed'] for c in v.checks), 'error': result.get('error')}))
    return 0 if result['status'] == 'passed_client_host_acceptance' else 1


if __name__ == '__main__':
    sys.exit(main())
