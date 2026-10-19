"""Replay bounded registry-source evidence; never calls the host or reads its session cache."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-registry-source-v1'
ADDED = {'SV_VA_VOICE_DB_REFRESH_NOTIFY': '0x140718420ULL',
         'SV_VA_PRODUCT_SESSION_RESTORE': '0x140AF55F0ULL',
         'SV_VA_PRODUCT_SESSION_DATE': '0x140AF2640ULL',
         'SV_VA_PRODUCT_REGISTRY_TIMER': '0x140AE6C80ULL'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sources', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'complete_inventory_verified': False,
              'limits': ['Static instructions and provenance, no new live ABI or element coverage.',
                         'Cause of empty host registry remains unproven; no session/cache/native methods invoked.']}
    def sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):
        return json.loads(Path(path).read_bytes())
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    try:
        raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative input', hashlib.sha256(raw).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        bodies = {}
        for folder in ('source-static-v1', 'callbacks-static-v1', 'state-static-v1'):
            index = load(BATCH / folder / 'index.json')
            check('input identity ' + folder, index['input_sha256'] == hashlib.sha256(raw).hexdigest())
            for item in index['functions']:
                row = load(BATCH / folder / (item['label'] + '.json'))
                start, end = int(row['va'], 16), int(row['end_va'], 16)
                check('whole function ' + row['label'], row['bytes_hex'] == raw[start-0x140000000:end-0x140000000].hex())
                bodies[row['label']] = row
            for table in index['tables']:
                va = int(table['va'], 16); body = bytes.fromhex(table['bytes_hex'])
                check('raw table window ' + folder + '/' + table['va'], body == raw[va-0x140000000:va-0x140000000+len(body)])
        check('ten distinct static functions', len(bodies) == 10 and len({row['va'] for row in bodies.values()}) == 10)
        def bytes_at(va, expected, label):
            check(label, raw[va-0x140000000:va-0x140000000+len(expected)] == expected)
        def branch(va, opcode, target, label):
            body = raw[va-0x140000000:va-0x140000000+5]
            check(label, len(body) == 5 and body[0] == opcode and va+5+struct.unpack('<i', body[1:])[0] == target)
        bytes_at(0x140718420, bytes.fromhex('4883c1f8'), 'secondary this subtract8')
        branch(0x140718424, 0xE9, 0x140AA6FE0, 'notification tail-jump refresh')
        for site, value in ((0x14158F170,0x140718420),(0x141592E88,0x140AE6C80)):
            bytes_at(site, struct.pack('<Q', value), 'callback table pointer ' + hex(site))
        bytes_at(0x140AFCB74, bytes.fromhex('4d8d86a8000000498d5630498d4e68'), 'ctor supplies product output A8 and session outputs30/68')
        branch(0x140AFCB83,0xE8,0x140AF55F0,'ctor restores optional product records')
        bytes_at(0x140AE6CDF,bytes.fromhex('488d5730488d4f684533c0'),'timer session restore has NULL product output')
        for site,target in ((0x140AE6CEA,0x140AF55F0),(0x140AE6CF8,0x140AF2640),
                            (0x140AE6D27,0x140AE5E00),(0x140AE6D79,0x140AE1570),
                            (0x140AF5637,0x140A8CCD0),(0x140AF5C95,0x140AF5E80),(0x140AF5CC7,0x140717550)):
            branch(site,0xE8,target,'direct call ' + hex(site))
        bytes_at(0x140AF2653,bytes.fromhex('488b4130803800'),'session String empty gate')
        bytes_at(0x140AF2675,bytes.fromhex('488b5940'),'session timestamp field40')
        bytes_at(0x140AF267E,bytes.fromhex('4881c3a015ffff'),'session threshold minus60000')
        bytes_at(0x140AF26A3,bytes.fromhex('0f9fc0'),'session predicate signed greater')
        for name in ('productSessionRefreshRequest', 'productRegistryStateStep'):
            check('partial analysis explicitly labeled ' + name, name in bodies)
        before = BATCH / 'before-v1'
        for item in load(before / 'manifest.json'):
            check('preserved baseline ' + item['path'], sha(before/item['path']) == item['sha256'])
            relative = Path(item['path'])
            if relative.suffix in ('.dll','.a'):
                check('product build unchanged ' + item['path'], sha(ROOT/relative) == item['sha256'])
            elif relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                current, old = without_comments((ROOT/relative).read_text(encoding='utf-8')), without_comments((before/relative).read_text(encoding='utf-8'))
                if relative.name == 'sv_layout.h':
                    def macros(text):
                        return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', text, re.M))
                    prior, latest = macros(old), macros(current)
                    check('367 prior macro values preserved',len(prior) == 367 and all(latest.get(k) == v for k,v in prior.items()))
                    check('four scoped additions',len(latest) == 371 and {k: v.strip() for k,v in latest.items() if k not in prior} == ADDED)
                    for key in ADDED:
                        current = re.sub(r'^#define[ \t]+'+key+r'[^\r\n]*', '', current, flags=re.M)
                check('product tokens unchanged ' + item['path'],re.findall(r'\S', current) == re.findall(r'\S', old))
        for folder in (ROOT/'sdk/backend/live',ROOT/'adapter/src'):
            for path in folder.iterdir():
                if path.name == 'sv_layout.h' or path.suffix not in ('.c','.cpp','.h'):continue
                code = without_comments(path.read_text(encoding='utf-8'))
                check('new addresses unused in product ' + path.name,not any(re.search(r'\b'+key+r'\b',code) for key in ADDED))
        cp = load(BATCH/'ida-checkpoint-v1.json')
        check('saved IDA10 readback',cp['status'] == 'saved_and_readback_passed' and cp['readback_count'] == 10 and sha(cp['idb_path']) == cp['idb_sha256'] and sha(cp['notes_path']) == cp['notes_sha256'])
        notes = load(cp['notes_path'])['rows']
        for row in notes:
            check('annotation evidence ' + row['va'],sha(row['evidence']) == row['evidence_sha256'] and row['before'] in row['after'] and 'STATIC' in row['after'])
        if args.sources:
            for item in load(args.sources/'manifest.json'):
                check('final source ' + item['path'],sha(args.sources/item['path']) == sha(ROOT/item['path']) == item['sha256'])
        report.update(status='passed_static_inventory_unresolved',functions=10,layout_macros=371)
    except Exception as exc:
        report.update(status='failed',failure=repr(exc))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))


if __name__ == '__main__':
    main()
