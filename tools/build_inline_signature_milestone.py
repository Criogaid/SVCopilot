"""Freeze sources and previous outputs, then build SDK and adapter in order.

No deployment or host access. Every command's complete output and terminal
status are preserved; an existing evidence directory is refused.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'captures'):
        parser.error('Use a NEW captures directory')
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'sources': [], 'before': [], 'outputs': [], 'commands': [],
              'limits': ['Build and offline regressions only; no live host ABI proof or deployment.']}

    def save():
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    try:
        report['head'] = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                                         text=True, check=True).stdout.strip()
        shutil.copyfile(__file__, out / 'tool.py')
        suffixes = {'.c', '.cpp', '.h', '.S', '.py', '.bat', '.def', '.ps1'}
        for directory in ('sdk', 'adapter', 'tools'):
            for source in sorted((ROOT / directory).rglob('*')):
                if not source.is_file() or source.suffix not in suffixes or '__pycache__' in source.parts:
                    continue
                relative = source.relative_to(ROOT)
                target = out / 'sources' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                report['sources'].append({'path': relative.as_posix(), 'sha256': sha(target)})
        for relative in ('adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'):
            source = ROOT / relative
            target = out / 'before' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            report['before'].append({'path': relative, 'sha256': sha(target)})
        env = dict(os.environ)
        env['PATH'] = 'C:/ProgramData/mingw64/mingw64/bin;' + env['PATH']
        env['PYTHONUTF8'] = '1'
        save()
        for directory, batch, log in (('sdk', 'build_sdk.bat', 'sdk.log'), ('adapter', 'build.bat', 'adapter.log')):
            row = {'argv': ['cmd.exe', '/d', '/c', batch], 'cwd': str(ROOT / directory), 'log': str(out / log)}
            report['commands'].append(row)
            save()
            with (out / log).open('wb') as output:
                process = subprocess.Popen(row['argv'], cwd=ROOT / directory, stdout=output,
                                           stderr=subprocess.STDOUT, env=env)
                row['pid'] = process.pid
                save()
                row['exit'] = process.wait(timeout=600)
            row['log_sha256'] = sha(out / log)
            save()
            print(json.dumps({'build': directory, 'exit': row['exit'], 'log': row['log']}), flush=True)
            if row['exit'] != 0:
                raise RuntimeError(directory + ' build failed; inspect retained log')
        for row in report['sources']:
            if sha(ROOT / row['path']) != row['sha256']:
                raise RuntimeError('Source changed during build: ' + row['path'])
        for row in report['before']:
            source = ROOT / row['path']
            target = out / 'outputs' / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            report['outputs'].append({'path': row['path'], 'sha256': sha(target)})
        report['status'] = 'passed_sdk_and_adapter_builds_sources_frozen'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        save()
    print(json.dumps({'status': report['status'], 'sources': len(report['sources'])}), flush=True)


if __name__ == '__main__':
    main()
