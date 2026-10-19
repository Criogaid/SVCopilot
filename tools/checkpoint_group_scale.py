"""Freeze the scoped scale read milestone; no live host operations."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from audit_c_abi_ida import without_comments
from generate_thunk_catalogue import render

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
    report = {'status': 'incomplete', 'checks': [], 'sources': [], 'evidence': [],
              'limits': ['15 type enums at root C, no public typed C scale getter, no setter/undo or arbitrary temporary state proof.',
                         'Frozen build/evidence snapshots preserve provenance; unrelated historical workspace assertions are not newly endorsed.']}

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label

    try:
        for name, status in (
            ('static-replay-v3/report.json', 'passed_static_group_scale_binding_and_schema'),
            ('build-v1/report.json', 'passed_sdk_and_adapter_builds_sources_frozen'),
            ('build-replay-v2/report.json', 'passed'),
            ('load-failure-resolution-v2/report.json', 'passed_terminal_failed_load_no_remote_run'),
            ('read-live-v2/report.json', 'passed'),
            ('read-replay-v1/report.json', 'passed_raw_scale_reads_and_restoration'),
            ('postlive-host-v1.json', 'read_only_transport_passed'),
            ('ida-scale-v1/checkpoint.json', 'saved_and_readback_passed')):
            value = load(BATCH / name)
            check('closed ' + name, value['status'] == status)
            if isinstance(value.get('checks'), list):
                check('all checks ' + name, all(row['passed'] for row in value['checks']))
            for row in value.get('inputs', []): check('input hash ' + row['path'], sha(Path(row['path'])) == row['sha256'])
        live = load(BATCH / 'read-live-v2/report.json')
        replay = load(BATCH / 'read-replay-v1/report.json')
        check('140 official reads /5 native steps closed', live['pending_remote_completion'] is False and live['restored'] is True and
              live['counts'] == {'scale_reads': 140, 'native_steps': 5} and replay['scale_reads'] == 140 and replay['native_steps'] == 5 and replay['checks'] == 100622)
        failed_path = BATCH / 'read-live-v1/report.json'
        failed = load(failed_path)
        resolution = load(BATCH / 'load-failure-resolution-v2/report.json')
        check('original failure remains failed', failed['status'] == 'failed' and failed['pending_remote_completion'] is True)
        check('failed load separately resolved', resolution['failed_report_sha256'] == sha(failed_path) and resolution['resolved_pending_remote_completion'] is False)
        build = load(BATCH / 'build-v1/report.json')
        for row in build['commands']:
            check('build log ' + row['log'], row['exit'] == 0 and sha(Path(row['log'])) == row['log_sha256'])
        product_paths = set()
        for row in build['sources']:
            frozen = BATCH / 'build-v1/sources' / row['path']
            check('frozen build source ' + row['path'], sha(frozen) == row['sha256'])
            if row['path'].startswith(('sdk/', 'adapter/')):
                check('built/current token equivalence ' + row['path'], tokens(ROOT / row['path']) == tokens(frozen))
                if row['path'].startswith(('sdk/backend/live/', 'sdk/core/', 'sdk/include/', 'adapter/src/')):
                    product_paths.add(row['path'])
        for row in build['outputs']:
            check('current output hash ' + row['path'], sha(ROOT / row['path']) == sha(BATCH / 'build-v1/outputs' / row['path']) == row['sha256'])
        helper = load(BATCH / 'native-build-v1/report.json')
        check('helper read-only features', helper['status'] == 'passed' and helper['features'] == [])
        for row in helper['sources']:
            check('helper frozen source', sha(Path(row['snapshot'])) == row['sha256'])
            check('helper/current tokens', tokens(ROOT / row['path']) == tokens(Path(row['snapshot'])))
        for row in helper['outputs']: check('helper artifact', sha(Path(row['path'])) == row['sha256'])
        maps = {key: load(ROOT / ('captures/thunk-' + key + '.json')) for key in ('tables', 'arities', 'returns')}
        generated = (ROOT / 'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
        check('generated catalogue exact reproduction', render(maps['tables'], maps['arities'], maps['returns']) == generated)
        check('only getter admitted', len(maps['tables']) == 372 and maps['arities']['NoteGroup.getScale'] == 0 and
              'NoteGroup.getScale' not in maps['returns'] and 'NoteGroup.setScale' not in maps['tables'])
        previous = subprocess.run(['git', 'show', 'HEAD:sdk/backend/live/sv_layout.h'], capture_output=True, check=True).stdout.decode('utf-8')
        macros = lambda text: dict(re.findall(r'^#define\s+(SV_\w+)\s+([^\r\n/]+)', without_comments(text), re.M))
        old, new = macros(previous), macros((ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        check('only two field macros added; old values preserved', set(new) - set(old) == {'SV_GROUP_FIELD_SCALE_TYPE', 'SV_GROUP_FIELD_SCALE_ROOT'} and
              all(new[key].strip() == value.strip() for key, value in old.items()))
        host = load(BATCH / 'postlive-host-v1.json')
        same_identity = host['before'] == host['after'] == live['identity']
        check('final exact identity', same_identity and host['after']['pid'] == 66412 and host['creation_filetime'] == live['creation_filetime'] == 134368673029754368)
        check('final inactive', json.loads(host['calls'][0]['body'])['result']['active'] is False)
        for row in host['fixture_files'] + host['disk_files']: check('host disk ' + row['path'], sha(Path(row['path'])) == row['sha256'])
        notes = load(BATCH / 'ida-scale-v1/checkpoint.json')
        check('five IDA notes saved and read back', notes['readback'] == 5 and sha(Path(notes['idb_path'])) == notes['idb_sha256'] and
              sha(BATCH / 'ida-scale-v1/annotations.json') == notes['notes_sha256'])
        paths = product_paths | {'adapter/tests/probe_track_removal_native.c', 'tools/verify_group_scale_static.py',
            'tools/verify_group_scale_build.py', 'tools/verify_group_scale_load_failure.py', 'tools/probe_group_scale_reads.py',
            'tools/verify_group_scale_reads.py', 'tools/annotate_group_scale_ida.py', 'tools/checkpoint_group_scale.py',
            'tools/probe_track_removal_native.py', 'tools/probe_track_retention.py', 'tools/revalidate_live_readonly.py',
            'tools/annotate_lock_imports_ida.py', 'tools/generate_thunk_catalogue.py', 'tools/extract_structured_bindings_ida.py',
            'tools/build_inline_signature_milestone.py', 'tools/build_track_removal_probe.py', 'tools/deploy_abi_read_fixes.py',
            'docs/GROUP_SCALE_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md', 'captures/thunk-tables.json',
            'captures/thunk-arities.json', 'captures/thunk-returns.json'}
        for relative in sorted(paths):
            source = ROOT / relative
            check('source exists ' + relative, source.is_file())
            target = out / 'sources' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            report['sources'].append({'path': relative, 'sha256': sha(target)})
        for path in sorted(BATCH.rglob('*')):
            if path.is_file() and not path.is_relative_to(out):
                report['evidence'].append({'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})
        report['status'] = 'passed_group_scale_read_milestone_checkpoint'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(report['sources'])}))


if __name__ == '__main__': main()
