"""Independently decode attribute Array/Var conversion evidence; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import capstone

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'
BASE = 0x140000000


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'checks': [], 'inputs': [], 'ranges': [],
         'limits': ['Static fixed borrowed representation and selected tag signatures only; no live admission, escape/copy lifetime or setter proof.']}
    def check(label, ok):
        r['checks'].append({'label': label, 'passed': bool(ok)}); assert ok, label
    def read(path):
        r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return json.loads(path.read_bytes())
    try:
        image = ROOT / 'captures/synthv-unpacked-fixed.exe'; raw = image.read_bytes()
        check('authoritative image', sha(image) == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        index = read(BATCH / 'input-static-v2/index.json'); check('IDA source identity', index['input_sha256'] == sha(image))
        cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); cs.detail = True
        functions = {}; at = {}; data = {}
        for row in index['functions']:
            path = Path(row['path']); check('capture hash ' + row['label'], sha(path) == row['sha256'])
            f = read(path); va = int(f['va'], 16); code = bytes.fromhex(f['bytes_hex'])
            check('whole original function ' + row['label'], code == raw[va - BASE:int(f['end_va'], 16) - BASE])
            seq = list(cs.disasm(code, va)); check('complete decode ' + row['label'], sum(i.size for i in seq) == len(code))
            functions[row['label']] = seq; at.update({i.address: i for i in seq})
            r['ranges'].append({'address': va, 'label': row['label'], 'hex': code.hex()})
        for row in index['data']:
            va = int(row['va'], 16); code = bytes.fromhex(row['bytes_hex'])
            check('original data ' + hex(va), code == raw[va - BASE:va - BASE + len(code)])
            data[va] = code; r['ranges'].append({'address': va, 'label': 'data-' + hex(va), 'hex': code.hex()})
        def ins(va, text): check(hex(va) + ' ' + text, at[va].mnemonic + ' ' + at[va].op_str == text)
        def target(va, wanted):
            i = at[va]; check(hex(va) + ' RIP target', i.mnemonic == 'lea' and i.address + i.size + i.operands[1].mem.disp == wanted)
        check('ARRAY slot40', struct.unpack_from('<Q', data[0x1415C0E50], 0x40)[0] == 0x1407FDE60)
        target(0x1407FDE6C, 0x1418C2258); target(0x1407FDE73, 0x1418C5708)
        ins(0x1407FDE7C, 'mov rcx, qword ptr [rcx]'); ins(0x1407FDE7F, 'call 0x140a0b4f0')
        ins(0x1407FDE84, 'lea rcx, [rax + 0x10]'); ins(0x1407FDE88, 'test rax, rax')
        ins(0x1407FDE8B, 'cmovne rbx, rcx'); ins(0x1407FDE8F, 'mov rax, rbx')
        check('array vtable COL', struct.unpack_from('<Q', data[0x1415C6040])[0] == 0x14163F280)
        check('COL image-relative type/self', struct.unpack('<6I', data[0x14163F280]) == (1, 0, 0, 0x18C2258, 0x163F8F8, 0x163F280))
        check('array RTTI descriptor string', b'p5pNOrXEajaJ1ja1RxO5LOecEL6eHF9blVTK' in data[0x1418C2258])
        target(0x140BCD8AC, 0x1415C0E50); target(0x140BCD8CE, 0x1415C6048)
        for va, text in ((0x140BCD8B7, 'mov ecx, 0x20'), (0x140BCD8BC, 'call 0x1409e5710'),
                         (0x140BCD8CB, 'mov dword ptr [rax + 8], edi'), (0x140BCD8D5, 'mov qword ptr [rbx], rax'),
                         (0x140BCD8D8, 'lea rcx, [rbx + 0x10]'), (0x140BCD8E0, 'call 0x1407330e0'),
                         (0x140BCD8E5, 'lock inc dword ptr [rbx + 8]')): ins(va, text)
        seq = [(i.mnemonic, i.op_str) for i in functions['arrayCopy']]
        for pair in [('mov', 'r14d, dword ptr [rdx + 0xc]'), ('mov', 'rsi, qword ptr [rdx]'),
                     ('add', 'rsi, 0x10'), ('add', 'rbx, 0x10'), ('add', 'dword ptr [rdi + 0xc], r14d')]:
            check('Array header/copy ' + str(pair), pair in seq)
        for tag, offset, label, va in ((0x1415C1000, 0x20, 'doubleRead', 0x1407FD810),
                                      (0x1415C3930, 0x30, 'boolRead', 0x1407FD950),
                                      (0x1415C3A50, 0x28, 'stringCopy', 0x1407FDA00)):
            check(label + ' tag dispatch', struct.unpack_from('<Q', data[tag], offset)[0] == va)
        check('double signature RCX value slot to XMM0', [(i.mnemonic, i.op_str) for i in functions['doubleRead']] == [('movsd', 'xmm0, qword ptr [rcx]'), ('ret', '')])
        check('bool signature RCX value slot to EAX', [(i.mnemonic, i.op_str) for i in functions['boolRead']] == [('movzx', 'eax, byte ptr [rcx]'), ('ret', '')])
        seq = [(i.mnemonic, i.op_str) for i in functions['stringCopy']]
        for pair in [('mov', 'rax, qword ptr [rdx]'), ('mov', 'qword ptr [rcx], rax'), ('add', 'rax, -0x10'),
                     ('lock inc', 'dword ptr [rax]'), ('mov', 'rax, rcx')]: check('String output/input/retain ' + str(pair), pair in seq)
        r['status'] = 'passed_static_attribute_input_abi'
    finally: (out / 'report.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status'], 'checks': len(r['checks'])}))


if __name__ == '__main__': main()
