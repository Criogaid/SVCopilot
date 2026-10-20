"""Replay clone's true registration, base-only copy and result ownership bytes."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_automation_clone_ida import ROOT,BATCH,PRIOR

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Static clone inputs/owned wrapper and base-only constructor copy. No actual clone, transient copy or per-free proof until live evidence.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    def gate(label,at,b):
        row=next((x for x in r['ranges'] if x['address']==at),None)
        if row:check('same existing loaded gate '+label,row['hex']==b.hex())
        else:r['ranges'].append({'label':label,'address':at,'hex':b.hex()})
    try:
        prior=load(PRIOR/'static-replay-v1/report.json');check('independent transient/scalar prerequisite',prior['status']=='passed_automation_transient_static' and all(x['passed'] for x in prior['checks']))
        for x in prior['ranges']:gate(x['label'],x['address'],bytes.fromhex(x['hex']))
        for x in prior['inputs']:check('retained prerequisite',sha(Path(x['path']))==x['sha256'])
        info=load(BATCH/'static-v2/report.json');manifest=load(BATCH/'static-v2/functions/index.json');reg=load(BATCH/'static-v2/registrations/registrations.json');raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image identity',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==info['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor',sha(ROOT/'tools/extract_automation_clone_ida.py')==info['tool_sha256']);fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        # Unrelated later catalogue additions do not invalidate these four
        # registrations. Compare every consumed table and arity explicitly.
        current_tables=load(ROOT/'captures/thunk-tables.json');current_arities=load(ROOT/'captures/thunk-arities.json')
        for name,item in info['methods'].items():
            check('current consumed catalogue '+name,int(current_tables[name],16)==int(item['table'],16) and current_arities[name]==0)
        for row in manifest['functions']:
            f=load(BATCH/'static-v2/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==raw[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));gate(row['label'],va,b)
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('full original table '+row['va'],b==raw[va-0x140000000:va-0x140000000+len(b)]);gate('table '+row['va'],va,b)
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        for name,x in info['methods'].items():
            y=reg['methods'][name];check('fresh actual registration '+name,x['table']==y['table'] and x['closure']==y['invoker'] and x['body']==y['body'] and y['arity']==0);label=name.split('.')[-1];check('closure adds8 calls BODY '+name,op(label+'Closure','add','rcx, 8') and op(label+'Closure','call',x['body']))
        check('clone method/table/body exact',info['methods']['Automation.clone']=={'table':'0x141598d88','closure':'0x140b8b200','body':'0x140bb9940'})
        check('clone zero-arity guard',op('clone','mov','ebx, dword ptr [r8 + 0x10]') and op('clone','test','ebx, ebx'))
        check('allocate144 and pass actual source to copy',op('clone','mov','ecx, 0x90') and op('clone','call','0x1409e5710') and op('clone','mov','rdx, rbp') and op('clone','call','0x140be39d0'))
        check('wrap via real environment slot1 then OBJECT retain',op('clone','mov','rbx, qword ptr [rdx + 8]') and op('clone','call','rbx') and op('clone','mov','qword ptr [rsi + 8], rax') and op('clone','lock inc','dword ptr [rax + 8]'))
        check('copy constructor detached provider and four empty trees',op('copyCtor','mov','qword ptr [rcx + 0x28], rbp') and all(op('copyCtor','mov',f'qword ptr [rsi + {hex(o)}], rbp') for o in (0x60,0x68,0x70,0x78,0x80,0x88)) and op('copyCtor','call','0x140be2ea0'))
        check('copy mode/type and retain suffix',op('assign','mov','eax, dword ptr [rdx + 0x38]') and op('assign','mov','dword ptr [rcx + 0x38], eax') and op('assign','mov','eax, dword ptr [rdx + 0x40]') and op('assign','mov','dword ptr [rcx + 0x40], eax') and op('assign','lock inc','dword ptr [rax]') and op('assign','xchg','qword ptr [rbx + 0x48], rcx'))
        check('assign only base tree plus metadata',op('assign','lea','rdx, [rdi + 0x50]') and op('assign','lea','rcx, [rbx + 0x50]') and op('assign','call','0x14076a290') and op('assign','lea','rdx, [rdi + 0x30]') and op('assign','xor','r8d, r8d') and op('assign','call','0x1407a48f0'))
        check('deep tree copy allocates48 and recursively copies both children',op('treeCopy','call','0x1407698b0') and op('treeNodeCopy','mov','ecx, 0x30') and op('treeNodeCopy','movups','xmm0, xmmword ptr [rsi + 0x20]') and sum(i.mnemonic=='call' and i.op_str=='0x1407698b0' for i in fs['treeNodeCopy'])==2)
        check('object cleanup value-slot ref decrement and deleting destructor',op('objectCleanup','mov','rcx, qword ptr [rcx]') and op('objectCleanup','lock xadd','dword ptr [rcx + 8], eax') and op('objectCleanup','cmp','eax, 1') and op('objectCleanup','mov','edx, 1') and op('objectCleanup','jmp','qword ptr [rax]'))
        check('own handle destructor retained as dependency',op('handleDelete','call','0x14075f4d0') and op('wrapperDelete','call','0x14080a160'))
        check('no duplicate catalogue mapping needed',json.loads((ROOT/'captures/thunk-arities.json').read_bytes())['Automation.clone']==0 and json.loads((ROOT/'captures/thunk-returns.json').read_bytes())['Automation.clone']=='Automation')
        check('bounded unique loaded ranges',len(r['ranges'])<=64 and len({x['address'] for x in r['ranges']})==len(r['ranges']));r['status']='passed_automation_clone_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
