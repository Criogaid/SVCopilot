"""Read-only resolution of the first scale probe's terminal failed DLL load."""
import json
import argparse
from pathlib import Path
import subprocess
import shutil
import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH)
    assert not out.exists()
    out.mkdir()
    shutil.copyfile(__file__, out / 'tool.py')
    failed_path = BATCH / 'read-live-v1/report.json'
    failed = json.loads(failed_path.read_bytes())
    owner = json.loads((BATCH / 'deployment-v1/report.json').read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'failed_report_sha256': transport.reads.sha(failed_path),
              'limit': 'No native call, retry, reload, session mutation or failed-report rewrite.'}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    process = None
    try:
        check('no getter/native body entered', failed['counts'] == {'scale_reads': 0, 'native_steps': 0} and len(failed['steps']) == 1)
        step = failed['steps'][0]
        lines = step['driver_stdout'].splitlines()
        check('load thread observed terminal zero before any run', step['driver_exit'] == 7 and len(lines) == 3 and
              lines[0].startswith('load thread ') and lines[0][12:].isdigit() and lines[1:] == ['load terminal 0', 'remote probe missing; preserve thread evidence'])
        check('only project info/session bookkeeping before failed load',
              [row['request']['method'] for row in failed['calls']] ==
              ['sv_get_project_info', 'session.status', 'session.finish', 'session.status'])
        check('session finished before failed load', json.loads(failed['calls'][-1]['response'])['result']['active'] is False)
        check('exact listener identity', snapshot() == failed['identity'] == owner['after'])
        process = transport.Process(owner['new_pid'])
        check('exact creation FILETIME', transport.filetime(process) == failed['creation_filetime'])
        command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                   f"$ErrorActionPreference='Stop'; @((Get-Process -Id {owner['new_pid']}).Modules | Select-Object ModuleName,FileName) | ConvertTo-Json -Compress"]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', timeout=20)
        report['module_observation'] = {'argv': command, 'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
        check('module observation succeeded', result.returncode == 0)
        modules = json.loads(result.stdout)
        check('no probe module loaded', not any('probe' in row['ModuleName'].lower() for row in modules))
        for key in ('source', 'copy'):
            check('unchanged ' + key, transport.reads.sha(Path(owner['fixture'][key])) == owner['fixture']['sha256'])
        check('installed DLL unchanged', transport.reads.sha(process.path.with_name('dwmapi.dll')) == owner['installed_after_sha256'])
        check('10s survival', process.state(10000) == (True, None))
        report.update(status='passed_terminal_failed_load_no_remote_run', resolved_pending_remote_completion=False,
                      pid=failed['pid'], creation_filetime=failed['creation_filetime'])
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        if process: process.close()
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__': main()
