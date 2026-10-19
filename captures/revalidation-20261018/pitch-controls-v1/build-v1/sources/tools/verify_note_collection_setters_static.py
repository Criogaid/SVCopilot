"""Replay saved Note collection ABI admission against the flat-RVA image.

This verifies static evidence and preservation of the pre-existing worktree;
it does not admit the still-unfixed public C mutation path for live testing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-collection-setters-v1'
BASE = 0x140000000


def verify(output, frozen=None):
    output = Path(output).resolve()
    if output.exists() or not output.is_relative_to(BATCH):
        raise ValueError('Use a NEW report directory below this batch')
    output.mkdir(parents=True)
    checks, inputs = [], []

    def check(label, condition):
        checks.append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    def read(path):
        data = path.read_bytes()
        inputs.append({'path': path.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(data).hexdigest()})
        return data

    report = {'status': 'running', 'checks': checks, 'inputs': inputs,
              'limits': ['Static evidence and unchanged implementation only; no new C live setter/factory, GUI, pending, undo or ownership proof.']}
    try:
        image = read(ROOT / 'captures/synthv-unpacked-fixed.exe')
        digest = hashlib.sha256(image).hexdigest()
        check('authoritative input SHA256', digest == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        rows = {}
        functions = 0
        tables = 0
        for phase in range(1, 8):
            directory = BATCH / f'static-v{phase}'
            index = json.loads(read(directory / 'index.json'))
            check(f'phase{phase} input', index['input_sha256'] == digest)
            check(f'phase{phase} database', Path(index['idb_path']).resolve() == ROOT / 'captures/synthv-unpacked-fixed.exe.i64')
            for item in index['functions']:
                row = json.loads(read(directory / (item['label'] + '.json')))
                va, end = int(row['va'], 16), int(row['end_va'], 16)
                check(f"{phase}/{row['label']} full bytes", bytes.fromhex(row['bytes_hex']) == image[va-BASE:end-BASE])
                check(f"{phase}/{row['label']} row identity", row['va'] == item['va'] and row['label'] == item['label'])
                rows[row['label']] = row
                functions += 1
            for item in index['tables']:
                va = int(item['va'], 16)
                raw = bytes.fromhex(item['bytes_hex'])
                check(f'phase{phase} table{va:x} bytes', raw == image[va-BASE:va-BASE+len(raw)])
                check(f'phase{phase} table{va:x} slots', [hex(int.from_bytes(raw[i:i+8], 'little')) for i in range(0, len(raw), 8)] == item['slots'])
                tables += 1
        check('33 full function ranges', functions == 33)
        check('seven captured table ranges', tables == 7)

        def qword(ea):
            return int.from_bytes(image[ea-BASE:ea-BASE+8], 'little')

        def direct_call(ea, target):
            start = ea-BASE
            check(f'{ea:x} direct E8 opcode', image[start] == 0xe8)
            check(f'{ea:x} target{target:x}', ea+5+int.from_bytes(image[start+1:start+5], 'little', signed=True) == target)

        for table, closure, site, body in ((0x14159C0A0, 0x140B8CCD0, 0x140B8CCDD, 0x140BB0CE0),
                                          (0x14159A7A0, 0x140B8CD80, 0x140B8CD8D, 0x140BB0A40)):
            check(f'{table:x} closure slot2', qword(table+16) == closure)
            check(f'{closure:x} closure+8 adjustment', bytes.fromhex('4883c108') in image[closure-BASE:closure-BASE+16])
            direct_call(site, body)
        registration = json.loads(read(BATCH / 'registrations-v1/registrations.json'))
        check('registration input', registration['input_sha256'] == digest)
        for name, table, body in (('addNote', 0x14159C0A0, 'addNoteBody'), ('removeNote', 0x14159A7A0, 'removeNoteBody')):
            item = registration['methods']['NoteGroup.' + name]
            check(name + ' registration mapping', int(item['table'], 16) == table and item['body'] == rows[body]['va'] and item['arity'] == 1)
            check(name + ' registration body bytes', item['body_hex'] == rows[body]['bytes_hex'])
            for field in ('table_site', 'name_site'):
                site = int(item[field], 16)
                raw = image[site-BASE:site-BASE+7]
                # Register allocation differs between table/name LEAs. Both
                # are RIP-relative LEA with 32-bit displacement.
                check(name + ' ' + field + ' LEA', raw[0] == 0x48 and raw[1] == 0x8d and raw[2] & 0xc7 == 0x05)
                target = site+7+int.from_bytes(raw[3:7], 'little', signed=True)
                check(name + ' ' + field + ' target', target == table if field == 'table_site' else image[target-BASE:target-BASE+len(name)+1] == name.encode()+b'\0')
            direct_call(int(item['factory_call'], 16), 0x140F360E0)
        for site, target in ((0x140BB108E, 0x140C12840), (0x140BB0B7E, 0x140C12660),
                             (0x140C12885, 0x140774E40), (0x140C12891, 0x140774CD0),
                             (0x140C1296F, 0x140773750), (0x140C126A3, 0x140773750),
                             (0x140C1270A, 0x1407757D0), (0x1407737D3, 0x140BEACD0),
                             (0x1407737F4, 0x140BE9440)):
            direct_call(site, target)

        def instruction(label, expression):
            text = '\n'.join(x['text'].split(';')[0].lower() for x in rows[label]['instructions'])
            check(label + ' instruction ' + expression, re.search(expression, text) is not None)

        for label, expression in (
            ('addNoteBody', r'cmp\s+r14d, 1'),
            ('addNoteBody', r'call\s+rdx'),
            ('addNoteBody', r'mov\s+r9b, 1'),
            ('addNoteBody', r'mov\s+r8d, 0ffffffffh'),
            ('addNoteBody', r'mov\s+\[rsi\+8\], ecx'),
            ('removeNoteBody', r'cmp\s+ebx, r12d'),
            ('removeNoteBody', r'mov\s+r8b, 1'),
            ('addCore', r'movzx\s+r12d, r9b'),
            ('addCore', r'mov\s+\[rsi\], r15'),
            ('addCore', r'test\s+ebp, ebp'),
            ('addCore', r'mov\s+ecx, 188h'),
            ('addCore', r'mov\s+eax, ebp'),
            ('removeCore', r'movsxd\s+rsi, edx'),
            ('removeCore', r'test\s+r8b, r8b'),
            ('removeCore', r'mov\s+ecx, 188h'),
            ('removeCore', r'mov\s+edx, ebp'),
            ('removeCore', r'call\s+qword ptr \[rax\]'),
            ('pointCollectionActionCtor', r'mov\s+byte ptr \[rsi\+40h\], 1'),
            ('pointCollectionActionCtor', r'mov\s+\[rsi\+48h\], r14d'),
            ('pointCollectionActionCtor', r'mov\s+\[rsi\+4ch\], bl'),
            ('pointCollectionActionCtor', r'lea\s+rbx, \[rsi\+50h\]'),
            ('actionUndo', r'jmp\s+qword ptr \[rax\+38h\]'),
            ('actionRedo', r'jmp\s+qword ptr \[rax\+40h\]'),
            ('actionInsert', r'mov\s+ecx, 138h'),
            ('noteDetached', r'cmp\s+qword ptr \[rcx\+28h\], 0'),
            ('noteSetParent', r'mov\s+\[rcx\+28h\], rdx'),
            ('sortedIndex', r'call\s+qword ptr \[rax\+8\]'),
            ('sortedIndex', r'call\s+qword ptr \[rax\+10h\]'),
            ('handleBaseDtor', r'cmp\s+dword ptr \[rax\+8\], 1'),
            ('handleBaseDtor', r'cmp\s+dword ptr \[rax\+8\], 2'),
        ):
            instruction(label, expression)
        for slot, value in ((1, 0x140D9A530), (2, 0x14076DBF0), (6, 0x14076DC10),
                            (7, 0x140C15E80), (8, 0x140C15DD0)):
            check(f'action slot{slot}', qword(0x14159DAF0+8*slot) == value)
        check('NUMBER output tag is distinct from VOID', qword(0x1415C0F80) != qword(0x1415C0CC0))

        before = BATCH / 'before-v1'
        for rel in ('sdk/backend/live/sv_access.c', 'sdk/include/sv_sdk.h', 'adapter/dwmapi.def'):
            check(rel + ' execution/contract tokens unchanged', re.sub(r'\s+', '', without_comments(read(before / rel).decode('utf-8-sig'))) ==
                  re.sub(r'\s+', '', without_comments(read(ROOT / rel).decode('utf-8-sig'))))
        def macros(data):
            code = without_comments(data.decode('utf-8-sig'))
            return dict(re.findall(r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', code, re.M))
        old = macros(read(before / 'sdk/backend/live/sv_layout.h'))
        layout = read(ROOT / 'sdk/backend/live/sv_layout.h')
        new = macros(layout)
        check('375 unchanged layout macro expressions', len(old) == len(new) == 375 and
              {k: v.strip() for k, v in old.items()} == {k: v.strip() for k, v in new.items()})
        cleaned = without_comments(layout.decode('utf-8-sig'))
        for name in ('SvHostNoteGroupRemoveFn', 'SvHostNoteCtorFn', 'SvHostNoteGroupAddFn'):
            cleaned, n = re.subn(r'typedef\s+[^;]+\(\*' + name + r'\)\([^;]+;', '', cleaned)
            check(name + ' added type only', n == 1)
        check('other layout execution tokens preserved', re.sub(r'\s+', '', cleaned) ==
              re.sub(r'\s+', '', without_comments((before / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8-sig'))))
        for rel in ('adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/sv_mock.dll'):
            check(rel + ' unchanged build output', read(before / rel) == read(ROOT / rel))

        live = json.loads(read(BATCH / 'identity-readonly-v1.json'))
        owner = json.loads(read(ROOT / 'captures/revalidation-20261018/automation-setters-v1/deployment-v1/report.json'))
        check('readonly identity terminal', live['status'] == 'read_only_transport_passed')
        check('exact established owned listener', live['before'] == live['after'] == owner['after'])
        check('inactive status only', json.loads(live['calls'][0]['body'])['result']['active'] is False)
        check('readonly RPC subset', [x['method'] for x in live['calls']] == ['session.status', 'bridge.ping'])
        check('disk DLL matches frozen output', all(x['sha256'] == hashlib.sha256((before / 'adapter/dwmapi.dll').read_bytes()).hexdigest() for x in live['disk_files']))
        checkpoint = BATCH / 'ida-checkpoint-v1.json'
        if checkpoint.exists():
            saved = json.loads(read(checkpoint))
            check('saved/readback IDA checkpoint', saved['status'] == 'saved_and_readback_passed' and saved['readback_count'] >= 10)
            check('current saved IDB checkpoint SHA', hashlib.sha256(read(ROOT / 'captures/synthv-unpacked-fixed.exe.i64')).hexdigest() == saved['idb_sha256'])
            check('annotation source checkpoint SHA', hashlib.sha256(read(Path(saved['notes_path']))).hexdigest() == saved['notes_sha256'])
        regression = BATCH / 'native-regressions-v1.log'
        if regression.exists():
            log = read(regression).decode('utf-8-sig')
            check('offline log reaches final mock-server suite', 'Ran 6 tests in' in log and log.rstrip().endswith('OK'))
            check('offline dispatcher coverage logged', 'Dispatch completion/cancellation: 0 failures' in log)
        for name in ('extract_note_collection_setters_ida.py', 'verify_note_collection_setters_static.py',
                     'annotate_note_collection_setters_ida.py'):
            path = ROOT / 'tools' / name
            compile(read(path), str(path), 'exec')
            check(name + ' syntax', True)
        if frozen:
            frozen = Path(frozen).resolve()
            check('final snapshot scope', frozen.is_relative_to(BATCH))
            manifest = json.loads(read(frozen / 'manifest.json'))
            for item in manifest:
                check('frozen ' + item['path'], hashlib.sha256(read(frozen / item['path'])).hexdigest() ==
                      item['sha256'] == hashlib.sha256(read(ROOT / item['path'])).hexdigest())
        report.update(status='passed_static_with_unfixed_public_creation_and_setters', functions=functions, tables=tables)
    except Exception as error:
        report.update(status='failed', error=repr(error))
        raise
    finally:
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return {'status': report['status'], 'checks': len(checks), 'output': str(output)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frozen', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.out, args.frozen)))
