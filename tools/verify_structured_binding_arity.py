"""Replay the bounded Mixer arity extraction against captured bytes.

No DAW calls, IDA edits, catalogue updates or deployment. Requires Capstone
and the original unpacked image; output must be a new directory in captures.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

from extract_structured_bindings_ida import extract_entry_arity

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/fx-setters-v1'
BASE = 0x140000000
IMAGE_SHA256 = 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'captures'):
        parser.error('Output must be NEW below captures')
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'methods': {},
              'limits': ['Ten selected static Mixer registrations, not exhaustive ABI or live proof.',
                         'This checks the observed entry patterns and explicit negative cases; '
                         'it does not prove a general register-dataflow parser.',
                         'No catalogue or product changes are accepted by this verifier.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        if not passed:
            raise AssertionError(label)

    def retain(path):
        report['inputs'].append({'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})
        return path

    def read(path):
        return json.loads(retain(path).read_text(encoding='utf-8'))

    try:
        retain(Path(__file__).resolve())
        retain(ROOT / 'tools/extract_structured_bindings_ida.py')
        image_path = retain(ROOT / 'captures/synthv-unpacked-fixed.exe')
        check('authoritative image SHA256', sha(image_path) == IMAGE_SHA256)
        raw = image_path.read_bytes()
        previous = read(BATCH / 'registrations-v1/registrations.json')
        current = read(BATCH / 'registrations-v2/registrations.json')
        check('both captures use authority', previous['input_sha256'] == current['input_sha256'] == IMAGE_SHA256)
        check('capture uses current extractor', current['tool_sha256'] == sha(ROOT / 'tools/extract_structured_bindings_ida.py'))
        check('ten methods retained', len(current['methods']) == 10 and previous['methods'].keys() == current['methods'].keys())
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
        decoder.detail = True
        for name, row in current['methods'].items():
            start, end = int(row['body'], 16), int(row['body_end'], 16)
            body = bytes.fromhex(row['body_hex'])
            table = int(row['table'], 16)
            prefix = bytes.fromhex(row['table_hex'])
            check(name + ' original body bytes', body == raw[start - BASE:end - BASE])
            check(name + ' table slot2 bytes', len(prefix) == 24 and prefix == raw[table - BASE:table - BASE + 24]
                  and int.from_bytes(prefix[16:24], 'little') == int(row['invoker'], 16))
            instructions = list(decoder.disasm(body, start))
            guard = None
            for i, insn in enumerate(instructions):
                if i >= 96 or insn.address - start >= 256 or insn.group(capstone.CS_GRP_CALL) or insn.group(capstone.CS_GRP_JUMP) or insn.group(capstone.CS_GRP_RET):
                    break
                operands = insn.operands
                if insn.mnemonic != 'mov' or len(operands) != 2 or operands[0].type != X86_OP_REG or operands[1].type != X86_OP_MEM:
                    continue
                source = operands[1]
                if source.size != 4 or insn.reg_name(source.mem.base) != 'r8' or source.mem.index != 0 or source.mem.disp != 16:
                    continue
                compare, branch = instructions[i + 1:i + 3]
                args = compare.operands
                if len(args) != 2 or args[0].type != X86_OP_REG or args[0].reg != operands[0].reg or branch.mnemonic not in ('je', 'jne'):
                    continue
                count = None
                if compare.mnemonic == 'test' and args[1].type == X86_OP_REG and args[1].reg == operands[0].reg:
                    count = 0
                elif compare.mnemonic == 'cmp' and args[1].type == X86_OP_IMM:
                    count = args[1].imm
                if count is not None:
                    guard = (count, [insn.address, compare.address, branch.address])
                    break
            check(name + ' independently decoded guard', guard is not None and guard[0] == row['arity']
                  and guard[1] == [int(x['ea'], 16) for x in row['arity_evidence']])
            old = previous['methods'][name]
            check(name + ' binding identity preserved', all(old[k] == row[k] for k in
                  ('table', 'invoker', 'body', 'body_end', 'table_hex', 'body_hex', 'table_site', 'name_site', 'factory_call')))
            check(name + ' only missing FX arity repaired', old['arity'] == row['arity'] or
                  name == 'TrackMixer.setFxParams' and old['arity'] is None and row['arity'] == 1)
            report['methods'][name] = {'arity': guard[0], 'guard_addresses': [hex(x) for x in guard[1]]}

        captured = read(BATCH / 'static-v1/legacyFxSetterCandidate.json')
        check('long prologue bytes match authority', bytes.fromhex(captured['bytes_hex']) ==
              raw[int(captured['va'], 16) - BASE:int(captured['end_va'], 16) - BASE])
        instructions = captured['instructions']
        arity, evidence = extract_entry_arity(instructions)
        pos = next(i for i, row in enumerate(instructions) if row == evidence[0])
        check('actual guard after first20 instructions', arity == 1 and pos >= 20)
        for text in ('call rax', 'jmp loc_140BA42EF', 'ret', 'int3'):
            altered = copy.deepcopy(instructions)
            altered[1]['text'] = text
            check('reject before guard: ' + text, extract_entry_arity(altered) == (None, []))
        for offset, text in ((1, 'mov edi, 1'), (2, 'nop')):
            altered = copy.deepcopy(instructions)
            altered[pos + offset]['text'] = text
            check('reject broken guard: ' + text, extract_entry_arity(altered) == (None, []))
        check('empty entry rejects', extract_entry_arity([]) == (None, []))
        for count in (0, 1, 64):
            fixture = [{'ea': hex(BASE), 'text': 'mov edi, [r8+10h]'},
                       {'ea': hex(BASE + 4), 'text': f'cmp edi, {count}'},
                       {'ea': hex(BASE + 7), 'text': 'je loc_target'}]
            check('explicit bounded arity ' + str(count), extract_entry_arity(fixture)[0] == count)
        fixture[1]['text'] = 'cmp edi, 65'
        check('unaccepted arity rejects', extract_entry_arity(fixture) == (None, []))
        report['status'] = 'passed_static_mixer_arity_milestone'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__':
    main()
