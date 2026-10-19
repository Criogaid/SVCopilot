"""Derive clone controllers from reviewed exact-owner transports."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def one(s,old,new):assert s.count(old)==1,(old,s.count(old));return s.replace(old,new)
s=(ROOT/'tools/probe_automation_ranges.py').read_text(encoding='utf-8')
s=one(s,'Read official Automation inclusive ranges against source and actual exported C points.','Read two owned clone generations against original source curves, with no model writes.')
s=one(s,"ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-ranges-v1'","from extract_automation_clone_ida import ROOT,BATCH")
s=one(s,'def cases(fixture):','def source_cases(fixture):')
at=s.index('\ndef main():')
s=s[:at]+'''\ndef cases(fixture):
    result=[]
    for query,points in source_cases(fixture):
        q={**query,'rangeQueries':[],'cloneRead':True}
        positions=sorted({-1,0,points[0][0],points[-1][0],(points[0][0]+points[-1][0])//2,points[-1][0]+1}) if points else [-1,0,100,705600000]
        q['evaluationQueries']=positions;result.append((q,points))
    return result
'''+s[at:]
s=one(s,'    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()','    p.add_argument("--first",action="store_true")\n    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()')
s=s.replace('passed_automation_ranges_static','passed_automation_clone_static').replace("helper['features'],['automation'])","helper['features'],['automation','automation-clone'])").replace('passed_automation_ranges_reads','passed_automation_clone_reads')
s=one(s,"            same('stable captured Automation reads',result['before']['automation'],result['after']['automation'])","            same('stable original Automation reads',{k:v for k,v in result['before']['automation'].items() if k!='clone'},{k:v for k,v in result['after']['automation'].items() if k!='clone'})")
start=s.index('        def official(');end=s.index('        for i,(query,points) in enumerate(cases(fixture)):',start)
s=s[:start]+'''        if not a.first:
            first=retained(BATCH/'first-replay-v1/report.json');check('first owned clone independently verified',first['status']=='passed_raw_automation_clone_reads' and first['counts']['curves']==1 and first['counts']['clones']==4 and all(x['passed'] for x in first['checks']))
            for x in first['inputs']:same('retained first clone evidence',sha(x['path']),x['sha256'])
        selected=cases(fixture);selected=selected[-1:] if a.first else selected
        for i,(query,points) in enumerate(selected):'''+s[end+len('        for i,(query,points) in enumerate(cases(fixture)):'):]
s=one(s,"            official(query,points);r['coverage']['curves']+=1;r['coverage']['sourcePoints']+=len(points);finish()","            r['coverage']['curves']+=1;r['coverage']['sourcePoints']+=len(points);finish()")
s=one(s,'All seven distinct nonempty sample parameter curves and one empty main-group curve. No selected overlay, arbitrary numeric tag conversion, huge limits, observer/audio or per-free proof.','Actual two owned clone generations for each selected source curve, base values and interpolation. No source writes, selected overlay, bridge clone, arbitrary lifetime or per-free proof.')
(ROOT/'tools/probe_automation_clone_reads.py').write_text(s,encoding='utf-8')
s=(ROOT/'tools/probe_automation_transient.py').read_text(encoding='utf-8')
s=one(s,'Verify divergent Automation working reads via native stage/shift/commit.','Verify base-only Automation clones while real selected/working trees diverge.')
s=one(s,"ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-transient-v1'","from extract_automation_clone_ida import ROOT,BATCH")
s=one(s,"'interpolation':g['parameters'][kind]['mode'],'selectedKeys':keys","'interpolation':g['parameters'][kind]['mode'],'cloneRead':True,'selectedKeys':keys")
s=s.replace('static-replay-v1/report.json','static-replay-v2/report.json').replace('passed_automation_transient_static','passed_automation_clone_static').replace("helper['features'],['automation'])","helper['features'],['automation','automation-clone'])").replace('passed_automation_transient_reads','passed_automation_clone_transient_reads')
s=one(s,"            exact('stable captured Automation reads',result['before']['automation'],result['after']['automation'])","            exact('stable original Automation reads',{k:v for k,v in result['before']['automation'].items() if k!='clone'},{k:v for k,v in result['after']['automation'].items() if k!='clone'})")
s=one(s,"        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)","        proof=retained(BATCH/'reads-replay-v1/report.json');check('all normal clone reads independently proved',proof['status']=='passed_raw_automation_clone_reads' and proof['counts']['curves']==8 and proof['counts']['clones']==32 and all(x['passed'] for x in proof['checks']))\n        for x in proof['inputs']:same('retained normal clone evidence',sha(x['path']),x['sha256'])\n        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)")
(ROOT/'tools/probe_automation_clone_transient.py').write_text(s,encoding='utf-8')
s=(ROOT/'tools/verify_automation_transient_live.py').read_text(encoding='utf-8')
s=one(s,'Replay divergent four-tree native reads/history against untouched source.','Replay the standard transient phases for the added clone diagnostic.')
s=one(s,'from extract_automation_transient_ida import ROOT,BATCH','from extract_automation_clone_ida import ROOT,BATCH')
s=s.replace('static-replay-v1/report.json','static-replay-v2/report.json').replace('passed_automation_transient_static','passed_automation_clone_static').replace('passed_automation_transient_reads','passed_automation_clone_transient_reads').replace('passed_raw_automation_transient_reads','passed_raw_automation_clone_transient_base')
(ROOT/'tools/verify_automation_clone_transient_base.py').write_text(s,encoding='utf-8')
