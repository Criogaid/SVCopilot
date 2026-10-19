"""Replay scale binding/field/schema facts from IDA captures and image bytes.

Does not invoke the DAW or mutate source/catalogue/IDA. Decodes the native
type-name jump table independently of names and decompiler output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'
BASE = 0x140000000


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'type_names': [],
              'limits': ['Static selected bindings/fields/schema only. No runtime call or catalogue promotion.',
                         'Setter indirect notification effects, malformed objects, ownership failures and undo are not live-proven.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        assert passed, label

    def retained(path):
        path = Path(path).resolve()
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def load(path): return json.loads(retained(path).read_bytes())

    try:
        retained(Path(__file__).resolve())
        image = retained(ROOT / 'captures/synthv-unpacked-fixed.exe')
        check('authority SHA256', sha(image) == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        raw = image.read_bytes()
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        bodies = {}
        for phase in ('static-v1', 'dependencies-v1', 'dependencies-v2'):
            index = load(BATCH / phase / 'index.json')
            check(phase + ' IDA authority', index['input_sha256'] == sha(image))
            for item in index['functions']:
                row = load(BATCH / phase / (item['label'] + '.json'))
                start, end = int(row['va'], 16), int(row['end_va'], 16)
                check(item['label'] + ' whole original bytes', bytes.fromhex(row['bytes_hex']) == raw[start - BASE:end - BASE])
                bodies[item['label']] = {i.address: i for i in decoder.disasm(bytes.fromhex(row['bytes_hex']), start)}

        def instruction(label, address, expected):
            i = bodies[label][address]
            check(hex(address) + ' ' + expected, i.mnemonic + ' ' + i.op_str == expected)

        def target_string(i):
            operand = i.operands[1]
            check('RIP-relative string address ' + hex(i.address), operand.type == X86_OP_MEM and i.reg_name(operand.mem.base) == 'rip')
            offset = i.address + i.size + operand.mem.disp - BASE
            return raw[offset:raw.index(b'\0', offset, offset + 128)].decode('ascii')

        registrations = load(BATCH / 'registrations-v1/registrations.json')
        check('registration input identity', registrations['input_sha256'] == sha(image))
        for method, table, invoker, body, argc in (
            ('getScale', 0x14159BC40, 0x140B8CAC0, 0x140BB1A60, 0),
            ('setScale', 0x141599628, 0x140B8CB70, 0x140BB1460, 1)):
            row = registrations['methods']['NoteGroup.' + method]
            check(method + ' binding identity', (int(row['table'], 16), int(row['invoker'], 16), int(row['body'], 16), row['arity']) ==
                  (table, invoker, body, argc))
            check(method + ' closure slot2', bytes.fromhex(row['table_hex']) == raw[table - BASE:table - BASE + 24] and
                  struct.unpack_from('<Q', raw, table - BASE + 16)[0] == invoker)
            name_instruction = bodies['groupRegistration'][int(row['name_site'], 16)]
            check(method + ' literal registered name', target_string(name_instruction) == method)
            factory = bodies['groupRegistration'][int(row['factory_call'], 16)]
            check(method + ' native factory registration', factory.mnemonic == 'call' and factory.operands[0].imm == 0x140F360E0)
            closure = list(bodies[method + 'Closure'].values())
            check(method + ' closure+8 before body call', any(i.mnemonic == 'add' and i.op_str == 'rcx, 8' for i in closure) and
                  [i.operands[0].imm for i in closure if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM] == [body])
            guards = row['arity_evidence']
            first, compare, branch = [bodies[method][int(item['ea'], 16)] for item in guards]
            check(method + ' actual argc load/guard', first.mnemonic == 'mov' and first.operands[1].type == X86_OP_MEM and
                  first.reg_name(first.operands[1].mem.base) == 'r8' and first.operands[1].mem.disp == 16 and
                  (argc == 0 and compare.mnemonic == 'test' or argc == 1 and compare.mnemonic == 'cmp' and compare.operands[1].imm == 1) and
                  branch.mnemonic in ('je', 'jne'))

        instruction('getScale', 0x140BB1B63, 'lea rcx, [rax + 0x298]')
        instruction('getScale', 0x140BB1B6A, 'call 0x140bcbc00')
        instruction('getScale', 0x140BB1B79, 'mov qword ptr [rdi + 8], rax')
        instruction('getScale', 0x140BB1B86, 'lock inc dword ptr [rax + 8]')
        instruction('scaleDictionary', 0x140BCBC32, 'mov ecx, 0x20')
        instruction('scaleDictionary', 0x140BCBC58, 'mov edx, dword ptr [r15]')
        instruction('scaleDictionary', 0x140BCBD8D, 'movsxd rcx, dword ptr [r15 + 4]')
        dictionary_strings = [target_string(i) for i in bodies['scaleDictionary'].values() if i.mnemonic == 'lea' and len(i.operands) == 2 and
                              i.operands[1].type == X86_OP_MEM and i.reg_name(i.operands[1].mem.base) == 'rip' and
                              i.address + i.size + i.operands[1].mem.disp - BASE >= 0 and
                              raw[i.address + i.size + i.operands[1].mem.disp - BASE:][:5] in (b'type\0', b'root\0')]
        check('owned object contains type/root keys', sorted(dictionary_strings) == ['root', 'type'])
        instruction('setScale', 0x140BB18E9, 'mov qword ptr [rbx + 0x298], rax')
        instruction('setScale', 0x140BB18B9, 'call 0x140c54dd0')
        instruction('setScale', 0x140BB18D9, 'call 0x140c54c40')
        instruction('setScale', 0x140BB1917, 'call 0x140d9b120')
        for address, text in ((0x140BB1717, 'cmp byte ptr [rax + 0xa], 0'),
                              (0x140BB17A6, 'cmp byte ptr [rcx + 0xa], 0'),
                              (0x140BB17CD, 'mov r8, qword ptr [rax + 0x28]'),
                              (0x140BB17D5, 'call r8'),
                              (0x140BB187A, 'mov r8, qword ptr [rax + 0x28]'),
                              (0x140BB1882, 'call r8')):
            instruction('setScale', address, text)
        tags = load(BATCH / 'tag-flags-v2.json')
        check('tag counterevidence authority', tags['authority'] == sha(image))
        check('four distinct tag identities', {row['label'] for row in tags['tags']} == {'STRING', 'OBJECT', 'NUMBER', 'VOID'})
        for row in tags['tags']:
            va = int(row['va'], 16)
            prefix = bytes.fromhex(row['prefix_hex'])
            check(row['label'] + ' tag original48', len(prefix) == 48 and prefix == raw[va - BASE:va - BASE + 48])
            check(row['label'] + ' metadata+0A zero does not establish String', prefix[10] == row['byte_0a'] == 0)
        instruction('groupLoad', 0x140C3D90A, 'mov dword ptr [rcx + 0x298], eax')
        instruction('groupLoad', 0x140C3D934, 'mov dword ptr [rcx + 0x29c], eax')
        instruction('scaleTypeToString', 0x140C55169, 'cmp edx, 0xe')
        table_load = bodies['scaleTypeToString'][0x140C5517C]
        table_rva = table_load.operands[1].mem.disp
        check('type-name jump table is indexed by int32 case', table_load.mnemonic == 'mov' and
              table_load.reg_name(table_load.operands[1].mem.base) == 'rcx' and
              table_load.reg_name(table_load.operands[1].mem.index) == 'rax' and table_load.operands[1].mem.scale == 4)
        for number in range(15):
            case = BASE + struct.unpack_from('<I', raw, table_rva + number * 4)[0]
            string_load = bodies['scaleTypeToString'][case]
            check('case begins with type string ' + str(number), string_load.mnemonic == 'lea' and string_load.op_str.startswith('rdx,'))
            report['type_names'].append({'raw': number, 'name': target_string(string_load), 'case_va': hex(case)})
        check('all15 distinct canonical names', len({row['name'] for row in report['type_names']}) == 15)
        check('file source exposes musicalScale', all('musicalScale' in group for group in json.loads((ROOT / 'Synthesizer V Studio 2 Pro - Sample Project.svp').read_bytes().rstrip(b'\0'))['library']))
        report['status'] = 'passed_static_group_scale_binding_and_schema'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'types': len(report['type_names'])}))


if __name__ == '__main__': main()
