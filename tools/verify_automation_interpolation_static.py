"""Replay effective interpolation inputs, constants and rounding instructions."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,x86
from extract_automation_interpolation_ida import ROOT,BATCH,METHODS
from revalidate_sample_reads import sha as _sha
def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'mutableDataRanges':[],'limits':['Static scalar INT64 and normal tree only. Definition records contain runtime heap pointers and are excluded from immutable loaded-code admission. Cosine branch not live-proven, no vector/working-overlay or arbitrary numeric admission.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v4/index.json');manifest=load(BATCH/'static-v4/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor',sha(ROOT/'tools/extract_automation_interpolation_ida.py')==index['tool_sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
        for row in manifest['functions']:
            f=load(BATCH/'static-v4/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('whole bytes '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table/data '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)])
            target=r['mutableDataRanges'] if va==0x14191D7F0 else r['ranges'];target.append({'label':'tableOrData'+row['va'],'address':va,'hex':b.hex()})
            if va==0x14191D7F0:check('pitchDelta default first56B record',struct.unpack_from('<I',b)[0]==0 and struct.unpack_from('<f',b,52)[0]==0.0)
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        for name,(table,body) in METHODS.items():
            key=name.replace('.','_');check(key+' env-cell closure',op(key+'_closure','add','rcx, 8') and op(key+'_closure','call',hex(body)))
        check('mode actually read from third integer parameter',op('evaluateCore','mov','r11d, r8d'))
        check('get passes actual mode38',op('Automation_get','mov','r8d, dword ptr [r13 + 0x38]'))
        check('getLinear forces0',op('Automation_getLinear','xor','r8d, r8d'))
        check('mode getter field38',op('Automation_getInterpolationMethod','mov','eax, dword ptr [rax + 0x38]'))
        check('working tree priority',op('evaluateCore','cmp','qword ptr [rcx + 0x88], 0') and op('evaluateCore','mov','esi, 0x80') and op('evaluateCore','mov','eax, 0x50') and op('evaluateCore','cmovbe','esi, eax'))
        check('mode2/count>2 cubic dispatch',op('evaluateCore','cmp','r11d, 2') and op('evaluateCore','cmp','r10, 2'))
        check('empty uses definition ctor/dtor',op('evaluateCore','call','0x140706cd0') and op('evaluateCore','call','0x1407070e0'))
        check('definition float default34',op('definitionCtor','movss','xmm6, dword ptr [rdx + r10 + 0x34]'))
        check('cubic fractional time rounds float32',op('evaluateCore','divss','xmm12, xmm1'))
        check('cubic blend mixed precision',op('evaluateCore','mulsd','xmm6, xmm1') and op('evaluateCore','addsd','xmm0, xmm6') and op('evaluateCore','cvtpd2ps','xmm0, xmm0'))
        check('final cubic float32 return',op('evaluateCore','cvtpd2ps','xmm0, xmm5'))
        constants=load(BATCH/'static-v4/constants.json');core={i.address:i for i in fs['evaluateCore']}
        for row in constants:
            i=core[int(row['instruction'],16)];va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);refs=[i.address+i.size+o.mem.disp for o in i.operands if o.type==x86.X86_OP_MEM and o.mem.base==x86.X86_REG_RIP]
            check('independent RIP constant address',refs==[va]);check('original arithmetic constant',b==image[va-0x140000000:va-0x140000000+len(b)] and row['value']==struct.unpack('<f' if len(b)==4 else '<d',b)[0]);r['ranges'].append({'label':'constant'+row['instruction'],'address':va,'hex':b.hex()})
        check('actual cubic constants',[(x['mnemonic'],x['value']) for x in constants[:6]]==[('movsd',1.0),('divss',705600000.0),('subss',0.25),('comiss',4.0),('mulss',10.0),('mulsd',3.0)])
        r['status']='passed_automation_interpolation_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
