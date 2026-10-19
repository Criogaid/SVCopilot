"""Replay selected conversion signatures and element-filter instructions."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],
       'limits':['Static effective conversion signatures and filter order only; fixed live admission/setter remain separate gates.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path):
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(Path(path).read_bytes())
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=read(BATCH/'coercions-static-v2/index.json')
        check('image authority',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('extractor source',sha(ROOT/'tools/extract_attribute_coercions_ida.py')==index['tool_sha256'])
        md=Cs(CS_ARCH_X86,CS_MODE_64);fs={};data={}
        for row in index['functions']:
            path=Path(row['path']);f=read(path);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex'])
            check(row['label']+' capture digest',sha(path)==row['sha256'])
            check(row['label']+' full original bytes',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            fs[row['label']]=list(md.disasm(code,va));r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        for row in index['data']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex']);data[va]=code
            check('original data '+hex(va),code==raw[va-0x140000000:va-0x140000000+len(code)])
            r['ranges'].append({'label':'data-'+hex(va),'address':va,'hex':code.hex()})
        tag_slots={0x1415C0F80:{0x20:0x1407FD570,0x28:0x1407FD580,0x30:0x1407FD5E0},
                   0x1415C3930:{0x20:0x1407FD900},0x1415C3A50:{0x20:0x1407FD9E0,0x30:0x1407FDA20},
                   0x1415C0CC0:{0x20:0x1407880E0,0x28:0x1407FD480}}
        for va,slots in tag_slots.items():
            check(hex(va)+' metadata array0/key10zero',data[va][8]==data[va][10]==0)
            for slot,target in slots.items():check(hex(va)+' slot '+hex(slot),struct.unpack_from('<Q',data[va],slot)[0]==target)
            check(hex(va)+' nonobject/null slot38',struct.unpack_from('<Q',data[va],0x38)[0]==0x140709A90)
        def ops(label):return [(i.mnemonic,i.op_str) for i in fs[label]]
        exact={'numberDouble':[('movd','xmm0, dword ptr [rcx]'),('cvtdq2pd','xmm0, xmm0'),('ret','')],
               'voidDouble':[('xorps','xmm0, xmm0'),('ret','')],
               'numberBool':[('cmp','dword ptr [rcx], 0'),('setne','al'),('ret','')],
               'nullObject':[('xor','eax, eax'),('ret','')]}
        for label,wanted in exact.items():check(label+' exact signature/operation',ops(label)==wanted)
        check('BOOL numeric low byte test',ops('boolDouble')[0]==('cmp','byte ptr [rcx], 0'))
        check('BOOL numeric true constant',struct.unpack('<d',data[0x1415EB590])[0]==1.)
        check('BOOL numeric false zero',('xorps','xmm0, xmm0') in ops('boolDouble'))
        check('String numeric input deref',('mov','rax, qword ptr [rcx]') in ops('stringDouble'))
        check('String numeric parser call',('call','0x140804de0') in ops('stringDouble'))
        check('NUMBER String reads signed32 source',('mov','edx, dword ptr [rdx]') in ops('numberString'))
        check('NUMBER String output ABI',('mov','rbx, rcx') in ops('numberString') and ('mov','rax, rbx') in ops('numberString'))
        check('NUMBER String formatter/span constructor',('call','0x140f0d3f0') in ops('numberString') and ('call','0x1407fced0') in ops('numberString'))
        check('span String allocated owner',('call','0x1409e5c38') in ops('stringFromSpan') and ('mov','qword ptr [r14], rax') in ops('stringFromSpan') and ('add','rax, 0x10') in ops('stringFromSpan'))
        check('allocation thunk original target',ops('allocateThunk')==[('jmp','0x1409e5710')])
        check('VOID String singleton empty',data[0x1418AD770][16]==0 and ('mov','qword ptr [rcx], rax') in ops('voidString') and ('mov','rax, rcx') in ops('voidString'))
        check('String bool true/yes bytes',data[0x141596508]==b'true\0' and data[0x1415976E4]==b'yes\0')
        check('String bool actual keyword compare calls',sum(op==('call','0x1408046e0') for op in ops('stringBool'))==2)
        setter={i.address:(i.mnemonic,i.op_str) for i in fs['setter']}
        check('nonarray skips update',setter[0x140BBB175]==('cmp','byte ptr [rax + 8], 0') and setter[0x140BBB179]==('je','0x140bbb78b'))
        check('array count clear before element walk',setter[0x140BBB181][0]=='mov' and setter[0x140BBB18F]==('mov','rdx, qword ptr [rax + 0x40]'))
        check('element value-slot object conversion',setter[0x140BBB1D0]==('lea','rcx, [r12 + 8]') and setter[0x140BBB1D9]==('mov','rdx, qword ptr [rax + 0x38]') and setter[0x140BBB1DD]==('call','rdx'))
        check('nonobject elements skip before record rebuild',setter[0x140BBB1F7]==('call','0x140a0b4f0') and setter[0x140BBB1FF]==('test','rax, rax') and setter[0x140BBB202]==('je','0x140bbb770'))
        r['status']='passed_attribute_coercions_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
