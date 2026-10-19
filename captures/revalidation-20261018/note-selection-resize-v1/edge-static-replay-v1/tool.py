"""Admit fixed-mode resize and snapshot-aware adjacent bounds from original bytes."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_note_resize_ida import ROOT,BATCH

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Only already admitted real grid fixed8/snap1/preferences1; ignored native return, flag0 and true typed current Ref. Not full UI events/flag1 or arbitrary grid/receiver admission.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        prior=load(BATCH/'grid-static-replay-v1/report.json');check('prior grid proof',prior['status']=='passed_note_resize_grid_identity' and all(x['passed'] for x in prior['checks']))
        for x in prior['inputs']:check('retained prior evidence',sha(Path(x['path']))==x['sha256'])
        r['ranges']=[x for x in prior['ranges'] if x['label'] not in ('editorGridOwner','derivedGridCtor')];manifest=load(BATCH/'edge-static-v1/functions/index.json');info=load(BATCH/'edge-static-v1/report.json');image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('original image identity',sha(image)==info['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extractor hash',sha(ROOT/'tools/extract_note_resize_edges_ida.py')==info['tool_sha256'])
        f=load(BATCH/'edge-static-v1/functions/noteEnd.json');at=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('original full end function',b==raw[at-0x140000000:at-0x140000000+len(b)] and at+len(b)==int(f['end_va'],16));r['ranges'].append({'label':'noteEnd','address':at,'hex':b.hex()});md=Cs(CS_ARCH_X86,CS_MODE_64);ins=list(md.disasm(b,at))
        def op(m,s):return any(i.mnemonic==m and i.op_str==s for i in ins)
        check('effective end is virtual onset plus virtual duration',op('mov','rdi, qword ptr [rax + 0x10]') and op('call','qword ptr [rax + 8]') and op('call','rdi') and op('add','rax, rbx'))
        vt=0x14159CCA8;table=raw[vt-0x140000000:vt-0x140000000+32];check('actual end slot3 and time slots1/2',[int.from_bytes(table[i:i+8],'little') for i in (8,16,24)]==[0x140BE9350,0x140BE9330,at]);check('IDA original vtable captured',any(x['va']=='0x14159cca8' and x['bytes_hex']==table.hex() for x in manifest['vtables']));r['ranges'].append({'label':'Note time vtable four slots','address':vt,'hex':table.hex()})
        f=load(BATCH/'static-v1/functions/resize.json');ins=list(md.disasm(bytes.fromhex(f['bytes_hex']),int(f['va'],16)))
        check('single selected preference branch and neighbour snapshots',op('cmp','eax, 1') and op('call','0x140707410') and op('call','0x140c109b0'))
        check('left adjacent canonical duration write with fixed floor',op('mov','eax, 0x2a0e9a0') and op('mov','qword ptr [rdx + 0x78], rax') and op('mov','qword ptr [rbp + 0x48], r15'))
        check('right adjacent canonical onset/duration with fixed floor',op('lea','r8, [rax - 0x2a0e9a0]') and op('mov','qword ptr [rax + 0x70], rdx') and op('mov','qword ptr [rcx + 0x78], rax') and op('mov','qword ptr [rbp + 0x50], r15'))
        check('same ignored resize code loaded',next(x for x in r['ranges'] if x['label']=='resize')['hex']==f['bytes_hex']);check('bounded unique immutable gates',len(r['ranges'])==64 and len({x['address'] for x in r['ranges']})==64);r['status']='passed_note_resize_edges_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
