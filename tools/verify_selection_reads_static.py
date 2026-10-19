"""Replay selection closure/input/layout evidence without executing the host."""
import argparse,json,shutil,struct
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_selection_reads_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Positive current-scope Note and existing-key INT64 ARRAY inputs only. No invalid receiver/coercion, Note pending, full event controller or per-free proof. BOOL removal/clear values report committed edits, not selection emptiness.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v2/index.json');m=load(BATCH/'static-v2/functions/index.json');methods=load(BATCH/'static-v2/methods.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image identity',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extraction source',sha(ROOT/'tools/extract_selection_reads_ida.py')==index['tool_sha256']);check('catalogue source',sha(methods['catalogue'])==methods['sha256'])
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64);tables={}
        def body(label,p):
            f=load(p);va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('original full function '+label,b==image[va-0x140000000:va-0x140000000+len(b)] and va+len(b)==int(f['end_va'],16));fs[label]=list(md.disasm(b,va));r['ranges'].append({'label':label,'address':va,'hex':b.hex()})
        for row in m['functions']:body(row['label'],BATCH/'static-v2/functions'/(row['label']+'.json'))
        for row in m['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table '+hex(va),b==image[va-0x140000000:va-0x140000000+len(b)]);tables[va]=struct.unpack('<'+'Q'*(len(b)//8),b);r['ranges'].append({'label':'table '+hex(va),'address':va,'hex':b.hex()})
        prior=load(ROOT/'captures/revalidation-20261018/automation-vectors-v1/static-replay-v2/report.json');check('prior borrowed INT64 array proof',prior['status']=='passed_automation_vectors_static' and all(x['passed'] for x in prior['checks']))
        for row in prior['inputs']:check('prior source retained',sha(row['path'])==row['sha256'])
        for label in ('arrayElementCopy','arrayAccess','arrayCleanup','integerCopy','integerCleanup'):body(label,ROOT/'captures/revalidation-20261018/automation-vectors-v1/static-v1/functions'/(label+'.json'))
        for row in prior['ranges']:
            if row['address'] in (0x1415C0E50,0x1415C39B0):r['ranges'].append(row)
        for label in ('stage','commit'):body(label,ROOT/'captures/revalidation-20261018/automation-transient-v1/static-v1/functions'/(label+'.json'))
        def op(n,m,s):return any(i.mnemonic==m and i.op_str==s for i in fs[n])
        def has(n,s):return any(s in i.op_str for i in fs[n])
        def rip(n,target):return any(i.mnemonic=='lea' and 'rip' in i.op_str and i.address+i.size+int(i.op_str.split('rip')[1].split(']')[0].replace(' ',''),0)==target for i in fs[n])
        for name,row in methods['methods'].items():
            label=name.replace('.','_');check(name+' table slot2',tables[int(row['table'],16)][2]==int(row['entry'],16));check(name+' closure env-cell+8 and BODY',op(label+'_closure','add','rcx, 8') and op(label+'_closure','call',row['body']))
        check('embedded editor selection C8',has('MainEditorView_getSelection','+ 0xc8]'))
        for n in ('getSelectedNotes','getSelectedPoints'):
            label='TrackInnerSelectionState_'+n;check(n+' real owned ARRAY',rip(label,0x1415C0E50) and rip(label,0x1415C6048) and has(label,'+ 8]'))
        check('Note pointers/count',has('TrackInnerSelectionState_getSelectedNotes','+ 0x40]') and has('TrackInnerSelectionState_getSelectedNotes','+ 0x4c]'))
        check('points getter may allocate set',op('TrackInnerSelectionState_getSelectedPoints','call','0x140763550') and has('TrackInnerSelectionState_getSelectedPoints','+ 0xe8]') and op('pointLookup','mov','ecx, 0x20'))
        for n,core in (('selectPoints',0x140BFE400),('unselectPoints',0x140BFE120)):
            label='TrackInnerSelectionState_'+n;check(n+' arity2 + array40/element copy/int64 conversion/cleanup',has(label,', 2') and has(label,'+ 0x40]') and op(label,'call','0x140733020') and has(label,'+ 0x18]') and has(label,'+ 0x58]'));check(n+' host buffer owns copied keys',op(label,'call','0x140703490') and op(label,'call',hex(core)) and op(label,'call','0x140a16150') and rip(label,0x1415C0CC0))
        check('selectNote scope and VOID',op('TrackInnerSelectionState_selectNote','call','0x140709bf0') and op('TrackInnerSelectionState_selectNote','call','0x140c010e0') and rip('TrackInnerSelectionState_selectNote',0x1415C0CC0))
        for n in ('unselectNote','clearNotes','clearAll','hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits'):check(n+' BOOL tag',rip('TrackInnerSelectionState_'+n,0x1415C3930))
        check('primary slots9/10/11',tables[0x14159D2A8][9:12]==(0x140BF93A0,0x140BF9410,0x140BF5460))
        check('official virtual content/unfinished/clear slots',has('TrackInnerSelectionState_hasSelectedContent','+ 0x48]') and has('TrackInnerSelectionState_hasUnfinishedEdits','+ 0x50]') and has('TrackInnerSelectionState_clearAll','+ 0x58]'))
        check('unfinished Note snapshot and curve tail',has('unfinishedCore','+ 0x118]') and op('unfinishedCore','jmp','0x140bf9310'))
        check('weak ref180 and curve selected68',has('unfinishedCurves','+ 0x180]') and has('unfinishedCurves','+ 0x28]') and has('unfinishedCurves','+ 0x10]') and has('unfinishedCurves','+ 0x68]'))
        check('no-shift commit still action when original count78 nonzero',has('commit','+ 0x78]') and op('commit','call','0x140c17830'))
        check('bounded immutable loaded gate',0<len(r['ranges'])<=64 and len({x['address'] for x in r['ranges']})==len(r['ranges']))
        r['status']='passed_selection_reads_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
