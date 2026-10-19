"""Decode boundary branches and execute their captured bytes in an own process."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import capstone
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'commands':[],'limits':['Exact own-process arithmetic with masked invalid exception; no live host input/setter/NaN mask/undo proof.','Float32 capsules only; conversion rounding/subnormal modes and signaling NaN untested.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path):
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('authority',sha(image)=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        index=read(BATCH/'bounds-static-v1/index.json');check('IDA identity',index['input_sha256']==sha(image))
        cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);cs.detail=True
        header=[];r['ranges']=[]
        for row in index['functions']:
            path=Path(row['path']);check('capture hash',sha(path)==row['sha256']);f=read(path);va,end=int(f['va'],16),int(f['end_va'],16)
            code=bytes.fromhex(f['bytes_hex']);check('original '+row['label'],code==raw[va-0x140000000:end-0x140000000]);r['ranges'].append({'address':va,'label':row['label'],'hex':code.hex()})
        for row in index['data']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex']);check('original constant '+hex(va),code==raw[va-0x140000000:va-0x140000000+len(code)])
        for row in index['capsules']:
            va,end=int(row['va'],16),int(row['end_va'],16);code=bytes.fromhex(row['bytes_hex']);check('original capsule '+row['label'],code==raw[va-0x140000000:end-0x140000000])
            ins=list(cs.disasm(code,va));check('six complete instructions '+row['label'],len(ins)==6 and sum(i.size for i in ins)==len(code))
            lower='xmm8' if row['label']=='strength' else 'xmm6'
            check('exact arithmetic '+row['label'],[(i.mnemonic,i.op_str) for i in ins]==[
                ('comiss',lower+', xmm1'),('jbe',hex(ins[4].address)),('movaps','xmm0, '+lower),('jmp',hex(end)),
                ('movaps','xmm0, xmm7'),('minss','xmm0, xmm1')])
            header.append('static const unsigned char '+row['label']+'_bytes[]={'+','.join('0x%02x'%b for b in code)+'};\n')
        (out/'attribute_clamp_bytes.h').write_text(''.join(header),encoding='utf-8')
        source=ROOT/'adapter/tests/test_attribute_clamp_bytes.c';shutil.copyfile(source,out/source.name);r['inputs'].append({'path':str(source),'sha256':sha(source)})
        command=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc','-I',str(out),str(out/source.name),'-o',str(out/'clamp.exe')]
        for argv in (command,[str(out/'clamp.exe')]):
            run=subprocess.run(argv,capture_output=True,text=True,timeout=60);r['commands'].append({'argv':argv,'exit':run.returncode,'stdout':run.stdout,'stderr':run.stderr});run.check_returncode()
        result=json.loads(r['commands'][-1]['stdout']);check('invalid masked/CSR restored',result['mxcsrMasked']&128 and result['mxcsrRestored']==result['mxcsrBefore'])
        check('30 real-byte rows',len(result['rows'])==30)
        for row in result['rows']:
            word=row['inputBits'];v=struct.unpack('<f',struct.pack('<I',word))[0];lower=-1. if row['field']=='strength' else 0.
            wanted=word if word==0x7fc00000 or word==0x80000000 else struct.unpack('<I',struct.pack('<f',max(lower,min(1.,v))))[0]
            check('actual-byte result '+row['field']+'/'+hex(word),row['outputBits']==wanted)
        r['status']='passed_static_and_own_process_attribute_clamps'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
