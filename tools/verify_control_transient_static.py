"""Replay affine-transform bytes and inherited independently verified bracket gate."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_control_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static only; valid attached complete receiver, existing clone and finite translation. Broad controller, arbitrary matrix and allocation failure not admitted.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        previous=load(ROOT/'captures/revalidation-20261018/pending-edit-v1/static-replay-v3/report.json')
        check('previous independently verified bracket/getter gate',previous['status']=='passed_control_pending_static' and all(x['passed'] for x in previous['checks']))
        for row in previous['inputs']:check('previous gate preserved',sha(row['path'])==row['sha256'])
        r['ranges'].extend(previous['ranges'])
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_control_transient_ida.py'))
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex'])
            check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16))
            fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row,vt,target in zip(manifest['tables'],(0x14159CD30,0x14159CF00),(0x140BEC420,0x140BEBB80)):
            b=bytes.fromhex(row['bytes_hex']);check('complete vtable original',int(row['va'],16)==vt and b==image[vt-0x140000000:vt-0x140000000+len(b)])
            check('slot12 complete transform',int.from_bytes(b[96:104],'little')==target);r['ranges'].append({'label':'table'+row['va'],'address':vt,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        check('Point clone read RCX58',op('pointTransform','mov','rax, qword ptr [rcx + 0x58]'))
        check('Point snapshot scalar loads',op('pointTransform','cvtsi2sd','xmm3, qword ptr [rax + 0x40]') and op('pointTransform','movss','xmm2, dword ptr [rax + 0x48]'))
        for offset in ('',' + 4',' + 8',' + 0xc',' + 0x10',' + 0x14'):
            for name,reg in [('pointTransform','rdx'),('curveTransform','rsi')]:check(name+' float32 coefficient'+offset,any(i.mnemonic=='movss' and i.op_str.endswith('dword ptr ['+reg+offset+']') for i in fs[name]))
        check('Point stores canonical',op('pointTransform','mov','qword ptr [rcx + 0x40], rax') and op('pointTransform','movss','dword ptr [rcx + 0x48], xmm0'))
        check('Curve loads snapshot',op('curveTransform','mov','rcx, qword ptr [r14 + 0x58]') and op('curveTransform','cvtsi2sd','xmm9, qword ptr [rcx + 0x40]'))
        check('Curve stores canonical',op('curveTransform','mov','qword ptr [r14 + 0x40], rax') and op('curveTransform','movss','dword ptr [r14 + 0x48], xmm0'))
        for name in ('pointTransform','curveTransform'):check(name+' host notification',any(i.mnemonic in ('call','jmp') and i.op_str=='0x140d9b120' for i in fs[name]))
        check('UI prepares before transform',op('uiTransform','call','0x140bf7380') and op('uiTransform','call','qword ptr [rax + 0x60]'))
        r['status']='passed_control_transient_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
