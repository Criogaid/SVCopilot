"""Replay vector branch, Array RTTI, trivial integer copies and owner cleanup."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_automation_vectors_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
def sha(p):return _sha(Path(p))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Vector INT64 elements only; borrowed input must never be cleaned/copied as a native array owner. No arbitrary nested owners/malformed inputs.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extractor current',index['tool_sha256']==sha(ROOT/'tools/extract_automation_vectors_ida.py'))
        previous=load(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/static-replay-v2/report.json');check('prior scalar/mode gate',previous['status']=='passed_automation_interpolation_static' and all(x['passed'] for x in previous['checks']));r['ranges'].extend(previous['ranges'])
        for row in previous['inputs']:check('retained scalar gate input',sha(row['path'])==row['sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original tag '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)]);check('array-vs-integer metadata byte8',bool(b[8])==(va==0x1415C0E50));r['ranges'].append({'label':'tag'+row['va'],'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        for name in ('get','getLinear'):
            check(name+' array slot40',op(name,'mov','rax, qword ptr [rdx + 0x40]'))
            check(name+' native element copy',op(name,'call','0x140733020'))
            check(name+' temporary cleanup slot58',op(name,'mov','rdx, qword ptr [rax + 0x58]'))
        check('element copies16B Var via tag60',op('arrayElementCopy','shl','rcx, 4') and op('arrayElementCopy','mov','rax, qword ptr [r8 + 0x60]') and op('arrayElementCopy','call','rax'))
        check('integer copy only value bits',[(i.mnemonic,i.op_str) for i in fs['integerCopy']]==[('mov','rax, qword ptr [rdx]'),('mov','qword ptr [rcx], rax'),('ret','')])
        check('integer cleanup no-op',len(fs['integerCleanup'])==1 and fs['integerCleanup'][0].mnemonic=='ret')
        check('array access pointee RTTI then header10',op('arrayAccess','mov','rcx, qword ptr [rcx]') and op('arrayAccess','call','0x140a0b4f0') and op('arrayAccess','lea','rcx, [rax + 0x10]'))
        check('array cleanup oldrefs1 branch',op('arrayCleanup','cmp','eax, 1'))
        r['status']='passed_automation_vectors_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
