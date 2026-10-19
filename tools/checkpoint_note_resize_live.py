"""Freeze the native resize, differential reads and adjacency/history milestone."""
import argparse,json,shutil,sys
from pathlib import Path
from extract_note_resize_ida import ROOT,BATCH
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_note_resize_write.h','sdk/backend/live/sv_layout.h','tools/build_automation_probe.py','tools/extract_note_resize_edges_ida.py','tools/verify_note_resize_edges.py','tools/note_resize_write_oracle.py','tools/probe_note_resize.py','tools/verify_note_resize_live.py','tools/annotate_note_resize_live_ida.py','tools/checkpoint_note_resize_live.py','docs/NOTE_RESIZE_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','python':sys.version,'inputs':[],'checks':[],'sources':[],'limits':['10distinct core resize cases fixed8/snap1/flag0/actual zero-offset Ref; no flag1/full UI/other grid/settings/individual-free/render/audio proof. First admission case repeated, not included in10case counts. Full ABI goal active.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        edge=load('edge-static-replay-v2/report.json');check('snapshot end and resize static proof',edge['status']=='passed_note_resize_edges_static' and len(edge['checks'])==17 and len(edge['ranges'])==64 and all(x['passed'] for x in edge['checks']))
        for x in edge['inputs']:check('retained static input',sha(Path(x['path']))==x['sha256'])
        old=load('edge-static-replay-v1/report.json');check('static manifest-key error preserved before native calls',old['status']=='incomplete' and not old['ranges'][-1]['label'].startswith('Note time vtable') and "manifest['vtables']" in (BATCH/'edge-static-replay-v1/tool.py').read_text(encoding='utf-8'))
        total={};proofs={}
        for rel,n in [('write-first-replay-v1',1555),('write-first-replay-v2',1556),('write-replay-v1',12195),('write-left-limit-replay-v1',1557),('write-right-limit-replay-v1',1557)]:
            proof=load(rel+'/report.json');proofs[rel]=proof;check('independent raw proof '+rel,proof['status']=='passed_raw_note_resize_live' and len(proof['checks'])==n and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained raw proof input',sha(Path(x['path']))==x['sha256'])
            if not rel.startswith('write-first'):
                for k,v in proof['counts'].items():total[k]=total.get(k,0)+v
            if rel!='write-first-replay-v1':check('current independent replay retained',sha(ROOT/'tools/verify_note_resize_live.py')==sha(BATCH/rel/'tool.py'))
        check('exact ten-case independent scope',total=={'cases':10,'phases':80,'methodCalls':3332,'resizeCalls':20,'noteRecords':960,'officialNoteValues':2880,'sdkNoteValues':2880,'activeClones':44,'unfinishedTrue':30,'divergentOnsetReads':16,'divergentDurationReads':32,'adjacentPhases':8});r['counts']=total
        failed=load('helper-write-v1/report.json');check('Werror compile failure retained and not deployed',failed['status']=='incomplete' and len(failed['commands'])==1 and failed['commands'][0]['exit']!=0 and 'misleading-indentation' in failed['commands'][0]['stderr'] and 'outputs' not in failed)
        for x in failed['sources']:check('frozen failed helper source',sha(Path(x['snapshot']))==x['sha256'])
        helper=load('helper-write-v2/report.json');check('only successful write helper',helper['status']=='passed' and helper['features']==['automation','selection-reads','note-selection-transient','note-resize'] and len(helper['sources'])==18 and all(x['exit']==0 for x in helper['commands']))
        for x in helper['sources']:check('frozen native helper source',sha(Path(x['snapshot']))==x['sha256']);check('current helper source tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
        for x in helper['outputs']:check('native helper binary retained',sha(Path(x['path']))==x['sha256'])
        check('current helper builder retained',sha(ROOT/'tools/build_automation_probe.py')==sha(BATCH/'helper-write-v2/tool.py'))
        labels=[];live=None
        for rel,steps,calls,checks in [('write-first-v1',3,21,423),('write-live-v1',17,105,1822),('write-left-limit-v1',3,21,423),('write-right-limit-v1',3,21,423)]:
            live=load(rel+'/report.json');check('closed restored live '+rel,live['status']=='passed_note_resize_live' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==steps and len(live['calls'])==calls and len(live['checks'])==checks and all(x['passed'] for x in live['checks']))
            if rel!='write-first-v1':labels.extend(x['label'] for x in live['cases'])
            check('only final helper supplied to retained controller', [Path(x['path']).resolve() for x in live['inputs'] if Path(x['path']).parent.name.startswith('helper-write-')]==[(BATCH/'helper-write-v2/report.json').resolve()])
            for x in live['steps']:
                check('terminal unloaded native helper',x['driver_exit']==0 and 'run terminal 0\n' in x['driver_stdout'] and x['driver_stdout'].endswith('unload terminal 1\n'))
                for k in ('request','output'):check('raw native bytes preserved',sha(Path(x[k]))==x[k+'_sha256'])
        check('ten distinct named cases',len(labels)==len(set(labels))==10);check('current controller retained in final limit runs',sha(ROOT/'tools/probe_note_resize.py')==sha(BATCH/'write-right-limit-v1/tool.py'))
        annotations=load('ida-write-v2/annotations.json');ida=load('ida-write-v2/checkpoint.json');oldnotes=load('ida-write-v1/annotations.json');failure=load('ida-write-v1/failed-readback-v1.json');check('three truncated IDA notes preserved',len(failure)==3 and {x['va'] for x in failure}=={'0x140bfa2c0','0x14159cca8','0x141366010'} and all(x['first_difference']==x['actual_length']<x['expected_length'] for x in failure));check('original annotator retained',sha(BATCH/'ida-write-v1/tool.py')==oldnotes['tool_sha256']);check('13 repaired saved/readback annotations preserve all prior notes',ida['status']=='saved_and_readback_passed' and ida['readback']==len(annotations['rows'])==13 and all(x['before']==y['before'] and x['after'].startswith(x['before']) for x,y in zip(annotations['rows'],oldnotes['rows'])));check('saved IDB hash/current annotator',sha(Path(ida['idb_path']))==ida['idb_sha256'] and sha(BATCH/'ida-write-v2/annotations.json')==ida['notes_sha256'] and annotations['tool_sha256']==sha(ROOT/'tools/annotate_note_resize_live_ida.py'))
        assembly=load('product-write-assembly-v1/compare/report.json');check('13 unchanged product assemblies',assembly['status']=='passed_existing_product_assembly_equal' and len(assembly['consumers'])==13 and all(x['assembly_equal'] for x in assembly['consumers']) and all(x['exit']==0 for x in assembly['commands']))
        for x in assembly['headers']:check('retained compared header',sha(Path(x['path']))==x['sha256'])
        check('current layout token equality',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(assembly['headers'][1]['path']))
        for x in assembly['consumers']:
            check('current consumer retained',sha(ROOT/x['path'])==x['source_sha256'])
            for o in x['outputs']:check('retained assembly bytes',sha(Path(o['path']))==o['sha256'])
        tests=load('checks-write-v1/report.json');check('full native regressions/guard/self',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-write-v1/run.py'))
        for x in tests['commands']:
            for k in ('stdout','stderr'):check('retained regression log',sha(Path(x[k]['path']))==x[k]['sha256'])
        inv=load('inventory-write-v1/inventory.json');check('current lexical inventory',len(inv['source_files'])==17 and len(inv['layout_definitions'])==523 and len(inv['va_classifications'])==182 and len(inv['function_pointer_sites_lexical'])==71 and not inv['numeric_host_addresses_outside_owner']);check('no byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for x in inv['source_files']:check('current inventoried source',sha(ROOT/x['path'])==x['sha256'])
        host=load('host-after-write-v1.json');before=load('host-before-write-v1.json');check('same exact owned host',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive commits62->95',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':62} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':95})
        modules=json.loads(host['module_observation']['stdout']);check('no remaining probe',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('unchanged source/copy/product',sha(Path(x['path']))==x['sha256'])
        products=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for x in products['outputs']:check('all product outputs unchanged',sha(ROOT/x['path'])==x['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_resize_live_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
