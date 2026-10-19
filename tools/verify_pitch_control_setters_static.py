"""Replay complete IDA setter/input bytes against the original image, offline."""
import argparse
import json
from pathlib import Path
import shutil
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_pitch_control_setters_ida import ROOT,BATCH
from extract_pitch_control_mutations_ida import METHODS
from revalidate_sample_reads import sha

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Static only; does not establish live undo, input lifetime, rejection or notifications.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(path):path=Path(path);r['inputs'].append({'path':str(path.resolve()),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_pitch_control_setters_ida.py'))
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex'])
            check('full original '+row['label'],len(b)==int(f['end_va'],16)-va and b==image[va-0x140000000:va-0x140000000+len(b)])
            fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)]);r['ranges'].append({'label':'table'+row['va'],'address':va,'hex':b.hex()})
        def has(n,m,o):return any(i.mnemonic==m and i.op_str==o for i in fs[n])
        def call(n,va):return has(n,'call',hex(va))
        maps={k:load(ROOT/('captures/thunk-'+k+'.json')) for k in ('tables','arities')}
        for name,(table,body) in METHODS.items():
            if '.set' not in name:continue
            n=name.replace('.','_');closure='closure'+hex(table)
            check(name+' maintained mapping',int(maps['tables'][name],16)==table and maps['arities'][name]==1)
            check(name+' closure+8 BODY',has(closure,'add','rcx, 8') and call(closure,body))
            check(name+' parent pending guard',has(n,'cmp','dword ptr [rax + 0x2c0], 0'))
            check(name+' distinct transaction',call(n,0x140C0E180) and call(n,0x140D9B120) and call(n,0x140C0DE30))
            if name.endswith('setPosition'):
                check(name+' int64 slot and store',has(n,'mov','rdx, qword ptr [rax + 0x18]') and has(n,'mov','qword ptr [rcx + 0x40], rax'))
            if name.endswith('setPitch'):
                check(name+' double to float32 store',has(n,'mov','rdx, qword ptr [rax + 0x20]') and has(n,'cvtsd2ss','xmm1, xmm0') and has(n,'movss','dword ptr [rax + 0x48], xmm1'))
        n='PitchControlCurve_setPoints';calls=[i.op_str for i in fs[n] if i.mnemonic=='call']
        check('clear before per-element copy',calls.index('0x140763a70')<calls.index('0x140733020'))
        check('pair shape requires2',has(n,'cmp','dword ptr [rax + 0xc], 2'))
        check('point insertion and owning pair copy',call(n,0x140763AE0) and calls.count('0x140733020')==3)
        check('array access slot40',has(n,'mov','rax, qword ptr [rax + 0x40]'))
        check('element helper owning tag60 copy',has('arrayGetElement','mov','rax, qword ptr [r8 + 0x60]') and has('arrayGetElement','shl','rcx, 4'))
        check('array copy retains actual pointee',has('arrayCopy','lock inc','dword ptr [rax + 8]'))
        check('array cleanup deletes at old refs1',has('arrayCleanup','lock xadd','dword ptr [rcx + 8], eax') and has('arrayCleanup','cmp','eax, 1') and has('arrayCleanup','jmp','qword ptr [rax]'))
        check('array access RTTI and header10',call('arrayAccess',0x140A0B4F0) and has('arrayAccess','lea','rcx, [rax + 0x10]'))
        check('child transaction counter',has('prepare','inc','dword ptr [rbx + 0x2c4]') and has('commit','sub','dword ptr [r15 + 0x2c4], 1'))
        check('commit reorders',call('commit',0x140775580) and call('commit',0x140775690))
        r['status']='passed_pitch_control_setters_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
