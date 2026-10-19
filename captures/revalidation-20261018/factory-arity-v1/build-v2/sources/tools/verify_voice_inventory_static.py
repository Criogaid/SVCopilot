"""Replay bounded static inventory evidence; no live calls or IDB changes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-inventory-v1'
ADDED = {
    'SV_VA_VOICE_SELECTED_REFS': '0x140D7CA30ULL',
    'SV_VA_VOICE_DB_MANAGER_GET': '0x1407069B0ULL',
    'SV_VA_VOICE_DB_MANAGER_SLOT': '0x14191CC38ULL',
    'SV_VA_VOICE_DB_LOOKUP_VERSION': '0x140AB0C50ULL',
    'SV_VA_VOICE_DB_LOOKUP_DESC': '0x14070AFD0ULL',
    'SV_VA_VOICE_DB_MANAGER_REFRESH': '0x140AA6FE0ULL',
    'SV_VA_VOICE_DB_MERGED_RECORDS': '0x140AFBE10ULL',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sources', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):
        raise ValueError('Use NEW batch output')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'functions': [],
              'limits': ['Static byte/layout/consumer verification only; no installed/activated live inventory proof.']}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value:
            raise AssertionError(label)
    def sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):
        return json.loads(Path(path).read_text(encoding='utf-8'))
    def macros(path):
        return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(Path(path).read_text(encoding='utf-8')), re.M))
    def tokens(path):
        text = without_comments(Path(path).read_text(encoding='utf-8'))
        for name in ADDED:
            text = re.sub(r'^#define[ \t]+' + name + r'[ \t]+[^\r\n]*', '', text, flags=re.M)
        return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S', text)
    try:
        image = ROOT / 'captures/synthv-unpacked-fixed.exe'
        raw = image.read_bytes()
        check('authoritative input', sha(image) == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for folder in ('picker-static-v1', 'manager-static-v1', 'manager-static-v2', 'records-static-v1'):
            index = load(BATCH / folder / 'index.json')
            check(folder + ' input identity', index['input_sha256'] == sha(image))
            for row in index['functions']:
                evidence = load(BATCH / folder / (row['label'] + '.json'))
                start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
                check(folder + '/' + row['label'] + ' complete bytes', evidence['bytes_hex'] == raw[start-0x140000000:end-0x140000000].hex())
                report['functions'].append({'va': evidence['va'], 'path': str(BATCH / folder / (row['label'] + '.json'))})
        check('19 unique static functions', len(report['functions']) == len({row['va'] for row in report['functions']}) == 19)
        # Independently encoded x64 anchors, not IDA labels or types.
        for ea, expected in ((0x140D7CA62, '488b81b8080000'), (0x140D7CA6E, '488bb838010000'),
                             (0x140D7CA75, '48638044010000')):
            data = bytes.fromhex(expected)
            check(hex(ea) + ' selected Ref source anchor', raw[ea-0x140000000:ea-0x140000000+len(data)] == data)
        before = BATCH / 'before-v1'
        for item in load(before / 'manifest.json'):
            source = before / item['path']
            check('preserved baseline ' + item['path'], sha(source) == item['sha256'])
            relative = Path(item['path'])
            if relative.suffix in ('.dll', '.a'):
                check('product unchanged ' + item['path'], sha(ROOT / relative) == item['sha256'])
            elif relative.parts[0] in ('sdk', 'adapter') and 'tests' not in relative.parts and relative.suffix in ('.c', '.cpp', '.h', '.bat', '.def'):
                check('only comments and unused constants ' + item['path'], tokens(source) == tokens(ROOT / relative))
        old, new = macros(before / 'sdk/backend/live/sv_layout.h'), macros(ROOT / 'sdk/backend/live/sv_layout.h')
        check('326 existing macros preserved', len(old) == 326 and all(new.get(k, '').strip() == v.strip() for k, v in old.items()))
        check('seven explicit static-only additions', {k: v.strip() for k, v in new.items() if k not in old} == ADDED)
        report['layout'] = {'before': len(old), 'after': len(new)}
        for root in (ROOT / 'sdk/backend/live', ROOT / 'adapter/src'):
            for path in root.glob('*'):
                if path.suffix not in ('.c', '.cpp', '.h') or path.name == 'sv_layout.h':
                    continue
                code = without_comments(path.read_text(encoding='utf-8'))
                check('no new runtime consumer ' + path.name, not any(re.search(r'\b' + k + r'\b', code) for k in ADDED))
        checkpoint = load(BATCH / 'ida-checkpoint-v1.json')
        check('saved IDA7 readback', checkpoint['status'] == 'saved_and_readback_passed' and checkpoint['readback_count'] == 7 and sha(checkpoint['idb_path']) == checkpoint['idb_sha256'] and sha(checkpoint['notes_path']) == checkpoint['notes_sha256'])
        for row in load(checkpoint['notes_path'])['rows']:
            check('annotated evidence identity ' + row['va'], sha(row['evidence']) == row['evidence_sha256'])
        proof = load(BATCH / 'build-equivalence-v1/report.json')
        check('three actual objects unchanged', proof['status'] == 'passed' and len(proof['objects']) == 3 and all(row['equal'] and sha(row['archive']) == row['archive_sha256'] and sha(row['member']) == row['built_sha256'] and sha(row['source']) == row['sha256'] for row in proof['objects']))
        if args.sources:
            for item in load(args.sources / 'manifest.json'):
                check('final source ' + item['path'], sha(args.sources / item['path']) == sha(ROOT / item['path']) == item['sha256'])
        report['status'] = 'passed'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'functions': len(report['functions'])}))


if __name__ == '__main__':
    main()
