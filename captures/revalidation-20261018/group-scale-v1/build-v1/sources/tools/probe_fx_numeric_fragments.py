"""Test original FX arithmetic fragments in an owned offline child, never DAW.

Synthetic frame/register/stack inputs and appended RET are explicit. This is
not whole-BODY execution, native argument conversion or live setter evidence.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess

import capstone
from capstone.x86_const import X86_OP_MEM

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/fx-setters-v1'
BASE=0x140000000

# name, store, lower, upper, lower-XMM, upper-XMM, lower-stack, upper-stack,
# lower constant-load VA (None denotes independently checked XOR zero), upper VA.
FIELDS=[
 ('room.positionX',0x140BA476B,None,None,None,None,0,0,None,None),
 ('room.positionY',0x140BA486B,None,None,None,None,0,0,None,None),
 ('room.size',0x140BA49B2,5.,30.,6,7,0x38,0x40,0x140BA4946,0x140BA4938),
 ('room.reflectionGain',0x140BA4AF7,-15.,15.,6,7,0x40,0x38,0x140BA4A8B,0x140BA4A7D),
 ('eq.filters.freq',0x140BA5095,25.,19500.,8,7,0x38,0x60,0x140BA4ECB,0x140BA4EC3),
 ('eq.filters.gain',0x140BA51D2,-24.,24.,10,9,0x60,0x38,0x140BA4E49,0x140BA4E40),
 ('eq.filters.q',0x140BA52FF,.1,18.,11,6,0x60,0x38,0x140BA4BC0,0x140BA4ED4),
 ('eq.lowShelf.freq',0x140BA5616,20.,20000.,7,6,0x30,0x48,0x140BA5556,0x140BA5548),
 ('eq.lowShelf.gain',0x140BA57A2,-24.,24.,10,9,0x188,0x30,0x140BA4E49,0x140BA4E40),
 ('compressor.attack',0x140BA5C02,0.,.5,8,6,0x188,0x30,None,0x140BA5B38),
 ('compressor.ratio',0x140BA5D95,1.,40.,9,6,0x188,0x30,0x140BA5874,0x140BA5CCD),
 ('compressor.threshold',0x140BA5F36,-70.,12.,7,6,0x188,0x30,0x140BA5E76,0x140BA5E68),
 ('reverb.preDelay',0x140BA64E3,0.,.2,8,6,0x30,0x48,None,0x140BA63E8),
 ('reverb.decay',0x140BA6672,.1,10.,11,6,0x188,0x30,0x140BA4BC0,0x140BA65AE),
 ('reverb.dryWet',0x140BA67F7,0.,1.,8,9,0x188,0x30,None,0x140BA5874),
]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]
def f32(value):
    try:return struct.pack('<f',value)
    except OverflowError:return struct.pack('<f',math.copysign(math.inf,value))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','checks':[],'fragments':[],'commands':[],
            'limits':['Offline arithmetic only; synthetic post-conversion register/frame state plus RET.',
                      'MXCSR1f80 nearest/masked exceptions. Other rounding/exception modes not covered.',
                      'No DAW process, complete setter, nested input conversion, observer/history or audio proof.']}
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)});assert condition,label
    try:
        evidence=BATCH/'static-v1/legacyFxSetterCandidate.json';row=json.loads(evidence.read_bytes())
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authority',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        begin,end=int(row['va'],16),int(row['end_va'],16);raw=bytes.fromhex(row['bytes_hex'])
        check('whole BODY bytes',raw==image[begin-BASE:end-BASE])
        cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);cs.detail=True
        ins=list(cs.disasm(raw,begin));lookup={i.address:i for i in ins}
        check('complete BODY decode',sum(i.size for i in ins)==len(raw))
        # The original RBP=entry-68h; seven pushes and SUB130h make RSP=entry-168h.
        check('original frame relation',lookup[0x140BA42B6].op_str=='rbp, [rax - 0x68]' and
              lookup[0x140BA42BA].op_str=='rsp, 0x130' and sum(i.mnemonic=='push' for i in ins[:14])==7)
        zero=[i for i in ins if i.mnemonic in ('xorps','xorpd') and i.op_str=='xmm8, xmm8']
        check('zero lower bound source',bool(zero))
        arrays=[];cases=[]
        allowed={'nop','xorps','movsd','lea','comisd','cmovbe','cvtpd2ps','cvtsd2ss','movss','mov'}
        for n,(name,store,lower,upper,lreg,ureg,lslot,uslot,lva,uva) in enumerate(FIELDS):
            index=next(i for i,x in enumerate(ins) if x.address==store)
            last_call=max(i for i in range(index) if ins[i].mnemonic=='call')
            fragment=ins[last_call+1:index+1];start=fragment[0].address;stop=fragment[-1].address+fragment[-1].size
            check(name+' admitted straight arithmetic',all(i.mnemonic in allowed for i in fragment))
            check(name+' no RIP or external memory',all(op.type!=X86_OP_MEM or i.reg_name(op.mem.base) in ('rsp','rbp','r12','rax') for i in fragment for op in i.operands))
            for value,register,address in ((lower,lreg,lva),(upper,ureg,uva)):
                if address is None:continue
                i=lookup[address];op=i.operands[1];target=i.address+i.size+op.mem.disp
                check(name+' original bound '+str(value),i.mnemonic=='movsd' and i.op_str.startswith('xmm'+str(register)+',') and
                      op.type==X86_OP_MEM and i.reg_name(op.mem.base)=='rip' and struct.unpack_from('<d',image,target-BASE)[0]==value)
            code=image[start-BASE:stop-BASE];arrays.append('static const unsigned char fx_code_'+str(n)+'[]={'+','.join(str(x) for x in code)+'};')
            indexed='.filters.' in name;offset=fragment[-1].operands[0].mem.disp
            report['fragments'].append({'name':name,'start':hex(start),'end':hex(stop),'bytes_hex':code.hex(),
                'lower':lower,'upper':upper,'lower_xmm':lreg,'upper_xmm':ureg,'lower_slot':lslot,'upper_slot':uslot,
                'lower_load':hex(lva) if lva else None,'upper_load':hex(uva) if uva else None,'store_offset':offset,'indexed':indexed})
            values=[-math.inf,-1e308,-1.,-0.,0.,.125,1.,1e308,math.inf,math.nan]
            if lower is not None:values += [math.nextafter(lower,-math.inf),lower,math.nextafter(lower,math.inf),(lower+upper)/2,
                                          math.nextafter(upper,-math.inf),upper,math.nextafter(upper,math.inf)]
            for key in ([1,2,3] if indexed else [0]):
                for value in values:
                    xmm=[0.]*6
                    if lower is not None:xmm[lreg-6]=lower;xmm[ureg-6]=upper
                    expected=value if lower is None or math.isnan(value) else lower if value<lower else upper if value>upper else value
                    cases.append({'fragment':n,'name':name,'index':key,'input_bits':bits(value),'input':value,'expected':expected,
                                  'offset':offset+(12*key if indexed else 0),'xmm':xmm,'lower':lower,'upper':upper,'lslot':lslot,'uslot':uslot})
        (out/'cases.json').write_text(json.dumps([{'name':c['name'],'fragment':c['fragment'],'index':c['index'],
            'input_bits':c['input_bits'],'offset':c['offset'],'expected_nan':math.isnan(c['expected']),
            'expected_float_bits':None if math.isnan(c['expected']) else struct.unpack('<I',f32(c['expected']))[0]}
            for c in cases],indent=2)+'\n',encoding='utf-8')
        def cdouble(value):return float(value or 0).hex()
        header='typedef struct {const unsigned char* bytes;size_t length;uint64_t input;int indexed,index,offset,bounded,lower_slot,upper_slot;double lower,upper,xmm[6];} FxFixtureCase;\n'
        header+='\n'.join(arrays)+'\nstatic const FxFixtureCase fx_cases[]={\n'
        for case in cases:
            n=case['fragment'];header+='{fx_code_%d,sizeof(fx_code_%d),UINT64_C(%d),%d,%d,%d,%d,%d,%d,%s,%s,{%s}},\n'%(n,n,case['input_bits'],int(bool(case['index'])),case['index'],case['offset'],int(case['lower'] is not None),case['lslot'],case['uslot'],cdouble(case['lower']),cdouble(case['upper']),','.join(cdouble(x) for x in case['xmm']))
        header+='};\n';(out/'fx_numeric_fixture.h').write_text(header,encoding='utf-8')
        sources=['sdk/tests/test_fx_numeric_fragments.c','sdk/tests/fx_numeric_fragment_call.S']
        for source in sources:shutil.copyfile(ROOT/source,out/Path(source).name)
        command=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(out),str(out/'test_fx_numeric_fragments.c'),str(out/'fx_numeric_fragment_call.S'),'-o',str(out/'fx_numeric.exe')]
        built=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60)
        report['commands'].append({'argv':command,'exit_code':built.returncode,'stdout':built.stdout,'stderr':built.stderr});built.check_returncode()
        run=subprocess.run([str(out/'fx_numeric.exe')],cwd=out,capture_output=True,text=True,timeout=30)
        (out/'native.jsonl').write_text(run.stdout,encoding='utf-8');(out/'native.stderr.txt').write_text(run.stderr,encoding='utf-8')
        report.update(child_exit_code=run.returncode);run.check_returncode()
        observed=[json.loads(line) for line in run.stdout.splitlines()];check('all child rows',len(observed)==len(cases))
        for n,(case,result) in enumerate(zip(cases,observed)):
            label=case['name']+' '+str(n);check(label+' guard/index',result['case']==n and result['guard'] is True)
            actual=struct.unpack('<f',struct.pack('<I',result['output_bits']))[0]
            check(label+' independent IEEE32 expectation',math.isnan(actual) if math.isnan(case['expected']) else
                  result['output_bits']==struct.unpack('<I',f32(case['expected']))[0])
        report.update(status='passed_original_fx_arithmetic_fragments_offline',case_count=len(cases),fragment_count=len(FIELDS),
                      evidence={'path':str(evidence),'sha256':sha(evidence)},sources=[{'path':source,'sha256':sha(ROOT/source)} for source in sources])
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'cases':report['case_count'],'fragments':report['fragment_count']}))


if __name__=='__main__':main()
