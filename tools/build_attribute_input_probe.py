"""Freeze/build admission-only native diagnostic and failure-cleanup test."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--write', action='store_true', help='Enable fixed official setter and selected raw attribute snapshot')
    p.add_argument('--scale', action='store_true', help='Include fixed scale setter diagnostic (requires --write)')
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    if a.scale and not a.write:p.error('--scale requires --write')
    out.mkdir(parents=True); src = out / 'src'
    report = {'status': 'incomplete', 'features': ['attribute-input-admission'] + (['attribute-write'] if a.write else []) + (['scale-setters'] if a.scale else []), 'sources': [], 'commands': [],
              'limits': ['Own-process builder/cleanup only; native admission requires a separate exact-owner controller.']}
    try:
        for relative in ('adapter/tests/probe_track_removal_native.c', 'adapter/tests/probe_thunk_cache.h', 'adapter/tests/probe_attribute_input.h',
                         'adapter/tests/attribute_input_tree.h', 'adapter/tests/test_attribute_input_tree.c',
                         'sdk/include/sv_sdk.h', 'sdk/backend/live/sv_layout.h', 'sdk/backend/live/sv_internal.h',
                         'sdk/backend/live/sv_thunk.c', 'sdk/backend/live/sv_thunk_tables.c', 'sdk/backend/live/sv_thunk_tables.h',
                         'sdk/core/sv_voice_contract.h', 'sdk/third_party/yyjson/yyjson.c', 'sdk/third_party/yyjson/yyjson.h') + \
                        (('adapter/tests/probe_attribute_state.h', 'adapter/tests/probe_attribute_write.h', 'adapter/tests/attribute_result_bits.h',
                          'adapter/tests/probe_attribute_rejections.h','adapter/tests/probe_attribute_detached.h',
                          'adapter/tests/probe_attribute_pending.h') if a.write else ()) + (('adapter/tests/probe_scale_setters.h','adapter/tests/scale_coercion_input.h') if a.scale else ()):
            target = src / relative; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / relative, target)
            report['sources'].append({'path': relative, 'snapshot': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
        shutil.copyfile(__file__, out / 'tool.py')
        report['compiler'] = subprocess.run(['gcc', '--version'], capture_output=True, text=True, check=True).stdout
        common = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-static-libgcc']
        includes = ['-I', str(src / 'sdk/include'), '-I', str(src / 'sdk/backend/live'), '-I', str(src / 'sdk/third_party/yyjson')]
        probe = src / 'adapter/tests/probe_track_removal_native.c'
        paths = [out / name for name in ('test_attribute_input_tree.exe', 'probe_track_removal_native.dll', 'probe_track_removal_native.exe')]
        commands = [common + includes + [str(src / 'adapter/tests/test_attribute_input_tree.c'), '-o', str(paths[0])],
                    [str(paths[0])], common + ['-shared', '-DSV_PROBE_DLL', '-DSV_PROBE_ATTRIBUTES'] + (['-DSV_PROBE_ATTRIBUTE_WRITE'] if a.write else []) + (['-DSV_PROBE_SCALE'] if a.scale else []) + includes +
                    [str(probe), str(src / 'sdk/third_party/yyjson/yyjson.c'), '-o', str(paths[1])],
                    common + ['-municode', str(probe), '-o', str(paths[2])]]
        for command in commands:
            run = subprocess.run(command, capture_output=True, text=True, timeout=60)
            report['commands'].append({'argv': command, 'exit': run.returncode, 'stdout': run.stdout, 'stderr': run.stderr}); run.check_returncode()
        report['outputs'] = [{'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} for path in paths]
        report['status'] = 'passed'
    finally: (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'out': str(out)}))


if __name__ == '__main__': main()
