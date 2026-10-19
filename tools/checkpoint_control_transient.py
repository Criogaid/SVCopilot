"""Freeze independently verified transient reads, cleanup and scoped sources."""
import argparse,json,shutil
from pathlib import Path
from extract_control_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from checkpoint_pitch_control_reads import tokens
def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_pitch_control_pending.h','sdk/backend/live/sv_layout.h',
         'tools/extract_control_transient_ida.py','tools/verify_control_transient_static.py',
         'tools/probe_control_transient.py','tools/verify_control_transient_live.py',
         'tools/annotate_control_transient_ida.py','tools/checkpoint_control_transient.py',
         'tools/build_pitch_control_probe.py','tools/verify_pending_product_assembly.py','tools/audit_c_abi_ida.py',
         'docs/PITCH_CONTROL_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'sources':[],'limits':['Finite translations of two attached Controls only. Broad selection/arbitrary matrices/nested/deferred nonempty/observer/audio and full ABI goal remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,count in [('static-replay-v2/report.json','passed_control_transient_static',58),('replay-v1/report.json','passed_raw_control_transient_and_history',331)]:
            gate=load(rel);check('independent proof '+rel,gate['status']==status and len(gate['checks'])==count and all(x['passed'] for x in gate['checks']))
            for row in gate['inputs']:check('retained input',sha(row['path'])==row['sha256'])
        failed=load('static-replay-v1/report.json');reason=load('static-replay-v1/failure.json');check('preserved pre-host tool failure',failed['status']=='incomplete' and reason['status']=='verification_tool_error_no_host_call')
        helper=load('helper-v1/report.json');check('helper compiled',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
        for row in helper['sources']:
            check('helper frozen source',sha(row['snapshot'])==row['sha256']);check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in helper['outputs']:check('helper binary retained',sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');check('native closed and restored',live['status']=='passed_control_transient_and_history' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==10 and len(live['calls'])==53)
        for tool,rel in [('tools/probe_control_transient.py','live-v1/tool.py'),('tools/verify_control_transient_live.py','replay-v1/tool.py'),('tools/verify_control_transient_static.py','static-replay-v2/tool.py')]:check('current evidence tool '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('nine durable preserved annotations',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==9 and all(x['after'].startswith(x['before']) for x in notes['rows']))
        check('IDA hashes preserved',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and sha(ROOT/'tools/annotate_control_transient_ida.py')==notes['tool_sha256'])
        tests=load('checks-v1/report.json');check('native and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained check log',sha(row[stream]['path'])==row[stream]['sha256'])
        asm=load('product-assembly-v1/compare/report.json');check('13 product consumers assembly equal',asm['status']=='passed_existing_product_assembly_equal' and len(asm['consumers'])==13 and all(x['assembly_equal'] for x in asm['consumers']) and all(x['exit']==0 for x in asm['commands']))
        check('layout code unchanged since assembly',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(BATCH/'product-assembly-v1/compare/current-layout.h'))
        for row in asm['headers']:check('retained assembly header',sha(row['path'])==row['sha256'])
        for row in asm['consumers']:
            check('product source unchanged',sha(ROOT/row['path'])==row['source_sha256'])
            for x in row['outputs']:check('retained assembly',sha(x['path'])==x['sha256'])
        host=load('host-after-v1.json');check('exact live host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits33',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':33})
        modules=json.loads(host['module_observation']['stdout']);check('no remaining probe',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('fixture/product unchanged',sha(row['path'])==row['sha256'])
        prior=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in prior['outputs']:check('all product outputs preserved',sha(ROOT/row['path'])==row['sha256'])
        inventory=load('inventory-v1/inventory.json');check('source inventory only',not inventory['extracted_bodies_requested'] and not inventory['numeric_host_addresses_outside_owner'] and len(inventory['layout_definitions'])==492 and len(inventory['function_pointer_sites_lexical'])==56)
        for row in inventory['source_files']:check('inventory current sources',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_control_transient_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
