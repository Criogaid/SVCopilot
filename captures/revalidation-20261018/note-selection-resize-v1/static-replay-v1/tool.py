"""Replay Note resize, targeted preferences and native time-grid arguments."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_note_resize_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Only targeted Editor overlapless descriptors. No global preference setters, config/license inventory or synthetic time-grid inputs admitted. UI parent methods static only.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        prior=load(ROOT/'captures/revalidation-20261018/note-selection-transient-v1/static-replay-v2/report.json');check('prior Note read/bracket proof',prior['status']=='passed_note_selection_transient_static' and all(x['passed'] for x in prior['checks']))
        for x in prior['inputs']:check('retained original prerequisite',sha(x['path'])==x['sha256'])
        r['ranges'].extend(prior['ranges']);index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('original image identity',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('current extraction tool',sha(ROOT/'tools/extract_note_resize_ida.py')==index['tool_sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+row['label'],b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[row['label']]=list(md.disasm(b,va))
            existing=[x for x in r['ranges'] if x['address']==va]
            if existing:check('prior identical target '+row['label'],existing[0]['hex']==b.hex())
            elif row['label']!='uiPrepareC':r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        descriptors=load(BATCH/'static-v1/descriptors.json');merged=b''
        for row,name in zip(descriptors,('overlaplessPlacementMode','overlaplessResizingMode')):
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original descriptor '+name,b==image[va-0x140000000:va-0x140000000+len(b)] and len(b)==24 and row['default_bool']==1);check('only targeted Editor key',[x['text'] for x in row['strings']]==['Editor',name]);merged+=b
            for s in row['strings']:
                address=int(s['va'],16);raw=bytes.fromhex(s['bytes_hex']);check('descriptor immutable narrow string',raw==image[address-0x140000000:address-0x140000000+len(raw)]);r['ranges'].append({'label':s['text'],'address':address,'hex':raw.hex()})
        check('adjacent descriptor table',int(descriptors[0]['va'],16)+24==int(descriptors[1]['va'],16));r['ranges'].append({'label':'Editor overlapless descriptors','address':int(descriptors[0]['va'],16),'hex':merged.hex()})
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def has(n,s):return any(s in i.op_str for i in fs[n])
        def rip(n,target):return any(i.mnemonic=='lea' and 'rip' in i.op_str and i.address+i.size+int(i.op_str.split('rip')[1].split(']')[0].replace(' ',''),0)==target for i in fs[n])
        check('UI nonzero prepare flag branch',op('uiPrepareA','call','0x140bfae90') and has('uiPrepareA','dl, 1'))
        check('normal resize setup flag0 and edge flag field',op('uiPrepareB','call','0x140bfae90') and op('uiPrepareB','xor','edx, edx') and has('uiPrepareB','+ 0x770]'))
        check('normal resize actual local time-grid type',op('uiResize','call','0x140bfa2c0') and rip('uiResize',0x14158DD58))
        check('alternate actual editor gridB8',has('uiPrepareA','+ 0xb8]') and op('uiPrepareA','call','0x140bf7150'))
        check('resize input flag DL/pixel R8D/grid R9/fifth Ref',op('resize','mov','esi, r8d') and op('resize','movzx','edi, dl') and op('resize','mov','qword ptr [rsp + 0x20], r9') and op('resize','mov','r11, qword ptr [rsp + 0xa8]') and op('resize','mov','rax, qword ptr [rsp + 0xb0]'))
        check('controller fifth actual Ref and grid',op('resizeController','mov','qword ptr [rsp + 0x20], r10') and op('resizeController','mov','r9, rdi') and op('resizeController','call','0x140bfa2c0'))
        check('signed pixels converted by double grid48 then truncated',op('resize','divsd','xmm0, qword ptr [r11 + 0x48]') and has('resize','cvtt') is False and any(i.mnemonic=='cvttsd2si' for i in fs['resize']))
        check('minimum quarter/division5C/2 and automaticFF01',op('resize','mov','ecx, dword ptr [r11 + 0x5c]') and op('resize','cmp','ecx, 0xff01') and op('resize','call','0x140c8ce90') and op('resize','mov','eax, 0x2a0e9a00') and op('resize','sar','eax, 1'))
        check('real grid snapping and Note notify',op('resize','call','0x140c8d830') and op('resize','call','0x140d9b120'))
        check('single selected adjacent policy and snapshots',has('resize','cmp eax, 1') is False and op('resize','cmp','eax, 1') and op('resize','call','0x140707410') and op('resize','call','0x140c109b0') and has('resize','+ 0x48]') and has('resize','+ 0x50]'))
        check('grid snap disabled guard61',has('snap','+ 0x5c]') and has('snap','+ 0x61]'))
        check('auto grid scale48 and mode5C',has('automaticGrid','+ 0x48]') and has('automaticGrid','+ 0x5c]'))
        check('preference singleton slot and already initialized return',has('preferenceObject','rip +') and has('preferenceObject','rax') and any(i.mnemonic=='ret' for i in fs['preferenceObject']))
        check('bool descriptor default16 and owned native result',has('preferenceBool','+ 0x10]') and op('preferenceBool','call','0x140f4ad20') and has('preferenceBool','+ 0x30]') and has('preferenceBool','+ 0x58]'))
        check('all loaded ranges bounded and unique',len(r['ranges'])==64 and len({x['address'] for x in r['ranges']})==64)
        r['status']='passed_note_resize_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
