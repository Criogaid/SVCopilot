"""Admit source-defined inputs, verify origin/placement move and restore each case."""
import argparse,copy,http.client,json,shutil,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
from note_move_boundary_cases import ROOT,BATCH,PRIOR,cases

def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation','history'):v.pop(k,None)
    return v

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument("--admission",action="store_true");p.add_argument("--first",action="store_true")
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,'limits':['Actual source12/13Note groups; direct move with flag0/actual Ref and existing placement1. No invalid resulting pitch, settings writes or full UI event/per-free/render/audio proof.']}
    process=None;owned=False;need_restore=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):
        r['checks'].append({'label':s,'passed':bool(v)})
        if not v or len(r['checks'])%50==0:save()
        assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    def rpc(method,params=None):
        same('held process alive',process.state(),(True,None));q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}};row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True
        save();c=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            c.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=c.getresponse();raw=response.read(262145);row.update(http_status=response.status,response=raw.decode('utf-8'));v=json.loads(raw)
            check('RPC envelope',response.status==200 and len(raw)<=262144 and v.get('id')==q['id'] and 'error' not in v)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return v['result']
        finally:c.close();save()
    def finish():
        if rpc('session.status')['active']:same('finish owned session',rpc('session.finish')['ok'],True)
        same('inactive',rpc('session.status')['active'],False)
    def native(label,query=None,action='read'):
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':action,'argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'expectedPath':str(copy_path),'ranges':gate['ranges']}
        if query:req['automationWrite']=query
        path=out/(label+'-request.json');target=out/(label+'-native.json');req['output']=str(target);path.write_text(json.dumps(req)+'\n',encoding='utf-8')
        row={'label':label,'request':str(path),'request_sha256':sha(path)};r['steps'].append(row);r['pending_remote_completion']=True;save()
        v=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(path)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=v.returncode,driver_stdout=v.stdout,driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',v.returncode==0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker']);same(label+' statuses',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        check(label+' loaded bytes',len(req['ranges'])==len(result['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(result['loadedByteChecks'],req['ranges'])))
        same(label+' whole model/current preserved',model(result['before']),model(result['after']));finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_note_move_boundaries_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        admission=retained(PRIOR/'read-replay-v1/report.json');check('independent input read admission',admission['status']=='passed_raw_note_resize_reads' and all(x['passed'] for x in admission['checks']));
        for x in admission['inputs']:same('retained independent read evidence',sha(x['path']),x['sha256'])
        if not a.admission:
            proof=retained(BATCH/'admission-replay-v1/report.json');check('new references independently admitted',proof['status']=='passed_raw_note_move_boundaries_admission' and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:same('retained new reference admission',sha(x['path']),x['sha256'])
        if not a.admission and not a.first:
            first=retained(BATCH/'first-replay-v1/report.json');check('first move case independently passed',first['status']=='passed_raw_note_move_boundaries_live' and first['counts']['cases']==1 and all(x['passed'] for x in first['checks']))
            for x in first['inputs']:same('retained first move case',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['automation','selection-reads','note-selection-transient','note-resize'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        r['inputs'].append({'path':str(ROOT/'tools/note_move_boundary_cases.py'),'sha256':sha(ROOT/'tools/note_move_boundary_cases.py')})
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check);same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        r['cases']=cases(fixture,a.admission,a.first)
        for case in r['cases']:
            label=case['label'];need_restore=not a.admission;query={k:v for k,v in case.items() if k!='label'};query['admissionOnly']=a.admission
            result=native(label,query,'note-move-boundaries');s=result['noteMove'];same('phase count',len(s['phases']),1 if a.admission else 8)
            if not a.admission:same('flag0 used',s['prepareFlagUsed'],0);same('normal cleanup',s['normalizedCleanup'],False);same('actual history calls',[s[k] for k in ('undo1','redo','undo2')],[True,True,True]);same('no unclosed action',s['appliedAfterCleanup'],False)
            else:same('no move invoked','moveCalls' in s,False);same('clean history after admission',[result['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            same('navigation restored',s['navigationRestored'],True);same('selection owner released',s['selectionReleaseStatus'],0);same('real grid preserved',s['gridAfter'],s['gridBefore'])
            for key,value in admission['observations'].items():same('same admitted grid/preference '+key,s['gridBefore'][key],value)
            if not a.admission:
                rpc('ui.open_project',{'path':copy_path.as_posix()});need_restore=False
                final=native(label+'-restored')['after'];same('full original sample/current restored',model(final),model(baseline));file_projection(final,fixture,check);same('clean restored history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish()
        final=native('preserved')['after'];same('full source/current final',model(final),model(baseline));file_projection(final,fixture,check);same('clean final history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_note_move_boundaries_admission' if a.admission else 'passed_note_move_boundaries_live',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            finish()
            if need_restore:
                same('held exact owner before cleanup',snapshot(),owner['after']);same('owned sample path before cleanup',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));rpc('ui.open_project',{'path':copy_path.as_posix()});clean=native('cleanup-restored')['after'];file_projection(clean,fixture,check);same('cleanup full sample',model(clean),model(baseline));same('cleanup history',[clean['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish();r['restored']=True
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
