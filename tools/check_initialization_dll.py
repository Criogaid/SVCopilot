"""Call the real adapter C exports in a foreign process; never starts the host."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dll', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--expect-original-failure', action='store_true')
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True)
    r = {'status': 'incomplete', 'commands': [], 'files': []}
    try:
        for source in (ROOT/'adapter/tests/test_initialization_dll.c', ROOT/'sdk/include/sv_sdk.h', a.dll.resolve()):
            target = out/source.name
            shutil.copyfile(source, target)
            r['files'].append({'source': str(source), 'snapshot': str(target), 'sha256': sha(target)})
        exe = out/'check_initialization.exe'
        for command in (['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-municode', '-I', str(out),
                         str(out/'test_initialization_dll.c'), '-o', str(exe)], [str(exe), str(out/a.dll.name)]):
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            r['commands'].append(dict(argv=command, exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
            result.check_returncode()
        r['result'] = json.loads(result.stdout)
        if a.expect_original_failure:
            assert r['result'] == dict(readyBefore=False, status=0, readyAfter=True), r['result']
        else:
            assert r['result']['status'] in (-6, -5) and not r['result']['readyBefore'] and not r['result']['readyAfter'], r['result']
        r['status'] = 'confirmed_original_false_success' if a.expect_original_failure else 'passed_foreign_process_rejection'
        r['executable_sha256'] = sha(exe)
    finally:
        (out/'tool.py').write_bytes(Path(__file__).read_bytes())
        (out/'report.json').write_text(json.dumps(r, indent=2)+'\n', encoding='utf-8')
    print(r['status'])


if __name__ == '__main__':
    main()
