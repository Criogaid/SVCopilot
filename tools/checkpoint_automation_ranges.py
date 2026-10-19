"""Freeze independently verified normal range reads and exact-owned cleanup."""
import argparse,json,shutil
from pathlib import Path
from extract_automation_ranges_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from checkpoint_pitch_control_reads import tokens
def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_automation_ranges.h',
         'sdk/backend/live/sv_layout.h','sdk/backend/live/sv_automation.c','tools/build_automation_probe.py',
         'tools/extract_automation_ranges_ida.py','tools/verify_automation_ranges_static.py',
         'tools/probe_automation_ranges.py','tools/verify_automation_ranges_live.py',
         'tools/annotate_automation_ranges_ida.py','tools/checkpoint_automation_ranges.py',
         'docs/AUTOMATION_RANGES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'sources':[],'limits':['Normal finite ranges only; selected overlay/arbitrary tags/huge endpoints/interpolation/observer/audio and full ABI goal remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,count in [('static-replay-v2/report.json','passed_automation_ranges_static',25),('replay-v1/report.json','passed_raw_automation_ranges_reads',1732)]:
            gate=load(rel);check('independent proof '+rel,gate['status']==status and len(gate['checks'])==count and all(x['passed'] for x in gate['checks']))
            for row in gate['inputs']:check('retained input',sha(row['path'])==row['sha256'])
        failed=load('static-replay-v1/report.json');check('preserved pre-host verifier failure',failed['status']=='incomplete' and not failed['checks'][-1]['passed'] and failed['checks'][-1]['label']=='two numeric virtual conversions')
        failed=load('helper-v1/report.json');check('preserved diagnostic build failure',failed['status']=='incomplete' and failed['commands'][0]['exit']!=0 and 'misleading-indentation' in failed['commands'][0]['stderr'])
        helper=load('helper-v2/report.json');check('helper compiled',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
        for row in helper['sources']:
            check('frozen helper source',sha(row['snapshot'])==row['sha256']);check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in helper['outputs']:check('helper binary retained',sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');check('closed preserved live',live['status']=='passed_automation_ranges_reads' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==10 and len(live['calls'])==263 and len(live['checks'])==2000)
        for tool,rel in [('tools/probe_automation_ranges.py','live-v1/tool.py'),('tools/verify_automation_ranges_live.py','replay-v1/tool.py'),('tools/verify_automation_ranges_static.py','static-replay-v2/tool.py')]:check('current evidence tool '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('six preserved saved annotations',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==6 and all(x['after'].startswith(x['before']) for x in notes['rows']))
        check('IDA hash checkpoint',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_automation_ranges_ida.py'))
        tests=load('checks-v1/report.json');check('native and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(row[stream]['path'])==row[stream]['sha256'])
        product=load('product-source-v1/report.json');check('14 comment-only product sources',product['status']=='passed_comment_only_product_sources' and len(product['sources'])==14 and all(x['tokens_equal'] for x in product['sources']))
        for row in product['sources']:
            check('frozen previous product source',sha(row['before'])==row['before_sha256']);check('current frozen product source',sha(row['current'])==row['sha256']==sha(ROOT/row['path']));check('product code tokens equal',tokens(row['before'])==tokens(row['current']))
        prior=product['prior_assembly'];check('preserved prior product assembly',sha(prior['path'])==prior['sha256'])
        host=load('host-after-v1.json');check('exact host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive unchanged commits33',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':33})
        modules=json.loads(host['module_observation']['stdout']);check('no probe remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixture/product hash',sha(row['path'])==row['sha256'])
        before=load('host-before-v1.json');check('same initial and final process/session',before['before']==host['after'] and before['calls'][0]['body']==host['calls'][0]['body'])
        old=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in old['outputs']:check('all existing product outputs unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_automation_ranges_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
