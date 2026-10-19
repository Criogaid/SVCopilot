"""Reuse the exact-owned reviewed resize controller for existing nonzero Refs."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'tools/probe_note_resize.py').read_text(encoding='utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
replace('Run exact-owned native resize cases after independent read admission; restore each case.','Admit existing nonzero sample Refs, then verify native resize and restore each case.')
replace('from extract_note_resize_ida import ROOT,BATCH','from note_resize_reference_cases import ROOT,BATCH,PRIOR,cases')
replace('    p.add_argument("--case",choices=("left-adjacent","right-adjacent","right-gap","left-minimum","right-minimum","left-origin","right-pair","left-pair","left-adjacent-limit","right-adjacent-limit"))','    p.add_argument("--admission",action="store_true")')
replace('Fixed real grid8/snap1 and actual Ref, prepare flag0; core-only resize. No flag1/full UI controller, changed preference modes, individual-free/render/audio proof.','Existing sample13/23Note groups, true nonzero Ref offsets and source aliases; grid8/snap1/flag0. No Ref/grid setter, synthetic fixture, flag1/fullUI/per-free/render/audio proof.')
replace("gate=retained(BATCH/'edge-static-replay-v2/report.json');check('static gate',gate['status']=='passed_note_resize_edges_static'", "gate=retained(BATCH/'static-replay-v1/report.json');check('static gate',gate['status']=='passed_note_resize_reference_static'")
replace("admission=retained(BATCH/'read-replay-v1/report.json')", "admission=retained(PRIOR/'read-replay-v1/report.json')")
start=s.index('        if not a.case:');end=s.index("        helper=retained",start)
s=s[:start]+'''        if not a.admission:
            proof=retained(BATCH/'admission-replay-v1/report.json');check('new references independently admitted',proof['status']=='passed_raw_note_resize_reference_admission' and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:same('retained new reference admission',sha(x['path']),x['sha256'])
'''+s[end:]
start=s.index("        g=next(g for g in fixture['library']");end=s.index("        for path in (source,copy_path):same('final",start)
s=s[:start]+'''        r['cases']=cases(fixture,a.admission)
        for case in r['cases']:
            label=case['label'];need_restore=not a.admission;query={k:v for k,v in case.items() if k!='label'};query['admissionOnly']=a.admission
            result=native(label,query,'note-resize');s=result['noteResize'];same('phase count',len(s['phases']),1 if a.admission else 8)
            if not a.admission:same('actual history calls',[s[k] for k in ('undo1','redo','undo2')],[True,True,True]);same('no unclosed action',s['appliedAfterCleanup'],False)
            else:same('no resize invoked','resizeCalls' in s,False);same('clean history after admission',[result['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            same('navigation restored',s['navigationRestored'],True);same('selection owner released',s['selectionReleaseStatus'],0);same('real grid preserved',s['gridAfter'],s['gridBefore'])
            for key,value in admission['observations'].items():same('same admitted grid/preference '+key,s['gridBefore'][key],value)
            if not a.admission:
                rpc('ui.open_project',{'path':copy_path.as_posix()});need_restore=False
                final=native(label+'-restored')['after'];same('full original sample/current restored',model(final),model(baseline));file_projection(final,fixture,check);same('clean restored history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish()
        final=native('preserved')['after'];same('full source/current final',model(final),model(baseline));file_projection(final,fixture,check);same('clean final history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
'''+s[end:]
replace("status='passed_note_resize_live'", "status='passed_note_resize_reference_admission' if a.admission else 'passed_note_resize_reference_live'")
p=ROOT/'tools/probe_note_resize_reference.py';assert not p.exists();p.write_text(s,encoding='utf-8')
