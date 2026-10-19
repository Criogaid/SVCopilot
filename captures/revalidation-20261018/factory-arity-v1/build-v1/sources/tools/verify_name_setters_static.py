"""Replay IDA name binding/core/history evidence; never invokes the host."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/name-setters-v1'
BASE = 0x140000000
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes())
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--sources', type=Path)
p.add_argument('--checkpoint', type=Path)
a = p.parse_args()
out = a.out.resolve()
assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True)
(out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [],
          'limits': ['STATIC name setter admission, old SDK owner unfixed; no new C live name setter/undo/session/lifetime proof.']}
def check(label, value):
    report['checks'].append({'label': label, 'passed': bool(value)})
    assert value, label
def retained(path):
    report['inputs'].append({'path': str(path), 'sha256': sha(path)})
    return load(path)
try:
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    check('authoritative input', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    rows, instructions, tables = {}, {}, []
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); decoder.detail = True
    for phase in range(1, 5):
        folder = BATCH/f'static-v{phase}'; index = retained(folder/'index.json')
        check('IDA identity '+str(phase), index['input_sha256'] == hashlib.sha256(image).hexdigest() and Path(index['idb_path']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
        for item in index['functions']:
            row = retained(folder/(item['label']+'.json'))
            start, end = int(row['va'],16), int(row['end_va'],16); raw = bytes.fromhex(row['bytes_hex'])
            check('full function '+item['label'], raw == image[start-BASE:end-BASE] and item['va'] == row['va'])
            rows[item['label']] = row; instructions[item['label']] = list(decoder.disasm(raw, start))
        for table in index['tables']:
            start = int(table['va'],16); raw = bytes.fromhex(table['bytes_hex'])
            check('table '+table['va'], raw == image[start-BASE:start-BASE+len(raw)] and table['slots'] == [hex(x[0]) for x in struct.iter_unpack('<Q',raw)])
            tables.append(table)
    check('16 whole functions / five ranges', len(rows) == 16 and len(tables) == 5)
    def calls(label): return [i.operands[0].imm for i in instructions[label] if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM]
    def has_memory(label, mnemonic, offset):
        return any(i.mnemonic == mnemonic and any(op.type == X86_OP_MEM and op.mem.disp == offset for op in i.operands) for i in instructions[label])
    def rip_lea(label, address):
        return any(i.mnemonic == 'lea' and len(i.operands) > 1 and i.operands[1].type == X86_OP_MEM and
                   i.reg_name(i.operands[1].mem.base) == 'rip' and i.address+i.size+i.operands[1].mem.disp == address for i in instructions[label])
    methods = retained(BATCH/'static-v1/methods.json')
    registration = retained(BATCH/'registrations-v1/registrations.json')['methods']
    for label, name, core, event in (('track','Track.setName',0x140c0d960,0x14159d980),('group','NoteGroup.setName',0x140c0e440,0x14159dd50)):
        method, reg = methods[name], registration[name]
        table, closure, body = (int(method[k],16) for k in ('table','closure','body'))
        check(name+' registered/arity', reg['table'] == method['table'] and reg['body'] == method['body'] and reg['arity'] == 1)
        check(name+' slot2/closure', struct.unpack_from('<Q',image,table-BASE+16)[0] == closure and calls(label+'Closure') == [body])
        for field in ('table_site','name_site'):
            site = int(reg[field],16); raw = image[site-BASE:site-BASE+7]
            check(name+' registration RIP '+field, raw[:2] == b'\x48\x8d' and raw[2]&0xc7 == 5)
            target = site+7+int.from_bytes(raw[3:7],'little',signed=True)
            check(name+' registration target '+field, target == table if field == 'table_site' else image[target-BASE:target-BASE+8] == b'setName\0')
        site = int(reg['factory_call'],16)
        check(name+' userdata registration', image[site-BASE] == 0xe8 and site+5+int.from_bytes(image[site-BASE+1:site-BASE+5],'little',signed=True) == 0x140f360e0)
        check(name+' official core/VOID', core in calls(label+'Body') and rip_lea(label+'Body',0x1415c0cc0))
        check(name+' argument String slot28', has_memory(label+'Body','mov',0x28))
        check(name+' canonical owned exchange', has_memory(label+'Core','xchg',0x38))
        check(name+' native notification', 0x140d9b120 in calls(label+'Core') and rip_lea(label+'Core',event))
        check(name+' refcount release instructions', any(i.mnemonic == 'lock xadd' for i in instructions[label+'Core']))
        check(name+' separate native history path', 0x140c109b0 not in calls(label+'Core') and 0x140c104f0 not in calls(label+'Core'))
    check('Track action table ctor', rip_lea('trackActionCtor',0x14159db58))
    check('Group action table', rip_lea('groupCore',0x14159d800))
    for label, core, old, new in (('track',0x140c0d960,0x48,0x50),('group',0x140c0e440,0x48,0x50)):
        check(label+' undo old String', core in calls(label+'Undo') and has_memory(label+'Undo','mov',old))
        check(label+' redo new String', core in calls(label+'Redo') and has_memory(label+'Redo','mov',new))
    check('Track history preserves old/new color too', 0x140c0d860 in calls('trackUndo') and 0x140c0d860 in calls('trackRedo') and
          has_memory('trackUndo','mov',0x58) and has_memory('trackRedo','mov',0x5c))
    for table in tables:
        if table['va'] in ('0x14159db58','0x14159d800'): check('action seven slots '+table['va'], len(table['slots']) == 7 and table['slots'][1] == '0x140d9a530')
    for name in ('sdk/backend/live/sv_cores.c','sdk/backend/live/sv_access.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/include/sv_sdk.h'):
        check('static phase keeps execution '+name, tokens(BATCH/'before-v1'/name) == tokens(ROOT/name))
    for name in ('adapter/dwmapi.dll','sdk/lib/libsv_live.a'): check('static phase no build '+name, sha(BATCH/'before-v1'/name) == sha(ROOT/name))
    if a.checkpoint:
        cp = retained(a.checkpoint)
        check('IDA saved/readback', cp['status'] == 'saved_and_readback_passed' and cp['readback_count'] == 9 and sha(cp['notes_path']) == cp['notes_sha256'] and sha(cp['idb_path']) == cp['idb_sha256'])
    if a.sources:
        for row in retained(a.sources/'manifest.json'): check('frozen/current '+row['path'], sha(a.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
    report['status'] = 'passed_static_name_admission_sdk_owner_unfixed'
finally:
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))
