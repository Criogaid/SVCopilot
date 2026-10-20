"""Replay selection closure/input/layout evidence without executing the host."""
import argparse,json,shutil,struct
from pathlib import Path
from extract_selection_reads_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def compare_current_ida(db,output):
    """Reuse complete body comparison and add selection/grid identity bytes."""
    from verify_note_selection_transient_static import compare_current_ida as compare
    out=Path(output).resolve()
    compare(db,out,include_resize=True,additional_manifests=(BATCH/'static-v2/functions/index.json',))
    report_path=out/'report.json';report=json.loads(report_path.read_bytes());raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();extra=[]
    def take(va,code,label):
        assert db.bytes.get_bytes_at(va,len(code))==raw[va-0x140000000:va-0x140000000+len(code)]==code
        extra.append(dict(label=label,va=hex(va),bytes_hex=code.hex()))
    for label,relative in (
        ('bind_current_ref','selected-points-controller-v1/static-v1/bind_current_ref.json'),
        ('curve_stage','automation-transient-v1/static-v1/functions/stage.json'),
        ('curve_commit','automation-transient-v1/static-v1/functions/commit.json'),
    ):
        path=ROOT/'captures/revalidation-20261018'/relative
        body=json.loads(path.read_bytes());va,end=int(body['va'],16),int(body['end_va'],16);f=db.functions.get_at(va)
        assert f and f.start_ea==va and f.end_ea==end
        assert db.bytes.get_bytes_at(va,end-va)==raw[va-0x140000000:end-0x140000000]==bytes.fromhex(body['bytes_hex'])
        report['functions'].append(dict(label=label,input=str(path),sha256=sha(path),va=hex(va),end_va=hex(end)))
    grid=ROOT/'captures/revalidation-20261018/note-selection-resize-v1/grid-static-v1/report.json'
    for row in json.loads(grid.read_bytes())['ranges']:take(int(row['va'],16),bytes.fromhex(row['bytes_hex']),'grid RTTI')
    descriptors=ROOT/'captures/revalidation-20261018/note-selection-resize-v1/static-v1/descriptors.json'
    for row in json.loads(descriptors.read_bytes()):
        take(int(row['va'],16),bytes.fromhex(row['bytes_hex']),'preference descriptor')
        for s in row['strings']:take(int(s['va'],16),bytes.fromhex(s['bytes_hex']),'preference string')
    vt=0x14159D2A8;col=struct.unpack_from('<Q',raw,vt-0x140000000-8)[0]
    take(vt-8,raw[vt-0x140000000-8:vt-0x140000000],'selection COL pointer')
    cv=struct.unpack_from('<6I',raw,col-0x140000000)
    assert cv[:3]==(1,0,0) and cv[5]+0x140000000==col and cv[3]+0x140000000==0x1418AF768
    take(col,raw[col-0x140000000:col-0x140000000+24],'selection primary COL')
    report['extra_ranges']=extra
    report['additional_inputs']=[dict(path=str(p),sha256=sha(p)) for p in (grid,descriptors)]
    report['verifier']=dict(path=str(Path(__file__).resolve()),sha256=sha(Path(__file__)))
    assert report_path.parent==out and report_path.name=='report.json'
    report_path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return dict(status=report['status'],functions=len(report['functions']))


