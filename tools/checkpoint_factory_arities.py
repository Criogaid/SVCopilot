"""Freeze the factory arity repair milestone after raw replay and host audit."""
import argparse
import json
from pathlib import Path
import re
import shutil
from generate_thunk_catalogue import render, arity_bounds
from checkpoint_pitch_control_reads import tokens
from revalidate_sample_reads import ROOT, sha

BATCH = ROOT / 'captures/revalidation-20261018/factory-arity-v1'
SOURCES = (
    'adapter/tests/attribute_result_bits.h', 'adapter/tests/probe_attribute_detached.h',
    'adapter/tests/probe_attribute_write.h', 'adapter/tests/probe_scale_setters.h',
    'sdk/backend/live/bridge.c', 'sdk/backend/live/sv_rpc_legacy.c', 'sdk/backend/live/sv_track.c',
    'sdk/backend/live/sv_scalar_setters.cpp', 'sdk/backend/live/sv_automation.c', 'sdk/backend/live/sv_fx.c',
    'sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_layout.h', 'sdk/backend/live/sv_thunk_tables.h',
    'sdk/backend/live/sv_thunk_tables.c', 'sdk/tests/test_bridge_json.c', 'sdk/tests/test_invoke_chain_arity.c',
    'sdk/tests/run_native_regressions.py', 'captures/thunk-tables.json', 'captures/thunk-arities.json',
    'captures/thunk-returns.json', 'tools/generate_thunk_catalogue.py', 'tools/migrate_thunk_arities.py',
    'tools/run_factory_arity_boundaries.py', 'tools/build_pitch_control_probe.py', 'tools/probe_factory_arities.py',
    'tools/verify_factory_arities.py', 'tools/annotate_factory_arities_ida.py', 'tools/checkpoint_factory_arities.py',
    'docs/PITCH_CONTROL_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md')


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
         'limits': ['Private arity representation and scoped factories only; full ABI/CRUD goal remains active.']}
    def check(s, v): r['checks'].append({'label': s, 'passed': bool(v)}); assert v, s
    def retained(rel):
        path = BATCH / rel; r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return json.loads(path.read_bytes())
    try:
        statuses = {'baseline-v1/report.json': 'passed_exact_old_catalogue',
                    'generated-v1/report.json': 'passed_generated_inclusive_arities',
                    'boundaries-v2/report.json': 'passed_actual_bridge_and_legacy_arity_boundaries',
                    'build-v2/report.json': 'passed_sdk_and_adapter_builds_sources_frozen',
                    'native-build-v1/report.json': 'passed', 'deployment-v1/report.json': 'deployed_and_open_readback_passed',
                    'live-v2/report.json': 'passed_live_factory_arities', 'replay-v1/report.json': 'passed_raw_factory_arity_replay',
                    'surface-v1/report.json': 'passed_public_sdk_symbol_surface', 'ida-v1/checkpoint.json': 'saved_and_readback_passed'}
        reports = {}
        for rel, status in statuses.items():
            v = retained(rel); reports[rel] = v
            check('gate ' + rel, v['status'] == status and all(x['passed'] for x in v.get('checks', [])))
        build = reports['build-v2/report.json']
        for row in build['sources']:
            current = ROOT / row['path']; frozen = BATCH / 'build-v2/sources' / row['path']
            check('frozen build source ' + row['path'], sha(frozen) == row['sha256'])
            if current.suffix in ('.c', '.cpp', '.h'):
                check('build code unchanged ' + row['path'], tokens(current) == tokens(frozen))
            else: check('build source unchanged ' + row['path'], sha(current) == row['sha256'])
        for row in build['outputs']: check('build product ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        maps = {key: json.loads((ROOT / ('captures/thunk-' + key + '.json')).read_bytes()) for key in ('tables', 'arities', 'returns')}
        check('exact current generation', render(**maps) == (ROOT / 'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8'))
        check('verified create inclusive range', arity_bounds(maps['arities']['SV.create']) == (1, 2))
        for key, data in maps.items():
            baseline = json.loads((BATCH / 'baseline-v1/captures' / ('thunk-' + key + '.json')).read_bytes())
            if key == 'arities': baseline['SV.create'] = {'min': 1, 'max': 2}
            check('only intended catalogue change ' + key, baseline == data)
        for directory in ('sdk', 'adapter'):
            for current in (ROOT / directory).rglob('*'):
                if current.suffix in ('.c', '.cpp', '.h'):
                    check('no obsolete arity field ' + str(current.relative_to(ROOT)), not re.search(r'(?:->|\.)arity\b', current.read_text(encoding='utf-8-sig')))
        host = retained('host-after-v1.json'); live = reports['live-v2/report.json']
        check('closed exact process audit', host['status'] == 'read_only_transport_passed' and host['before'] == host['after'] == live['identity'] and host['creation_filetime'] == live['creation_filetime'])
        check('inactive final session', json.loads(host['calls'][0]['body'])['result']['active'] is False)
        modules = json.loads(host['module_observation']['stdout'])
        check('no loaded probe', len(modules) == 2 and all(x['ModuleName'].lower() == 'dwmapi.dll' for x in modules))
        for x in host['fixture_files'] + host['disk_files']: check('final hash ' + x['path'], sha(Path(x['path'])) == x['sha256'])
        for relative in SOURCES:
            target = out / 'sources' / relative; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / relative, target)
            r['sources'].append({'path': relative, 'snapshot': str(target), 'sha256': sha(target)})
        r['status'] = 'passed_factory_arity_checkpoint'
    finally: (out / 'report.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status'], 'checks': len(r['checks']), 'sources': len(r['sources'])}))


if __name__ == '__main__': main()
