"""Replay native staging/shift/commit signatures and transient read branches."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_automation_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static core stage/shift/commit and tree reads only; no full GUI controller or arbitrary inputs/invalid keys. Returns ignored, not asserted void.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extraction tool',sha(ROOT/'tools/extract_automation_transient_ida.py')==index['tool_sha256'])
        prior=load(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/static-replay-v2/report.json');check('prior scalar/static proof',prior['status']=='passed_automation_interpolation_static' and all(x['passed'] for x in prior['checks']));r['ranges'].extend(prior['ranges'])
        for row in prior['inputs']:check('retained scalar evidence',sha(row['path'])==row['sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        for name,va in (('stageCaller',0x140BE1220),('shiftCaller',0x140BE0E70),('commitCaller',0x140BE09F0)):check(name+' calls target',op(name,'call',hex(va)))
        check('stage consumes header data/count only',op('stage','mov','r15, rdx') and op('stage','mov','r14, qword ptr [r15]') and op('stage','movsxd','rax, dword ptr [r15 + 0xc]') and op('stage','lea','r12, [r14 + rax*8]'))
        check('stage working80/base50',op('stage','lea','rsi, [rcx + 0x80]') and op('stage','lea','rbp, [r13 + 0x50]'))
        check('stage selected60/original70 and borrowed header not freed by caller until return',op('stage','lea','rdx, [r13 + 0x60]') and op('stage','lea','rcx, [r13 + 0x70]') and op('stage','jmp','0x14076a290') and op('stageCaller','call','0x140a16150'))
        check('shift effective XMM2 float and RDX int64',op('shift','movaps','xmm8, xmm2') and op('shift','mov','r13, rdx') and op('shift','addss','xmm6, xmm8'))
        check('shift rebuilds working from base and original70',op('shift','lea','rdx, [rcx + 0x50]') and op('shift','lea','r12, [rcx + 0x80]') and op('shift','call','0x14076a290') and op('shift','mov','rbx, qword ptr [r15 + 0x70]'))
        check('shift native bounds and notification',op('shift','call','0x140706cd0') and op('shift','minss','xmm7, xmm6') and op('shift','call','0x140d9b120'))
        check('commit real point action/perform ownership',op('commit','call','0x140c17830') and op('commit','mov','rsi, qword ptr [rax + 0x38]') and op('commit','call','rsi'))
        check('commit working assignment and staged clears',op('commit','lea','rdx, [r13 + 0x80]') and op('commit','call','0x14076a290') and op('commit','lea','rcx, [r13 + 0x70]') and op('commit','lea','rcx, [r13 + 0x80]') and op('commit','call','0x140d9b120'))
        check('node48 and int64/float fields',op('stage','mov','ecx, 0x30') and op('stage','mov','qword ptr [rax + 0x20], rbx') and op('stage','movss','dword ptr [rax + 0x28], xmm6'))
        check('getter empty-base guards',op('copyAll','cmp','qword ptr [rcx + 0x58], rax') and op('rangeCore','cmp','qword ptr [rcx + 0x58], rdx'))
        check('evaluator working-count priority',op('evaluateCore','cmp','qword ptr [rcx + 0x88], 0') and op('evaluateCore','mov','esi, 0x80') and op('evaluateCore','cmovbe','esi, eax'))
        r['status']='passed_automation_transient_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
