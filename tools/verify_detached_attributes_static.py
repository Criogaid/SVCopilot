"""Replay original defaults and branch order, independent of IDA names/types."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Static construction and detached branches only; actual SDK owner lifetime and attach/redo require live evidence.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path):r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(Path(path).read_bytes())
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=read(BATCH/'detached-static-v1/index.json')
        check('authoritative image',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('extractor source',sha(ROOT/'tools/extract_detached_attributes_ida.py')==index['tool_sha256']);md=Cs(CS_ARCH_X86,CS_MODE_64);fs={};data={}
        for row in index['functions']:
            path=Path(row['path']);f=read(path);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex'])
            check(row['label']+' capture hash',sha(path)==row['sha256']);check(row['label']+' full original',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            fs[row['label']]={i.address:(i.mnemonic,i.op_str) for i in md.disasm(code,va)};r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        for row in index['data']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex']);data[va]=code;check('data original '+hex(va),code==raw[va-0x140000000:va-0x140000000+len(code)]);r['ranges'].append({'label':hex(va),'address':va,'hex':code.hex()})
        ctor=fs['noteCtor'];ops=list(ctor.values())
        check('ctor NULL provider',('mov','qword ptr [rcx + 0x28], rbp') in ops and ('xor','ebp, ebp') in ops)
        for i in range(8):check('ctor canonical qNaN '+str(i),('mov',f'dword ptr [rcx + {hex(0x80+4*i)}], 0x7fc00000') in ops)
        check('ctor empty phoneme ptr and capacity/count',('mov','qword ptr [rcx + 0xa0], rbp') in ops and ('mov','qword ptr [rcx + 0xa8], rbp') in ops)
        check('ctor even1/muted0 word',('mov','word ptr [rcx + 0xb0], 1') in ops)
        check('ctor empty native Strings',('mov','qword ptr [rcx + 0xb8], rax') in ops and ('mov','qword ptr [rcx + 0xc0], rax') in ops and data[0x1418AD770][16]==0)
        check('ctor pitch60 detune0',('mov','qword ptr [rbx + 0x64], 0x3c') in ops)
        check('ctor zero times',('mov','qword ptr [rbx + 0x70], rbp') in ops and ('mov','qword ptr [rbx + 0x78], rbp') in ops)
        check('getter canonical block regardless parent',fs['getter'][0x140BBE453]==('lea','rcx, [rax + 0x80]') and fs['getter'][0x140BBE45A]==('call','0x140bccce0'))
        check('Note parent slot3',struct.unpack_from('<Q',data[0x14159CCD0],3*8)[0]==0x140709A80 and list(fs['noteParent'].values())==[('mov','rax, qword ptr [rcx + 0x28]'),('ret','')])
        check('no parent skips prepare',fs['setter'][0x140BBA551]==('test','rax, rax') and fs['setter'][0x140BBA554]==('je','0x140bba5eb') and fs['setter'][0x140BBA5E6]==('call','0x140c109b0'))
        check('notify still runs before conditional commit',fs['setter'][0x140BBBDB4]==('call','0x140bea700') and fs['setter'][0x140BBBDBD]==('test','rcx, rcx') and fs['setter'][0x140BBBDC0]==('je','0x140bbbdd0') and fs['setter'][0x140BBBDCB]==('call','0x140c104f0'))
        check('notify routes with flag0',fs['notify'][0x140BEA73F]==('xor','r8d, r8d') and fs['notify'][0x140BEA75F]==('jmp','0x140d9b120'))
        root=fs['rootPath'];check('no provider marks missing root',root[0x140D9A627]==('mov','rcx, qword ptr [r13 + 0x28]') and root[0x140D9A630]==('mov','word ptr [rbx + 0x30], 0x100'))
        route=fs['route'];check('route obtains path flags',route[0x140D9B147]==('call','0x140d9a550') and route[0x140D9B14F][0]=='cmp')
        check('missing root disposes descriptor',route[0x140D9B15D]==('mov','edx, 1') and route[0x140D9B165]==('call','qword ptr [rax]') and route[0x140D9B167]==('jmp','0x140d9b1cd'))
        check('descriptor vtable deleting slot0',struct.unpack_from('<Q',data[0x14159CC78])[0]==0x14070C290)
        check('factory calls real Note ctor',('call','0x140beacd0') in fs['factoryDispatch'].values())
        check('redo insert clones via ctor/assign',('call','0x140beacd0') in fs['actionInsert'].values() and ('call','0x140be9440') in fs['actionInsert'].values())
        r['default_attributes']={'overrideBits':[0x7fc00000]*8,'evenSyllableDuration':1,'muted':0,'languageOverride':'','phonesetOverride':'','phonemes':[]}
        r['default_scalars']={'pitch':60.,'onset':0,'duration':0,'detune':0,'lyrics':'','phonemes':'','language':'','detached':True}
        r['status']='passed_detached_attribute_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
