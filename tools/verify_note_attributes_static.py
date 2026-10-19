"""Replay Note attribute binding, scalar schema and transaction call sites offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'
BASE = 0x140000000


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'scalar_fields': [], 'phoneme_fields': [],
              'limits': ['Static selected ABI only, no setter live invocation, input admission, notification completion or undo proof.',
                         'No public attribute C struct contract; metadata guards do not establish exact accepted input types.']}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    def read(path):
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return json.loads(path.read_bytes())
    try:
        image = ROOT / 'captures/synthv-unpacked-fixed.exe'
        report['inputs'].append({'path': str(image), 'sha256': sha(image)})
        check('authority', sha(image) == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        raw = image.read_bytes()
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        index = read(BATCH / 'static-v2/index.json')
        check('IDA authority', index['input_sha256'] == sha(image))
        functions = {}
        for item in index['functions']:
            path = Path(item['path'])
            check('captured function digest', sha(path) == item['sha256'])
            row = read(path)
            va, end = int(row['va'], 16), int(row['end_va'], 16)
            check('original body ' + item['label'], bytes.fromhex(row['bytes_hex']) == raw[va - BASE:end - BASE])
            functions[item['label']] = list(decoder.disasm(bytes.fromhex(row['bytes_hex']), va))
        data = {}
        for item in index['data']:
            va, code = int(item['va'], 16), bytes.fromhex(item['bytes_hex'])
            check('original data ' + hex(va), code == raw[va - BASE:va - BASE + len(code)])
            data[va] = code
        registrations = read(BATCH / 'registrations-v1/registrations.json')
        check('registration authority', registrations['input_sha256'] == sha(image))
        for method, label, table, closure, body, arity in (
            ('setAttributes', 'setClosure', 0x14159A2F0, 0x140B8B0A0, 0x140BBA3B0, 1),
            ('getAttributes', 'getClosure', 0x14159B770, 0x140B8A910, 0x140BBE350, 0)):
            row = registrations['methods']['Note.' + method]
            check(method + ' registration mapping', (int(row['table'], 16), int(row['invoker'], 16), int(row['body'], 16), row['arity']) == (table, closure, body, arity))
            check(method + ' slot2 original', struct.unpack_from('<Q', data[table], 16)[0] == closure)
            code = functions[label]
            check(method + ' closure adds8 then calls BODY', any(i.mnemonic == 'add' and i.op_str == 'rcx, 8' for i in code) and
                  [i.operands[0].imm for i in code if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM] == [body])
            maintained = read(ROOT / 'captures/thunk-tables.json')
            check(method + ' maintained table agrees', int(maintained['Note.' + method], 16) == table)
            check(method + ' maintained arity agrees', read(ROOT / 'captures/thunk-arities.json')['Note.' + method] == arity)
        def instruction(label, va, text):
            actual = next(i for i in functions[label] if i.address == va)
            check(hex(va) + ' ' + text, actual.mnemonic + ' ' + actual.op_str == text)
            return actual
        for va, text in (
            (0x140BBA3EF, 'mov esi, dword ptr [r8 + 0x10]'), (0x140BBA3F3, 'cmp esi, 1'),
            (0x140BBA3F6, 'je 0x140bba473'), (0x140BBA513, 'je 0x140bbbde0'),
            (0x140BBA55A, 'cmp dword ptr [rax + 0x2c0], 0'), (0x140BBA561, 'je 0x140bba5c2'),
            (0x140BBA5E6, 'call 0x140c109b0'), (0x140BBBDB4, 'call 0x140bea700'),
            (0x140BBBDC2, 'mov r9b, 1'), (0x140BBBDC5, 'mov r8d, esi'),
            (0x140BBBDCB, 'call 0x140c104f0'), (0x140BBBDD7, 'mov qword ptr [r12], rax')):
            instruction('setAttributes', va, text)
        void = next(i for i in functions['setAttributes'] if i.address == 0x140BBBDD0)
        check('VOID descriptor result', void.address + void.size + void.operands[1].mem.disp == 0x1415C0CC0)
        instruction('getAttributes', 0x140BBE453, 'lea rcx, [rax + 0x80]')
        instruction('getAttributes', 0x140BBE45A, 'call 0x140bccce0')
        instruction('getAttributes', 0x140BBE476, 'lock inc dword ptr [rax + 8]')
        code = functions['setAttributes']
        scalar_names = ['rTone', 'rIntonation', 'dF0VbrMod', 'expValueX', 'expValueY', 'cTimeDispersion', 'cPhraseTailDispersion', 'cPitchDispersion']
        fields = dict(zip(scalar_names, range(0x80, 0xA0, 4)))
        fields.update(muted=0xB1, evenSyllableDuration=0xB0, languageOverride=0xB8, phonesetOverride=0xC0)
        last_key = None
        captured = {}
        field_start = 0
        for n, i in enumerate(code):
            if i.mnemonic == 'lea' and len(i.operands) == 2 and i.operands[1].type == X86_OP_MEM and i.reg_name(i.operands[1].mem.base) == 'rip':
                offset = i.address + i.size + i.operands[1].mem.disp - BASE
                value = raw[offset:offset + 80].split(b'\0')[0]
                if value and all(32 <= c < 127 for c in value): last_key = value.decode('ascii')
            if not i.operands or i.operands[0].type != X86_OP_MEM: continue
            destination = i.operands[0]
            if i.reg_name(destination.mem.base) != 'r14' or last_key not in fields or destination.mem.disp != fields[last_key]: continue
            if i.mnemonic not in ('movss', 'mov'): continue
            if len(i.operands) != 2 or i.operands[1].type != X86_OP_REG: continue
            block = code[field_start:n]
            check(last_key + ' metadata+0A guard exists before conversion',
                  any(p.mnemonic == 'cmp' and p.op_str in ('byte ptr [rcx + 0xa], 0', 'byte ptr [rax + 0xa], 0') for p in block))
            if last_key in scalar_names:
                preceding = [(p.mnemonic, p.op_str) for p in code[n - 4:n]]
                check(last_key + ' conversion directly precedes float32 store', preceding == [('mov', 'rdx, qword ptr [rax + 0x20]'), ('call', 'rdx'), ('xorps', 'xmm1, xmm1'), ('cvtsd2ss', 'xmm1, xmm0')])
                conversion = 'tag.slot+20 numeric ->float32; no intervening BODY bound'
            elif last_key in ('muted', 'evenSyllableDuration'):
                check(last_key + ' bool slot30 before byte store', any(p.mnemonic == 'mov' and p.op_str == 'rdx, qword ptr [rax + 0x30]' for p in code[n - 5:n]))
                conversion = 'tag.slot+30 ->byte'
            else:
                check(last_key + ' String slot28 before pointer transfer', any(p.mnemonic == 'mov' and p.op_str == 'r8, qword ptr [rax + 0x28]' for p in code[n - 6:n]))
                conversion = 'tag.slot+28 ->owned String swapped; old reference released'
            captured[last_key] = {'key': last_key, 'note_offset': hex(destination.mem.disp), 'store_va': hex(i.address), 'conversion': conversion}
            field_start = n + 1
        check('all12 scalar/string fields mapped', set(captured) == set(fields))
        report['scalar_fields'] = list(captured.values())
        check('distinct sampled tags share metadata+0A zero', all(data[va][10] == 0 for va in (0x1415C3A50, 0x1415C38B0, 0x1415C0F80, 0x1415C1000, 0x1415C3930, 0x1415C0CC0)))
        instruction('setAttributes', 0x140BBA6CF, 'cmp byte ptr [rcx + 0xa], 0')
        instruction('setAttributes', 0x140BBB175, 'cmp byte ptr [rax + 8], 0')
        check('sampled ARRAY metadata+8 set', data[0x1415C0E50][8] != 0)
        for va, text in ((0x140BBB181, 'mov dword ptr [r14 + 0xac], ebx'), (0x140BBB18F, 'mov rdx, qword ptr [rax + 0x40]'),
                         (0x140BBB199, 'movsxd rax, dword ptr [rax + 0xc]'), (0x140BBB19D, 'shl rax, 4'),
                         (0x140BBB754, 'lea rcx, [rcx + rcx*4]'), (0x140BBB764, 'movups xmmword ptr [rax + rcx*4], xmm0'),
                         (0x140BBB76A, 'mov dword ptr [rax + rcx*4 + 0x10], ebx')):
            instruction('setAttributes', va, text)
        check('phoneme default bits NaN/NaN/NaN/zero', struct.unpack('<4I', data[0x1415EC6B0]) == (0x7FC00000, 0x7FC00000, 0x7FC00000, 0))
        check('clamp constants original+1/-1', struct.unpack('<f', data[0x1415EB1B8])[0] == 1.0 and struct.unpack('<f', data[0x1415EC0E8])[0] == -1.0)
        for va, register, target in ((0x140BBB1AD, 'xmm9', 0x1415EC6B0), (0x140BBB1B9, 'xmm7', 0x1415EB1B8), (0x140BBB1C1, 'xmm8', 0x1415EC0E8)):
            load = next(i for i in code if i.address == va)
            check('actual default/clamp load ' + register, load.reg_name(load.operands[0].reg) == register and
                  load.operands[1].type == X86_OP_MEM and load.reg_name(load.operands[1].mem.base) == 'rip' and
                  load.address + load.size + load.operands[1].mem.disp == target)
        instruction('setAttributes', 0x140BBB1B6, 'xorps xmm6, xmm6')
        for key, store, text in (
            ('leftOffset', 0x140BBB31E, 'movss dword ptr [rsp + 0x60], xmm1'),
            ('position', 0x140BBB460, 'movss dword ptr [rsp + 0x64], xmm0'),
            ('activity', 0x140BBB5A2, 'movss dword ptr [rsp + 0x68], xmm0'),
            ('strength', 0x140BBB6EC, 'movss dword ptr [rsp + 0x6c], xmm0')):
            instruction('setAttributes', store, text)
            report['phoneme_fields'].append({'key': key, 'entry_offset': {'leftOffset': 0, 'position': 4, 'activity': 8, 'strength': 12}[key], 'store_va': hex(store)})
        for va, text in ((0x140BBB44F, 'comiss xmm6, xmm1'), (0x140BBB45C, 'minss xmm0, xmm1'),
                         (0x140BBB591, 'comiss xmm6, xmm1'), (0x140BBB59E, 'minss xmm0, xmm1'),
                         (0x140BBB6D9, 'comiss xmm8, xmm1'), (0x140BBB6E8, 'minss xmm0, xmm1')):
            instruction('setAttributes', va, text)
        check('notification ends in host op poster', functions['noteNotify'][-1].mnemonic == 'jmp' and functions['noteNotify'][-1].operands[0].imm == 0x140D9B120)
        report['status'] = 'passed_static_note_attribute_binding_schema_and_transaction_sites'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'scalars': len(report['scalar_fields'])}))


if __name__ == '__main__': main()
