"""Freeze the static attribute milestone without invoking a host ABI."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes())
def tokens(value): return re.findall(r'\w+|[^\w\s]', without_comments(value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'sources': [],
              'limits': ['Static selected schema/transaction sites and read-only transport only. Setter admission/live/undo/temporary states remain open.']}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    try:
        gate = load(BATCH / 'static-replay-v2/report.json')
        check('106 static checks closed', gate['status'] == 'passed_static_note_attribute_binding_schema_and_transaction_sites' and len(gate['checks']) == 106 and all(row['passed'] for row in gate['checks']))
        for row in gate['inputs']: check('input ' + row['path'], sha(Path(row['path'])) == row['sha256'])
        check('verifier unchanged since run', sha(ROOT / 'tools/verify_note_attributes_static.py') == sha(BATCH / 'static-replay-v2/tool.py'))
        index = load(BATCH / 'static-v2/index.json')
        check('extractor unchanged', sha(ROOT / 'tools/extract_note_attributes_ida.py') == index['tool_sha256'])
        previous = subprocess.run(['git', 'show', 'HEAD:sdk/backend/live/sv_layout.h'], capture_output=True, check=True).stdout.decode('utf-8')
        current = (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        check('layout tokens unchanged from HEAD', tokens(previous) == tokens(current))
        built = load(ROOT / 'captures/revalidation-20261018/group-scale-v1/build-v1/report.json')
        for row in built['outputs']: check('product output unchanged', sha(ROOT / row['path']) == row['sha256'])
        host = load(BATCH / 'host-after-static-v1.json')
        check('transport exact owner terminal', host['status'] == 'read_only_transport_passed' and host['before'] == host['after'] and
              host['after']['pid'] == 66412 and host['creation_filetime'] == 134368673029754368)
        check('only session/ping bookkeeping', [row['method'] for row in host['calls']] == ['session.status', 'bridge.ping'])
        check('inactive', json.loads(host['calls'][0]['body'])['result']['active'] is False)
        for row in host['fixture_files'] + host['disk_files']: check('host disk unchanged', sha(Path(row['path'])) == row['sha256'])
        notes = load(BATCH / 'ida-static-v1/checkpoint.json')
        check('IDA saved/two comments read back', notes['status'] == 'saved_and_readback_passed' and notes['readback'] == 2 and
              sha(Path(notes['idb_path'])) == notes['idb_sha256'] and sha(BATCH / 'ida-static-v1/annotations.json') == notes['notes_sha256'])
        for relative in ('sdk/backend/live/sv_layout.h', 'tools/extract_note_attributes_ida.py', 'tools/verify_note_attributes_static.py',
                         'tools/annotate_note_attributes_ida.py', 'tools/checkpoint_note_attributes.py',
                         'docs/NOTE_ATTRIBUTES_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md'):
            target = out / 'sources' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
            report['sources'].append({'path': relative, 'sha256': sha(target)})
        for path in sorted(BATCH.rglob('*')):
            if path.is_file() and not path.is_relative_to(out): report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        report['status'] = 'passed_static_note_attribute_milestone_checkpoint'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(report['sources'])}))


if __name__ == '__main__': main()
