"""Close a completed 275-method sweep on the same host; never restarts it."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_nonui_live import Runner, admission, finalize_process, same, sha
from capture_bridge_native_state import static_ranges


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid', type=int, required=True)
    p.add_argument('--owned-report', type=Path, required=True)
    p.add_argument('--sweep', type=Path, required=True)
    p.add_argument('--helpers', type=Path, required=True)
    p.add_argument('--static-index', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.base_url = 'http://127.0.0.1:28765/'
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / 'report.json'
    report = {'status': 'incomplete', 'calls': [], 'native_steps': [],
              'pending_remote_completion': False, 'restored': False, 'restart_permitted': False}
    process = client = None
    try:
        sweep = json.loads(args.sweep.read_text('utf-8'))
        same(sweep['status'], 'completed_request_sweep', 'complete sweep')
        same(sweep['coverage'], {'expected': 275, 'requested': 275, 'successful': 275,
                                'not_requested': [], 'without_success': []}, '275 successful methods')
        same(sweep['pending_remote_completion'], False, 'no pending sweep call')
        same([sweep['remaining_owners'], sweep['remaining_results']], [[], []], 'sweep owners released')
        process, owner, fixture, admitted = admission(args)
        report.update(admitted)
        for key in ('pid', 'creation_filetime', 'adapter_sha256', 'identity'):
            same(report[key], sweep[key], 'unchanged sweep ' + key)
        report['sweep'] = {'path': str(args.sweep.resolve()), 'sha256': sha(args.sweep)}
        report['sources'][str(Path(__file__).resolve())] = sha(__file__)
        (args.out / Path(__file__).name).write_bytes(Path(__file__).read_bytes())
        ranges, evidence = static_ranges(args.static_index)
        report['static_evidence'] = evidence
        helper_path = args.helpers / 'report.json' if args.helpers.is_dir() else args.helpers
        helper = json.loads(helper_path.read_text('utf-8'))
        same(helper['status'], 'passed', 'frozen helper build')
        outputs = {Path(x['path']).suffix: Path(x['path']) for x in helper['outputs']}
        for row in helper['outputs']:
            same(sha(row['path']), row['sha256'], 'frozen native helper bytes')
        for row in helper['sources']:
            same(sha(row['snapshot']), row['sha256'], 'frozen helper source snapshot')
        report['helper_build'] = {'path': str(helper_path.resolve()), 'sha256': sha(helper_path)}
        client = Runner(process, path, args.base_url, report)
        client.admitted = True
        same(client.rpc('session.status', {})['active'], False, 'inactive after sweep')
        previous = None
        initial = None
        for i, action in enumerate(('undo', 'redo', 'undo'), 1):
            target = (args.out / (str(i) + '-' + action + '.json')).resolve()
            request_path = (args.out / (str(i) + '-request.json')).resolve()
            request = {'action': action, 'argument': 'project', 'index': 0, 'extended': True,
                       'explicit': False, 'inventory': False, 'voiceState': False, 'sdkVoice': False,
                       'localDatabase': False, 'expectedPath': owner['fixture']['copy'],
                       'ranges': ranges, 'output': str(target)}
            request_path.write_text(json.dumps(request) + '\n', encoding='utf-8')
            argv = [str(outputs['.exe']), str(args.pid), str(process.path),
                    str(report['creation_filetime']), str(outputs['.dll']), str(request_path)]
            row = {'action': action, 'request': str(request_path), 'request_sha256': sha(request_path), 'argv': argv}
            report['native_steps'].append(row)
            client.pending = True
            client.save()
            try:
                run = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=110)
            except subprocess.TimeoutExpired as error:
                row.update(timeout=True, failure=repr(error))
                raise
            row.update(exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr)
            terminal = 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n')
            if terminal:
                client.pending = False
            client.save()
            same(run.returncode, 0, 'native driver exit')
            same(terminal, True, 'native run/unload terminal')
            assert 'run terminal 0\n' in run.stdout
            native = json.loads(target.read_text('utf-8'))
            row.update(native=str(target), native_sha256=sha(target))
            same([native[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0], 'native action statuses')
            same(native['snapshotValid'], True, 'valid native snapshot')
            same(native['pid'], args.pid, 'same native PID')
            assert native['guiBefore'] == native['guiAfter'] != native['worker']
            for loaded, expected in zip(native['loadedByteChecks'], ranges):
                same(loaded['actualHex'], expected['hex'], 'complete loaded function bytes')
                same(loaded['match'], True, 'loaded function match')
            same(len(native['loadedByteChecks']), len(ranges), 'all loaded ranges')
            before, after = native['before'], native['after']
            if previous:
                for key in ('tracks', 'timeaxis', 'current', 'history'):
                    same(before[key], previous[key], 'history continuity ' + key)
            else:
                initial = before
            step = -1 if action == 'undo' else 1
            same(after['history']['cursor'], before['history']['cursor'] + step, 'actual native history movement')
            same(after['history']['count'], before['history']['count'], 'history transaction count preserved')
            if action == 'redo':
                for key in ('tracks', 'timeaxis', 'current', 'history'):
                    same(after[key], initial[key], 'redo restores captured state ' + key)
            previous = after
            client.rpc('session.finish', {})
            same(client.rpc('session.status', {})['active'], False, 'finish after native history')
            client.save()
        # No process lifecycle operation: release the old environment and load
        # the exact same byte-for-byte test copy through verified native open.
        client.rpc('ui.open_project', {'path': owner['fixture']['copy']})
        info = client.rpc('sv_get_project_info', {})
        same(str(Path(info['fileName']).resolve()).casefold(),
             str(Path(owner['fixture']['copy']).resolve()).casefold(), 'same owned copy reopened')
        same(info['trackCount'], len(fixture['tracks']), 'original Track count restored')
        client.cleanup()
        second, _, _, _ = admission(args)
        second.close()
        report.update(status='passed_same_host_history_and_reopen', restored=True,
                      limits=['One real undo/redo/undo sequence and native fixture reload; full baseline equality is verified by the subsequent native-after capture. No restart, deployment, Lua source, voice inventory or desktop input.'])
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if client and not client.pending and process.state()[0]:
            try:
                if not report.get('owners_released'):
                    client.cleanup()
            except Exception as error:
                report.update(status='failed', cleanup_failure=repr(error))
        finalize_process(process, report)
        if client:
            client.save()
        else:
            path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(report['status'] + ': ' + str(path), flush=True)
    return 0 if report['status'] == 'passed_same_host_history_and_reopen' else 1


if __name__ == '__main__':
    raise SystemExit(main())
