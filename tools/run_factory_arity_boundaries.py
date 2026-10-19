"""Compile actual bridge and legacy gates with native stubs; retain all output."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from revalidate_sample_reads import ROOT, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'commands': [], 'inputs': []}
    try:
        for rel in ('sdk/backend/live/sv_rpc_legacy.c', 'sdk/backend/live/bridge.c',
                    'sdk/backend/live/sv_thunk_tables.c', 'sdk/backend/live/sv_thunk_tables.h',
                    'sdk/tests/test_bridge_json.c', 'sdk/tests/test_invoke_chain_arity.c'):
            r['inputs'].append({'path': str(ROOT / rel), 'sha256': sha(ROOT / rel)})
        source = (ROOT / 'sdk/backend/live/sv_rpc_legacy.c').read_text(encoding='utf-8')
        start = source.index('typedef struct {\n    char steps[1024];')
        end = source.index('typedef struct {\n    const char* source;', start)
        (out / 'invoke_chain_under_test.c').write_text(source[start:end], encoding='utf-8')
        for name in ('invoke_chain_arity', 'bridge_json'):
            exe = out / ('test_' + name + '.exe')
            command = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', str(out),
                       '-I', 'sdk/include', '-I', 'sdk/backend/live', 'sdk/tests/test_' + name + '.c',
                       'sdk/backend/live/sv_thunk_tables.c', 'sdk/third_party/yyjson/yyjson.c']
            if name == 'bridge_json': command.append('sdk/core/sv_bridge_json.c')
            for argv in (command + ['-o', str(exe)], [str(exe)]):
                v = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=60)
                r['commands'].append({'argv': argv, 'exit': v.returncode, 'stdout': v.stdout, 'stderr': v.stderr})
                v.check_returncode()
        r['status'] = 'passed_actual_bridge_and_legacy_arity_boundaries'
    finally:
        (out / 'report.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status']}))


if __name__ == '__main__': main()
