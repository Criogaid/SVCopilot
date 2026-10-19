"""Independently replay Automation range conversion, bounds and closure bytes."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_automation_ranges_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Static normal INT64 range and owned result only; overlay, arbitrary numeric tags and native exceptions not admitted.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('extractor current',sha(ROOT/'tools/extract_automation_ranges_ida.py')==index['tool_sha256']);fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex'])
            check('complete bytes '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)]);r['ranges'].append({'label':'table'+row['va'],'address':va,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        for n,body in [('rangeClosure',0x140BB8110),('allClosure',0x140BB7C80)]:check(n+' environment cell+8 and result pointer',op(n,'add','rcx, 8') and op(n,'call',hex(body)) and op(n,'mov','rax, rbx'))
        check('arity2',op('getPoints','cmp','ebx, 2'))
        # Later result cleanup also dispatches through RDX. Restrict the
        # conversion assertion to the captured argument region before range
        # construction, and require both value-slot addresses and tag slot18.
        args=[i for i in fs['getPoints'] if 0x140BB8239<=i.address<0x140BB8260]
        check('two numeric virtual conversions',sum(i.mnemonic=='call' and i.op_str=='rdx' for i in args)==2 and
              sum(i.mnemonic=='mov' and i.op_str=='rdx, qword ptr [rax + 0x18]' for i in args)==2 and
              op('getPoints','lea','rcx, [rax + 8]') and op('getPoints','lea','rcx, [rax + 0x18]'))
        check('INT64 conversion preserves signed bits',[(i.mnemonic,i.op_str) for i in fs['int64Convert']]==[('mov','rax, qword ptr [rcx]'),('ret','')])
        check('begin retained',op('getPoints','mov','qword ptr [rbp - 0x19], rbx'))
        check('end max normalization',op('getPoints','cmp','rbx, rax') and op('getPoints','cmovl','rbx, rax') and op('getPoints','mov','qword ptr [rbp - 0x11], rbx'))
        check('range core include selected flag1',op('getPoints','mov','r9b, 1') and op('getPoints','call','0x140be48c0'))
        check('core first checks base count58',op('rangeCore','cmp','qword ptr [rcx + 0x58], rdx'))
        check('base tree50',op('rangeCore','mov','r9, qword ptr [rcx + 0x50]'))
        check('inclusive lower bound',op('rangeCore','cmp','qword ptr [rax + 0x20], r10') and op('rangeCore','jge','0x140be492e'))
        check('inclusive upper bound',op('rangeCore','cmp','rax, qword ptr [rcx + 0x20]') and op('rangeCore','jge','0x140be494b'))
        catalogue=load(ROOT/'captures/thunk-tables.json');arities=load(ROOT/'captures/thunk-arities.json')
        check('existing generated range table',int(catalogue['Automation.getPoints'],16)==0x14159B258)
        check('existing generated arity2',arities['Automation.getPoints']==2)
        r['status']='passed_automation_ranges_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
