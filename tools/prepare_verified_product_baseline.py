"""Reconstruct the pre-signature product baseline in a private build tree.

Frozen sources plus five retained pre-change files must rebuild all ten SDK
members and the complete deployed adapter identically (three PE link fields
excluded). No staging, deployment or host calls occur here.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import pefile

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'commands': [], 'sources': [], 'overrides': [],
              'limits': ['Proves source/binary provenance of the existing pre-change product, not universal ABI validity.',
                         'No host lifecycle or model operations; original worktree/index remain unchanged.']}
    working = out / 'working'
    env = dict(os.environ)
    env['PATH'] = 'C:/ProgramData/mingw64/mingw64/bin;' + env['PATH']
    env['PYTHONUTF8'] = '1'

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label

    def run(argv, cwd, log):
        with (out / log).open('wb') as stream:
            result = subprocess.run([str(x) for x in argv], cwd=cwd, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=120)
        report['commands'].append({'argv': [str(x) for x in argv], 'cwd': str(cwd), 'exit': result.returncode,
                                   'log': log, 'log_sha256': sha(out / log)})
        check('terminal ' + log, result.returncode == 0)

    try:
        build = BATCH / 'build-v2'
        frozen = json.loads((build / 'report.json').read_bytes())
        for row in frozen['sources']:
            source = build / 'sources' / row['path']
            check('frozen source ' + row['path'], sha(source) == row['sha256'])
            target = working / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        checkpoint = ROOT / 'captures/revalidation-20261018/fx-setters-v1/contract-gap-checkpoint-v1'
        original = {row['path']: row['sha256'] for row in json.loads((checkpoint / 'manifest.json').read_bytes())}
        for name in ('sv_layout.h', 'sv_live.c', 'sv_thunk.c', 'sv_rpc_legacy.c'):
            path = 'sdk/backend/live/' + name
            source = checkpoint / 'sources' / path
            check('pre-change source ' + path, sha(source) == original[path])
            shutil.copyfile(source, working / path)
            report['overrides'].append({'path': path, 'source': str(source), 'sha256': sha(source)})
        previous = ROOT / 'captures/revalidation-20261018/playback-v1/control-live-final-sources-v2'
        path = 'sdk/tests/test_voice_arguments.c'
        source = previous / path
        original = {row['path']: row['sha256'] for row in json.loads((previous / 'manifest.json').read_bytes())}
        check('pre-change typed test substitute', sha(source) == original[path])
        shutil.copyfile(source, working / path)
        report['overrides'].append({'path': path, 'source': str(source), 'sha256': sha(source)})
        for row in frozen['sources']:
            report['sources'].append({'path': row['path'], 'sha256': sha(working / row['path'])})
        batch = (working / 'sdk/build_sdk.bat').read_text(encoding='utf-8')
        native_phase = batch.split('echo [2/6]', 1)[0]
        check('native SDK build slice bounded', 'ar rcs lib/libsv_live.a' in native_phase and 'sv_mock.dll' not in native_phase)
        (working / 'sdk/build_baseline_native.bat').write_text(native_phase + '\nexit /b 0\n', encoding='utf-8')
        run(['cmd.exe', '/d', '/c', 'build_baseline_native.bat'], working / 'sdk', 'sdk.log')
        run(['cmd.exe', '/d', '/c', 'build.bat'], working / 'adapter', 'adapter.log')
        archives = (BATCH / 'build-v1/before/sdk/lib/libsv_live.a', working / 'sdk/lib/libsv_live.a')
        for label, archive in zip(('old-members', 'rebuilt-members'), archives):
            folder = out / label
            folder.mkdir()
            run(['C:/ProgramData/mingw64/mingw64/bin/ar.exe', 'x', archive], folder, label + '.log')
        members = sorted(p.name for p in (out / 'old-members').iterdir())
        same_members = sorted(p.name for p in (out / 'rebuilt-members').iterdir())
        check('same ten members', members == same_members and len(members) == 10)
        for name in members:
            check('deployed baseline exact SDK member ' + name, sha(out / 'old-members' / name) == sha(out / 'rebuilt-members' / name))

        def normalized(path):
            raw = bytearray(path.read_bytes())
            with pefile.PE(data=bytes(raw)) as image:
                fields = [(image.FILE_HEADER, 'TimeDateStamp'), (image.OPTIONAL_HEADER, 'CheckSum'),
                          (image.DIRECTORY_ENTRY_EXPORT.struct, 'TimeDateStamp')]
                masked = [{'offset': obj.get_field_absolute_offset(name), 'field': name, 'value': getattr(obj, name)} for obj, name in fields]
            for row in masked:
                raw[row['offset']:row['offset'] + 4] = b'\0' * 4
            return bytes(raw), masked
        before, masks_before = normalized(BATCH / 'build-v1/before/adapter/dwmapi.dll')
        after, masks_after = normalized(working / 'adapter/dwmapi.dll')
        report.update(original_link_fields=masks_before, rebuilt_link_fields=masks_after,
                      normalized_adapter_sha256=hashlib.sha256(after).hexdigest())
        check('complete baseline adapter identical except three link fields', before == after)
        (out / 'manifest.json').write_text(json.dumps(report['sources'], indent=2) + '\n', encoding='utf-8')
        report['status'] = 'passed_pre_signature_product_baseline_provenance'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}), flush=True)


if __name__ == '__main__': main()
