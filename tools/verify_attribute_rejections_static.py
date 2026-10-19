"""Independently replay captured Note guards and Lua error-delivery bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[]}
    def check(label,ok):
        r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(path):
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
        index=load(BATCH/'rejections-static-v3/index.json');check('authoritative image hash',sha(image)==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('extractor hash',sha(ROOT/'tools/extract_attribute_rejections_ida.py')==index['tool_sha256'])
        md=Cs(CS_ARCH_X86,CS_MODE_64);functions={}
        for row in index['functions']:
            path=Path(row['path']);f=load(path);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex'])
            check(row['label']+' retained capture',sha(path)==row['sha256'])
            check(row['label']+' full original bytes',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            ins=list(md.disasm(code,va));functions[row['label']]={i.address:(i.mnemonic,i.op_str) for i in ins}
            r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        data={}
        for row in index['data']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex'])
            check(row['label']+' original bytes',code==raw[va-0x140000000:va-0x140000000+len(code)])
            data[row['label']]=(va,code)
            if row['label']=='luaEnvVtable':check('Lua env error slot7',struct.unpack_from('<Q',code,7*8)[0]==0x140B84D30)
            r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        expected={'setter':{
            0x140BBA3EF:('mov','esi, dword ptr [r8 + 0x10]'),
            0x140BBA42E:('call','qword ptr [rax + 0x38]'),
            0x140BBA4E3:('mov','r8, qword ptr [rdx + 0x38]'),
            0x140BBA4E7:('call','r8'),
            0x140BBA513:('je','0x140bbbde0'),
            0x140BBA5E6:('call','0x140c109b0'),
            0x140BBBE64:('call','qword ptr [rax + 0x38]')},
            'luaInvocationError':{0x140B84D44:('mov','rdi, r8'),0x140B84EE9:('call','0x140e56a80')},
            'luaError':{0x140E56A84:('call','0x140e4dc80')},
            'luaRuntimeError':{0x140E4DCDC:('mov','edx, 2'),0x140E4DCE4:('call','0x140e4d820')}}
        for label,items in expected.items():
            for va,expected_ins in items.items():check(label+' instruction '+hex(va),functions[label].get(va)==expected_ins)
        instructions=list(functions['setter'].items())
        check('arity1 test before object validation',any(va<0x140BBA42E and op==('cmp','esi, 1') for va,op in instructions))
        check('typed root rejection before prepare',0x140BBA513<0x140BBA5E6)
        throw=list(functions['luaThrow'].values())
        check('Lua throw tests active error boundary',('cmp','qword ptr [rcx + 0x58], 0') in throw)
        check('Lua throw contains C++ throw call',any(op[0]=='call' and op[1]=='0x140a0b710' for op in throw))
        va=0x140E4D897;code=raw[va-0x140000000:va-0x140000000+7]
        check('throwInfo original RIP target',code[:3]==bytes.fromhex('488d15') and va+7+struct.unpack_from('<i',code,3)[0]==data['throwInfo'][0])
        check('throwInfo links catchable array',struct.unpack_from('<I',data['throwInfo'][1],12)[0]+0x140000000==data['catchableTypes'][0])
        check('catchable array first type',struct.unpack_from('<II',data['catchableTypes'][1])[0]==2 and struct.unpack_from('<I',data['catchableTypes'][1],4)[0]+0x140000000==data['catchableType'][0])
        check('catchable type links descriptor',struct.unpack_from('<I',data['catchableType'][1],4)[0]+0x140000000==data['throwTypeDescriptor'][0])
        descriptor=data['throwTypeDescriptor'][1][16:]
        check('actual throw type original mangled bytes',b'\0' in descriptor and descriptor.split(b'\0',1)[0]==b'.PEAUlua_longjmp@@')
        r['status']='passed_attribute_rejection_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
