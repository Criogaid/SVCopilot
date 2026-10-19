"""Freeze the completed inline-signature milestone without host operations."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
              'limits': ['Scoped signature/normal read/Note factory milestone; full ABI and CRUD objective remains open.',
                         'Lexical inventory is not a C parser or complete decimal-offset/dataflow proof.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        assert passed, label

    def retain(path):
        path = Path(path).resolve()
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def read(path): return json.loads(retain(path).read_bytes())

    def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(path.read_text(encoding='utf-8-sig')))

    try:
        for relative, status in (
            ('static-replay-v3/report.json', 'passed_selected_static_signatures_and_layout_owners'),
            ('build-v2/report.json', 'passed_sdk_and_adapter_builds_sources_frozen'),
            ('build-replay-v1/report.json', 'passed_sdk_member_and_adapter_boundary_provenance'),
            ('factory-replay-v1/report.json', 'passed_actual_c_factory_unwrap_and_restoration'),
            ('postlive-host-v1.json', 'read_only_transport_passed')):
            value = read(BATCH / relative)
            check('closed ' + relative, value['status'] == status)
            for row in value.get('checks', []): check(relative + ' ' + row['label'], row['passed'])
        reads = read(ROOT / 'captures/revalidation-20261018/playback-v1/inline-signatures-read-replay-v1/report.json')
        check('independent full reads closed', reads['status'] == 'passed_raw_playback_read_replay' and
              len(reads['checks']) == 41694 and all(row['passed'] for row in reads['checks']))
        inventory = read(BATCH / 'layout-inventory-v3/inventory.json')
        for row in inventory['source_files']:
            check('inventory current ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        sites = inventory['function_pointer_sites_lexical']
        layout_sites = [row for row in sites if row['path'].endswith('/sv_layout.h')]
        outside = [row for row in sites if not row['path'].endswith('/sv_layout.h')]
        check('51 lexical sites =46 layout +5 adapter OS/callbacks', len(sites) == 51 and len(layout_sites) == 46 and
              len(outside) == 5 and all(row['path'] == 'adapter/src/main.c' for row in outside))
        report['remaining_adapter_sites'] = outside
        check('NTAPI type now counted', any('SvNativeCriticalSectionFn' in row['code'] for row in layout_sites))
        check('no raw VAs outside layout/catalogue scanned scope', not inventory['numeric_host_addresses_outside_owner'])
        check('no inside-function VAs', len(inventory['va_classifications']) == 163 and
              all(row['classification'] != 'inside_function' and row.get('bytes_equal_flat_rva', True) for row in inventory['va_classifications']))
        build = read(BATCH / 'build-v2/report.json')
        for row in build['sources']:
            if row['path'].startswith(('sdk/', 'adapter/')):
                check('compiled product/test tokens ' + row['path'], tokens(ROOT / row['path']) == tokens(BATCH / 'build-v2/sources' / row['path']))
        for row in build['outputs']: check('product artifact ' + row['path'], sha(ROOT / row['path']) == row['sha256'])
        checkpoint = read(BATCH / 'ida-signatures-v1/checkpoint.json')
        check('four notes saved/readback', checkpoint['status'] == 'saved_and_readback_passed' and checkpoint['readback'] == 4 and
              sha(retain(checkpoint['idb_path'])) == checkpoint['idb_sha256'])
        check('annotation checkpoint identity', sha(retain(BATCH / 'ida-signatures-v1/annotations.json')) == checkpoint['notes_sha256'])
        host = read(BATCH / 'postlive-host-v1.json')
        check('final exact owned identity', host['before'] == host['after'] and host['after']['pid'] == 21328 and host['creation_filetime'] == 134368656666765123)
        for item in host['fixture_files'] + host['disk_files']: check('retained host file ' + item['path'], sha(retain(item['path'])) == item['sha256'])
        paths = {row['path'] for row in inventory['source_files']}
        paths.update(('sdk/tests/test_voice_arguments.c', 'tools/audit_c_abi_ida.py', 'tools/probe_note_collection_setters.py',
                      'tools/build_inline_signature_milestone.py', 'tools/verify_inline_signature_static.py',
                      'tools/verify_inline_signature_build.py', 'tools/verify_inline_signature_live.py',
                      'tools/annotate_inline_signature_live_ida.py', 'tools/checkpoint_inline_signatures.py',
                      'docs/INLINE_SIGNATURE_REVALIDATION.md', 'docs/C_ABI_REVALIDATION.md', 'docs/REVALIDATION.md', 'docs/SESSION_STATE.md'))
        for relative in sorted(paths):
            target = out / 'sources' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
            report['sources'].append({'path': relative, 'sha256': sha(target)})
        (out / 'manifest.json').write_text(json.dumps(report['sources'], indent=2) + '\n', encoding='utf-8')
        report['status'] = 'passed_inline_signature_milestone_checkpoint'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(report['sources'])}))


if __name__ == '__main__': main()
