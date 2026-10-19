"""Freeze native Note-selection divergent reads, ownership and restoration."""
import argparse,json,shutil,sys
from pathlib import Path
from extract_note_selection_transient_ida import ROOT,BATCH
from checkpoint_pitch_control_reads import tokens
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_selection_reads.h','adapter/tests/probe_note_selection_transient.h',
         'sdk/backend/live/sv_layout.h','tools/build_automation_probe.py','tools/extract_note_selection_transient_ida.py',
         'tools/verify_note_selection_transient_static.py','tools/probe_note_selection_transient.py','tools/verify_note_selection_transient_live.py',
         'tools/annotate_note_selection_transient_ida.py','tools/checkpoint_note_selection_transient.py',
         'docs/NOTE_SELECTION_TRANSIENT_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','python':sys.version,'checks':[],'inputs':[],'sources':[],'limits':['Only non-resize Note selection1/2 and gapped positive original-relative moves; not flag1/adjacent trim/clamp/arbitrary receiver/full GUI controller/individual-free/render/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status in [('static-replay-v2/report.json','passed_note_selection_transient_static'),('replay-v2/report.json','passed_raw_note_selection_transient')]:
            proof=load(rel);check('independent proof '+rel,proof['status']==status and all(x['passed'] for x in proof['checks']))
            for row in proof['inputs']:check('retained evidence bytes',sha(row['path'])==row['sha256'])
        failed=load('static-replay-v1/report.json');check('failed static tool expectation retained',failed['status']=='incomplete' and not failed['checks'][-1]['passed'] and failed['checks'][-1]['label']=='prepare caller selection+38 and flag0')
        static=load('static-replay-v2/report.json');check('84 static checks/50 immutable gates',len(static['checks'])==84 and len(static['ranges'])==50)
        for version in ('helper-v1','helper-v2','helper-v3'):
            helper=load(version+'/report.json');check('compiled native '+version,helper['status']=='passed' and helper['features']==['automation','selection-reads','note-selection-transient'] and all(x['exit']==0 for x in helper['commands']))
            for row in helper['sources']:
                check('frozen source '+version,sha(row['snapshot'])==row['sha256'])
                if version=='helper-v3':check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
            for row in helper['outputs']:check('frozen native binary',sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');check('closed restored native',live['status']=='passed_note_selection_transient_live' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==5 and len(live['calls'])==33 and len(live['checks'])==622 and all(x['passed'] for x in live['checks']))
        check('only final helper admitted',all('helper-v3' in x['driver_stdout'] or 'helper-v3' in live['inputs'][-1]['path'] for x in live['steps']))
        replay=load('replay-v2/report.json');check('exact independent scope',len(replay['checks'])==3088 and replay['counts']=={'cases':2,'phases':16,'methodCalls':667,'noteRecords':192,'officialNoteValues':576,'sdkNoteValues':576,'activeClones':9,'unfinishedTrue':6,'divergentOnsetReads':6,'divergentPitchReads':6})
        old=load('replay-v1/report.json');check('first successful replay preserved',old['status']=='passed_raw_note_selection_transient' and len(old['checks'])==3088 and all(x['passed'] for x in old['checks']))
        for tool,rel in [('tools/probe_note_selection_transient.py','live-v1/tool.py'),('tools/verify_note_selection_transient_live.py','replay-v2/tool.py'),('tools/verify_note_selection_transient_static.py','static-replay-v2/tool.py')]:check('current evidence tool frozen '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json');check('39 appended saved readback notes',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==39 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('saved IDB/annotation hashes',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_note_selection_transient_ida.py'))
        assembly=load('product-assembly-v1/compare/report.json');check('13 complete product assembly pairs',assembly['status']=='passed_existing_product_assembly_equal' and len(assembly['consumers'])==13 and all(x['assembly_equal'] for x in assembly['consumers']) and all(x['exit']==0 for x in assembly['commands']))
        for row in assembly['headers']:check('retained assembly header',sha(row['path'])==row['sha256'])
        check('current layout tokens same as compared',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(assembly['headers'][1]['path']))
        for row in assembly['consumers']:
            check('unchanged existing consumer',sha(ROOT/row['path'])==row['source_sha256'])
            for item in row['outputs']:check('retained full assembly',sha(item['path'])==item['sha256'])
        tests=load('checks-v1/report.json');check('full native regressions and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(row[stream]['path'])==row[stream]['sha256'])
        inv=load('inventory-v1/inventory.json');check('fresh lexical inventory',len(inv['source_files'])==17 and len(inv['layout_definitions'])==504 and len(inv['va_classifications'])==173 and len(inv['function_pointer_sites_lexical'])==66 and not inv['numeric_host_addresses_outside_owner']);check('no inherited address byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for row in inv['source_files']:check('inventory current source',sha(ROOT/row['path'])==row['sha256'])
        host=load('host-after-v1.json');before=load('host-before-v1.json');check('same exact test host',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive sessions56->62',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':56} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':62})
        modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged source/copy/product',sha(row['path'])==row['sha256'])
        products=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in products['outputs']:check('all existing build products unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_selection_transient_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
