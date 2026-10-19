"""Replay exact pending-bracket/getter bytes and effective Win64 inputs."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_control_pending_ida import ROOT,BATCH
from revalidate_sample_reads import sha
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Static only; valid attached index/flag1. No pending live/history/error propagation proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p);r['inputs'].append({'path':str(p.resolve()),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v2/index.json');manifest=load(BATCH/'static-v2/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_control_pending_ida.py'))
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v2/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('whole original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and len(b)==int(f['end_va'],16)-va)
            fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)]);r['ranges'].append({'label':'table'+row['va'],'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def call(n,va):return op(n,'call',hex(va))
        def lea(n,target):return any(i.mnemonic=='lea' and 'rip' in i.op_str and i.address+i.size+struct.unpack('<i',i.bytes[-4:])[0]==target for i in fs[n])
        for m,s in (('movsxd','rsi, edx'),('mov','rbx, rcx'),('test','r8b, r8b'),('inc','dword ptr [rbx + 0x2c4]'),('call','qword ptr [rax + 0x58]'),('mov','qword ptr [rsi + 0x58], rdx')):check('Control prepare '+s,op('controlPrepare',m,s))
        check('prepare flag1 flushes deferred',call('controlPrepare',0x140C09650))
        for m,s in (('mov','byte ptr [rsp + 0x20], r9b'),('mov','dword ptr [rsp + 0x18], r8d'),('mov','r15, rcx'),('movsxd','rbp, edx'),('mov','qword ptr [rsi + 0x58], r12'),('sub','dword ptr [r15 + 0x2c4], 1'),('mov','byte ptr [r15 + 0x2c9], 0'),('mov','eax, r13d')):check('Control commit '+s,op('controlCommit',m,s))
        check('commit posts and reorders',call('controlCommit',0x140D9B120) and call('controlCommit',0x140775580) and call('controlCommit',0x140775690))
        check('deferred count/cap reset',op('controlBegin','mov','dword ptr [rdi + 0x2bc], ebx') and op('controlBegin','mov','dword ptr [rdi + 0x2b8], ebx'))
        check('Curve ctor complete vs Nested table',lea('curveCtor',0x14159CF00) and lea('curveCtor',0x14159CE40) and op('curveCtor','mov','qword ptr [rdi], rax') and op('curveCtor','mov','qword ptr [rdi + 8], rax'))
        check('Point clone uses shared copy ctor',call('pointClone',0x140BEC610));check('Curve clone uses shared ctor/deep tree copy',call('curveClone',0x140BEC610) and call('curveClone',0x14076A290))
        check('clones have fresh ID and null own clone',op('pointCopyCtor','mov','qword ptr [rbx + 0x50], rcx') and op('pointCopyCtor','mov','qword ptr [rbx + 0x58], r9'))
        check('Note counter distinct',op('notePrepare','inc','dword ptr [rbp + 0x2c0]') and op('noteCommit','sub','dword ptr [r15 + 0x2c0], 1'))
        for n in fs:
            if '_set' in n:check(n+' real Note pending guard',op(n,'cmp','dword ptr [rax + 0x2c0], 0'))
        for n in ('PitchControlPoint_getPosition','PitchControlPoint_getPitch','PitchControlCurve_getPosition','PitchControlCurve_getPitch'):
            check(n+' typed canonical field read',op(n,'mov','rax, qword ptr [rax + 0x40]') if n.endswith('getPosition') else op(n,'movss','xmm0, dword ptr [rax + 0x48]'))
        r['status']='passed_control_pending_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
