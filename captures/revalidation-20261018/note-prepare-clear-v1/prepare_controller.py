"""Reuse reviewed exact-owned reference controller for prepareFlag1 only."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'tools/probe_note_resize_reference.py').read_text(encoding='utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
replace('Admit existing nonzero sample Refs, then verify native resize and restore each case.','Admit source-defined inputs, verify native prepareFlag1/resize and restore each case.')
replace('from note_resize_reference_cases import ROOT,BATCH,PRIOR,cases','from note_prepare_clear_cases import ROOT,BATCH,PRIOR,cases')
replace('    p.add_argument("--admission",action="store_true")','    p.add_argument("--admission",action="store_true");p.add_argument("--first",action="store_true")')
replace('Existing sample13/23Note groups, true nonzero Ref offsets and source aliases; grid8/snap1/flag0. No Ref/grid setter, synthetic fixture, flag1/fullUI/per-free/render/audio proof.','Actual sample12/13Note groups, flag1 followed by real native resize. Full UI creation/event path not invoked; left cases are direct core combinations. Fixed8/snap1, no Ref/grid setter/per-free/render/audio proof.')
replace("gate['status']=='passed_note_resize_reference_static'", "gate['status']=='passed_note_prepare_clear_static'")
replace("proof['status']=='passed_raw_note_resize_reference_admission'", "proof['status']=='passed_raw_note_prepare_clear_admission'")
replace("        helper=retained(helpers/'report.json');", "        if not a.admission and not a.first:\n            first=retained(BATCH/'first-replay-v1/report.json');check('first flag1 case independently passed',first['status']=='passed_raw_note_prepare_clear_live' and first['counts']['cases']==1 and all(x['passed'] for x in first['checks']))\n            for x in first['inputs']:same('retained first flag1 case',sha(x['path']),x['sha256'])\n        helper=retained(helpers/'report.json');")
replace("str(ROOT/'tools/note_resize_reference_cases.py'),'sha256':sha(ROOT/'tools/note_resize_reference_cases.py')", "str(ROOT/'tools/note_prepare_clear_cases.py'),'sha256':sha(ROOT/'tools/note_prepare_clear_cases.py')")
replace("r['cases']=cases(fixture,a.admission)","r['cases']=cases(fixture,a.admission,a.first)")
replace("if not a.admission:same('actual history calls'", "if not a.admission:same('flag1 used',s['prepareFlagUsed'],1);same('normal cleanup',s['normalizedCleanup'],False);same('actual history calls'")
replace("'passed_note_resize_reference_admission' if a.admission else 'passed_note_resize_reference_live'", "'passed_note_prepare_clear_admission' if a.admission else 'passed_note_prepare_clear_live'")
p=ROOT/'tools/probe_note_prepare_clear.py';assert not p.exists();p.write_text(s,encoding='utf-8')
