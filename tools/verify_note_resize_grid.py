"""Independently check derived editor TimeGrid construction and offset-zero base."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_note_resize_ida import ROOT,BATCH
from annotate_lock_imports_ida import sha

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Normal UI local base grid and actual editor derived grid have distinct vtables. Offset-zero base established by RTTI and actual owner constructor. No constructor invoked.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        prior=load(BATCH/'static-replay-v2/report.json');check('prior static passed',prior['status']=='passed_note_resize_static' and all(x['passed'] for x in prior['checks']))
        for x in prior['inputs']:check('retained prior evidence',sha(Path(x['path']))==x['sha256'])
        grid=load(BATCH/'grid-static-v1/report.json');image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('image identity',sha(image)==grid['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extractor identity',sha(ROOT/'tools/extract_note_resize_grid_ida.py')==grid['tool_sha256'])
        records={}
        for row in grid['ranges']:
            at=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original grid type bytes '+row['va'],b==raw[at-0x140000000:at-0x140000000+len(b)]);records[at]=b
        base,derived=grid['types'];check('distinct base and derived types',base['vtable']=='0x14158dd58' and derived['vtable']=='0x1415a23c0' and base['type_descriptor']!=derived['type_descriptor'])
        for t in grid['types']:
            vt=int(t['vtable'],16);col=int.from_bytes(records[vt-8][:8],'little');cv=struct.unpack('<6I',records[col]);check('self consistent primary COL',cv[0:3]==(1,0,0) and cv[5]+0x140000000==col and cv[3]+0x140000000==int(t['type_descriptor'],16))
            ch=struct.unpack('<4I',records[0x140000000+cv[4]]);ba=records[0x140000000+ch[3]]
            decoded=[]
            for i in range(ch[2]):
                at=0x140000000+struct.unpack_from('<I',ba,i*4)[0];b=records[at];td,count,mdisp,pdisp,vdisp,flags,owner=struct.unpack('<IIiiiII',b);decoded.append((td+0x140000000,mdisp,pdisp,vdisp));check('base record projection',hex(td+0x140000000)==t['bases'][i]['type_descriptor'] and mdisp==t['bases'][i]['mdisp'])
            if t==derived:check('derived has base at offset zero nonvirtual',(int(base['type_descriptor'],16),0,-1,0) in decoded)
        manifest=load(BATCH/'grid-static-v1/functions/index.json');fs={};extra=[];md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'grid-static-v1/functions'/(row['label']+'.json'));at=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original grid constructor',b==raw[at-0x140000000:at-0x140000000+len(b)] and at+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,at));extra.append({'label':row['label'],'address':at,'hex':b.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def rip(n,target):return any(i.mnemonic=='lea' and 'rip' in i.op_str and i.address+i.size+int(i.op_str.split('rip')[1].split(']')[0].replace(' ',''),0)==target for i in fs[n])
        check('actual editor owns constructed derived grid at B8',rip('editorGridOwner',0x1415A23C0) and op('editorGridOwner','mov','qword ptr [rax], rcx') and op('editorGridOwner','mov','qword ptr [rbx + 0xb8], rax'))
        check('derived ctor same field offsets and identity',rip('derivedGridCtor',0x1415A23C0) and op('derivedGridCtor','mov','qword ptr [rcx], rax') and op('derivedGridCtor','mov','qword ptr [rcx + 0x48], rax') and op('derivedGridCtor','mov','qword ptr [rcx + 0x58], 0xff') and op('derivedGridCtor','mov','byte ptr [rcx + 0x61], 1'))
        # UI methods are static evidence only, never called by the read helper.
        omitted={'uiPrepareA','uiPrepareB','uiResize','resizeController'}
        r['ranges']=[x for x in prior['ranges'] if x['label'] not in omitted]+extra
        for vt in (0x14158DD58,0x1415A23C0):r['ranges'].append({'label':'grid type '+hex(vt),'address':vt-8,'hex':records[vt-8].hex()})
        check('bounded unique immutable live gates',len(r['ranges'])==64 and len({x['address'] for x in r['ranges']})==64)
        r['status']='passed_note_resize_grid_identity'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
