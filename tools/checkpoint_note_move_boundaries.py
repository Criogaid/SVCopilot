"""Freeze source-defined move boundaries, snapshots and complete restoration."""
import argparse,json,shutil,sys
from pathlib import Path
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens
from extract_note_move_boundaries_ida import ROOT,BATCH
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_note_resize_write.h','sdk/backend/live/sv_layout.h','tools/extract_note_move_boundaries_ida.py','tools/verify_note_move_boundaries_static.py','tools/note_move_boundary_cases.py','tools/note_move_boundary_oracle.py','tools/probe_note_move_boundaries.py','tools/verify_note_move_boundaries_live.py','tools/annotate_note_move_boundaries_ida.py','tools/checkpoint_note_move_boundaries.py','docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','python':sys.version,'inputs':[],'checks':[],'sources':[],'limits':['Eight direct flag0 move cases with original placement1 and source Refs, legal pitch0..127 only. No direction reversal/invalid pitch/disabled settings/full UI/per-free/render/audio proof. Product regressions reused. Three tool failures retained; early replay mutable input report bytes not captured. Full ABI goal active.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,n in [('static-replay-v2/report.json','passed_note_move_boundaries_static',25),('admission-replay-v2/report.json','passed_raw_note_move_boundaries_admission',640),('first-replay-v1/report.json','passed_raw_note_move_boundaries_live',1806),('replay-v1/report.json','passed_raw_note_move_boundaries_live',14328),('product-v1/compare/report.json','passed_note_resize_reference_unchanged_product',54)]:
            proof=load(rel);check('independent proof '+rel,proof['status']==status and len(proof['checks'])==n and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained independent input',sha(Path(x['path']))==x['sha256'])
        counts=load('replay-v1/report.json')['counts'];check('exact exercised scope',counts=={'cases':8,'phases':64,'methodCalls':2698,'moveCalls':16,'noteRecords':776,'officialNoteValues':2328,'sdkNoteValues':2328,'activeClones':35,'unfinishedTrue':24,'divergentOnsetReads':20,'divergentDurationReads':8,'adjacentPhases':8,'aliasCNoteRecords':880,'aliasCValues':2640,'negativeCanonicalNotes':4,'negativeVisibleNotes':2,'offsetSensitiveTimes':2,'preparedZeroDurations':0,'zeroOriginalCopies':0,'divergentPitchReads':12,'pitchEndpoints':7,'originClamps':4,'floorNotes':8});r['counts']=counts
        for version in (1,2):
            helper=load(f'helper-v{version}/report.json');check('native compiled helper',helper['status']=='passed' and len(helper['sources'])==18 and helper['features']==['automation','selection-reads','note-selection-transient','note-resize'] and all(x['exit']==0 for x in helper['commands']))
            for x in helper['sources']:
                check('frozen native source',sha(Path(x['snapshot']))==x['sha256'])
                if version==2:check('current native source tokens',tokens(ROOT/x['path'])==tokens(x['snapshot']))
            for x in helper['outputs']:check('native binaries retained',sha(Path(x['path']))==x['sha256'])
            check('helper builder retained',sha(ROOT/'tools/build_automation_probe.py')==sha(BATCH/f'helper-v{version}/tool.py'))
        live=None
        for rel,status,steps,calls,n in [('admission-live-v1','passed_note_move_boundaries_admission',4,21,446),('first-live-v1','passed_note_move_boundaries_live',4,25,603),('live-v1','passed_note_move_boundaries_live',18,109,2020)]:
            live=load(rel+'/report.json');check('closed restored controller '+rel,live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==steps and len(live['calls'])==calls and len(live['checks'])==n and all(x['passed'] for x in live['checks']))
            text=(BATCH/rel/'tool.py').read_text(encoding='utf-8');text=text.replace('admission-replay-v1/report.json','admission-replay-v2/report.json');check('controller gate-only admission revision',text==(ROOT/'tools/probe_note_move_boundaries.py').read_text(encoding='utf-8'))
            used=1 if rel=='admission-live-v1' else 2;check('reviewed helper supplied',[Path(x['path']).resolve() for x in live['inputs'] if Path(x['path']).parent.name.startswith('helper-')]==[(BATCH/f'helper-v{used}/report.json').resolve()])
            for x in live['inputs']:check('retained controller dependency',sha(Path(x['path']))==x['sha256'])
            for x in live['steps']:
                check('native terminal and unloaded',x['driver_exit']==0 and 'run terminal 0\n' in x['driver_stdout'] and x['driver_stdout'].endswith('unload terminal 1\n'))
                for k in ('request','output'):check('raw request/response bytes',sha(Path(x[k]))==x[k+'_sha256'])
                raw=json.loads(Path(x['output']).read_bytes().rstrip(b'\0'));q=json.loads(Path(x['request']).read_bytes())
                if 'noteMove' in raw:
                    check('dedicated move action',q['action']=='note-move-boundaries')
                    if rel=='admission-live-v1':check('helper1 only readonly admission',q['automationWrite']['admissionOnly'] and 'moveCalls' not in raw['noteMove'])
                    else:check('normal cleanup / flag0 / move2',raw['noteMove']['normalizedCleanup'] is False and raw['noteMove']['prepareFlagUsed']==0 and len(raw['noteMove']['moveCalls'])==2)
        for rel in ('admission-replay-v2','first-replay-v1','replay-v1'):check('current independent verifier retained',sha(ROOT/'tools/verify_note_move_boundaries_live.py')==sha(BATCH/rel/'tool.py'))
        check('static verifier retained',sha(ROOT/'tools/verify_note_move_boundaries_static.py')==sha(BATCH/'static-replay-v2/tool.py'));check('product verifier retained',sha(ROOT/'tools/verify_note_resize_reference_product.py')==sha(BATCH/'product-v1/compare/tool.py'))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json');check('eight saved notes preserve prior contents',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==8 and all(x['after'].startswith(x['before']) for x in notes['rows']));check('saved IDB/annotation/tool hashes',sha(Path(ida['idb_path']))==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_note_move_boundaries_ida.py'))
        for x in notes['evidence']:check('retained annotation evidence',sha(Path(x['path']))==x['sha256'])
        inv=load('inventory-v1/inventory.json');check('no new runtime definitions or lexical leakage',len(inv['source_files'])==17 and len(inv['layout_definitions'])==523 and len(inv['va_classifications'])==182 and len(inv['function_pointer_sites_lexical'])==71 and not inv['numeric_host_addresses_outside_owner']);check('no byte mismatch',all(x.get('bytes_equal_flat_rva',True) for x in inv['va_classifications']))
        for x in inv['source_files']:check('current inventoried source',sha(ROOT/x['path'])==x['sha256'])
        host=load('host-after-v1.json');before=load('host-before-v1.json');check('same exact owner',host['status']=='read_only_transport_passed' and host['before']==host['after']==before['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']);check('inactive sessions150->179',json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':150} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':179});check('latest host reference',Path(host['reference']['path']).resolve()==(BATCH/'live-v1/report.json').resolve() and sha(Path(host['reference']['path']))==host['reference']['sha256']);modules=json.loads(host['module_observation']['stdout']);check('no diagnostic module left',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('unchanged source/copy/product',sha(Path(x['path']))==x['sha256'])
        failed=load('static-replay-v1/report.json');check('static tool failure retained',failed['status']=='incomplete' and any(not x['passed'] for x in failed['checks']));early=load('admission-replay-v1/report.json');check('early replay failure retained honestly',early['status']=='incomplete' and early['checks']==[{'label':'terminal restored native controller','passed':False}]);check('generator failure retained',(BATCH/'tool-failure-v1/prepare_tools.py').is_file() and (BATCH/'tool-failure-v1/failure.md').is_file())
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_move_boundaries_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
