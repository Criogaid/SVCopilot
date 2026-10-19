"""Freeze root-read evidence and prove the product is unchanged apart from comments."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-roots-v1'
PREVIOUS = ROOT / 'captures/revalidation-20261018/group-scale-v1'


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
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
              'limits': ['12 roots with mixed15 types, not all180 pairs, aliases/invalid roots, setters/undo or temporary edits.']}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    def read(path):
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return load(path)
    try:
        for name, status in (
            ('static-replay-v1/report.json', 'passed_static_root_initialization_and_mapping'),
            ('read-live-v1/report.json', 'passed'), ('read-replay-v1/report.json', 'passed_raw_scale_reads_and_restoration'),
            ('preflight-host-v1.json', 'read_only_transport_passed'), ('postlive-host-v1.json', 'read_only_transport_passed'),
            ('ida-roots-v1/checkpoint.json', 'saved_and_readback_passed')):
            value = read(BATCH / name)
            check('closed ' + name, value['status'] == status)
            if isinstance(value.get('checks'), list): check('all checks ' + name, all(row['passed'] for row in value['checks']))
            for row in value.get('inputs', []): check('input unchanged ' + row['path'], sha(Path(row['path'])) == row['sha256'])
        static = load(BATCH / 'static-replay-v1/report.json')
        check('194 static checks', len(static['checks']) == 194 and len(static['root_names']) == 12)
        live, replay = load(BATCH / 'read-live-v1/report.json'), load(BATCH / 'read-replay-v1/report.json')
        check('terminal restored roots matrix', live['matrix'] == 'roots' and live['restored'] is True and live['pending_remote_completion'] is False and
              live['counts'] == {'scale_reads': 140, 'native_steps': 5})
        check('independent root coverage', replay['checks'] == 100790 and replay['observed_roots'] == list(range(12)))
        for row in live['steps']:
            for kind in ('request', 'output'): check('native raw digest', sha(Path(row[kind])) == row[kind + '_sha256'])
        check('live controller source unchanged', sha(ROOT / 'tools/probe_group_scale_reads.py') == sha(BATCH / 'read-live-v1/tool.py'))
        check('replay source unchanged', sha(ROOT / 'tools/verify_group_scale_reads.py') == sha(BATCH / 'read-replay-v1/tool.py'))
        build = read(PREVIOUS / 'build-v1/report.json')
        check('prior build completed', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen')
        for row in build['sources']:
            if row['path'].startswith(('sdk/', 'adapter/')):
                frozen = PREVIOUS / 'build-v1/sources' / row['path']
                check('frozen product source ' + row['path'], sha(frozen) == row['sha256'])
                check('unchanged compiled product tokens ' + row['path'], tokens(ROOT / row['path']) == tokens(frozen))
        for row in build['outputs']: check('unchanged product output ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        helper = read(PREVIOUS / 'native-build-v1/report.json')
        check('same helper without mutation features', helper['status'] == 'passed' and helper['features'] == [])
        for row in helper['sources']:
            check('frozen helper source', sha(Path(row['snapshot'])) == row['sha256'])
            check('helper token equivalence', tokens(ROOT / row['path']) == tokens(Path(row['snapshot'])))
        for row in helper['outputs']: check('helper unchanged', sha(Path(row['path'])) == row['sha256'])
        host = load(BATCH / 'postlive-host-v1.json')
        check('same exact owned process', host['before'] == host['after'] == live['identity'] and
              host['creation_filetime'] == live['creation_filetime'] == 134368673029754368 and host['after']['pid'] == 66412)
        check('final session inactive', json.loads(host['calls'][0]['body'])['result']['active'] is False)
        for row in host['fixture_files'] + host['disk_files']: check('retained file ' + row['path'], sha(Path(row['path'])) == row['sha256'])
        notes = load(BATCH / 'ida-roots-v1/checkpoint.json')
        check('four IDA annotations saved/readback', notes['readback'] == 4 and sha(Path(notes['idb_path'])) == notes['idb_sha256'] and
              sha(BATCH / 'ida-roots-v1/annotations.json') == notes['notes_sha256'])
        paths = ['sdk/backend/live/sv_layout.h', 'adapter/tests/probe_track_removal_native.c',
                 'tools/probe_group_scale_reads.py', 'tools/verify_group_scale_reads.py', 'tools/extract_group_roots_ida.py',
                 'tools/verify_group_roots_static.py', 'tools/annotate_group_roots_ida.py', 'tools/checkpoint_group_roots.py',
                 'docs/GROUP_SCALE_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md']
        for relative in paths:
            target = out / 'sources' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
            report['sources'].append({'path': relative, 'sha256': sha(target)})
        for path in sorted(BATCH.rglob('*')):
            if path.is_file() and not path.is_relative_to(out): report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        report['status'] = 'passed_group_roots_milestone_checkpoint'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(report['sources'])}))


if __name__ == '__main__': main()
