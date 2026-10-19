"""Replay FX registration/contract gaps and check unchanged production objects.

Static input comes from IDA; validation independently decodes raw bytes.
Runs only disposable compiler/native regressions, never contacts the DAW.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'
BASE = 0x140000000


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out/'tool.py')
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'commands': [], 'numeric_endpoint_changes': [],
              'limits': ['No new host calls, API support, deployment or whole-goal completion.',
                         'Catalogue candidate is generated evidence only; maintained catalogue remains unchanged.',
                         'Native regression and object equality do not add live observer/audio or lifetime coverage.']}
    seen = set()
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    def retained(path):
        path = Path(path).resolve()
        if path not in seen:
            report['inputs'].append({'path': str(path), 'sha256': sha(path)}); seen.add(path)
        return path
    def read(path): return load(retained(path))
    def run(argv, cwd=ROOT):
        proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding='utf-8', timeout=300)
        report['commands'].append({'argv': [str(x) for x in argv], 'cwd': str(cwd), 'exit': proc.returncode,
                                   'stdout': proc.stdout, 'stderr': proc.stderr})
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        check('command '+str(argv[0])+' '+str(argv[-1]), proc.returncode == 0)
        return proc
    try:
        files = ('tools/extract_structured_bindings_ida.py', 'tools/generate_thunk_catalogue.py',
                 'tools/verify_fx_contract_gap.py', 'sdk/backend/live/sv_layout.h', 'sdk/backend/live/sv_thunk.c')
        for name in files:
            target = out/'sources'/name; target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/name, target); retained(target)
        old = read(BATCH/'registrations-v1/registrations.json')
        new = read(BATCH/'registrations-v2/registrations.json')
        check('same original image authority', old['input_sha256'] == new['input_sha256'] == sha(ROOT/'captures/synthv-unpacked-fixed.exe'))
        check('current extractor identity', sha(out/'sources/tools/extract_structured_bindings_ida.py') == new['tool_sha256'])
        image = retained(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); decoder.detail = True
        check('all ten bounded methods retained', old['methods'].keys() == new['methods'].keys() and len(new['methods']) == 10)
        for name, entry in new['methods'].items():
            previous = old['methods'][name]
            for key in ('table', 'invoker', 'body', 'table_site', 'name_site', 'factory_call', 'table_hex', 'body_hex', 'body_end'):
                check(name+' unchanged binding '+key, entry[key] == previous[key])
            address = int(entry['body'], 16); body = bytes.fromhex(entry['body_hex'])
            check(name+' whole body matches authority', body == image[address-BASE:int(entry['body_end'], 16)-BASE])
            table = int(entry['table'], 16); prefix = bytes.fromhex(entry['table_hex'])
            check(name+' closure slot2 authority', prefix == image[table-BASE:table-BASE+24] and
                  int.from_bytes(prefix[16:24], 'little') == int(entry['invoker'], 16))
            instructions = list(decoder.disasm(body, address)); arity = None
            for i, insn in enumerate(instructions):
                if insn.address-address >= 256 or i >= 96 or insn.group(capstone.CS_GRP_JUMP) or insn.group(capstone.CS_GRP_CALL) or insn.group(capstone.CS_GRP_RET): break
                args = insn.operands
                if insn.mnemonic != 'mov' or len(args) != 2 or args[0].type != X86_OP_REG or args[1].type != X86_OP_MEM: continue
                if insn.reg_name(args[1].mem.base) != 'r8' or args[1].mem.disp != 16 or args[0].size != 4: continue
                cmp, branch = instructions[i+1:i+3]; operands = cmp.operands
                if branch.mnemonic not in ('je', 'jne') or len(operands) != 2 or operands[0].type != X86_OP_REG or operands[0].reg != args[0].reg: continue
                if cmp.mnemonic == 'test' and operands[1].type == X86_OP_REG and operands[1].reg == args[0].reg: arity = 0
                elif cmp.mnemonic == 'cmp' and operands[1].type == X86_OP_IMM: arity = operands[1].imm
                if arity is not None:
                    check(name+' addressed arity evidence', [int(r['ea'], 16) for r in entry['arity_evidence']] == [insn.address, cmp.address, branch.address])
                    break
            check(name+' independent numeric arity', arity == entry['arity'] and arity in (0, 1))
            check(name+' only repaired missing arity', previous['arity'] == arity or name == 'TrackMixer.setFxParams' and previous['arity'] is None and arity == 1)
        spec = importlib.util.spec_from_file_location('frozen_binding_extractor', out/'sources/tools/extract_structured_bindings_ida.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        instructions = read(BATCH/'static-v1/legacyFxSetterCandidate.json')['instructions']
        arity, evidence = module.extract_entry_arity(instructions)
        check('real long prologue regression', arity == 1 and next(i for i,r in enumerate(instructions) if r == evidence[0]) >= 20)
        for mnemonic in ('call rax', 'jmp loc_140BA42EF', 'ret', 'int3'):
            altered = copy.deepcopy(instructions); altered[1]['text'] = mnemonic
            check('conservative window ends at '+mnemonic, module.extract_entry_arity(altered) == (None, []))
        altered = copy.deepcopy(instructions); pos = next(i for i,r in enumerate(instructions) if r == evidence[0])
        altered[pos+1]['text'] = 'mov edi, 1'
        check('clobbered argc is not arity', module.extract_entry_arity(altered) == (None, []))
        altered = copy.deepcopy(instructions); altered[pos+2]['text'] = 'nop'
        check('comparison without equality branch rejects', module.extract_entry_arity(altered) == (None, []))
        candidate = BATCH/'catalogue-candidate-v1'; generated = read(candidate/'report.json')
        check('generator baseline exact and one addition', generated['status'] == 'generated' and generated['baseline_exact'] is True and
              set(generated['additions']) == {'TrackMixer.setFxParams'})
        for kind in ('tables', 'arities', 'returns'):
            current = read(ROOT/f'captures/thunk-{kind}.json'); proposed = read(candidate/f'thunk-{kind}.json')
            if kind == 'returns': check('return classes preserved', proposed == current)
            else:
                check('candidate exactly one addition '+kind, set(proposed)-set(current) == {'TrackMixer.setFxParams'} and
                      all(proposed[k] == v for k,v in current.items()))
        current_c = retained(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
        proposed_c = retained(candidate/'sv_thunk_tables.c').read_text(encoding='utf-8')
        check('candidate correct typed identity', '{ "TrackMixer.setFxParams", 0x14159b5d8ULL, 1, NULL },' in proposed_c)
        check('candidate not promoted', 'TrackMixer.setFxParams' not in current_c)
        live = read(BATCH/'tree-setter-live-v2/report.json'); gate = read(BATCH/'tree-setter-replay-v1/report.json')
        check('independent scoped live evidence remains closed', live['restored'] is True and live['pending_remote_completion'] is False and
              gate['status'] == 'passed_raw_scoped_native_fx_setter_matrix' and all(c['passed'] for c in gate['checks']))
        for item in gate['inputs']: check('closed live input '+item['path'], sha(retained(item['path'])) == item['sha256'])
        for step in live['steps']:
            if step['label'] not in ('all-lower', 'all-upper'): continue
            q, observed = read(step['request']), read(step['output'])
            values = q['fxWrite']['values']; actual = observed['after']['tracks'][0]['mixer']['fxValues']
            for i, (input, output) in enumerate(zip(values, actual)):
                if i in (0, 5, 17, 21, 22): continue
                if input != output: report['numeric_endpoint_changes'].append({'case': step['label'], 'field_index': i, 'input_double': input, 'getter_double': output})
        check('getter preDelay endpoint exceeds decimal bound', any(r['case'] == 'all-upper' and r['field_index'] == 23 and
              r['input_double'] == .2 and r['getter_double'] == .20000000298023224 for r in report['numeric_endpoint_changes']))
        # Recompile all SDK units from current maintained sources, into this
        # disposable directory only. No product library/DLL is replaced.
        actual = out/'actual'; rebuilt = out/'rebuilt'; actual.mkdir(); rebuilt.mkdir()
        archive = ROOT/'sdk/lib/libsv_live.a'; before_sha = sha(retained(archive))
        run(['ar', 'x', str(archive)], actual)
        units = {'sv_access.o':'sv_access.c','sv_cores.o':'sv_cores.c','sv_track.o':'sv_track.c',
                 'sv_ref_offsets.o':'sv_scalar_setters.cpp','sv_thunk.o':'sv_thunk.c','sv_thunk_tables.o':'sv_thunk_tables.c',
                 'sv_live.o':'sv_live.c','sv_automation.o':'sv_automation.c','sv_fx.o':'sv_fx.c','sv_voice.o':'sv_voice.c'}
        check('ten archive members', {p.name for p in actual.iterdir()} == set(units))
        for member, source in units.items():
            compiler, flags = ('g++', ['-std=c++20','-fno-exceptions','-fno-rtti']) if source.endswith('.cpp') else ('gcc', [])
            run([compiler, '-c', *flags, '-O2', '-Wall', '-Wextra', '-I', 'include', '-I', 'backend/live', 'backend/live/'+source, '-o', str(rebuilt/member)], ROOT/'sdk')
            check('whole current object identical '+member, (rebuilt/member).read_bytes() == (actual/member).read_bytes())
        check('product archive unchanged', sha(archive) == before_sha)
        run([sys.executable, '-X', 'utf8', 'sdk/tests/run_native_regressions.py'])
        run([sys.executable, '-X', 'utf8', 'tools/check_re_free.py'])
        report['status'] = 'passed_fx_registration_and_private_contract_gap'
    except Exception as exc: report.update(status='failed', failure=repr(exc)); raise
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'endpoint_changes': report['numeric_endpoint_changes']}))


if __name__ == '__main__': main()
