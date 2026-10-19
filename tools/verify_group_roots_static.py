"""Decode root initialization from IDA bytes without assuming pitch-name order."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-roots-v1'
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
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'root_names': [], 'ranges': [],
              'limits': ['Static root table/schema, not live getter/setter, noncanonical aliases or invalid roots.']}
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
        index = read(BATCH / 'static-v1/index.json')
        check('IDA input authority', index['input_sha256'] == sha(image))
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        functions = {}
        for entry in index['functions']:
            path = Path(entry['path'])
            check('IDA capture digest', sha(path) == entry['sha256'])
            body = read(path)
            start, end = int(body['va'], 16), int(body['end_va'], 16)
            check('original entire body ' + entry['label'], bytes.fromhex(body['bytes_hex']) == raw[start - BASE:end - BASE])
            functions[entry['label']] = list(decoder.disasm(bytes.fromhex(body['bytes_hex']), start))
            report['ranges'].append({'label': entry['label'], 'address': start, 'hex': body['bytes_hex']})
        for data in index['data']:
            offset = int(data['va'], 16) - BASE
            check('original data prefix', bytes.fromhex(data['bytes_hex']) == raw[offset:offset + len(data['bytes_hex']) // 2])
        insns = functions['rootsInit']
        check('frame establishes rbp=rsp+100 at final rsp', insns[1].op_str == 'rbp, [rsp - 0xc0]' and insns[2].op_str == 'rsp, 0x1c0')
        registers = {'rsp': 0, 'rbp': 0x100, 'xmm0': bytes(16)}
        stack = bytearray(0x1c0)
        def reg(name): return registers['rax'] & 0xffff if name == 'ax' else registers[name]
        def address(i, operand):
            memory = operand.mem
            check('no indexed stack/init address', memory.index == 0)
            name = i.reg_name(memory.base)
            return i.address + i.size + memory.disp if name == 'rip' else reg(name) + memory.disp
        for i in insns:
            if i.address < 0x1406F0145: continue
            if i.mnemonic == 'call':
                check('vector constructor target', i.operands[0].imm == 0x1407076B0)
                break
            check('bounded initialization vocabulary', i.mnemonic in ('mov', 'movdqa', 'movups', 'lea'))
            destination, source = i.operands
            if i.mnemonic == 'lea': value = address(i, source)
            elif source.type == X86_OP_IMM: value = source.imm
            elif source.type == X86_OP_REG: value = reg(i.reg_name(source.reg))
            else:
                pointer = address(i, source)
                check('RIP-only metadata reads', BASE <= pointer < BASE + len(raw))
                value = raw[pointer - BASE:pointer - BASE + source.size]
            if destination.type == X86_OP_REG:
                name = i.reg_name(destination.reg)
                registers['rax' if name == 'eax' else name] = value
            else:
                pointer = address(i, destination)
                check('initializer write bounded to stack', 0 <= pointer <= len(stack) - destination.size)
                stack[pointer:pointer + destination.size] = value if isinstance(value, bytes) else value.to_bytes(destination.size, 'little')
        check('vector receiver and initializer range arguments', registers['rcx'] == 0x141930530 and registers['rdx'] == 0x20)
        begin, end = struct.unpack_from('<QQ', stack, registers['rdx'])
        check('12 contiguous 32B strings', begin == 0x30 and end - begin == 12 * 32)
        for number in range((end - begin) // 32):
            offset = begin + 32 * number
            size, capacity = struct.unpack_from('<QQ', stack, offset + 16)
            check('owned inline canonical root', 1 <= size <= 2 and capacity == 15 and stack[offset + size] == 0)
            name = stack[offset:offset + size].decode('ascii')
            report['root_names'].append({'raw': number, 'name': name})
        check('12 distinct root names', len({entry['name'] for entry in report['root_names']}) == 12)
        def contains(label, mnemonic, operand):
            check(label + ' ' + mnemonic + ' ' + operand, any(i.mnemonic == mnemonic and i.op_str == operand for i in functions[label]))
        for label, mn, op in (('vectorConstruct', 'sar', 'r14, 5'), ('vectorConstruct', 'add', 'rdi, 0x20'),
                              ('vectorConstruct', 'add', 'rbx, 0x20'), ('vectorConstruct', 'mov', 'qword ptr [rsi + 8], rdi'),
                              ('rootFromString', 'sar', 'rax, 5'), ('rootFromString', 'inc', 'rbp'),
                              ('rootFromString', 'add', 'r14, 0x20'), ('rootFromString', 'mov', 'eax, ebp'),
                              ('rootFromString', 'xor', 'eax, eax'), ('rootToString', 'shl', 'rdx, 5'),
                              ('scaleDictionary', 'movsxd', 'rcx, dword ptr [r15 + 4]'),
                              ('scaleDictionary', 'shl', 'rax, 5')): contains(label, mn, op)
        for label in ('rootFromString', 'rootToString', 'scaleDictionary'):
            targets = {i.address + i.size + op.mem.disp for i in functions[label] for op in i.operands
                       if op.type == X86_OP_MEM and i.reg_name(op.mem.base) == 'rip'}
            check(label + ' same vector begin/end', {0x141930530, 0x141930538} <= targets)
        report['status'] = 'passed_static_root_initialization_and_mapping'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'roots': report['root_names']}))


if __name__ == '__main__': main()
