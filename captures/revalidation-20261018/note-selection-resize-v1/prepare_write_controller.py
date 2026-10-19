"""Derive the scoped resize controller from the reviewed native transient owner."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
s=(ROOT/'tools/probe_note_selection_transient.py').read_text(encoding='utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
replace('Run exact-owned native Note-selection transient scenarios; restore the sample copy.','Run exact-owned native resize cases after independent read admission; restore each case.')
replace('from extract_note_selection_transient_ida import ROOT,BATCH','from extract_note_resize_ida import ROOT,BATCH')
replace('    a=p.parse_args();','    p.add_argument("--case",choices=("left-adjacent","right-adjacent","right-gap","left-minimum","right-minimum","left-origin","right-pair","left-pair"))\n    a=p.parse_args();')
replace('Non-resize positive Note-selection moves1/2 on source-defined gapped Notes; full GUI controller, adjacent trim, clamp, per-free, repaint and audio unproved.','Fixed real grid8/snap1 and actual Ref, prepare flag0; core-only resize. No flag1/full UI controller, changed preference modes, individual-free/render/audio proof.')
replace("gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_note_selection_transient_static'", "gate=retained(BATCH/'edge-static-replay-v2/report.json');check('static gate',gate['status']=='passed_note_resize_edges_static'")
replace("        helper=retained(helpers/'report.json');", "        admission=retained(BATCH/'read-replay-v1/report.json');check('independent input read admission',admission['status']=='passed_raw_note_resize_reads' and all(x['passed'] for x in admission['checks']));\n        for x in admission['inputs']:same('retained independent read evidence',sha(x['path']),x['sha256'])\n        helper=retained(helpers/'report.json');")
replace("['automation','selection-reads','note-selection-transient'])", "['automation','selection-reads','note-selection-transient','note-resize'])")
start=s.index('        targets=[i for i,n in enumerate(g[\'notes\'])');end=s.index("            rpc('ui.open_project'",start)
s=s[:start]+'''        touched=next(i for i in range(1,len(g['notes'])-1) if g['notes'][i-1]['onset']+g['notes'][i-1]['duration']==g['notes'][i]['onset'] and g['notes'][i]['onset']+g['notes'][i]['duration']==g['notes'][i+1]['onset'])
        gap=next(i for i,n in enumerate(g['notes'][:-1]) if g['notes'][i+1]['onset']-n['onset']-n['duration']>4*admission['observations']['minimum'])
        cases=[('left-adjacent',[touched],True,[-16,-32]),('right-adjacent',[touched],False,[16,32]),('right-gap',[gap],False,[16,32]),('left-minimum',[gap],True,[512,1024]),('right-minimum',[gap],False,[-512,-1024]),('left-origin',[0],True,[-1024,-2048]),('right-pair',[touched,gap],False,[16,32]),('left-pair',[touched,gap],True,[-16,-32])]
        r['cases']=[{'label':n,'noteIndices':idx,'left':left,'pixels':pixels} for n,idx,left,pixels in cases if not a.case or n==a.case]
        for case in r['cases']:
            label=case['label'];need_restore=True;result=native(label,{**query,**{k:case[k] for k in ('noteIndices','left','pixels')}},'note-resize');s=result['noteResize'];same('eight native phases',len(s['phases']),8);same('actual history calls',[s[k] for k in ('undo1','redo','undo2')],[True,True,True]);same('navigation restored',s['navigationRestored'],True);same('no unclosed action',s['appliedAfterCleanup'],False);same('selection owner released',s['selectionReleaseStatus'],0);same('real grid preserved',s['gridAfter'],s['gridBefore'])
            for key,value in admission['observations'].items():same('same admitted grid/preference '+key,s['gridBefore'][key],value)
''' +s[end:]
replace("status='passed_note_selection_transient_live'","status='passed_note_resize_live'")
p=ROOT/'tools/probe_note_resize.py';assert not p.exists();p.write_text(s,encoding='utf-8')
