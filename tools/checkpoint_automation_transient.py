"""Freeze no-hook Automation transient reads and real history restoration."""
import argparse,json,shutil
from pathlib import Path
from extract_automation_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from checkpoint_pitch_control_reads import tokens
def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_automation_interpolation.h',
         'adapter/tests/probe_automation_transient.h','sdk/backend/live/sv_layout.h','tools/build_automation_probe.py',
         'tools/extract_automation_transient_ida.py','tools/verify_automation_transient_static.py',
         'tools/probe_automation_transient.py','tools/verify_automation_transient_live.py',
         'tools/annotate_automation_transient_ida.py','tools/checkpoint_automation_transient.py',
         'docs/AUTOMATION_TRANSIENT_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'sources':[],'limits':['Core-only positive existing-key transient bracket; no full GUI controller/parent pending/collision/clamp/working vectors/huge values/per-free/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status in [('static-replay-v1/report.json','passed_automation_transient_static'),('replay-v1/report.json','passed_raw_automation_transient_reads')]:
            gate=load(rel);check('independent proof '+rel,gate['status']==status and all(x['passed'] for x in gate['checks']))
            for row in gate['inputs']:check('retained input',sha(row['path'])==row['sha256'])
        static=load('static-replay-v1/report.json');check('static scope',len(static['checks'])==43 and len(static['ranges'])==37)
        helper=load('helper-v1/report.json');check('helper compiled',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
        for row in helper['sources']:
            check('frozen helper source',sha(row['snapshot'])==row['sha256']);check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in helper['outputs']:check('helper binary retained',sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');check('closed preserved live',live['status']=='passed_automation_transient_reads' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==6)
        replay=load('replay-v1/report.json');check('exact coverage',replay['counts']=={'cases':2,'phases':16,'scalarValues':1792,'rangeResults':48,'emptyVisibleWorkingNonempty':3})
        for tool,rel in [('tools/probe_automation_transient.py','live-v1/tool.py'),('tools/verify_automation_transient_live.py','replay-v1/tool.py'),('tools/verify_automation_transient_static.py','static-replay-v1/tool.py')]:check('current evidence tool '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('14 preserved saved annotations',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==14 and all(x['after'].startswith(x['before']) for x in notes['rows']))
        check('IDA hash checkpoint',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_automation_transient_ida.py'))
        tests=load('checks-v1/report.json');check('native and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(row[stream]['path'])==row[stream]['sha256'])
        asm=load('product-assembly-v1/compare/report.json');check('13 product consumers assembly equal',asm['status']=='passed_existing_product_assembly_equal' and len(asm['consumers'])==13 and all(x['assembly_equal'] for x in asm['consumers']) and all(x['exit']==0 for x in asm['commands']))
        check('layout code same as assembly',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(BATCH/'product-assembly-v1/compare/current-layout.h'))
        for row in asm['headers']:check('retained assembly header',sha(row['path'])==row['sha256'])
        for row in asm['consumers']:
            check('product source same as assembly',sha(ROOT/row['path'])==row['source_sha256'])
            for item in row['outputs']:check('retained assembly output',sha(item['path'])==item['sha256'])
        host=load('host-after-v1.json');check('exact host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive completed native sessions commits50',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':50})
        modules=json.loads(host['module_observation']['stdout']);check('no probe remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixture/product hash',sha(row['path'])==row['sha256'])
        before=load('host-before-v1.json');check('same process and observed completion delta6',before['before']==host['after'] and json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':44} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':50})
        old=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in old['outputs']:check('all existing product outputs unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_automation_transient_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
