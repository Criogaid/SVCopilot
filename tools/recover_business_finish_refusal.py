"""Resolve one evidenced local misclassification, then restore the owned fixture.

This is not a timeout retry. Admission requires a complete, matching, successful
JSON-RPC frame with a synchronous session.finish ok:false, all owners released,
and terminal native diagnostics. It never reuses or unlocks the failed client.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_nonui_live import Runner, admission, finalize_process, same, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--failed-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.base_url = 'http://127.0.0.1:28765/'
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new retained captures directory')
    failed = json.loads(args.failed_report.read_bytes())
    same(failed['status'], 'failed', 'expected failed scope cleanup')
    same(failed.get('failure'), "ExceptionGroup('Session cleanup failed', [ProtocolError('Invalid session.finish response')])",
         'exact local protocol misclassification')
    same(failed['remaining_owners'], [], 'all model owners already released')
    same(failed['remaining_results'], [], 'all result cursors already released')
    same(all(p['status'] == 'completed' for p in failed['phases']), True, 'all business phases completed')
    for row in failed['calls']:
        same(row['http_status'], 200, 'complete HTTP response')
        frame = json.loads(row['response'])
        same(frame['jsonrpc'], '2.0', 'valid JSON-RPC version')
        same(frame['id'], row['request']['id'], 'matching complete response')
        same(set(frame), {'jsonrpc', 'id', 'result'}, 'no pending/remote error frame')
    last = failed['calls'][-1]
    same(last['request']['method'], 'session.finish', 'no later attempted operation')
    result = json.loads(last['response'])['result']
    same(set(result), {'ok', 'commits'}, 'known native synchronous result schema')
    same(result['ok'], False, 'known refusal, not missing or malformed response')
    same(type(result['commits']), int, 'actual native commit count')
    for row in failed['native_steps']:
        same(row['exit_code'], 0, 'all native diagnostics returned')
        same(row['stdout'].endswith('unload terminal 1\n'), True, 'all helpers unloaded')
    frozen_client = args.failed_report.parent / 'client.py'
    same(sha(frozen_client), failed['sources'][str((ROOT / 'sdk/clients/python/src/svbridge/client.py').resolve())],
         'actual failed client frozen source')
    if 'finished.get("ok") is not True' not in frozen_client.read_text('utf-8'):
        raise ValueError('Expected the evidenced client defect')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'calls': [], 'pending_remote_completion': False,
              'failed_run': {'path': str(args.failed_report.resolve()), 'sha256': sha(args.failed_report)},
              'resolution': 'Complete synchronous ok:false was locally misclassified; no operation is unresolved.',
              'restored': False, 'restart_permitted': False}
    process = client = None
    try:
        process, owner, fixture, identity = admission(args)
        report.update(identity)
        for key in ('pid', 'creation_filetime', 'adapter_sha256', 'identity'):
            same(report[key], failed[key], 'same failed-run identity ' + key)
        client = Runner(process, out / 'report.json', args.base_url, report)
        client.admitted = True
        state = client.rpc('session.status', {})
        same(state['active'], False, 'independently observe already-finished session')
        same(state['commits'], result['commits'], 'no intervening commit')
        client.rpc('ui.open_project', {'path': owner['fixture']['copy']})
        same(client.rpc('sv_get_project_info', {})['trackCount'], len(fixture['tracks']), 'fixture graph reopened')
        state = client.rpc('session.status', {})
        if state['active']:
            same(client.rpc('session.finish', {})['ok'], True, 'finish only active reopened session')
        same(client.rpc('session.status', {})['active'], False, 'final inactive')
        report.update(status='passed_known_finish_refusal_recovery', native_reopened=True,
                      limits=['Restoration requires a separate complete native baseline comparison.'])
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        finalize_process(process, report)
        if client:
            client.save()
        else:
            (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(report['status'])
    return 0 if report['status'] == 'passed_known_finish_refusal_recovery' else 1


if __name__ == '__main__':
    raise SystemExit(main())
