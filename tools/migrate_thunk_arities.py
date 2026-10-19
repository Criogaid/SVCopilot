"""Freeze the exact old catalogue, then generate inclusive private arity ranges.

No host calls. The sole semantic change is SV.create's independently verified
1..2 contract; other catalogue facts are preserved, not newly verified.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil

from revalidate_sample_reads import ROOT, sha

FILES = ['tools/generate_thunk_catalogue.py', 'sdk/backend/live/sv_thunk_tables.c'] + [
    'captures/thunk-' + key + '.json' for key in ('tables', 'arities', 'returns')]


def module(path):
    spec = importlib.util.spec_from_file_location('arity_renderer', path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--baseline', type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': [], 'checks': []}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    try:
        base = a.baseline.resolve() if a.baseline else out
        if a.baseline:
            prior = json.loads((base / 'report.json').read_text(encoding='utf-8'))
            check('successful frozen baseline', prior['status'] == 'passed_exact_old_catalogue')
            for row in prior['inputs']:
                check('retained ' + row['path'], sha(base / row['path']) == row['sha256'])
            report['baseline'] = {'path': str(base / 'report.json'), 'sha256': sha(base / 'report.json')}
        else:
            for rel in FILES:
                target = out / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, target)
                report['inputs'].append({'path': rel, 'sha256': sha(target)})
        maps = {key: json.loads((base / ('captures/thunk-' + key + '.json')).read_text(encoding='utf-8'))
                for key in ('tables', 'arities', 'returns')}
        old = module(base / FILES[0]).render(**maps)
        check('old renderer exactly matches old C', old == (base / FILES[1]).read_text(encoding='utf-8'))
        if not a.baseline:
            report['status'] = 'passed_exact_old_catalogue'
        else:
            for rel in FILES[1:]:
                check('current baseline unchanged ' + rel, sha(ROOT / rel) == sha(base / rel))
            check('inherited create exact2', maps['arities']['SV.create'] == 2)
            proof = ROOT / 'captures/revalidation-20261018/pitch-control-mutations-v1/static-replay-v2/report.json'
            evidence = json.loads(proof.read_text(encoding='utf-8'))
            check('verified native optional arity', evidence['status'] == 'passed_pitch_control_factory_and_mutation_static'
                  and all(x['passed'] for x in evidence['checks']))
            report['evidence'] = {'path': str(proof), 'sha256': sha(proof)}
            maps['arities']['SV.create'] = {'min': 1, 'max': 2}
            from generate_thunk_catalogue import render, arity_bounds
            for key, value in maps['arities'].items():
                lo, hi = arity_bounds(value)
                check('preserve arity ' + key, (lo, hi) == ((1, 2) if key == 'SV.create' else (value, value)))
            report['outputs'] = []
            for key, value in maps.items():
                target = out / ('thunk-' + key + '.json')
                target.write_text(json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8')
                report['outputs'].append({'path': str(target), 'sha256': sha(target)})
            target = out / 'sv_thunk_tables.c'
            target.write_text(render(**maps), encoding='utf-8')
            report['outputs'].append({'path': str(target), 'sha256': sha(target)})
            report['status'] = 'passed_generated_inclusive_arities'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__':
    main()
