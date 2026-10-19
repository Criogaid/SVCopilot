"""Freeze owning Automation clone reads, real transient semantics and cleanup."""
import argparse,json,shutil,sys
from pathlib import Path
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens
from extract_automation_clone_ida import ROOT,BATCH
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_automation_clone.h','sdk/backend/live/sv_layout.h','tools/build_automation_probe.py','tools/extract_automation_clone_ida.py','tools/verify_automation_clone_static.py','tools/probe_automation_clone_reads.py','tools/probe_automation_clone_transient.py','tools/verify_automation_clone_transient_base.py','tools/verify_automation_clone_live.py','tools/annotate_automation_clone_ida.py','tools/checkpoint_automation_clone.py','docs/AUTOMATION_CLONE_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','python':sys.version,'inputs':[],'checks':[],'sources':[],'limits':['Normal source32 and real transient40 owning clones; first/failure-first clones counted separately. Base-only copy, not logical working map. No clone mutation/bridge/invalid/OOM/per-free/lifetime/observer/audio proof. Prior unchanged product regression evidence reused. Full ABI goal active.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,n in [('static-replay-v2/report.json','passed_automation_clone_static',77),('first-replay-v2/report.json','passed_raw_automation_clone_reads',297),('first-failure-replay-v2/report.json','passed_raw_automation_clone_failed_first_state',289),('reads-replay-v2/report.json','passed_raw_automation_clone_reads',2530),('transient-base-replay-v1/report.json','passed_raw_automation_clone_transient_base',4099),('transient-replay-v2/report.json','passed_raw_automation_clone_transient',19250),('product-v1/compare/report.json','passed_note_resize_reference_unchanged_product',54)]:
            proof=load(rel);check('independent proof '+rel,proof['status']==status and len(proof['checks'])==n and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained independent input',sha(Path(x['path']))==x['sha256'])
        normal=load('reads-replay-v2/report.json')['counts'];trans=load('transient-replay-v2/report.json')['counts'];check('exact normal counts',normal=={'curves':8,'phases':0,'cloneOperations':16,'clones':32,'sourceStates':32,'clonePointRecords':336,'sourcePointRecords':336,'scalarValues':704,'emptyCloneWorkingSource':0,'differentScalarValues':0});check('exact transient counts',trans=={'curves':2,'phases':16,'cloneOperations':20,'clones':40,'sourceStates':40,'clonePointRecords':124,'sourcePointRecords':136,'scalarValues':8960,'emptyCloneWorkingSource':6,'differentScalarValues':1206});r['counts']={'normal':normal,'transient':trans}
        for name,features,n in [('helper-v2',['automation','automation-clone'],15),('legacy-helper-v1',['automation'],14)]:
            helper=load(name+'/report.json');check('compiled feature '+name,helper['status']=='passed' and len(helper['sources'])==n and helper['features']==features and all(x['exit']==0 for x in helper['commands']))
            for x in helper['sources']:check('frozen native source',sha(Path(x['snapshot']))==x['sha256']);check('current native source tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
            for x in helper['outputs']:check('native binaries retained',sha(Path(x['path']))==x['sha256'])
            check('current builder retained',sha(ROOT/'tools/build_automation_probe.py')==sha(BATCH/name/'tool.py'))
        live=None
        for name,status,steps,calls,n,controller in [('first-live-v2','passed_automation_clone_reads',3,21,421,'probe_automation_clone_reads.py'),('reads-live-v1','passed_automation_clone_reads',10,63,680,'probe_automation_clone_reads.py'),('transient-live-v1','passed_automation_clone_transient_reads',6,39,3620,'probe_automation_clone_transient.py')]:
            live=load(name+'/report.json');check('closed restored live '+name,live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==steps and len(live['calls'])==calls and len(live['checks'])==n and all(x['passed'] for x in live['checks']));check('current controller retained',sha(ROOT/'tools'/controller)==sha(BATCH/name/'tool.py'));check('only passing clone helper used',[Path(x['path']).resolve() for x in live['inputs'] if Path(x['path']).parent.name.startswith('helper-')]==[(BATCH/'helper-v2/report.json').resolve()])
            for x in live['inputs']:check('retained controller dependency',sha(Path(x['path']))==x['sha256'])
            for x in live['steps']:
                check('native run terminal / unloaded',x['driver_exit']==0 and 'run terminal 0\n' in x['driver_stdout'] and x['driver_stdout'].endswith('unload terminal 1\n'))
                for k in ('request','output'):check('raw request/response retained',sha(Path(x[k]))==x[k+'_sha256'])
        for name,tool in [('first-replay-v2','verify_automation_clone_live.py'),('first-failure-replay-v2','verify_automation_clone_live.py'),('reads-replay-v2','verify_automation_clone_live.py'),('transient-replay-v2','verify_automation_clone_live.py'),('transient-base-replay-v1','verify_automation_clone_transient_base.py'),('static-replay-v2','verify_automation_clone_static.py'),('product-v1/compare','verify_note_resize_reference_product.py')]:check('current verifier retained '+name,sha(ROOT/'tools'/tool)==sha(BATCH/name/'tool.py'))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json');check('eight saved notes preserve prior text',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==8 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('saved IDB/annotations/tool hashes',sha(Path(ida['idb_path']))==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_automation_clone_ida.py'))
        for x in notes['evidence']:check('retained annotation evidence',sha(Path(x['path']))==x['sha256'])
        inv=load('inventory-v1/inventory.json');check('no runtime definition or lexical address leakage',len(inv['source_files'])==17 and len(inv['layout_definitions'])==523 and len(inv['va_classifications'])==182 and len(inv['function_pointer_sites_lexical'])==71 and not inv['numeric_host_addresses_outside_owner']);check('no original byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for x in inv['source_files']:check('current inventory source',sha(ROOT/x['path'])==x['sha256'])
        host=load('host-after-v1.json');before=load('host-before-v1.json');check('same exact owned process',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive sessions179->215',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':179} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':215});check('latest reference',Path(host['reference']['path']).resolve()==(BATCH/'transient-live-v1/report.json').resolve() and sha(Path(host['reference']['path']))==host['reference']['sha256']);modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module left',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('unchanged source/copy/product',sha(Path(x['path']))==x['sha256'])
        failure=load('first-live-v1/report.json');check('failed first controller state retained',failure['status']=='incomplete' and not failure['restored'] and not failure['pending_remote_completion'] and failure['failure']=="AssertionError('stable captured Automation reads')")
        for x in failure['steps']:
            check('failed controller still native terminal/unloaded',x['driver_exit']==0 and x['driver_stdout'].endswith('unload terminal 1\n'))
            for k in ('request','output'):check('retained failed controller raw bytes',sha(Path(x[k]))==x[k+'_sha256'])
        for name in ('static-replay-v1','transient-replay-v1'):
            failed=load(name+'/report.json');check('failed verifier retained '+name,failed['status']=='incomplete' and any(not x['passed'] for x in failed['checks']))
        failed=load('helper-v1/report.json');check('failed build retained',failed['status']=='incomplete' and failed['commands'][-1]['exit']!=0 and 'misleading-indentation' in failed['commands'][-1]['stderr']);check('generator failure retained',(BATCH/'tool-failure-v1/prepare_tools.py').is_file() and (BATCH/'tool-failure-v1/failure.md').is_file())
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_automation_clone_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
