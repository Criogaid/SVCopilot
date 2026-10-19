"""Check frozen build provenance and the bounded getter catalogue change."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import pefile
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes())
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(path.read_text(encoding='utf-8-sig')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'checks': [], 'members': [], 'commands': [],
              'limits': ['Build/source/catalogue provenance, not runtime ABI proof.']}

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label

    def run(argv, cwd=ROOT, binary=False):
        result = subprocess.run([str(x) for x in argv], cwd=cwd, capture_output=True, timeout=60)
        report['commands'].append({'argv': [str(x) for x in argv], 'cwd': str(cwd), 'exit': result.returncode,
                                   'stderr': result.stderr.decode('utf-8', errors='replace')})
        check('command ' + str(argv[0]), result.returncode == 0)
        return result.stdout if binary else result.stdout.decode('utf-8')

    try:
        build = BATCH / 'build-v1'
        manifest = load(build / 'report.json')
        check('closed builds', manifest['status'] == 'passed_sdk_and_adapter_builds_sources_frozen' and
              len(manifest['commands']) == 2 and all(row['exit'] == 0 for row in manifest['commands']))
        for row in manifest['sources']:
            frozen, current = build / 'sources' / row['path'], ROOT / row['path']
            check('frozen source ' + row['path'], sha(frozen) == row['sha256'])
            if row['path'].startswith(('sdk/', 'adapter/')):
                if row['path'] in ('sdk/backend/live/sv_layout.h', 'adapter/tests/probe_track_removal_native.c'):
                    check('only comments since built ' + row['path'], tokens(current) == tokens(frozen))
                else: check('current product/test ' + row['path'], sha(current) == row['sha256'])
        for row in manifest['outputs']:
            check('output ' + row['path'], sha(ROOT / row['path']) == sha(build / 'outputs' / row['path']) == row['sha256'])
        names = []
        for label, archive in (('before', build / 'before/sdk/lib/libsv_live.a'), ('after', ROOT / 'sdk/lib/libsv_live.a')):
            target = out / label
            target.mkdir()
            run(['C:/ProgramData/mingw64/mingw64/bin/ar.exe', 'x', archive], target)
            names.append({p.name for p in target.iterdir()})
        check('same ten archive members', names[0] == names[1] and len(names[0]) == 10)
        for name in sorted(names[0]):
            old, new = out / 'before' / name, out / 'after' / name
            report['members'].append({'name': name, 'before_sha256': sha(old), 'after_sha256': sha(new), 'identical': sha(old) == sha(new)})
        check('only catalogue member changes', [row['name'] for row in report['members'] if not row['identical']] == ['sv_thunk_tables.o'])

        def boundary(path):
            with pefile.PE(str(path)) as image:
                return {'exports': sorted((row.name.decode('ascii') if row.name else None, row.ordinal, row.forwarder.decode('ascii') if row.forwarder else None)
                                          for row in image.DIRECTORY_ENTRY_EXPORT.symbols),
                        'imports': sorted((module.dll.decode('ascii').lower(), item.name.decode('ascii') if item.name else '#' + str(item.ordinal))
                                          for module in image.DIRECTORY_ENTRY_IMPORT for item in module.imports)}
        before, after = boundary(build / 'before/adapter/dwmapi.dll'), boundary(ROOT / 'adapter/dwmapi.dll')
        check('exports names ordinals forwarders preserved', before['exports'] == after['exports'])
        check('imports preserved', before['imports'] == after['imports'])
        report['boundary'] = after
        header = ROOT / 'sdk/include/sv_sdk.h'
        check('public header unchanged from HEAD', run(['git', 'show', 'HEAD:sdk/include/sv_sdk.h'], binary=True).replace(b'\r\n', b'\n') == header.read_bytes().replace(b'\r\n', b'\n'))
        for name in ('thunk-tables.json', 'thunk-arities.json', 'thunk-returns.json'):
            old = json.loads(run(['git', 'show', 'HEAD:captures/' + name]))
            new = load(ROOT / 'captures' / name)
            additions = set() if name == 'thunk-returns.json' else {'NoteGroup.getScale'}
            check(name + ' only intended mapping delta', set(new) - set(old) == additions and set(old) - set(new) == set())
            check(name + ' inherited entries preserved', all(new[key] == value for key, value in old.items()))
        check('catalogue count372', len(load(ROOT / 'captures/thunk-tables.json')) == 372)
        report.update(status='passed', build_report_sha256=sha(build / 'report.json'), sdk_sha256=sha(ROOT / 'sdk/lib/libsv_live.a'),
                      adapter_sha256=sha(ROOT / 'adapter/dwmapi.dll'))
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__': main()
