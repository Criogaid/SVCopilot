"""Offline, original-PE audit of selected native method closure operations.

Run with python -X utf8 tools/verify_method_closures.py. Missing full captures
remain explicit and fail validation; a bounded raw-PE pattern alone is not
reported as a complete captured-function check.
"""
from pathlib import Path
import hashlib
import json
import sys

from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x140000000
DIRECTORY = ROOT / 'captures/model-inventory-20261023'


def audit():
    image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    source = DIRECTORY / '098-closure-table-inventory.json'
    data = json.loads(source.read_text(encoding='utf8'))
    decoder = Cs(CS_ARCH_X86, CS_MODE_64)
    decoder.detail = True
    tables, operations, methods, errors, missing = {}, {}, {}, [], []
    patterns = {
        0: [('lea', None), ('mov', 'qword ptr [rdx], rax'), ('mov', 'rax, qword ptr [rcx + 8]'),
            ('mov', 'qword ptr [rdx + 8], rax'), ('mov', 'rax, rdx'), ('ret', '')],
        3: [('lea', None), ('ret', '')],
        4: [('test', 'dl, dl'), ('je', None), ('mov', 'edx, 0x10'), ('jmp', None), ('ret', '')],
        5: [('lea', 'rax, [rcx + 8]'), ('ret', '')],
    }
    patterns[1] = patterns[0]
    for table, entry in data['tables'].items():
        address = int(table, 16)
        expected = bytes.fromhex(entry['bytes'])
        actual = image[address-BASE:address-BASE+48]
        slots = [int.from_bytes(actual[i:i+8], 'little') for i in range(0, 48, 8)]
        if len(expected) != 48 or actual != expected or slots != [int(x, 16) for x in entry['slots']]:
            errors.append({'kind': 'table_bytes_or_slots', 'table': table})
        records = {}
        for slot in (0, 1, 3, 4, 5):
            va = slots[slot]
            key = hex(va)
            capture = DIRECTORY / 'functions' / (key + '.json')
            # Bounded preliminary decode is retained when a full capture is absent.
            ins = []
            for instruction in decoder.disasm(image[va-BASE:va-BASE+64], va):
                ins.append(instruction)
                if instruction.mnemonic == 'ret':
                    break
            shape = [(x.mnemonic, x.op_str) for x in ins]
            pattern = patterns[slot]
            valid = len(shape) == len(pattern) and all(a == c and (d is None or b == d)
                for (a, b), (c, d) in zip(shape, pattern))
            if valid and slot in (0, 1, 3):
                valid = ins[0].op_str.startswith('rax, [rip + ') or ins[0].op_str.startswith('rax, [rip - ')
            if valid and slot in (0, 1):
                valid = ins[0].address + ins[0].size + ins[0].operands[1].mem.disp == address
            if valid and slot == 4:
                valid = ins[1].operands[0].imm == ins[-1].address and ins[3].operands[0].imm == 0x1409E598C
            if not valid:
                errors.append({'kind': 'operation_exception', 'table': table, 'slot': slot, 'va': key, 'instructions': shape})
            record = {'va': key, 'slot': slot, 'schema_equal': valid,
                      'instructions': [{'ea': hex(x.address), 'text': x.mnemonic+' '+x.op_str} for x in ins],
                      'full_capture_present': capture.exists()}
            if capture.exists():
                captured = json.loads(capture.read_text(encoding='utf8'))
                chunks = []
                captured_bytes = {}
                for chunk in captured['chunks']:
                    start = int(chunk['start'], 16)
                    blob = bytes.fromhex(chunk['bytes_hex'])
                    equal = image[start-BASE:start-BASE+len(blob)] == blob
                    chunks.append({'start': chunk['start'], 'end': chunk['end'], 'bytes': len(blob), 'original_pe_equal': equal})
                    captured_bytes.update({start+i: value for i, value in enumerate(blob)})
                    if not equal:
                        errors.append({'kind': 'capture_pe_mismatch', 'va': key})
                decoded_bytes = {x.address+i: value for x in ins for i, value in enumerate(x.bytes)}
                # Every captured byte must belong to the inspected function schema;
                # no uninspected tail/chunk is accepted merely because it matches PE.
                if captured_bytes != decoded_bytes:
                    errors.append({'kind': 'function_extent_exception', 'va': key,
                                   'captured_bytes': len(captured_bytes), 'inspected_bytes': len(decoded_bytes)})
                record.update(path=capture.relative_to(ROOT).as_posix(),
                              sha256=hashlib.sha256(capture.read_bytes()).hexdigest(), chunks=chunks)
            else:
                missing.append(key)
            if slot == 3 and valid:
                record['type_information'] = hex(ins[0].address+ins[0].size+ins[0].operands[1].mem.disp)
            operations[key] = record
            records[str(slot)] = key
        tables[table] = {'start': table, 'end': hex(address+48), 'methods': entry['methods'], 'slots': entry['slots'], 'bytes_hex': actual.hex(),
                         'original_pe_equal': actual == expected, 'operation_records': records}
        for name in entry['methods']:
            if name in methods:
                errors.append({'kind': 'duplicate_method', 'method': name})
            methods[name] = {'table': table, 'invoker': entry['slots'][2], 'operation_records': records}
    sys.path.insert(0, str(ROOT / 'tools'))
    import verify_native_models
    names = set()
    import importlib
    for module in verify_native_models.MODULES:
        names.update(importlib.import_module('model_inventory.'+module).METHODS)
    if set(methods) != names or len(methods) != 275 or len(tables) != 174 or len(operations) != 870:
        errors.append({'kind': 'scope_mismatch', 'methods': len(methods), 'tables': len(tables), 'operations': len(operations),
                       'missing_methods': sorted(names-set(methods)), 'extra_methods': sorted(set(methods)-names)})
    helpers = {}
    for name in ('f360e0', '7fe6a0', '7fe650', '7fe790', '70ff90'):
        path = DIRECTORY / 'functions' / ('0x140'+name+'.json')
        captured = json.loads(path.read_text(encoding='utf8'))
        chunks = []
        for chunk in captured['chunks']:
            start = int(chunk['start'], 16)
            blob = bytes.fromhex(chunk['bytes_hex'])
            equal = image[start-BASE:start-BASE+len(blob)] == blob
            chunks.append({'start': chunk['start'], 'end': chunk['end'], 'bytes': len(blob), 'original_pe_equal': equal})
            if not equal:
                errors.append({'kind': 'holder_helper_pe_mismatch', 'function': name})
        helpers['0x140'+name] = {'path': path.relative_to(ROOT).as_posix(),
                               'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'chunks': chunks,
                               'instruction_sites': captured['instructions']}
    return {'build': 131585, 'host_calls': False, 'semantic_completion_proven': False,
            'original_pe_sha256': hashlib.sha256(image).hexdigest(),
            'inventory': source.relative_to(ROOT).as_posix(), 'inventory_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'validated': not errors and not missing, 'errors': errors, 'missing_full_captures': sorted(set(missing)),
            'methods': methods, 'tables': tables, 'operations': operations, 'holder_helpers': helpers,
            'contracts': {'0': 'copy to caller-provided RDX; return RDX; table+borrowed env; source unchanged',
                          '1': 'same inline copy ABI; not heap clone, no source clearing',
                          '2': 'invoker ABI reviewed separately per named method; not reclassified by this audit',
                          '3': 'return static type-information address via RAX',
                          '4': 'DL==0 no-op; nonzero tailcalls host delete(RCX,16); no environment release or zeroing',
                          '5': 'return borrowed address RCX+8, not environment value'},
            'holder_contracts': {
                'F360E0': 'Clones source target via slot0 into temporary56B storage, clones again into allocated64B holder, registers METHOD Var, destroys temporary target, releases temporary Var/key, destroys original source target and clears source56. This is not a Lua allocation ABI.',
                '7FE6A0': 'METHOD copy allocates independent64B holder, initializes target56=NULL then slot0 clones nonNULL source target; source owner not consumed.',
                '7FE650': 'NonNULL holder: slot4 target destruction with DL=(target!=holder), clears target56, unconditionally frees holder. Does not clear caller Var payload pointer.',
                '7FE790': 'Destroys target with independently computed allocation flag, clears target56; incoming flag bit0 controls holder allocation deletion.',
                '70FF90': 'Prepared destination required: NULL source does no destination write; inline source invokes slot1 into destination then slot4 destroys old source target and clears source56; heap source transfers pointer and clears source56.'},
            'limits': ['Exact275 selected registered method closures only; other callable families have different slot0/1 ABIs.',
                       'No runtime environment lifetime lease, reentrancy, thread safety or output delivery asserted.',
                       'No whole-program method closure table length assertion beyond independently checked48B selected prefix.']}


if __name__ == '__main__':
    report = audit()
    destination = DIRECTORY / 'independent-method-closure-review.json'
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'validated': report['validated'], 'errors': len(report['errors']),
                      'missing_full_captures': len(report['missing_full_captures']), 'report': str(destination)}))
    raise SystemExit(0 if report['validated'] else 1)
