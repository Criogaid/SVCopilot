"""Freeze the independently replayed native selection read milestone."""
import argparse,json,shutil
from pathlib import Path
from extract_selection_reads_ida import ROOT,BATCH
from checkpoint_pitch_control_reads import tokens
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_selection_reads.h','sdk/backend/live/sv_layout.h',
         'tools/build_automation_probe.py','tools/extract_selection_reads_ida.py','tools/verify_selection_reads_static.py',
         'tools/probe_selection_reads.py','tools/verify_selection_reads_live.py','tools/annotate_selection_reads_ida.py',
         'tools/checkpoint_selection_reads.py','docs/SELECTION_READS_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Positive selection/current-ref and Automation pending only; not Note/pitch pending, arbitrary receiver/coercion, full GUI controller, individual-free, render or audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status in [('static-replay-v1/report.json','passed_selection_reads_static'),('replay-v1/report.json','passed_partial_raw_selection_reads'),('replay-v2/report.json','passed_raw_selection_reads')]:
            gate=load(rel);check('independent evidence '+rel,gate['status']==status and all(x['passed'] for x in gate['checks']))
            for x in gate['inputs']:check('retained evidence bytes',sha(x['path'])==x['sha256'])
        static=load('static-replay-v1/report.json');check('115 static checks/57 immutable ranges',len(static['checks'])==115 and len(static['ranges'])==57)
        first=load('helper-v1/report.json');check('first helper failed before host on Werror',first['status']=='incomplete' and first['commands'][0]['exit']!=0 and 'misleading-indentation' in first['commands'][0]['stderr'])
        for version in ('helper-v2','helper-v3'):
            helper=load(version+'/report.json');check('compiled native '+version,helper['status']=='passed' and helper['features']==['automation','selection-reads'] and all(x['exit']==0 for x in helper['commands']))
            for x in helper['sources']:
                check('frozen source '+version,sha(x['snapshot'])==x['sha256'])
                if version=='helper-v3':check('current helper tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
            for x in helper['outputs']:check('frozen helper binary',sha(x['path'])==x['sha256'])
        for version in ('live-v1','live-v2'):
            live=load(version+'/report.json');check('closed exact native '+version,live['status']=='passed_selection_reads_live' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==3 and len(live['calls'])==21 and all(x['passed'] for x in live['checks']))
            check('current controller frozen '+version,sha(ROOT/'tools/probe_selection_reads.py')==sha(BATCH/version/'tool.py'))
        replay=load('replay-v2/report.json');check('complete fifteen-phase scope',replay['complete_point_removal_case'] and replay['counts']=={'phases':15,'methodCalls':89,'nonemptyNoteArrays':5,'nonemptyPointArrays':6,'unfinishedTrue':1} and len(replay['checks'])==618)
        partial=load('replay-v1/report.json');check('partial scenario preserved',not partial['complete_point_removal_case'] and bool(partial['coverage_gap']))
        for tool,rel in [('tools/verify_selection_reads_live.py','replay-v1/tool.py'),('tools/verify_selection_reads_live.py','replay-v2/tool.py'),('tools/verify_selection_reads_static.py','static-replay-v1/tool.py')]:check('current replay tool',sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json');check('35 appended notes saved/read back',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==35 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('saved IDB and notes hashes',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_selection_reads_ida.py'))
        product=load('product-source-v1/report.json');check('13 product consumers and layout only comments',product['status']=='passed_comment_only_product_sources' and len(product['sources'])==14)
        for row in product['sources']:check('product source retained/current tokens',sha(row['before'])==row['before_sha256'] and sha(row['current'])==row['sha256'] and tokens(ROOT/row['path'])==tokens(row['current'])==tokens(row['before']))
        previous=product['prior_assembly'];check('retained previous assembly manifest',sha(previous['path'])==previous['sha256']);assembly=json.loads(Path(previous['path']).read_bytes());check('previous 13 full assembly pairs',assembly['status']=='passed_existing_product_assembly_equal' and len(assembly['consumers'])==13 and all(x['assembly_equal'] for x in assembly['consumers']))
        for row in assembly['consumers']:
            check('same product consumer',sha(ROOT/row['path'])==row['source_sha256'])
            for x in row['outputs']:check('retained full assembly',sha(x['path'])==x['sha256'])
        check('current layout same code as assembly',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(assembly['headers'][1]['path']))
        tests=load('checks-v1/report.json');check('native regressions and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained check log',sha(row[stream]['path'])==row[stream]['sha256'])
        inv=load('inventory-after-v1/inventory.json');check('fresh lexical inventory',len(inv['source_files'])==17 and len(inv['layout_definitions'])==499 and len(inv['va_classifications'])==173 and len(inv['function_pointer_sites_lexical'])==63 and not inv['numeric_host_addresses_outside_owner']);check('no inherited address byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for row in inv['source_files']:check('inventory current source bytes',sha(ROOT/row['path'])==row['sha256'])
        host=load('host-after-v1.json');before=load('host-before-v1.json');live=load('live-v2/report.json');check('same exact owned host',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive completed sessions50->56',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':50} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':56})
        modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module left',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixtures/products',sha(row['path'])==row['sha256'])
        products=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in products['outputs']:check('all original product outputs unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_selection_reads_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
