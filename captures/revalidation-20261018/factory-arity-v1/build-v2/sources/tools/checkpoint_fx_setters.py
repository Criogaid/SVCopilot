"""Freeze scoped FX evidence/source provenance without contacting the host.

Checks the separately completed read-only host audit, saved IDA checkpoint,
raw native gates and unchanged production source tokens/artifacts.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil

from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'gate', 'host', 'ida-checkpoint', 'out'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out/'tool.py')
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
              'limits': ['Source/evidence checkpoint; no new ABI execution, build, observer or audio proof.']}
    seen = set()
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    def retain(path):
        path = Path(path).resolve()
        if path not in seen:
            report['inputs'].append({'path': str(path), 'sha256': sha(path)}); seen.add(path)
        return path
    def read(path): return load(retain(path))
    def closure(gate, status):
        value = read(gate)
        check('gate '+str(gate), value['status'] == status and all(c['passed'] for c in value['checks']))
        for item in value['inputs']:
            check('retained gate input '+item['path'], sha(retain(item['path'])) == item['sha256'])
        return value
    def tokens(path, strip_diagnostic=False):
        value = without_comments(Path(path).read_text(encoding='utf-8-sig'))
        if strip_diagnostic:
            value, count = re.subn(r'^#define[ \t]+SV_DIAG_FX_SETTER_CLOSURE_TABLE[^\r\n]*', '', value, flags=re.M)
            check('only one new diagnostic closure macro', count == 1)
        return re.findall(r'\w+|[^\w\s]', value)
    try:
        live = read(a.live); gate = closure(a.gate, 'passed_raw_scoped_native_fx_setter_matrix')
        check('native matrix closed', live['status'] == 'passed_scoped_native_fx_setter_matrix' and
              live['restored'] is True and live['pending_remote_completion'] is False)
        check('gate covers supplied matrix', str(a.live.resolve()) in {i['path'] for i in gate['inputs']})
        closure(BATCH/'tree-admission-replay-v1/report.json', 'passed_raw_fixed_fx_tree_admission')
        closure(BATCH/'tree-setter-failure-replay-v2/report.json', 'confirmed_tool_counter_expectation_failure_and_restoration')
        host = read(a.host)
        check('exact terminal host audit', host['status'] == 'read_only_transport_passed' and
              host['before'] == host['after'] == live['identity'] and host['creation_filetime'] == live['creation_filetime'])
        status = json.loads(next(c['body'] for c in host['calls'] if c['method'] == 'session.status'))['result']
        check('host session inactive', status['active'] is False)
        modules = json.loads(host['module_observation']['stdout'])
        check('no leftover diagnostic modules', len(modules) == 2 and all(m['ModuleName'].lower() == 'dwmapi.dll' for m in modules))
        for item in host['fixture_files']+host['disk_files']:
            check('host audited file '+item['path'], sha(retain(item['path'])) == item['sha256'])
        checkpoint = read(a.ida_checkpoint)
        check('IDA saved/readback', checkpoint['saved'] is True and checkpoint['readback'] > 0 and sha(retain(checkpoint['idb'])) == checkpoint['sha256'])
        annotations = a.ida_checkpoint.parent/'annotations.json'
        check('IDA annotation identity', sha(retain(annotations)) == checkpoint['annotation_sha256'])
        before = BATCH/'ownership-before-v1'; manifest = read(before/'manifest.json')
        for item in manifest:
            path, old = ROOT/item['path'], before/item['path']
            check('before retained '+item['path'], sha(retain(old)) == item['sha256'])
            if item['path'].startswith(('sdk/backend/live/', 'sdk/include/')) and path.suffix in ('.c', '.cpp', '.h'):
                check('production execution tokens '+item['path'], tokens(path, path.name == 'sv_layout.h') == tokens(old))
            elif path.suffix in ('.a', '.dll') or item['path'] in ('adapter/build.bat', 'adapter/dwmapi.def'):
                check('product artifact/contract '+item['path'], sha(path) == item['sha256'])
        consumers = [path for directory in ('sdk/backend/live', 'adapter/src') for path in (ROOT/directory).rglob('*')
                     if path.suffix in ('.c', '.cpp', '.h') and path.name != 'sv_layout.h']
        for path in consumers:
            check('diagnostic macro unused in product '+str(path.relative_to(ROOT)), 'SV_DIAG_FX_SETTER_CLOSURE_TABLE' not in without_comments(path.read_text(encoding='utf-8-sig')))
        extra = ('adapter/tests/fx_input_tree.h', 'adapter/tests/probe_fx_write.h', 'adapter/tests/test_fx_input_tree.c',
                 'tools/probe_fx_setters.py', 'tools/verify_fx_setters.py', 'tools/build_fx_probe.py',
                 'tools/probe_track_removal_native.py', 'tools/probe_track_retention.py', 'tools/annotate_fx_setter_ida.py',
                 'tools/checkpoint_fx_setters.py', 'tools/audit_c_abi_ida.py',
                 'captures/revalidation-20261018/fx-setters-v1/review.md')
        paths = sorted({item['path'] for item in manifest} | set(extra))
        for relative in paths:
            path = ROOT/relative; target = out/'sources'/relative
            if path.suffix == '.py': ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(path, target)
            check('source snapshot '+relative, sha(path) == sha(target))
            report['sources'].append({'path': relative, 'sha256': sha(target)})
        (out/'manifest.json').write_text(json.dumps(report['sources'], indent=2)+'\n', encoding='utf-8')
        report['status'] = 'passed_scoped_fx_setter_provenance'
    except Exception as exc: report.update(status='failed', failure=repr(exc)); raise
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(report['sources'])}))


if __name__ == '__main__': main()
