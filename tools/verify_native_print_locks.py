"""Verify CRT lock receiver adjustments using complete PE-matched instructions.

The old decompiler output for these tail thunks omitted their setup operations.
This reads saved evidence only; it does not call the host or Windows lock APIs.
"""
import hashlib
import json
import sys
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'captures/model-inventory-20261023'
BASE = 0x140000000


def audit():
    original = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    decoder = Cs(CS_ARCH_X86, CS_MODE_64)
    decoder.detail = True
    imported_path = ROOT / 'captures/revalidation-20261018/inline-signatures-v1/import-abi-v3/report.json'
    imported = json.loads(imported_path.read_text(encoding='utf-8'))
    assert imported['status'] == 'passed_runtime_import_and_owned_process_lock_abi'
    assert any(item['sha256'] == digest and item['path'].endswith('synthv-unpacked-fixed.exe')
               for item in imported['inputs'])
    rows = []
    for va, slot, file_adjust in (
            (0x140A1705C, 0x1411FB4B0, True), (0x140A17068, 0x1411FB4F8, True),
            (0x140A3F2E8, 0x1411FB4B0, False), (0x140A3F3D0, 0x1411FB4F8, False)):
        path = DIRECTORY / 'functions' / f'{va:#x}.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        instructions = []
        for chunk in data['chunks']:
            start, end = int(chunk['start'], 16), int(chunk['end'], 16)
            blob = bytes.fromhex(chunk['bytes_hex'])
            assert blob == original[start - BASE:end - BASE]
            decoded = list(decoder.disasm(blob, start))
            assert sum(i.size for i in decoded) == len(blob)
            instructions.extend(decoded)
        last = instructions[-1]
        assert last.mnemonic == 'jmp'
        assert last.address + last.size + last.operands[0].mem.disp == slot
        schema = [(i.mnemonic, i.op_str) for i in instructions[:-1]]
        if file_adjust:
            assert schema == [('add', 'rcx, 0x30')]
        else:
            assert schema[0] == ('movsxd', 'rdx, ecx')
            assert schema[1][0] == 'lea'
            lea = instructions[1]
            assert lea.address + lea.size + lea.operands[1].mem.disp == 0x141916F30
            assert schema[2:] == [
                ('mov', 'rax, rdx'), ('and', 'edx, 0x3f'), ('sar', 'rax, 6'),
                ('lea', 'rcx, [rdx + rdx*8]'), ('mov', 'rax, qword ptr [r8 + rax*8]'),
                ('lea', 'rcx, [rax + rcx*8]')]
        rows.append({'va': hex(va), 'path': path.relative_to(ROOT).as_posix(),
                     'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                     'chunks': data['chunks'], 'import_slot': hex(slot),
                     'receiver': 'FILE+48' if file_adjust else 'descriptor bucket+72*(fd&63)',
                     'instructions': [f'{i.mnemonic} {i.op_str}' for i in instructions]})
    header = Path('C:/ProgramData/mingw64/mingw64/x86_64-w64-mingw32/include/winnt.h')
    source = header.read_text(encoding='utf-8')
    start = source.index('typedef struct _RTL_CRITICAL_SECTION {')
    end = source.index('RTL_CRITICAL_SECTION,*PRTL_CRITICAL_SECTION;', start) + len('RTL_CRITICAL_SECTION,*PRTL_CRITICAL_SECTION;')
    return {'validated': True, 'host_calls': False, 'input_sha256': digest,
            'python_executable': sys.executable,
            'platform_header': {'path': str(header), 'sha256': hashlib.sha256(header.read_bytes()).hexdigest(),
                                'declaration': source[start:end],
                                'abi': 'Windows x64: pointers/ULONG_PTR8B,LONG4B,alignment8; prior native test sizeof40'},
            'prior_import_evidence': imported_path.relative_to(ROOT).as_posix(),
            'prior_import_evidence_sha256': hashlib.sha256(imported_path.read_bytes()).hexdigest(),
            'functions': rows,
            'correction': 'Tail-thunk pseudocode hid receiver setup. FILE lock begins at48; descriptor lock begins at0. Both use40B x64 Windows CRITICAL_SECTION, distinct from48B parent-reserved wrapper storage.',
            'limits': ['Existing build131585 import-ABI evidence is reused; no new runtime import read or lock call.',
                       'No current stdout handle, contention safety or complete275-model claim.']}


if __name__ == '__main__':
    report = audit()
    destination = DIRECTORY / 'independent-print-lock-review.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'validated': report['validated'], 'functions': len(report['functions']),
                      'report': str(destination)}))
