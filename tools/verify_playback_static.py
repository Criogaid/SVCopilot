"""Replay Playback registration/instruction contracts; never calls the host."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP, X86_REG_RSP
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/playback-v1'
p = argparse.ArgumentParser(); p.add_argument('--out', type=Path, required=True)
a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True); (out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status':'incomplete','checks':[],'inputs':[],
          'limits':['STATIC only: current Playback consumers remain unfixed, no new live play/pause/seek or read proof.']}
def check(label, passed):
    report['checks'].append({'label':label,'passed':bool(passed)}); assert passed,label
def retained(path):
    report['inputs'].append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}); return json.loads(path.read_bytes())
try:
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes(); base = 0x140000000
    check('authoritative input', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    decoder = capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); decoder.detail = True
    rows, ins, tables = {}, {}, []
    for phase in ('static-v1','static-v2'):
        folder = BATCH/phase; index = retained(folder/'index.json')
        check(phase+' IDA identity', index['input_sha256'] == hashlib.sha256(image).hexdigest() and Path(index['idb_path']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
        for item in index['functions']:
            row = retained(folder/(item['label']+'.json')); start, end = int(row['va'],16),int(row['end_va'],16)
            check('whole function '+item['label'], bytes.fromhex(row['bytes_hex']) == image[start-base:end-base])
            rows[item['label']] = row; ins[item['label']] = list(decoder.disasm(bytes.fromhex(row['bytes_hex']),start))
        for row in index['tables']:
            start=int(row['va'],16); raw=bytes.fromhex(row['bytes_hex'])
            check('whole table '+row['va'], raw == image[start-base:start-base+len(raw)] and row['slots'] == [hex(x[0]) for x in struct.iter_unpack('<Q',raw)])
            tables.append(row)
    check('15 whole functions and five tables', len(rows) == 15 and len(tables) == 5)
    methods = retained(BATCH/'static-v1/methods.json'); registrations = retained(BATCH/'registrations-v1/registrations.json')['methods']
    layout = without_comments((BATCH/'static-v1/sources/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
    def macro(name): return int(re.search(r'^#define\s+'+name+r'\s+(0x[0-9a-fA-F]+|[0-9]+)',layout,re.M).group(1),0)
    def calls(label): return [i.operands[0].imm for i in ins[label] if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM]
    def rip_targets(label):
        return [i.address+i.size+op.mem.disp for i in ins[label] if i.mnemonic == 'lea' for op in i.operands if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP]
    def memory(label, displacement): return [i for i in ins[label] if any(op.type == X86_OP_MEM and op.mem.disp == displacement for op in i.operands)]
    for method in ('getStatus','getPlayhead','play','pause','seek'):
        name='PlaybackControl.'+method; known=methods[name]; actual=registrations[name]
        table, closure, body = (int(known[key],16) for key in ('table','closure','body'))
        check(name+' closure slot2', struct.unpack_from('<Q',image,table-base+16)[0] == closure and calls(method+'Closure') == [body])
        check(name+' actual registration', known['table'] == actual['table'] and known['body'] == actual['body'] and actual['arity'] == (1 if method == 'seek' else 0))
        for key in ('name_site','table_site'):
            site=int(actual[key],16); raw=image[site-base:site-base+7]; target=site+7+int.from_bytes(raw[3:7],'little',signed=True)
            check(name+' RIP registration '+key, raw[:2] == b'\x48\x8d' and raw[2]&0xc7 == 5 and (target == table if key == 'table_site' else image[target-base:target-base+len(method)+1] == method.encode()+b'\0'))
        site=int(actual['factory_call'],16)
        check(name+' registration userdata factory', image[site-base] == 0xe8 and site+5+int.from_bytes(image[site-base+1:site-base+5],'little',signed=True) == 0x140f360e0)
        check(name+' typed Playback RTTI', macro('SV_TD_PLAYBACK') in rip_targets(method+'Body') and macro('SV_TD_NESTED_OBJECT') in rip_targets(method+'Body'))
    check('status int32+90h', any(i.mnemonic == 'mov' and i.operands[0].size == 4 for i in memory('getStatusBody',0x90)))
    check('status owned String result tag', 0x1415c3a50 in rip_targets('getStatusBody'))
    check('head NUMBER result and direct native', 0x1415c1000 in rip_targets('getPlayheadBody') and macro('SV_VA_PLAYBACK_HEAD_NATIVE') in calls('getPlayheadBody'))
    for method, native in (('play','PLAYBACK_PLAY_NATIVE'),('pause','PLAYBACK_PAUSE_NATIVE')):
        check(method+' official VOID/direct native', macro('SV_VA_'+native) in calls(method+'Body') and 0x1415c0cc0 in rip_targets(method+'Body'))
    check('play effective DL input', any(i.mnemonic == 'movzx' and i.op_str == 'ebp, dl' for i in ins['PLAYBACK_PLAY_NATIVE']))
    check('play R9B spill is not an effective read', any(i.address == 0x140ab6d2a and i.mnemonic == 'mov' and i.op_str.endswith(', r9b') for i in ins['PLAYBACK_PLAY_NATIVE']) and
          not any(op.type == X86_OP_MEM and op.mem.base == X86_REG_RSP and op.mem.disp == 0x78 for i in ins['PLAYBACK_PLAY_NATIVE'] for op in i.operands))
    for offset in (0x78,0x70,0x98,0x90,0x68,0xa0): check('head branch offset '+hex(offset), bool(memory('PLAYBACK_HEAD_NATIVE',offset)))
    rate_load = next(i for i in ins['PLAYBACK_HEAD_NATIVE'] if i.mnemonic == 'movd' and any(op.type == X86_OP_MEM and op.mem.disp == 0x14 for op in i.operands))
    paused_load = next(i for i in ins['PLAYBACK_HEAD_NATIVE'] if i.mnemonic == 'movsd' and any(op.type == X86_OP_MEM and op.mem.disp == 0x68 for op in i.operands))
    check('eager stream rate read before state4 result',rate_load.address == 0x140ab7944 and rate_load.address < paused_load.address)
    check('state4 conditional branch occurs after eager load',any(i.mnemonic == 'jne' and rate_load.address < i.address < paused_load.address for i in ins['PLAYBACK_HEAD_NATIVE']))
    check('head samples divided by stream rate', any(i.mnemonic == 'cvtsi2sd' and i.op_str == 'xmm0, rax' for i in ins['PLAYBACK_HEAD_NATIVE']) and any(i.mnemonic == 'divsd' for i in ins['PLAYBACK_HEAD_NATIVE']) and bool(memory('PLAYBACK_HEAD_NATIVE',0x14)))
    pause_transfers = [i.operands[0].imm for i in ins['PLAYBACK_PAUSE_NATIVE'] if i.mnemonic in ('call','jmp') and i.operands[0].type == X86_OP_IMM]
    check('pause tail fallback is distinct from start', 0x140ab7260 in pause_transfers and macro('SV_VA_PLAYBACK_PLAY_NATIVE') not in pause_transfers)
    check('seek clamps through MAXSD then sample cast', any(i.mnemonic == 'maxsd' and i.op_str == 'xmm6, xmm1' for i in ins['seekBody']) and any(i.mnemonic == 'cvttsd2si' and i.op_str == 'rdx, xmm1' for i in ins['seekBody']))
    check('seek direct notification/VOID, no newUndo entry', 0x140d9b120 in calls('seekBody') and 0x1415c0cc0 in rip_targets('seekBody') and 0x140d9a9f0 not in calls('seekBody'))
    for row in retained(BATCH/'static-v1/sources/manifest.json'):
        check('retained consumer '+row['path'], hashlib.sha256((BATCH/'static-v1/sources'/row['path']).read_bytes()).hexdigest() == row['sha256'])
    source = without_comments((BATCH/'static-v1/sources/sdk/backend/live/sv_live.c').read_text(encoding='utf-8'))
    status = source.split('sv_playback_status_t sv_playback_get_status(',1)[1].split('typedef struct',1)[0]
    check('consumer gap status caller raw read', 'SV_PLAYBACK_FIELD_STATUS' in status and 'sv_run_on_main_thread' not in status and 'SV_TD_PLAYBACK' not in status)
    check('head minimum span must exceed old status span', macro('SV_PLAYBACK_ACCESS_BYTES') == 0x94 and 0xa0+8 > macro('SV_PLAYBACK_ACCESS_BYTES'))
    report['status']='passed_playback_static_admission_consumers_unfixed'
finally: (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))
