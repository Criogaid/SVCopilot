"""Replay native FX input helpers and owned-child arithmetic evidence.

No host calls. Static NULL-dereference paths are documented without executing
invalid tables in Synthesizer V. Does not admit a complete setter consumer.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/fx-setters-v1'
BASE=0x140000000


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],
            'limits':['Static nested-argument signature/NULL-path facts and offline original arithmetic only.',
                      'No DAW/complete setter, input ownership trace, session/undo/observer or audio proof.',
                      'Parser radix/signature checked; arbitrary key acceptance/CRT locale behavior not executed.']}
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)});assert condition,label
    def read(path):
        path=Path(path);raw=path.read_bytes();report['inputs'].append({'path':str(path.resolve()),'sha256':hashlib.sha256(raw).hexdigest()});return json.loads(raw)
    def f32_bits(value):
        try:packed=struct.pack('<f',value)
        except OverflowError:packed=struct.pack('<f',math.copysign(math.inf,value))
        return struct.unpack('<I',packed)[0]
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        digest=hashlib.sha256(image).hexdigest()
        check('authority',digest=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);cs.detail=True
        functions={};tables={}
        for directory in ('input-static-v1','input-static-v2','input-tag-static-v1','input-scalar-static-v1'):
            index=read(BATCH/directory/'index.json');check('authority '+directory,index['input_sha256']==digest)
            for entry in index['functions']:
                row=read(BATCH/directory/(entry['label']+'.json'));start,end=int(row['va'],16),int(row['end_va'],16)
                raw=bytes.fromhex(row['bytes_hex']);check('whole original '+entry['label'],raw==image[start-BASE:end-BASE])
                decoded=list(cs.disasm(raw,start));check('complete decode '+entry['label'],sum(i.size for i in decoded)==len(raw))
                functions[entry['label']]=decoded
            for table in index['tables']:
                start=int(table['va'],16);raw=bytes.fromhex(table['bytes_hex'])
                check('original tag prefix '+hex(start),raw==image[start-BASE:start-BASE+len(raw)])
                tables[start]=[value[0] for value in struct.iter_unpack('<Q',raw)]
        body=read(BATCH/'static-v1/legacyFxSetterCandidate.json');start,end=int(body['va'],16),int(body['end_va'],16)
        check('original setter BODY',bytes.fromhex(body['bytes_hex'])==image[start-BASE:end-BASE])
        functions['body']=list(cs.disasm(bytes.fromhex(body['bytes_hex']),start));at={i.address:i for seq in functions.values() for i in seq}
        check('ten helper functions plus BODY',len(functions)==11)
        check('OBJECT getObject identity prefix',tables[0x1415C38B0][7]==0x140701470 and
              [i.mnemonic for i in functions['objectGetObject']]==['mov','ret'] and functions['objectGetObject'][0].op_str=='rax, qword ptr [rcx]')
        check('ARRAY getObject returns NULL',tables[0x1415C0E50][7]==0x140709A90 and
              [i.mnemonic for i in functions['arrayGetObject']]==['xor','ret'] and functions['arrayGetObject'][0].op_str=='eax, eax')
        check('Var object conversion uses tag38',at[0x140F3D2FB].operands[1].mem.disp==0x38 and at[0x140F3D2FF].mnemonic=='call')
        cast=at[0x140F3D31D];check('Var object conversion RTTI call',cast.mnemonic=='call' and cast.operands[0].imm==0x140A0B4F0)
        for address,target in ((0x140F3D30A,0x1418B4B80),(0x140F3D311,0x1418C5708)):
            i=at[address];check('Var object conversion TD '+hex(target),i.mnemonic=='lea' and i.address+i.size+i.operands[1].mem.disp==target)
        check('Var object helper no copied owner branch',all(not i.mnemonic.startswith('j') for i in functions['varToDynamicObject']))
        # Reuse the retained cast capture only after checking original bytes.
        # Its NULL entry branch is sufficient; no need to trust the old name.
        cast_row=read(ROOT/'captures/revalidation-20261018/fx-sdk-v1/static-v3/cast.json')
        cast_start,cast_end=int(cast_row['va'],16),int(cast_row['end_va'],16)
        check('retained RTTI original bytes',bytes.fromhex(cast_row['bytes_hex'])==image[cast_start-BASE:cast_end-BASE])
        cast_ins=list(cs.disasm(bytes.fromhex(cast_row['bytes_hex']),cast_start));cast_at={i.address:i for i in cast_ins}
        check('RTTI NULL entry return',cast_at[0x140A0B515].op_str=='rcx, rcx' and cast_at[0x140A0B518].mnemonic=='jne' and
              cast_at[0x140A0B51A].op_str=='eax, eax' and any(i.mnemonic=='ret' for i in cast_ins if 0x140A0B51A<i.address<cast_at[0x140A0B518].operands[0].imm) and
              not any(i.mnemonic=='call' for i in cast_ins if 0x140A0B51A<i.address<cast_at[0x140A0B518].operands[0].imm))
        check('filter key narrow text supplied',at[0x140BA4F12].op_str=='rcx, qword ptr [rsi]' and at[0x140BA4F15].operands[0].imm==0x140A287D0)
        check('key parser only explicit text input',at[0x140A28819].op_str=='qword ptr [rbp - 0x50], rcx')
        check('key parser decimal signed',at[0x140A2881D].op_str=='r9b, 1' and at[0x140A28824].op_str=='r8d, 0xa' and at[0x140A2882A].operands[0].imm==0x140A179FC)
        check('key parser int32 return',at[0x140A28871].op_str=='eax, edi')
        check('numeric filter key1..3',at[0x140BA4F1A].operands[1].mem.disp==-1 and at[0x140BA4F1D].operands[1].imm==2 and at[0x140BA4F20].mnemonic=='ja')
        # Exact immediate use, with no NULL test on returned RBX between the
        # object conversion and first read. Other branches release a key owner.
        segment=[i for i in functions['body'] if 0x140BA4E84<=i.address<0x140BA4EAA]
        check('filters converted object kept RBX',at[0x140BA4E84].op_str=='rbx, rax')
        check('filters conversion lacks RBX NULL guard',not any(i.mnemonic in ('test','cmp') and any(op.type!=X86_OP_MEM and i.reg_name(op.reg)=='rbx' for op in i.operands) for i in segment))
        check('filters immediately dereferenced',at[0x140BA4EAA].op_str=='rsi, qword ptr [rbx + 0x10]' and at[0x140BA4EAE].operands[1].mem.disp==0x1c)
        check('prepare precedes nested conversion',at[0x140BA4422].operands[0].imm==0x140C11CF0 and 0x140BA4422<0x140BA4E7F)
        check('lookup24B entries borrowed Var',at[0x140F396C0].operands[1].mem.disp==0x10 and at[0x140F396C4].operands[1].mem.disp==0x1c and
              at[0x140F396DD].operands[1].imm==24 and at[0x140F396EB].operands[1].imm==8)
        for label,table,slot,target,first in (
                ('bool',0x1415C3930,6,0x1407FD950,('movzx','eax, byte ptr [rcx]')),
                ('double',0x1415C1000,4,0x1407FD810,('movsd','xmm0, qword ptr [rcx]')),
                ('number',0x1415C0F80,2,0x1407FD550,('mov','eax, dword ptr [rcx]'))):
            seq=functions[label+'ScalarConversion']
            check(label+' supplied scalar tag slot',tables[table][slot]==target)
            check(label+' borrowed value-slot leaf',len(seq)==2 and (seq[0].mnemonic,seq[0].op_str)==first and seq[1].mnemonic=='ret')
        # Enumerate every register-indirect BODY call, retaining the exact
        # preceding slot load. The two env error callbacks are separate memory
        # calls; IAT lock calls do not dispatch a Var tag.
        conversions=[];env_errors=[]
        for n,i in enumerate(functions['body']):
            if i.mnemonic!='call' or i.operands[0].type==X86_OP_IMM:continue
            op=i.operands[0]
            if op.type==X86_OP_MEM:
                if i.reg_name(op.mem.base)!='rip':env_errors.append((i.address,op.mem.disp))
                continue
            prior=functions['body'][n-1]
            check('input conversion slot load '+hex(i.address),prior.mnemonic=='mov' and prior.operands[1].type==X86_OP_MEM and
                  prior.reg_name(prior.operands[0].reg)==i.reg_name(op.reg))
            conversions.append({'call':hex(i.address),'slot_offset':prior.operands[1].mem.disp})
        counts={offset:sum(row['slot_offset']==offset for row in conversions) for offset in (0x10,0x20,0x30,0x38)}
        check('all supplied argument conversion slots',len(conversions)==23 and counts=={0x10:1,0x20:15,0x30:4,0x38:3})
        check('two separate env error callbacks',env_errors==[(0x140BA4332,0x38),(0x140BA689F,0x38)])
        report['input_conversion_calls']=conversions

        arithmetic=read(BATCH/'numeric-fragments-v2/report.json');cases=read(BATCH/'numeric-fragments-v2/cases.json')
        observed_path=BATCH/'numeric-fragments-v2/native.jsonl';observed=[json.loads(line) for line in observed_path.read_text(encoding='utf-8').splitlines()]
        report['inputs'].append({'path':str(observed_path),'sha256':hashlib.sha256(observed_path.read_bytes()).hexdigest()})
        check('closed owned child arithmetic',arithmetic['status']=='passed_original_fx_arithmetic_fragments_offline' and arithmetic['child_exit_code']==0 and
              arithmetic['case_count']==len(cases)==len(observed)==343 and arithmetic['fragment_count']==15 and all(row['passed'] for row in arithmetic['checks']))
        for row in arithmetic['sources']:
            check('retained fixture source '+row['path'],hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'])
        fragments=arithmetic['fragments']
        for fragment in fragments:
            begin,end=int(fragment['start'],16),int(fragment['end'],16)
            raw=bytes.fromhex(fragment['bytes_hex']);check('original arithmetic slice '+fragment['name'],raw==image[begin-BASE:end-BASE])
            decoded=list(cs.disasm(raw,begin));check('no external calls/branches/RIP '+fragment['name'],all(i.mnemonic!='call' and not i.mnemonic.startswith('j') and
                all(op.type!=X86_OP_MEM or i.reg_name(op.mem.base)!='rip' for op in i.operands) for i in decoded))
        coverage={}
        for n,(case,value) in enumerate(zip(cases,observed)):
            fragment=fragments[case['fragment']];input_value=struct.unpack('<d',struct.pack('<Q',case['input_bits']))[0]
            result=struct.unpack('<f',struct.pack('<I',value['output_bits']))[0];lo,hi=fragment['lower'],fragment['upper']
            want=input_value
            if lo is not None and not math.isnan(input_value):
                if input_value<lo:want=lo
                elif input_value>hi:want=hi
            check('independent numeric output '+str(n),value['case']==n and value['guard'] is True and
                  (math.isnan(result) if math.isnan(want) else value['output_bits']==f32_bits(want)))
            coverage.setdefault(fragment['name'],set()).add(case['index'])
        check('all fields/index slots covered',len(coverage)==15 and all(keys==({1,2,3} if '.filters.' in name else {0}) for name,keys in coverage.items()))
        report.update(status='passed_static_fx_input_and_offline_math_partial',arithmetic_cases=343,helpers=10,
                      static_risk='ARRAY getObject NULL -> RTTI result -> unchecked filters+10h read after prepare. Do not probe invalid nested arrays in host.')
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'arithmetic_cases':343}))


if __name__=='__main__':main()
