"""Replay selected raw instructions for the remaining inline host signatures.

Read-only static/source validation. No host invocation; point checks document
the inspected calling/ownership sequence rather than claiming full dataflow.
"""
import argparse
import hashlib
import json
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'
BASE = 0x140000000


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'instructions': [],
              'limits': ['Selected static instruction/sequence checks, not a general ABI inference engine.',
                         'Return values of project open and pool entry are intentionally ignored; no void-return inference.',
                         'No new host call, deployment, arbitrary stale model or pool ownership proof.']}

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        assert condition, label

    def retain(path):
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def read(path): return json.loads(retain(path).read_bytes())

    try:
        retain(Path(__file__).resolve())
        image = retain(ROOT / 'captures/synthv-unpacked-fixed.exe')
        check('image authority', sha(image) == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        raw = image.read_bytes()
        index = read(BATCH / 'static-v1/index.json')
        check('IDA authority identity', index['input_sha256'] == sha(image) and Path(index['idb_path']).resolve() == image.with_suffix('.exe.i64'))
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        bodies = {}
        for entry in index['functions']:
            row = read(BATCH / ('static-v1/' + entry['label'] + '.json'))
            start, end = int(row['va'], 16), int(row['end_va'], 16)
            body = bytes.fromhex(row['bytes_hex'])
            check(row['label'] + ' original bytes', body == raw[start - BASE:end - BASE] and row['bytes_equal_flat_rva'])
            bodies[row['label']] = {i.address: i for i in decoder.disasm(body, start)}

        def instruction(label, address, expected):
            i = bodies[label][address]
            actual = i.mnemonic + ' ' + i.op_str
            report['instructions'].append({'label': label, 'va': hex(address), 'bytes_hex': i.bytes.hex(), 'text': actual})
            check(hex(address) + ' ' + expected, actual == expected)

        for address, expected in {
            0x140BC2FAC: 'mov rbp, rcx', 0x140BC2FB1: 'test rcx, rcx',
            0x140BC2FBA: 'call 0x140f08af0',
            0x140BC2FD5: 'mov rcx, rbx', 0x140BC2FD8: 'call 0x140f08c80',
            0x140BC2FEE: 'mov rdx, rbx', 0x140BC2FF6: 'call 0x140eee270',
            0x140BC3056: 'lock xadd dword ptr [rcx], edx',
            0x140BC309F: 'cmp dword ptr [rcx + 8], 0',
            0x140BC30A5: 'mov rax, qword ptr [rax + 0x10]',
            0x140BC30A9: 'mov rsi, qword ptr [rax]', 0x140BC30AC: 'mov rax, rsi',
            0x140BC30BC: 'xor eax, eax',
        }.items(): instruction('bindingUnwrap', address, expected)
        lock_call = bodies['bindingUnwrap'][0x140BC2FCE]
        check('unwrap imported lock slot target', lock_call.mnemonic == 'call' and
              lock_call.address + lock_call.size + lock_call.operands[0].mem.disp == 0x1411FB4B0)
        prefix = [i for ea, i in bodies['bindingUnwrap'].items() if ea < 0x140BC2FBA]
        check('unwrap incoming RDX unused before getter call', all(not any(i.reg_name(r) in ('rdx', 'edx', 'dx', 'dl', 'dh') for r in i.regs_access()[0]) for i in prefix))
        instruction('poolGet', 0x140F08AFD, 'mov ecx, 0x2c8')
        for address in (0x140F08B10, 0x140F08B60):
            i = bodies['poolGet'][address]
            check(hex(address) + ' singleton return address', i.mnemonic == 'lea' and i.op_str.startswith('rax, [rip + ') and
                  i.address + i.size + i.operands[1].mem.disp == 0x1419307C8)
        all_getter_reads = {i.reg_name(r) for i in bodies['poolGet'].values() for r in i.regs_access()[0]}
        check('getter never reads RDX/R8/R9 inputs', not all_getter_reads.intersection({'rdx', 'edx', 'r8', 'r8d', 'r9', 'r9d'}))
        instruction('poolEntry', 0x140F08C92, 'mov rdi, rcx')
        instruction('poolEntry', 0x140F08C95, 'cmp dword ptr [rcx + 0xc], 0x12c')
        instruction('poolEntry', 0x140F08CED, 'lea rbp, [rdi + 0x10]')
        instruction('projectOpen', 0x140A84ED1, 'mov r12, rdx')
        instruction('projectOpen', 0x140A84ED4, 'mov r15, rcx')
        first_r8 = next(i for i in bodies['projectOpen'].values() if any(i.reg_name(r) in ('r8', 'r8d') for r in sum((list(v) for v in i.regs_access()), [])))
        check('project body first R8 reference overwrites it', first_r8.address == 0x140A85096 and first_r8.mnemonic == 'lea' and first_r8.op_str.startswith('r8,'))
        instruction('projectOpen', 0x140A85312, 'mov rcx, qword ptr [r12]')
        instruction('projectOpen', 0x140A8531F, 'lock xadd dword ptr [rcx], esi')

        layout = retain(ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        signatures = {'SvHostProjectOpenFn': '(void* document, uintptr_t* owned_path)',
                      'SvHostBindingUnwrapFn': '(void* dynamic_object)', 'SvHostPoolGetFn': '(void)',
                      'SvHostPoolEntryFn': '(uintptr_t pool)', 'SvNativeCriticalSectionFn': '(LPCRITICAL_SECTION section)'}
        for name, tail in signatures.items(): check(name + ' layout owner', '(*' + name + ')' + tail in layout or '*'+name+')'+tail in layout)
        for name in ('sv_live.c', 'sv_thunk.c', 'sv_rpc_legacy.c'):
            source = retain(ROOT / 'sdk/backend/live' / name).read_text(encoding='utf-8')
            check(name + ' no old inline typedefs', not any(x in source for x in ('(*unwrap_fn)', '(*pool_get_fn)', '(*pool_enter_fn)', '(*lock_fn)')))
        lock = read(BATCH / 'import-abi-v3/report.json')
        check('separate scoped lock evidence closed', lock['status'] == 'passed_runtime_import_and_owned_process_lock_abi' and all(c['passed'] for c in lock['checks']))
        report['status'] = 'passed_selected_static_signatures_and_layout_owners'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__': main()
