"""Admit an existing exact host, record the real TypeScript client, never restart.

The child changes detached copies only. Native before/after closure belongs to
the outer controller; this wrapper does not reopen a project or send cleanup RPC.
Run npm test and compile the live script before invocation so all used bytes can
be frozen before the first host request. No npm install or product build occurs.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading

from bridge_live_evidence import EvidenceProxy
from test_bridge_nonui_live import admission, finalize_process, same, sha

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'sdk/clients/typescript'


def command(arguments):
    """Run the precompiled, frozen JavaScript directly with native argv.

    Compilation belongs to offline preparation. Avoid npm.cmd's additional
    script-shell argument escaping, which changes Windows paths with spaces.
    """
    node = shutil.which('node')
    if not node:
        raise FileNotFoundError('Node.js executable is unavailable')
    return [node, str(PACKAGE / 'dist-test/test/live_business.js'), *map(str, arguments)]


def source_files():
    files = [Path(__file__), Path(__file__).with_name('bridge_live_evidence.py'),
             ROOT / 'sdk/contracts/native_methods.json',
             PACKAGE / 'package.json', PACKAGE / 'package-lock.json',
             PACKAGE / 'tsconfig.json', PACKAGE / 'tsconfig.live.json',
             PACKAGE / 'scripts/generate-native-methods.mjs', PACKAGE / 'test/live_business.ts']
    files.extend(sorted((PACKAGE / 'src').glob('*.ts')))
    files.extend(sorted((PACKAGE / 'dist').glob('*.js')))
    files.extend(sorted((PACKAGE / 'dist-test').rglob('*.js')))
    # The pinned installed runtime dependency is part of the actual executable
    # client, not just the lockfile declaration.
    dependency = PACKAGE / 'node_modules/lossless-json'
    files.append(dependency / 'package.json')
    files.extend(sorted((dependency / 'lib/esm').rglob('*.js')))
    required = [PACKAGE / 'dist-test/test/live_business.js', PACKAGE / 'dist-test/src/index.js',
                PACKAGE / 'dist-test/src/json.js', PACKAGE / 'dist-test/src/native-methods.js']
    for path in [*required, *files]:
        if not path.is_file():
            raise FileNotFoundError('Offline preparation required: ' + str(path))
    if json.loads((dependency / 'package.json').read_text('utf-8'))['version'] != '4.3.3':
        raise ValueError('Unexpected installed lossless-json runtime version')
    return sorted(set(path.resolve() for path in files))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', '--owner', dest='owned_report', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, help='Optional byte-identical original fixture; defaults to owner source')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.base_url = 'http://127.0.0.1:28765/'
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    report_path = args.out / 'report.json'
    report = {'status': 'incomplete', 'calls': [], 'restart_permitted': False,
              'pending_remote_completion': False, 'owners_released': False,
              'native_restore_required': False, 'native_restoration_verified': False,
              'scope': 'Selected TypeScript native business integration, detached edits only',
              'limits': ['No all275 TypeScript business coverage claim.',
                         'Full native model/history preservation requires the outer before/after comparison.',
                         'No wrapper RPC, project reopen, restart, deployment or UI operation.']}
    process = proxy = None
    pending_latched = False
    save_lock = threading.RLock()

    def save():
        with save_lock:
            report['pending_remote_completion'] = pending_latched or bool(proxy and (proxy.pending or proxy.failed))
            report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')

    try:
        # Everything before entering EvidenceProxy is OS/file inspection only.
        process, owner, _, admitted = admission(args)
        report.update(admitted)
        baseline = json.loads(args.baseline.read_text('utf-8'))
        same(baseline['status'], 'passed_bridge_native_state', 'closed outer native baseline')
        for key in ('pid', 'creation_filetime', 'adapter_sha256', 'identity'):
            same(report[key], baseline[key], 'baseline exact identity ' + key)
        report['baseline'] = {'path': str(args.baseline.resolve()), 'sha256': sha(args.baseline)}
        fixture = (args.fixture or Path(owner['fixture']['source'])).resolve()
        same(sha(fixture), owner['fixture']['sha256'], 'TypeScript fixture exact original bytes')
        report['typescript_fixture'] = {'path': str(fixture), 'sha256': sha(fixture)}
        sources = source_files()
        sources.extend(Path(path).resolve() for path in report['sources'])
        frozen = args.out / 'sources'
        frozen.mkdir()
        report['source_snapshots'] = []
        for index, source in enumerate(sorted(set(sources))):
            digest = sha(source)
            snapshot = frozen / (str(index).zfill(3) + '-' + source.name)
            snapshot.write_bytes(source.read_bytes())
            same(sha(snapshot), digest, 'source snapshot exact bytes')
            report['sources'][str(source)] = digest
            report['source_snapshots'].append({'path': str(source), 'sha256': digest, 'snapshot': str(snapshot)})
        node = shutil.which('node')
        if not node:
            raise FileNotFoundError('Node.js executable is unavailable')
        observed = subprocess.run([node, '--version'], capture_output=True, text=True, check=True, timeout=10)
        report['node'] = {'path': node, 'sha256': sha(node), 'version': observed.stdout.strip()}
        child_directory = args.out / 'client'
        with EvidenceProxy(report, save) as active_proxy:
            proxy = active_proxy
            argv = command(['--url', proxy.url, '--fixture', str(fixture), '--out', str(child_directory)])
            report['child'] = {'argv': argv, 'cwd': str(PACKAGE), 'started': datetime.now(timezone.utc).isoformat()}
            save()
            try:
                completed = subprocess.run(argv, cwd=PACKAGE, capture_output=True, text=True,
                                           encoding='utf-8', errors='strict', timeout=180)
            except subprocess.TimeoutExpired as error:
                # A killed parent command does not establish child/native
                # completion. Permanently close the proxy to all further I/O.
                proxy.failed = True
                pending_latched = True
                report['child']['failure'] = repr(error)
                raise
            report['child'].update(exit_code=completed.returncode, stdout=completed.stdout,
                                   stderr=completed.stderr, terminal=True)
            # Block a leftover process if the child did not provide a terminal
            # report; do not guess that known commands imply known completion.
            child_report_path = child_directory / 'report.json'
            if not child_report_path.is_file():
                if report['calls']:
                    proxy.failed = True
                    pending_latched = True
                raise ValueError('Missing terminal TypeScript client report')
            child_report = json.loads(child_report_path.read_text('utf-8'))
            report['client_report'] = {'path': str(child_report_path), 'sha256': sha(child_report_path)}
            if child_report.get('pending_remote_completion') is not False:
                proxy.failed = True
                pending_latched = True
            same(proxy.pending or proxy.failed, False, 'all forwarded exchanges have known completion')
            same(completed.returncode, 0, 'TypeScript subprocess exit')
            same(child_report['status'], 'passed_typescript_native_business', 'terminal TypeScript checks')
            same(child_report.get('completed'), True, 'TypeScript scope completed')
            same(child_report.get('remaining_owners'), [], 'all model owners released')
            same(child_report.get('remaining_results'), [], 'all result owners released')
            same(child_report['fixture_sha256'], owner['fixture']['sha256'], 'child original fixture bytes')
            same(child_report['initial_session']['active'], child_report['final_session']['active'], 'caller session state preserved')
            if not child_report.get('checks') or not all(row.get('passed') is True for row in child_report['checks']):
                raise AssertionError('Every selected business check must actually pass')
            # The exact precompiled JavaScript and runtime bytes are frozen
            # before host requests and must remain unchanged.
            for source, digest in report['sources'].items():
                same(sha(source), digest, 'source/compiled bytes unchanged after child')
            compiled = PACKAGE / 'dist-test'
            same(set(child_report['sources']), {'test/live_business.js', 'src/index.js', 'src/json.js', 'src/native-methods.js'},
                 'exact used child JavaScript source roles')
            for relative, digest in child_report['sources'].items():
                same(sha(compiled / relative), digest, 'child used compiled source bytes')
            report['owners_released'] = True
            report['client_checks'] = len(child_report['checks'])
            report['status'] = 'passed_typescript_native_business_live'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if proxy and (proxy.pending or proxy.failed):
            pending_latched = True
        finalize_process(process, report)
        save()
    print(json.dumps({'status': report['status'], 'pending': report['pending_remote_completion'],
                      'report': str(report_path)}), flush=True)
    return 0 if report['status'] == 'passed_typescript_native_business_live' else 1


if __name__ == '__main__':
    raise SystemExit(main())
