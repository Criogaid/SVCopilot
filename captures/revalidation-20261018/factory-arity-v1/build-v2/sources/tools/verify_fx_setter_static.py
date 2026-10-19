"""Replay FX setter binding/signature/transaction facts; no host calls.

The retained generic registration extractor searches only20 instructions for
arity. This body has a longer prologue; decode its explicit load/compare here.
This does not add the method to a catalogue or admit live setter execution.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'
BASE = 0x140000000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'inputs': [], 'checks': [],
              'limits': ['STATIC binding, effective BODY signature and transaction/selected store facts only.',
                         'No host calls, catalogue changes or public FX setter implementation.',
                         'No complete dictionary validation, boundary/NaN/undo/notification/audio live proof.']}

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        assert condition, label

    def read(path):
        raw = Path(path).read_bytes()
        report['inputs'].append({'path': str(Path(path).resolve()), 'sha256': hashlib.sha256(raw).hexdigest()})
        return json.loads(raw)

    def tokens(path):
        return re.findall(r'\w+|[^\w\s]', without_comments(path.read_text(encoding='utf-8-sig')))

    try:
        image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        digest = hashlib.sha256(image).hexdigest()
        check('authority image', digest == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        functions, tables = {}, {}
        for directory in ('static-v1', 'static-v2'):
            index = read(BATCH/directory/'index.json')
            check('authority '+directory, index['input_sha256'] == digest and
                  Path(index['idb_path']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
            for entry in index['functions']:
                row = read(BATCH/directory/(entry['label']+'.json'))
                start, end = int(row['va'], 16), int(row['end_va'], 16)
                raw = bytes.fromhex(row['bytes_hex'])
                check('whole bytes '+entry['label'], raw == image[start-BASE:end-BASE])
                ins = list(decoder.disasm(raw, start))
                check('complete decode '+entry['label'], sum(item.size for item in ins) == len(raw))
                functions[entry['label']] = ins
            for table in index['tables']:
                start = int(table['va'], 16)
                raw = bytes.fromhex(table['bytes_hex'])
                check('table bytes '+hex(start), raw == image[start-BASE:start-BASE+len(raw)])
                tables[start] = [value[0] for value in struct.iter_unpack('<Q', raw)]
        check('five whole functions', len(functions) == 5)
        check('three-slot closure prefix', tables == {0x14159B5D8: [0x140B8ECE0, 0x140B8ED00, 0x140B8ED20]})

        def calls(name):
            return [(i.address, i.operands[0].imm) for i in functions[name]
                    if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM]

        def at(address):
            return next(i for seq in functions.values() for i in seq if i.address == address)

        def reg(i, operand):
            return i.reg_name(operand.reg) if operand.type == X86_OP_REG else None

        registration = read(BATCH/'registrations-v1/registrations.json')['methods']['TrackMixer.setFxParams']
        check('registration table/closure/body', [int(registration[k], 16) for k in ('table', 'invoker', 'body')] ==
              [0x14159B5D8, 0x140B8ED20, 0x140BA42A0])
        for field, target in (('table_site', 0x14159B5D8), ('name_site', None)):
            i = at(int(registration[field], 16))
            mem = i.operands[-1]
            check('RIP LEA '+field, i.mnemonic == 'lea' and mem.type == X86_OP_MEM and i.reg_name(mem.mem.base) == 'rip')
            address = i.address+i.size+mem.mem.disp
            check('literal target '+field, address == target if target else image[address-BASE:address-BASE+12] == b'setFxParams\0')
        check('native userdata factory registration', (int(registration['factory_call'], 16), 0x140F360E0) in calls('mixerRegistration'))
        check('closure calls BODY once', [target for _, target in calls('fxSetterClosure')] == [0x140BA42A0])
        check('closure adjusts env cell', any(i.mnemonic == 'add' and reg(i, i.operands[0]) == 'rcx' and
              i.operands[1].type == X86_OP_IMM and i.operands[1].imm == 8 for i in functions['fxSetterClosure']))

        load, compare = at(0x140BA42EF), at(0x140BA42F3)
        check('arity from CallContext+10', load.mnemonic == 'mov' and reg(load, load.operands[0]) == 'edi' and
              load.operands[1].type == X86_OP_MEM and load.reg_name(load.operands[1].mem.base) == 'r8' and load.operands[1].mem.disp == 16)
        check('arity1 compare', compare.mnemonic == 'cmp' and reg(compare, compare.operands[0]) == 'edi' and compare.operands[1].imm == 1)
        check('old extractor prologue limitation recorded', registration['arity'] is None and registration['arity_evidence'] == [])
        check('owned self unwrap before typed Mixer', [(site, target) for site, target in calls('legacyFxSetterCandidate') if 0x140BA4380 <= site < 0x140BA43CB] ==
              [(0x140BA43A0, 0x140A0B4F0), (0x140BA43A9, 0x140BC2FA0), (0x140BA43C6, 0x140A0B4F0)])
        mixer_type = at(0x140BA43B3)
        check('numeric Mixer RTTI target', mixer_type.mnemonic == 'lea' and
              mixer_type.address+mixer_type.size+mixer_type.operands[1].mem.disp == 0x1418B6660)
        tx = [(site, target) for site, target in calls('legacyFxSetterCandidate') if target in (0x140C11CF0, 0x140C11B30)]
        check('one prepare and one commit', tx == [(0x140BA4422, 0x140C11CF0), (0x140BA6822, 0x140C11B30)])
        history = at(0x140BA681D)
        check('native history true', history.mnemonic == 'mov' and reg(history, history.operands[0]) == 'dl' and history.operands[1].imm == 1)
        result = at(0x140BA682B)
        check('VOID result tag', result.mnemonic == 'lea' and result.address+result.size+result.operands[1].mem.disp == 0x1415C0CC0)

        stores = [(0x140BA466B, 0x58, 1), (0x140BA476B, 0x5C, 4), (0x140BA486B, 0x60, 4),
                  (0x140BA49B2, 0x64, 4), (0x140BA4AF7, 0x68, 4), (0x140BA5A69, 0xA0, 1),
                  (0x140BA5C02, 0xA4, 4), (0x140BA5D95, 0xA8, 4), (0x140BA5F36, 0xAC, 4),
                  (0x140BA61E5, 0xB0, 4), (0x140BA6318, 0xB4, 1), (0x140BA64E3, 0xB8, 4),
                  (0x140BA6672, 0xBC, 4), (0x140BA67F7, 0xC0, 4)]
        for address, offset, size in stores:
            i = at(address)
            check('typed Mixer store '+hex(address), i.mnemonic.startswith('mov') and i.operands[0].type == X86_OP_MEM and
                  i.reg_name(i.operands[0].mem.base) == 'r12' and i.operands[0].mem.disp == offset and i.operands[0].size == size)
        check('all selected stores enclosed by transaction', all(tx[0][0] < address < tx[1][0] for address, _, _ in stores))
        check('filter dictionary keys1..3 unsigned admission', at(0x140BA4F1A).mnemonic == 'lea' and
              at(0x140BA4F1A).operands[1].mem.disp == -1 and at(0x140BA4F1D).mnemonic == 'cmp' and
              at(0x140BA4F1D).operands[1].imm == 2 and at(0x140BA4F20).mnemonic == 'ja')
        for address, offset in ((0x140BA5095, 0x70), (0x140BA51D2, 0x74), (0x140BA52FF, 0x78)):
            i = at(address)
            check('indexed filter float store '+hex(address), i.mnemonic == 'movss' and
                  i.operands[0].mem.disp == offset and i.operands[0].mem.scale == 4 and i.reg_name(i.operands[0].mem.index) == 'r12')

        # Verify the old getter evidence against authority before comparing
        # schemas. A getter dictionary is not automatically valid setter input.
        getter = read(ROOT/'captures/revalidation-20261018/fx-sdk-v1/static-v1/fx_builder.json')
        start, end = int(getter['va'], 16), int(getter['end_va'], 16)
        getter_raw = bytes.fromhex(getter['bytes_hex'])
        check('retained whole getter builder original bytes', getter_raw == image[start-BASE:end-BASE])
        getter_ins = list(decoder.disasm(getter_raw, start))
        check('complete getter builder decode', sum(i.size for i in getter_ins) == len(getter_raw))

        def literals(sequence):
            values = {}
            for i in sequence:
                if i.mnemonic != 'lea' or len(i.operands) != 2:
                    continue
                op = i.operands[1]
                if op.type != X86_OP_MEM or i.reg_name(op.mem.base) != 'rip':
                    continue
                address = i.address+i.size+op.mem.disp
                if not BASE <= address < BASE+len(image):
                    continue
                text = image[address-BASE:address-BASE+80].split(b'\0')[0]
                if text and all(32 <= value < 127 for value in text):
                    values.setdefault(text.decode('ascii'), []).append(hex(i.address))
            return values

        setter_literals = literals(functions['legacyFxSetterCandidate'])
        getter_literals = literals(getter_ins)
        check('setter eq vs getter postRoomEq', 'eq' in setter_literals and 'postRoomEq' not in setter_literals and
              'postRoomEq' in getter_literals and 'eq' not in getter_literals)
        check('setter dryWet vs getter dryWetRatio', 'dryWet' in setter_literals and 'dryWetRatio' not in setter_literals and
              'dryWetRatio' in getter_literals and 'dryWet' not in getter_literals)
        type_slot = at(0x140BA61DE)
        check('setter reverb type uses integer conversion slot', type_slot.mnemonic == 'mov' and
              type_slot.operands[1].type == X86_OP_MEM and type_slot.operands[1].mem.disp == 0x10 and
              at(0x140BA61E2).mnemonic == 'call' and at(0x140BA61E5).operands[1].size == 4)
        check('getter emits reverb string choices', {'clean', 'hall', 'room'}.issubset(getter_literals))
        check('setter no getter string-choice literal conversion', {'clean', 'hall'}.isdisjoint(setter_literals))
        for address, expected in ((0x140BA4938, 30.0), (0x140BA4946, 5.0)):
            i = at(address)
            target = i.address+i.size+i.operands[1].mem.disp
            check('room size raw bound '+str(expected), i.mnemonic == 'movsd' and
                  struct.unpack_from('<d', image, target-BASE)[0] == expected)
        for address, mnemonic in ((0x140BA4995, 'comisd'), (0x140BA4999, 'cmovbe'),
                                  (0x140BA49A2, 'comisd'), (0x140BA49A6, 'cmovbe'),
                                  (0x140BA49AE, 'cvtpd2ps')):
            check('room size finite clamp selection '+hex(address), at(address).mnemonic == mnemonic)
        report.update(setter_literals=setter_literals, getter_literals=getter_literals,
                      schema_mismatches=['eq/postRoomEq', 'dryWet/dryWetRatio', 'reverb numeric conversion/string getter'])
        for file in ('sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_fx.c', 'sdk/include/sv_sdk.h'):
            check('execution tokens retained '+file, tokens(ROOT/file) == tokens(BATCH/'before-v1'/file))
        check('setter absent from generated catalogue', 'TrackMixer.setFxParams' not in json.loads((ROOT/'captures/thunk-tables.json').read_bytes()))
        report.update(status='passed_static_fx_setter_binding_partial', effective_body_arity=1,
                      selected_mixer_stores=[{'va': hex(a), 'offset': hex(o), 'bytes': n} for a, o, n in stores])
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__':
    main()
