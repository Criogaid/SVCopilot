"""Freeze the scoped native Note resize input-read milestone."""
import argparse,json,shutil,sys
from pathlib import Path
from extract_note_resize_ida import ROOT,BATCH
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens

SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_note_resize.h','sdk/backend/live/sv_layout.h','tools/build_automation_probe.py','tools/extract_note_resize_ida.py','tools/verify_note_resize_static.py','tools/extract_note_resize_grid_ida.py','tools/verify_note_resize_grid.py','tools/note_resize_oracle.py','tools/probe_note_resize_reads.py','tools/verify_note_resize_reads.py','tools/annotate_note_resize_reads_ida.py','tools/checkpoint_note_resize_reads.py','docs/NOTE_RESIZE_READS_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','python':sys.version,'inputs':[],'checks':[],'sources':[],'limits':['Only actual fixed grid8/snap1 and targeted preferences queried; resize/adjacent/history changes not executed. Full ABI goal active.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,n in [('static-replay-v2/report.json','passed_note_resize_static',85),('grid-static-replay-v1/report.json','passed_note_resize_grid_identity',48),('read-replay-v1/report.json','passed_raw_note_resize_reads',213)]:
            proof=load(rel);check('scoped independent proof '+rel,proof['status']==status and len(proof['checks'])==n and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained independent input',sha(Path(x['path']))==x['sha256'])
        for i in range(1,5):
            h=load('helper-read-v'+str(i)+'/report.json');check('native helper built',h['status']=='passed' and h['features']==['automation','selection-reads','note-selection-transient','note-resize'] and all(x['exit']==0 for x in h['commands']))
            for x in h['sources']:
                check('helper frozen source',sha(Path(x['snapshot']))==x['sha256'])
                if i==4:check('current helper source tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
            for x in h['outputs']:check('local native output hash',sha(Path(x['path']))==x['sha256'])
        for rel,steps,status in [('read-live-v1',2,'incomplete'),('read-live-v2',2,'incomplete'),('read-live-v3',4,'passed_note_resize_read_admission')]:
            live=load(rel+'/report.json');check('live evidence terminal and retained',live['status']==status and not live['pending_remote_completion'] and len(live['steps'])==steps)
            for x in live['steps']:
                check('native unloaded',x['driver_exit']==0 and 'run terminal 0\n' in x['driver_stdout'] and x['driver_stdout'].endswith('unload terminal 1\n'))
                for key in ('request','output'):check('raw native evidence hash',sha(Path(x[key]))==x[key+'_sha256'])
            if rel=='read-live-v3':check('scoped successful read controller',live['restored'] and len(live['calls'])==23 and len(live['checks'])==405 and all(x['passed'] for x in live['checks']))
        check('current controller frozen',sha(ROOT/'tools/probe_note_resize_reads.py')==sha(BATCH/'read-live-v3/tool.py'));check('current independent replay frozen',sha(ROOT/'tools/verify_note_resize_reads.py')==sha(BATCH/'read-replay-v1/tool.py'))
        notes=load('ida-read-v1/annotations.json');ida=load('ida-read-v1/checkpoint.json');check('15 preserved saved IDA notes',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==15 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('saved IDB hashes',sha(Path(ida['idb_path']))==ida['idb_sha256'] and sha(BATCH/'ida-read-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_note_resize_reads_ida.py'))
        assembly=load('product-assembly-v1/compare/report.json');check('13 product consumers assembly equal',assembly['status']=='passed_existing_product_assembly_equal' and len(assembly['consumers'])==13 and all(x['assembly_equal'] for x in assembly['consumers']) and all(x['exit']==0 for x in assembly['commands']))
        for x in assembly['headers']:check('retained compared header',sha(Path(x['path']))==x['sha256'])
        check('current layout compared tokens',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(assembly['headers'][1]['path']))
        for x in assembly['consumers']:
            check('unchanged consumer',sha(ROOT/x['path'])==x['source_sha256'])
            for o in x['outputs']:check('retained full assembly',sha(Path(o['path']))==o['sha256'])
        tests=load('checks-v1/report.json');check('full native regressions and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for x in tests['commands']:
            for s in ('stdout','stderr'):check('retained test log',sha(Path(x[s]['path']))==x[s]['sha256'])
        inv=load('inventory-read-v1/inventory.json');check('current lexical scope',len(inv['source_files'])==17 and len(inv['layout_definitions'])==520 and len(inv['va_classifications'])==181 and len(inv['function_pointer_sites_lexical'])==71 and not inv['numeric_host_addresses_outside_owner']);check('no original byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for x in inv['source_files']:check('current inventoried source',sha(ROOT/x['path'])==x['sha256'])
        host=load('host-after-read-v1.json');before=load('host-before-v1.json');check('exact test host unchanged',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive unchanged commits62',json.loads(before['calls'][0]['body'])['result']==json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':62})
        modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('unchanged fixture/product',sha(Path(x['path']))==x['sha256'])
        products=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for x in products['outputs']:check('all product outputs retained',sha(ROOT/x['path'])==x['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_resize_reads_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
