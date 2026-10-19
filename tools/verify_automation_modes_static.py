"""Replay mode loader and captured cosine rounding without host execution."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_automation_modes_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static only; no direct mode parser/kernel call, no setter/undo proof. Mutable CPU dispatch DATA excluded from fixed byte gates.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extraction tool',sha(ROOT/'tools/extract_automation_modes_ida.py')==index['tool_sha256'])
        prior=load(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/static-replay-v2/report.json');check('prior scalar/static proof',prior['status']=='passed_automation_interpolation_static' and all(x['passed'] for x in prior['checks']));r['ranges'].extend(prior['ranges'])
        for row in prior['inputs']:check('retained scalar evidence',sha(row['path'])==row['sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        check('loader parses owned String then mode38',op('curveLoad','call','0x140be2d80') and op('curveLoad','mov','dword ptr [rdi + 0x38], eax'))
        for mode in (1,2):check('parser enum '+str(mode),op('parseMode','mov','eax, '+str(mode)))
        check('parser zero default/linear',op('parseMode','xor','eax, eax'))
        check('mode1 cosine branch',op('evaluateCore','cmp','r11d, 1') and op('evaluateCore','call','0x140a2c280'))
        start=next(i for i,x in enumerate(fs['evaluateCore']) if x.address==0x140BE5163)
        actual=[x.mnemonic for x in fs['evaluateCore'][start:start+12]]
        check('cosine mixed precision sequence',actual==['cvtps2pd','mulsd','call','movsd','subsd','movss','mulsd','cvtpd2ps','subss','mulss','mulss','addss'])
        constants=load(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/static-v4/constants.json')
        for va,value in ((0x1415EB708,3.1415926535),(0x1415EB590,1.0),(0x1415EB478,0.5),(0x1415EB1B8,1.0)):
            row=next(x for x in constants if int(x['va'],16)==va);b=bytes.fromhex(row['bytes_hex']);check('captured literal '+hex(va),row['value']==value and b==image[va-0x140000000:va-0x140000000+len(b)] and struct.unpack('<f' if len(b)==4 else '<d',b)[0]==value)
        r['status']='passed_automation_modes_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