def verify_current_reuse(load,check,current):
    from verify_note_selection_transient_static import verify_current_consumers,verify_resize_reuse,RESIZE_MANIFESTS
    from revalidate_binding_string_current import tokens
    from verify_model_scalars import compare_scalar_abi
    check('current full IDA body comparison',current['status']=='passed_current_note_selection_ida')
    check('current comparison tool',Path(current['verifier']['path'])==Path(__file__).resolve() and sha(current['verifier']['path'])==current['verifier']['sha256'])
    expected={BATCH/'static-v2/functions/index.json',BATCH.parent/'note-selection-transient-v1/static-v2/functions/index.json'}
    expected.update(BATCH.parent/rel/'functions/index.json' for rel in RESIZE_MANIFESTS)
    check('complete selected manifest set',{Path(row['path']) for row in current['manifests']}==expected)
    bodies={str(path.parent/(row['label']+'.json')) for path in expected for row in load(path)['functions']}
    bodies.update(str(BATCH.parent/rel) for rel in ('selected-points-controller-v1/static-v1/bind_current_ref.json','automation-transient-v1/static-v1/functions/stage.json','automation-transient-v1/static-v1/functions/commit.json'))
    check('complete selected function set',{row['input'] for row in current['functions']}==bodies and len(current['functions'])==len(bodies))
    for row in current['manifests']+current['additional_inputs']:
        check('complete manifest/input retained '+row['path'],sha(row['path'])==row['sha256'])
    for row in current['functions']:check('complete current body input '+row['label'],sha(row['input'])==row['sha256'])
    verify_current_consumers(load,check);verify_resize_reuse(load,check)
    helper=load(BATCH/'helper-v3/report.json')
    check('original compiled selection helper',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
    for row in helper['sources']+helper['outputs']:
        path=Path(row.get('snapshot',row['path']));check('original selection producer '+str(path),sha(path)==row['sha256'])
    row=next(x for x in helper['sources'] if x['path']=='adapter/tests/probe_selection_reads.h')
    check('entire original selection reader unchanged',tokens(Path(row['snapshot']).read_text(encoding='utf8'))==tokens((ROOT/row['path']).read_text(encoding='utf8')))
    compare_scalar_abi(BATCH/'helper-v3/src',set(tokens(Path(row['snapshot']).read_text(encoding='utf8'))),lambda label,x,y:check(label,x==y))
    latest=load(BATCH.parent/'note-move-boundaries-v1/helper-v2/report.json')
    row=next(x for x in latest['sources'] if x['path']=='adapter/tests/probe_note_resize.h')
    compare_scalar_abi(BATCH.parent/'note-move-boundaries-v1/helper-v2/src',set(tokens(Path(row['snapshot']).read_text(encoding='utf8'))),lambda label,x,y:check(label,x==y))
    for relative,tool in (('selection-reads-v1/replay-v2','verify_selection_reads_live.py'),('note-selection-resize-v1/read-replay-v1','verify_note_resize_reads.py')):
        path=BATCH.parent/relative/'report.json';report=load(path)
        check('independent raw oracle '+relative,report['status'].startswith('passed_raw_') and all(x['passed'] for x in report['checks']))
        check('unchanged oracle implementation '+relative,sha(path.parent/'tool.py')==sha(ROOT/'tools'/tool))
        for row in report['inputs']:check('immutable raw input '+row['path'],sha(row['path'])==row['sha256'])
    for relative,tool in (('static-replay-v2','verify_note_resize_static.py'),('grid-static-replay-v1','verify_note_resize_grid.py')):
        path=BATCH.parent/'note-selection-resize-v1'/relative/'report.json';report=load(path)
        check('retained grid/preference static oracle '+relative,report['status'].startswith('passed_note_resize_') and all(x['passed'] for x in report['checks']))
        check('unchanged grid/preference oracle '+relative,sha(path.parent/'tool.py')==sha(ROOT/'tools'/tool))
        for row in report['inputs']:check('immutable grid/preference input '+row['path'],sha(row['path'])==row['sha256'])


def annotate_current_ida(db,evidence,output):
    import ida_funcs,idc
    path=Path(evidence).resolve();report=json.loads(path.read_bytes())
    assert report['status']=='passed_selection_reads_static' and all(x['passed'] for x in report['checks'])
    assert any('Current native adapter/tests selection/grid/preference' in x for x in report['limits'])
    for row in report['inputs']:assert sha(row['path'])==row['sha256']
    rows=[]
    for va,ret,args,note in (
        (0x140C8CE90,'int','void *grid','Effective signed EAX division consumed by snap/resize. Uses scale double+48 and mode int32+5C; 5px threshold,10px for FF01. Zero starts division1, distinct from resize zero-mode fallback32.'),
        (0x140C8D830,'__int64','void *grid, __int64 value, __int64 minimum, __int64 base, unsigned char left','Full signed64 Win64 input/result; raw mode0 or disabled byte61 returns value. Native signed rounding and edge minimum adjustment; actual Ref offset composition belongs to resize caller.'),
        (0x140703A40,'void *','void','No inputs; returns preferences singleton14191CBF8. May allocate/initialize when absent. Current diagnostics require already nonNULL slot and compare pointer identity.'),
        (0x140707410,'unsigned char','void *preferences, const void *descriptor','AL bool from real24B descriptor {narrow group*,narrow key*,default byte+10}. Native query owns its Identifier/String/Var temps; only original Editor placement/resizing descriptors admitted.'),
        (0x14070AEE0,'void','void *selection, void *reference','Effective ignored-return binding. Selection+180 owns a refcounted weak handle; token+28/alive int32+8 gates cell+10 dereference. Resolves typed Ref before equality, replaces/releases old handle; no strong model lifetime.'),
        (0x140BF9310,'bool','void *selection','AL false for missing/dead/wrong-type weak Ref; otherwise resolves actual Ref target+200 and checks curve selected-count+68. Does not infer installed voices or parent pending counters.'),
        (0x140BF9410,'bool','void *selection','AL bool, primary slot10; checks selected Note time snapshots then other selections and curve tailBF9310. Clear/unselect BOOL return is separately committed-edit status, not selection emptiness.'),
    ):
        f=ida_funcs.get_func(va);assert f and f.start_ea==va
        before=str(db.types.get_at(va));decl=ret+' __fastcall '+idc.get_name(va)+'('+args+');'
        db.types.apply_declaration_at(va,decl)
        comment='RV20261020 build131585 selection-grid-current: '+note+' Complete bodies/RTTI/descriptors match current IDA and original PE; current native helper/used ABI and retained independent file/official/C/history oracles admitted. Fixed grid8/snap1 and initialized preferences only for live reuse. No new host run, full UI, expired/stale/concurrent, arbitrary modes/settings or preference persistence proof.'
        old=ida_funcs.get_func_cmt(f,True) or ''
        if comment not in old:assert ida_funcs.set_func_cmt(f,old+('\n' if old else '')+comment,True)
        assert comment in (ida_funcs.get_func_cmt(f,True) or '')
        rows.append(dict(va=hex(va),declaration=decl,before=before,after=str(db.types.get_at(va)),comment=comment))
    out=Path(output).resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.write_text(json.dumps(dict(status='annotated',evidence=str(path),evidence_sha256=sha(path),functions=rows),indent=2)+'\n',encoding='utf8')
    return dict(status='annotated',functions=len(rows))

def main():
    from capstone import Cs,CS_ARCH_X86,CS_MODE_64
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--current-ida',type=Path);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Positive current-scope Note and existing-key INT64 ARRAY inputs only. No invalid receiver/coercion, Note pending, full event controller or per-free proof. BOOL removal/clear values report committed edits, not selection emptiness.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        index=load(BATCH/'static-v2/index.json');m=load(BATCH/'static-v2/functions/index.json');methods=load(BATCH/'static-v2/methods.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image identity',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extraction source',sha(ROOT/'tools/extract_selection_reads_ida.py')==index['tool_sha256']);catalogue=load(methods['catalogue']);check('selected catalogue entries',all(catalogue.get(name)==row['table'] for name,row in methods['methods'].items()))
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
            argc={'getSelectedPoints':1,'selectNote':1,'unselectNote':1,'selectPoints':2,'unselectPoints':2}.get(name.split('.')[-1],0)
            body=fs[label];load_argc=next(i for i,x in enumerate(body[:33]) if x.mnemonic=='mov' and 'dword ptr [r8 + 0x10]' in x.op_str);reg=body[load_argc].op_str.split(',')[0]
            guard=next(i for i in range(load_argc+1,min(33,len(body))) if body[i].mnemonic==('cmp' if argc else 'test') and body[i].op_str==(reg+', '+str(argc) if argc else reg+', '+reg))
            check(name+' fixed argc guard',body[guard+1].mnemonic=='je' and any(x.mnemonic=='call' and x.op_str=='0x140bcb9e0' for x in body[guard+2:guard+18]))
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
        if a.current_ida:
            current=load(a.current_ida);check('original image in current IDA',current['image_sha256']==index['input_sha256'] and Path(current['idb'])==ROOT/'captures/synthv-unpacked-fixed.exe.i64')
            verify_current_reuse(load,check,current)
            r['limits'].append('Current native adapter/tests selection/grid/preference consumers only; retained fixed grid8/snap1 and initialized preferences. Clear BOOL means edit commit; getter may allocate a set. No new host run, full UI, expired/stale/concurrent, arbitrary modes, preference writes or inventory authority.')
        r['status']='passed_selection_reads_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
