"""Freeze flag1 canonical clearing, independent reads, resize and restoration."""
import argparse,json,shutil,sys
from pathlib import Path
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens
from extract_note_prepare_clear_ida import ROOT,BATCH

SOURCES=('adapter/tests/probe_note_resize_write.h','sdk/backend/live/sv_layout.h','tools/extract_note_prepare_clear_ida.py','tools/verify_note_prepare_clear_static.py','tools/note_prepare_clear_cases.py','tools/note_prepare_clear_oracle.py','tools/probe_note_prepare_clear.py','tools/verify_note_prepare_clear_live.py','tools/annotate_note_prepare_clear_ida.py','tools/checkpoint_note_prepare_clear.py','docs/NOTE_PREPARE_CLEAR_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','python':sys.version,'inputs':[],'checks':[],'sources':[],'limits':['Eight flag1 direct core cases, actual division8/snap1 and source zero/nonzero Refs. Two left cases do not prove UI creation. Originals cache observations stop before project reopen. Failure-only normalization not triggered. Product regression results reused; full ABI goal active.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,n in [('static-replay-v1/report.json','passed_note_prepare_clear_static',20),('admission-replay-v1/report.json','passed_raw_note_prepare_clear_admission',640),('first-replay-v1/report.json','passed_raw_note_prepare_clear_live',1797),('replay-v1/report.json','passed_raw_note_prepare_clear_live',15424),('product-v1/compare/report.json','passed_note_resize_reference_unchanged_product',54)]:
            proof=load(rel);check('independent proof '+rel,proof['status']==status and len(proof['checks'])==n and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained independent input',sha(Path(x['path']))==x['sha256'])
        check('static verifier frozen',sha(ROOT/'tools/verify_note_prepare_clear_static.py')==sha(BATCH/'static-replay-v1/tool.py'))
        counts=load('replay-v1/report.json')['counts'];check('exact eight-case scope',counts=={'cases':8,'phases':64,'methodCalls':2774,'resizeCalls':16,'noteRecords':800,'officialNoteValues':2400,'sdkNoteValues':2400,'activeClones':38,'unfinishedTrue':24,'divergentOnsetReads':8,'divergentDurationReads':38,'adjacentPhases':8,'aliasCNoteRecords':1216,'aliasCValues':3648,'negativeCanonicalNotes':0,'negativeVisibleNotes':0,'offsetSensitiveTimes':18,'preparedZeroDurations':10,'zeroOriginalCopies':70});r['counts']=counts
        helper=load('helper-v1/report.json');check('native compiled helper',helper['status']=='passed' and len(helper['sources'])==18 and helper['features']==['automation','selection-reads','note-selection-transient','note-resize'] and all(x['exit']==0 for x in helper['commands']))
        for x in helper['sources']:check('frozen native source',sha(Path(x['snapshot']))==x['sha256']);check('current native source tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
        for x in helper['outputs']:check('native binaries retained',sha(Path(x['path']))==x['sha256'])
        check('unchanged helper builder',sha(ROOT/'tools/build_automation_probe.py')==sha(BATCH/'helper-v1/tool.py'))
        live=None
        for rel,status,steps,calls,n in [('admission-live-v1','passed_note_prepare_clear_admission',4,21,444),('first-live-v1','passed_note_prepare_clear_live',4,25,601),('live-v1','passed_note_prepare_clear_live',18,109,2018)]:
            live=load(rel+'/report.json');check('closed restored controller '+rel,live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==steps and len(live['calls'])==calls and len(live['checks'])==n and all(x['passed'] for x in live['checks']));check('current controller retained',sha(ROOT/'tools/probe_note_prepare_clear.py')==sha(BATCH/rel/'tool.py'));check('only reviewed helper supplied',[Path(x['path']).resolve() for x in live['inputs'] if Path(x['path']).parent.name.startswith('helper-')]==[(BATCH/'helper-v1/report.json').resolve()])
            for x in live['inputs']:check('retained controller dependency',sha(Path(x['path']))==x['sha256'])
            for x in live['steps']:
                check('native terminal and unloaded',x['driver_exit']==0 and 'run terminal 0\n' in x['driver_stdout'] and x['driver_stdout'].endswith('unload terminal 1\n'))
                for k in ('request','output'):check('raw request/response bytes',sha(Path(x[k]))==x[k+'_sha256'])
                raw=json.loads(Path(x['output']).read_bytes().rstrip(b'\0'))
                if rel!='admission-live-v1' and 'noteResize' in raw:check('normal cleanup path only',raw['noteResize']['normalizedCleanup'] is False and raw['noteResize']['prepareFlagUsed']==1)
        for rel in ('admission-replay-v1','first-replay-v1','replay-v1'):check('current independent verifier retained',sha(ROOT/'tools/verify_note_prepare_clear_live.py')==sha(BATCH/rel/'tool.py'))
        check('product reuse verifier retained',sha(ROOT/'tools/verify_note_resize_reference_product.py')==sha(BATCH/'product-v1/compare/tool.py'))
        notes=load('ida-v2/annotations.json');old_notes=load('ida-v1/annotations.json');ida=load('ida-v2/checkpoint.json');check('eleven saved notes preserve previous content',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==11 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('only own cache wording corrected',sum(x['after']!=y['after'] for x,y in zip(notes['rows'],old_notes['rows']))==1 and all(x['before']==y['before'] for x,y in zip(notes['rows'],old_notes['rows'])));check('saved IDB/annotation/current tool hashes',sha(Path(ida['idb_path']))==ida['idb_sha256'] and sha(BATCH/'ida-v2/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_note_prepare_clear_ida.py'))
        for x in notes['evidence']:check('retained annotation evidence',sha(Path(x['path']))==x['sha256'])
        inv=load('inventory-v2/inventory.json');check('no new definitions or lexical leakage',len(inv['source_files'])==17 and len(inv['layout_definitions'])==523 and len(inv['va_classifications'])==182 and len(inv['function_pointer_sites_lexical'])==71 and not inv['numeric_host_addresses_outside_owner']);check('no byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for x in inv['source_files']:check('current inventoried source',sha(ROOT/x['path'])==x['sha256'])
        host=load('host-after-v1.json');before=load('host-before-v1.json');check('same owned test host',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive sessions121->150',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':121} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':150});check('latest host reference',Path(host['reference']['path']).resolve()==(BATCH/'live-v1/report.json').resolve() and sha(Path(host['reference']['path']))==host['reference']['sha256'])
        modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module left',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('unchanged source/copy/product',sha(Path(x['path']))==x['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_prepare_clear_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
