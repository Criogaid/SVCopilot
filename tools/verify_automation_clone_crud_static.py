"""Replay clone CRUD closure/dispatch bytes; build bounded immutable load gates."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_automation_clone_crud_ida import ROOT,BATCH,PRIOR

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Official add/remove/removeAll closures on detached typed clones, no direct core calls. BOOL add counts new keys; half-open range. No live proof until separate replay.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        prior=load(PRIOR/'static-replay-v2/report.json');check('verified owning clone prerequisite',prior['status']=='passed_automation_clone_static' and all(x['passed'] for x in prior['checks']))
        for x in prior['inputs']:check('prerequisite unchanged',sha(Path(x['path']))==x['sha256'])
        info=load(BATCH/'static-v2/report.json');index=load(BATCH/'static-v2/functions/index.json');reg=load(BATCH/'static-v2/registrations/registrations.json');image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('original image/current extractor',sha(image)==info['image_sha256'] and info['tool_sha256']==sha(ROOT/'tools/extract_automation_clone_crud_ida.py'));r['ranges']=list(prior['ranges']);fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        def gate(label,va,b):
            check('original immutable bytes '+label,b==raw[va-0x140000000:va-0x140000000+len(b)])
            row=next((x for x in r['ranges'] if x['address']==va),None)
            if row:check('equal duplicate '+label,row['hex']==b.hex())
            else:r['ranges'].append({'label':label,'address':va,'hex':b.hex()})
        for row in index['functions']:
            f=load(BATCH/'static-v2/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('complete function '+row['label'],va+len(b)==int(f['end_va'],16));gate(row['label'],va,b);fs[row['label']]=list(md.disasm(b,va))
        for row in index['tables']:gate('table '+row['va'],int(row['va'],16),bytes.fromhex(row['bytes_hex']))
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def call(n,va):return op(n,'call',hex(va))
        for n in ('add','remove','removeAll'):
            x=info['methods'][n];y=reg['methods']['Automation.'+n];check('actual registration '+n,x['table']==y['table'] and x['closure']==y['invoker'] and x['body']==y['body']);check('closure adds8 calls BODY '+n,op(n+'Closure','add','rcx, 8') and call(n+'Closure',int(x['body'],16)))
        check('fixed arities and bounded remove arity',reg['methods']['Automation.add']['arity']==2 and reg['methods']['Automation.remove']['arity'] is None and op('removeBody','cmp','ebx, 1') and op('removeBody','cmp','ebx, 2') and reg['methods']['Automation.removeAll']['arity']==0)
        check('official record bytes',op('addBody','mov','r9b, 1') and op('removeBody','mov','r8b, 1') and op('removeAllBody','mov','dl, 1'))
        check('BODY core routing',call('addBody',0x140BE40C0) and call('removeBody',0x140BE2F30) and call('removeBody',0x140BE3D80) and call('removeAllBody',0x140BE3B60))
        check('BOOL add counts new nodes',call('addOne',0x140BE1900) and op('addOne','test','eax, eax') and op('addOne','setne','bl') and op('addPoints','inc','r13d') and op('addPoints','mov','eax, r13d'))
        check('BOOL key remove counts removed nodes',call('removeOne',0x140BE1540) and op('removeOne','setne','bl'))
        check('native clamp before add',op('addPoints','comiss','xmm7, xmm6') and op('addPoints','minss','xmm7, xmm6'))
        check('range normalizes end=max(begin,end)',op('removeBody','cmovl','rbx, rax'))
        check('range lower-bound searches use >= for both endpoints',op('removeRange','cmp','qword ptr [rcx + 0x20], r8') and op('removeRange','jge','0x140be3dfc') and op('removeRange','cmp','qword ptr [rax + 0x20], rcx') and op('removeRange','jge','0x140be3e1c'))
        check('all mutations notify and create official action',all(call(n,0x140D9B120) and call(n,0x140C17830) for n in ('addPoints','removeKeys','removeRange','clear')))
        check('detached perform provider check and action-owned delete',op('performForward','mov','rcx, qword ptr [rcx + 0x28]') and op('performForward','test','rcx, rcx') and op('performForward','call','qword ptr [rax + 0x28]') and op('performForward','call','qword ptr [rax + 8]') and op('performForward','jmp','qword ptr [rax]'))
        check('first perform byte skips replay',op('firstPerform','cmp','byte ptr [rcx + 0x40], 0') and op('firstPerform','mov','byte ptr [rcx + 0x40], 0') and op('firstPerform','mov','al, 1'))
        table=next(x for x in index['tables'] if int(x['va'],16)==0x14159CA50);check('Automation virtual perform slot7',int(table['slots'][7],16)==0x140D9B2B0)
        check('notify builds nested path then drops invalid operation',call('notifyForward',0x140D9A550) and op('notifyForward','call','qword ptr [rax]') and op('notifyForward','mov','edx, 1'))
        # Union adjacent original spans, preserving coverage and recording gap bytes.
        original=sorted(r['ranges'],key=lambda x:x['address']);r['source_ranges']=original;merged=[]
        for row in original:
            start=row['address'];end=start+len(bytes.fromhex(row['hex']))
            if merged and start<=merged[-1]['end']+32 and end-merged[-1]['address']<65536:
                merged[-1]['end']=max(end,merged[-1]['end']);merged[-1]['members'].append(row['label'])
            else:merged.append({'address':start,'end':end,'members':[row['label']]})
        r['ranges']=[{'label':' + '.join(x['members']),'address':x['address'],'hex':raw[x['address']-0x140000000:x['end']-0x140000000].hex()} for x in merged]
        check('bounded union load gates',0<len(r['ranges'])<=64)
        check('union preserves every original span',all(any(x['address']<=y['address'] and y['address']+len(bytes.fromhex(y['hex']))<=x['address']+len(bytes.fromhex(x['hex'])) and bytes.fromhex(x['hex'])[y['address']-x['address']:y['address']-x['address']+len(bytes.fromhex(y['hex']))].hex()==y['hex'] for x in r['ranges']) for y in original))
        r['methods']=info['methods'];r['status']='passed_automation_clone_crud_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
