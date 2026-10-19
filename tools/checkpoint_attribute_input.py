"""Freeze fixed attribute admission milestone; does not contact the host."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from audit_c_abi_ida import without_comments
import re

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'
SOURCES = ('sdk/backend/live/sv_layout.h', 'adapter/tests/probe_track_removal_native.c',
           'adapter/tests/attribute_input_tree.h', 'adapter/tests/probe_attribute_input.h', 'adapter/tests/test_attribute_input_tree.c',
           'tools/extract_attribute_input_ida.py', 'tools/verify_attribute_input_static.py', 'tools/build_attribute_input_probe.py',
           'tools/probe_attribute_input_admission.py', 'tools/verify_attribute_input_admission.py', 'tools/annotate_attribute_input_ida.py',
           'tools/checkpoint_attribute_input.py', 'docs/NOTE_ATTRIBUTES_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md')


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes())
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8')))


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
         'limits': ['Fixed borrowed attribute input admission; no model setter, native array ownership/escape, observer/dirty or undo proof.']}
    def check(label, ok):
        r['checks'].append({'label': label, 'passed': bool(ok)}); assert ok, label
    def evidence(relative):
        path = BATCH / relative; r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return load(path)
    try:
        for relative, status, count in (('input-static-replay-v1/report.json', 'passed_static_attribute_input_abi', 64),
                                        ('input-admission-replay-v3/report.json', 'passed_raw_fixed_attribute_input_admission', 311)):
            gate = evidence(relative); check(relative + ' checks', gate['status'] == status and len(gate['checks']) == count and all(row['passed'] for row in gate['checks']))
            for row in gate['inputs']: check('retained evidence ' + row['path'], sha(row['path']) == row['sha256'])
        for tool, directory in (('verify_attribute_input_static.py', 'input-static-replay-v1'),
                                ('verify_attribute_input_admission.py', 'input-admission-replay-v3'),
                                ('probe_attribute_input_admission.py', 'input-admission-live-v1'),
                                ('build_attribute_input_probe.py', 'input-native-build-v1')):
            check('maintained tool equals exercised source ' + tool, sha(ROOT / 'tools' / tool) == sha(BATCH / directory / 'tool.py'))
        capture = evidence('input-static-v2/index.json'); check('extractor unchanged', capture['tool_sha256'] == sha(ROOT / 'tools/extract_attribute_input_ida.py'))
        live = evidence('input-admission-live-v1/report.json')
        check('seven native terminal steps', live['status'] == 'passed_fixed_attribute_input_admission' and live['restored'] and not live['pending_remote_completion'] and len(live['steps']) == 7)
        for row in live['steps']:
            check('request/raw output frozen', sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
        build = evidence('input-native-build-v1/report.json')
        for row in build['sources']:
            path = Path(row['snapshot']); check('built source frozen ' + row['path'], sha(path) == row['sha256'])
            check('current effective source equals built ' + row['path'], tokens(ROOT / row['path']) == tokens(path))
        for row in build['outputs']: check('helper artifact unchanged', sha(row['path']) == row['sha256'])
        tests = evidence('input-checks-v1/report.json'); check('complete regressions/boundary guard', tests['status'] == 'passed' and len(tests['commands']) == 3 and all(row['exit_code'] == 0 for row in tests['commands']))
        for command in tests['commands']:
            for key in ('stdout', 'stderr'): check('raw regression ' + command[key]['path'], sha(command[key]['path']) == command[key]['sha256'])
        host = evidence('host-after-input-v1.json')
        check('exact owner transport closure', host['status'] == 'read_only_transport_passed' and host['before'] == host['after'] == live['identity'] and host['creation_filetime'] == live['creation_filetime'])
        check('inactive/commits5', json.loads(host['calls'][0]['body'])['result'] == {'active': False, 'commits': 5})
        modules = json.loads(host['module_observation']['stdout']); check('no residual probe', len(modules) == 2 and all(row['ModuleName'].lower() == 'dwmapi.dll' for row in modules))
        for row in host['fixture_files'] + host['disk_files']: check('source/copy/product preserved ' + row['path'], sha(row['path']) == row['sha256'])
        product = load(ROOT / 'captures/revalidation-20261018/group-scale-v1/build-v1/report.json')
        for row in product['outputs']: check('product output unchanged ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        notes = evidence('ida-input-v1/checkpoint.json'); annotations = evidence('ida-input-v1/annotations.json')
        check('IDA saved and4 readback', notes['status'] == 'saved_and_readback_passed' and notes['readback'] == 4 and sha(notes['idb_path']) == notes['idb_sha256'] and sha(BATCH / 'ida-input-v1/annotations.json') == notes['notes_sha256'])
        check('annotation source matches current', annotations['tool_sha256'] == sha(ROOT / 'tools/annotate_attribute_input_ida.py'))
        for relative in SOURCES:
            target = out / 'sources' / relative; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / relative, target)
            r['sources'].append({'path': relative, 'snapshot': str(target), 'sha256': sha(target)})
        r['status'] = 'passed_fixed_attribute_input_checkpoint'
    finally: (out / 'report.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status'], 'checks': len(r['checks']), 'sources': len(r['sources'])}))


if __name__ == '__main__': main()
