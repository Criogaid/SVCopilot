"""Replay IDA bytes and bounded pitch-control read contracts offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from extract_pitch_control_reads_ida import METHODS

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/pitch-controls-v1'


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],
       'limits':['No host execution; method names/types in decompiler are not proof.','No setter/temporary-state/ownership proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();md=Cs(CS_ARCH_X86,CS_MODE_64)
    def decode(row):
        va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex'])
        check('original bytes '+hex(va),b==raw[va-0x140000000:va-0x140000000+len(b)])
        r['ranges'].append({'label':row.get('label',hex(va)),'address':va,'hex':b.hex()})
        return list(md.disasm(b,va))
    def has(ins, mnemonic, operands):return any(i.mnemonic==mnemonic and i.op_str==operands for i in ins)
    def lea_targets(ins,reg):
        result=[]
        for i in ins:
            if i.mnemonic=='lea' and i.op_str.startswith(reg+', [rip '):
                result.append(i.address+i.size+struct.unpack('<i',i.bytes[-4:])[0])
        return result
    try:
        index=load(BATCH/'static-v2/index.json');regs=load(BATCH/'static-v2/registrations/registrations.json')
        check('extractor current',index['tool_sha256']==sha(ROOT/'tools/extract_pitch_control_reads_ida.py'))
        check('image identity',index['input_sha256']==hashlib.sha256(raw).hexdigest())
        for name,(table,body) in METHODS.items():
            label=name.replace('.','_');row=load(BATCH/'static-v2/functions'/(label+'.json'));ins=decode(row)
            registered=regs['methods'][name]
            check(name+' registered table/body/arity',int(registered['table'],16)==table and int(registered['body'],16)==body and registered['arity']==(1 if name.endswith('.getPitchControl') else 0))
            closure=load(BATCH/'static-v2/functions'/(label+'_closure.json'));cl=decode(closure)
            check(name+' closure adds8',has(cl,'add','rcx, 8') and any(i.mnemonic=='call' and i.op_str==hex(body) for i in cl))
            check(name+' arity load',any(i.mnemonic=='mov' and '[r8 + 0x10]' in i.op_str for i in ins))
            if name.endswith('getNumPitchControls'):check('Group count int32',has(ins,'mov','eax, dword ptr [rax + 0x1bc]'))
            if name.endswith('.getPitchControl'):
                check('container receiver Group+180',has(ins,'lea','r13, [rax + 0x180]'))
                check('container pointer adjusted8',has(ins,'lea','rdx, [rax + 8]'))
            if name.startswith('PitchControl'):
                td=0x1418AE000 if name.startswith('PitchControlCurve') else 0x1418ADFD8
                check(name+' RTTI target',td in lea_targets(ins,'r9'))
                if name.endswith('getPitch'):check(name+' float32 source',has(ins,'movss','xmm0, dword ptr [rax + 0x48]'))
                if name.endswith('getPosition'):check(name+' int64 source',has(ins,'mov','rax, qword ptr [rax + 0x40]'))
                if name.endswith('getPoints'):
                    check('curve tree60',has(ins,'mov','rbx, qword ptr [rax + 0x60]'))
                    check('node key20',any(i.mnemonic=='mov' and 'qword ptr [rbx + 0x20]' in i.op_str for i in ins))
                    check('node float28',has(ins,'cvtss2sd','xmm0, dword ptr [rbx + 0x28]'))
        helper=decode(load(BATCH/'static-v2/functions/containerIndex.json'))
        check('vector data30',has(helper,'mov','rax, qword ptr [rbx + 0x30]'))
        check('vector count3c',any(i.mnemonic=='cmp' and '[rbx + 0x3c]' in i.op_str for i in helper))
        for row in index['data']:decode(row)
        r['status']='passed_pitch_control_read_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
