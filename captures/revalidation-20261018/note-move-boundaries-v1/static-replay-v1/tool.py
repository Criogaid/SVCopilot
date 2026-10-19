"""Verify original move bytes: origin clamp, unclamped pitch add and trim."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_note_move_boundaries_ida import ROOT,BATCH,CLEAR

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Direct NoteSelection move; no pitch clamp in contiguous original write. Diagnostics admit only resulting pitches0..127, no invalid pitch invocation. Settings unchanged, UI event not invoked.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        old=load(CLEAR/'static-replay-v1/report.json');check('complete prerequisite',old['status']=='passed_note_prepare_clear_static' and all(x['passed'] for x in old['checks']))
        for x in old['inputs']:check('retained prerequisite',sha(Path(x['path']))==x['sha256'])
        r['ranges']=[x for x in old['ranges'] if x['label'] not in ('resize','snap','automaticGrid')];info=load(BATCH/'static-v1/report.json');manifest=load(BATCH/'static-v1/functions/index.json');raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image/extractor identity',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==info['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3' and sha(ROOT/'tools/extract_note_move_boundaries_ida.py')==info['tool_sha256']);fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==raw[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va))
            if not any(x['address']==va for x in r['ranges']):r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
            else:check('existing byte gate equal '+row['label'],next(x for x in r['ranges'] if x['address']==va)['hex']==b.hex())
        def op(n,va,m,s):return any(i.address==va and i.mnemonic==m and i.op_str==s for i in fs[n])
        def seq(n,va,expected):
            actual=[(i.mnemonic,i.op_str) for i in fs[n] if i.address>=va][:len(expected)];return actual==expected
        check('minimum saved onset then optional signed64 Ref',op('move',0x140BFA870,'cmovl','r14, rax') and seq('move',0x140BFA87D,[('mov','rax, qword ptr [rsp + 0x80]'),('test','rax, rax'),('je','0x140bfa88e'),('add','r14, qword ptr [rax + 0x58]')]))
        check('origin delta max(request,-absolute saved onset)',seq('move',0x140BFA88E,[('neg','r14'),('cmp','r14, rsi'),('cmovl','r14, rsi')]))
        check('original-relative onset/pitch, no pitch clamp',seq('move',0x140BFA8D5,[('mov','rax, qword ptr [rbp + 0x38]'),('imul','rdx, rcx, 0x138'),('mov','rcx, qword ptr [rdx + rax + 0x70]'),('add','rcx, r14'),('mov','qword ptr [rdi + 0x70], rcx'),('mov','ecx, 0x18'),('mov','edx, dword ptr [rdx + rax + 0x64]'),('add','edx, r15d'),('mov','dword ptr [rdi + 0x64], edx')]))
        placement=next(i for i in fs['move'] if i.address==0x140BFA89D);check('actual placement descriptor',placement.mnemonic=='lea' and placement.address+placement.size+int.from_bytes(placement.bytes[-4:],'little',signed=True)==0x141365FF8)
        check('direction picks saved onset/end extremum',op('move',0x140BFA935,'jg','0x140bfa991') and op('move',0x140BFA97F,'cmovge','rdi, rsi') and op('move',0x140BFA9CF,'cmovle','rdi, rsi'))
        check('two real neighbour snapshot calls',sum(i.mnemonic=='call' and i.op_str=='0x140c109b0' for i in fs['move'])==2)
        check('both saved neighbour endpoint paths',sum(i.mnemonic=='call' and i.op_str.endswith('+ 0x18]') for i in fs['move'])>=8)
        check('floor44100000 on both trim directions',any(i.mnemonic=='mov' and i.op_str=='eax, 0x2a0e740' for i in fs['move']) and any(i.mnemonic=='sub' and i.op_str=='r8, 0x2a0e740' for i in fs['move']))
        check('caller uses actual fifth Ref / reserved ignored',op('moveCaller',0x140BF7253,'mov','qword ptr [rsp + 0x20], r9') and op('moveCaller',0x140BF7258,'mov','r8d, edi') and op('moveCaller',0x140BF725B,'mov','rdx, rsi') and op('moveCaller',0x140BF725E,'call','0x140bfa7f0'))
        check('bounded unique loaded gates',len(r['ranges'])<=64 and len({x['address'] for x in r['ranges']})==len(r['ranges']));r['status']='passed_note_move_boundaries_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
