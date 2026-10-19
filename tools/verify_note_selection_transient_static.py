"""Replay original Note-selection instructions and effective call signatures."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_note_selection_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static non-resize Note selection; move returns ignored with reserved fourth argument and actual Ref fifth. No direct admission of UI parent controllers or arbitrary overlap/clamp inputs.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v2/index.json');manifest=load(BATCH/'static-v2/functions/index.json');methods=load(BATCH/'static-v2/methods.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor',sha(ROOT/'tools/extract_note_selection_transient_ida.py')==index['tool_sha256']);check('catalogue unchanged',sha(methods['catalogue'])==methods['sha256'])
        fs={};tables={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v2/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for t in manifest['tables']:
            va=int(t['va'],16);b=bytes.fromhex(t['bytes_hex']);check('original table '+hex(va),b==image[va-0x140000000:va-0x140000000+len(b)]);tables[va]=struct.unpack('<'+'Q'*(len(b)//8),b);r['ranges'].append({'label':'table '+hex(va),'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def has(n,s):return any(s in i.op_str for i in fs[n])
        for name,row in methods['methods'].items():
            n=name.replace('.','_');check(name+' slot2 closure/env8/BODY',tables[int(row['table'],16)][2]==int(row['entry'],16) and op(n+'_closure','add','rcx, 8') and op(n+'_closure','call',row['body']))
        check('prepare caller selection+38 and flag0',op('prepareCaller','lea','rcx, [rbx + 0x38]') and op('prepareCaller','xor','edx, edx') and op('prepareCaller','call','0x140bfae90'))
        check('prepare per Note typed group snapshot',op('prepare','call','0x140c109b0') and op('prepare','call','0x140a0b4f0'))
        check('nonzero flag changes duration78',op('prepare','xor','r15d, r15d') and op('prepare','mov','qword ptr [rdi + 0x78], r15'))
        check('separate original array38/count44/stride138',has('prepare','[rbp + 0x38]') and has('prepare','[rbp + 0x44]') and op('prepare','imul','rcx, rax, 0x138') and op('prepare','call','0x140be9440'))
        check('original array owns complete Note copies',op('prepare','call','0x14070fbe0') and op('prepare','call','0x140770c60') and op('originalAppend','imul','rcx, rcx, 0x138'))
        check('move RDX int64 and R8D int32',op('move','mov','rsi, rdx') and op('move','mov','r15d, r8d'))
        check('fifth Ref stack and ref time offset58',op('moveCaller','mov','qword ptr [rsp + 0x20], r9') and op('moveCaller','call','0x140bfa7f0') and op('move','mov','rax, qword ptr [rsp + 0x80]') and has('move','+ 0x58]'))
        entry=fs['move'][0];check('entry fourth argument home only then overwritten before reads',entry.mnemonic=='mov' and entry.op_str=='qword ptr [rsp + 0x20], r9' and next(i for i in fs['move'] if '[rsp + 0x78]' in i.op_str).op_str.startswith('qword ptr [rsp + 0x78],'))
        check('move original relative onset/pitch stores',op('move','mov','qword ptr [rdi + 0x70], rcx') and op('move','mov','dword ptr [rdi + 0x64], edx') and has('move','[rdx + rax + 0x70]') and has('move','[rdx + rax + 0x64]'))
        check('move sends host descriptor',op('move','call','0x140d9b120'))
        check('move contains optional adjacent48/50 state',has('move','[rbp + 0x48]') and has('move','[rbp + 0x50]'))
        check('commit calls actual group commit target-1/record1',op('commit','call','0x140c104f0') and has('commit','0xffffffff') and has('commit','r9b, 1'))
        check('commit optional adjacent48/50',has('commit','[rsi + 0x48]') and has('commit','[rsi + 0x50]'))
        check('pitch getter uses clone130 or canonical64',op('notePitch','mov','rax, qword ptr [rcx + 0x130]') and op('notePitch','mov','eax, dword ptr [rax + 0x64]') and op('notePitch','mov','eax, dword ptr [rcx + 0x64]'))
        for n,saved,raw in [('noteOnset','0xe8','0x38'),('noteDuration','0xf0','0x40')]:check(n+' secondary flagE0/saved/canonical',op(n,'cmp','byte ptr [rcx + 0xe0], 0') and has(n,'[rcx + '+saved+']') and has(n,'[rcx + '+raw+']'))
        check('group prepare owns Note130/time118 and pending counter2C0',has('notePrepare','+ 0x130]') and has('notePrepare','+ 0x118]') and has('notePrepare','+ 0x2c0]'))
        check('group commit closes clone/time/counter',has('noteCommit','+ 0x130]') and has('noteCommit','+ 0x118]') and has('noteCommit','+ 0x2c0]'))
        check('official unfinished selected Note flag',has('unfinished','+ 0x118]'))
        check('bounded loaded ranges',0<len(r['ranges'])<=64 and len({x['address'] for x in r['ranges']})==len(r['ranges']))
        r['status']='passed_note_selection_transient_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
