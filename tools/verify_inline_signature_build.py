"""Compare the freshly built SDK members and adapter boundary to old outputs."""
import argparse
import hashlib
import json
from pathlib import Path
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
    report = {'status': 'incomplete', 'checks': [], 'members': [], 'commands': [],
              'limits': ['Binary provenance and public PE boundary, not live ABI proof.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        assert passed, label

    def run(argv, cwd=ROOT):
        result = subprocess.run([str(x) for x in argv], cwd=cwd, capture_output=True, text=True, timeout=60)
        report['commands'].append({'argv': [str(x) for x in argv], 'cwd': str(cwd), 'exit': result.returncode,
                                   'stdout': result.stdout, 'stderr': result.stderr})
        check('command ' + str(argv[0]), result.returncode == 0)
        return result.stdout

    try:
        build = BATCH / 'build-v2'
        manifest = json.loads((build / 'report.json').read_bytes())
        check('closed builds', manifest['status'] == 'passed_sdk_and_adapter_builds_sources_frozen' and
              len(manifest['commands']) == 2 and all(row['exit'] == 0 for row in manifest['commands']))
        for row in manifest['sources']:
            check('frozen source ' + row['path'], sha(build / 'sources' / row['path']) == row['sha256'])
            if row['path'].startswith(('sdk/', 'adapter/')):
                check('current product/test ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        for row in manifest['outputs']:
            check('current output ' + row['path'], sha(ROOT / row['path']) == sha(build / 'outputs' / row['path']) == row['sha256'])
        before = BATCH / 'build-v1/before'
        names = []
        for label, archive in (('before', before / 'sdk/lib/libsv_live.a'), ('after', ROOT / 'sdk/lib/libsv_live.a')):
            target = out / label
            target.mkdir()
            run(['C:/ProgramData/mingw64/mingw64/bin/ar.exe', 'x', archive], target)
            names.append({p.name for p in target.iterdir()})
        check('same ten members', names[0] == names[1] and len(names[0]) == 10)
        for name in sorted(names[0]):
            old, new = out / 'before' / name, out / 'after' / name
            report['members'].append({'name': name, 'before_sha256': sha(old), 'after_sha256': sha(new), 'identical': sha(old) == sha(new)})
        changed = [row['name'] for row in report['members'] if not row['identical']]
        check('only unwrap consumer member differs', changed == ['sv_thunk.o'])
        for label in ('before', 'after'):
            (out / (label + '-sv_thunk.txt')).write_text(run(['C:/ProgramData/mingw64/mingw64/bin/objdump.exe', '-dr',
                                                           out / label / 'sv_thunk.o']), encoding='utf-8')

        def boundary(path):
            with pefile.PE(str(path)) as image:
                return {'exports': sorted((row.name.decode('ascii') if row.name else None, row.ordinal, row.forwarder.decode('ascii') if row.forwarder else None)
                                          for row in image.DIRECTORY_ENTRY_EXPORT.symbols),
                        'imports': sorted((module.dll.decode('ascii').lower(), item.name.decode('ascii') if item.name else '#' + str(item.ordinal))
                                          for module in image.DIRECTORY_ENTRY_IMPORT for item in module.imports)}
        old, new = boundary(before / 'adapter/dwmapi.dll'), boundary(ROOT / 'adapter/dwmapi.dll')
        report['boundary'] = new
        check('adapter exported names/ordinals/forwarders preserved', old['exports'] == new['exports'])
        check('adapter imports preserved', old['imports'] == new['imports'])
        old_header = ROOT / 'captures/revalidation-20261018/fx-setters-v1/contract-gap-checkpoint-v1/sources/sdk/include/sv_sdk.h'
        check('public C header unchanged', sha(old_header) == sha(ROOT / 'sdk/include/sv_sdk.h'))
        report.update(status='passed_sdk_member_and_adapter_boundary_provenance',
                      build_report_sha256=sha(build / 'report.json'), sdk_sha256=sha(ROOT / 'sdk/lib/libsv_live.a'),
                      adapter_sha256=sha(ROOT / 'adapter/dwmapi.dll'))
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']),
                          'changed_members': [row['name'] for row in report['members'] if not row['identical']]}))


if __name__ == '__main__': main()
