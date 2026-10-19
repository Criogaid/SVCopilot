"""Verify snapshot -> canonical clear -> original-copy ordering from bytes."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_note_prepare_clear_ida import ROOT,BATCH,REF

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['flag1 nonzero branch and real UI right-resize caller; direct left/core pair combinations are not proof of a full UI workflow. No host invocation in extraction/replay.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        old=load(REF/'static-replay-v1/report.json');check('prior complete resize/ref gate',old['status']=='passed_note_resize_reference_static' and all(x['passed'] for x in old['checks']))
        for x in old['inputs']:check('retained dependency',sha(Path(x['path']))==x['sha256'])
        r['ranges']=old['ranges'];info=load(BATCH/'static-v1/report.json');manifest=load(BATCH/'static-v1/functions/index.json');image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('original image identity',sha(image)==info['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('fresh extractor identity',sha(ROOT/'tools/extract_note_prepare_clear_ida.py')==info['tool_sha256']);fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for x in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(x['label']+'.json'));at=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+x['label'],b==raw[at-0x140000000:at-0x140000000+len(b)] and at+len(b)==int(f['end_va'],16));fs[x['label']]=list(md.disasm(b,at))
            if x['label']=='prepare':check('same prepare bytes gated live',next(x for x in r['ranges'] if x['label']=='prepare')['hex']==b.hex())
        def at(n,m,s):return [i.address for i in fs[n] if i.mnemonic==m and i.op_str==s]
        check('flag nonzero branch before zero branch',at('prepare','test','dl, dl') and at('prepare','je','0x140bfaf30'))
        snapshots=at('prepare','call','0x140c109b0');clears=at('prepare','mov','qword ptr [rdi + 0x78], r15');copy=at('prepare','call','0x140be9440');append=at('prepare','call','0x14076b7d0')
        check('two prepare branches only nonzero clears',len(snapshots)==2 and len(clears)==1 and snapshots[0]<clears[0]<snapshots[1]);check('zero register and ordered rebuild/copies',at('prepare','xor','r15d, r15d') and clears[0]<at('prepare','call','0x14070fbe0')[0]<at('prepare','call','0x140770c60')[0]<copy[0]<append[0]);check('actual original-copy stride312',at('prepare','imul','rcx, rax, 0x138'))
        check('actual UI flag1 followed by right resize controller',at('uiCaller','mov','dl, 1') and at('uiCaller','call','0x140bfae90')[0]<at('uiCaller','xor','edx, edx')[-1]<at('uiCaller','call','0x140bf7150')[0]);check('UI real editor grid and selection',at('uiCaller','mov','r9, qword ptr [r9 + 0xb8]') and at('uiCaller','lea','rcx, [r9 + 0xc8]'));check('controller forwards actual Ref and core',at('resizeController','mov','qword ptr [rsp + 0x20], r10') and at('resizeController','call','0x140bfa2c0'));check('bounded unchanged live byte ranges',len(r['ranges'])==64);r['status']='passed_note_prepare_clear_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
