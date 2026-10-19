"""Read-gated native PitchControl factory/add/remove and undo/redo checks."""
import argparse
import copy
import hashlib
import http.client
import json
from pathlib import Path
import shutil
import subprocess
import time
import probe_track_removal_native as transport
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-mutations-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def semantic(v):
    out=copy.deepcopy(v);out.pop('sessionActive',None)
    for t in out['tracks']:
        for ref in t['refs']:
            for pc in ref['pitchControlsRaw']:
                pc.pop('object',None)
                for key in ('officialStatus','officialTag','officialReleaseStatus','officialPoints'):pc.pop(key,None)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--read-only',action='store_true');p.add_argument('--read-report',type=Path);p.add_argument('--read-gate',type=Path)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    if not a.read_only and not(a.read_report and a.read_gate):p.error('Writes require independent completed factory read report and gate')
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','read_only':a.read_only,'checks':[],'inputs':[],'calls':[],'steps':[],
       'restored':False,'pending_remote_completion':False,'limits':['Point/Curve defaults on one empty sample library Group; no setter, pending, malformed inputs, sorting collisions or audio proof.','Native cleanup calls and survival are not per-free/destructor tracing.']}
    process=None;owner=None;baseline=None;changed=False;session_owned=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    def rpc(method,params=None):
        same('alive before RPC',process.state(),(True,None));q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}}
        row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True
        save();conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(262145);row.update(http_status=response.status,response=raw.decode('utf-8'))
            v=json.loads(raw);check('RPC envelope '+method,response.status==200 and v.get('id')==q['id'] and len(raw)<=262144 and 'error' not in v)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return v['result']
        finally:conn.close();save()
    def finish():
        if rpc('session.status')['active']:same('finish owned session',rpc('session.finish')['ok'],True)
        same('inactive session',rpc('session.status')['active'],False)
    def native(label,action='read',mode=None):
        nonlocal changed
        same(label+' exact listener',snapshot(),owner['after']);finish()
        query={'action':action,'argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,
               'pitchControlsRead':True,'expectedPath':str(copy_path),'ranges':ranges}
        if mode:query['pitchWrite']={'mode':mode,'track':0,'ref':1,'controlIndex':0}
        req=out/(label+'-request.json');target=out/(label+'-native.json');query['output']=str(target)
        req.write_text(json.dumps(query)+'\n',encoding='utf-8');step={'label':label,'request':str(req),'request_sha256':sha(req)};r['steps'].append(step)
        r['pending_remote_completion']=True
        if action in ('undo','redo') or mode in ('add-point','add-curve','remove'):changed=True
        save()
        v=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),
                          str(helpers/'probe_track_removal_native.dll'),str(req)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        step.update(driver_exit=v.returncode,driver_stdout=v.stdout,driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',v.returncode==0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result=load(target);step.update(output=str(target),output_sha256=sha(target))
        check(label+' valid GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        same(label+' statuses',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        same(label+' ranges',len(ranges),len(result['loadedByteChecks']))
        for x,y in zip(ranges,result['loadedByteChecks']):check(label+' code '+x['label'],y['match'] and y['actualHex']==x['hex'])
        if action=='read' or mode=='factory':same(label+' no model change',semantic(result['before']),semantic(result['after']))
        finish();return result
    def verify_model(label,v,expected):
        actual=semantic(v['after']);desired=semantic(baseline)
        # History changes are inspected separately. Everything else, including
        # source controls on every other Group, must remain exactly equal.
        actual.pop('history');desired.pop('history');desired['tracks'][0]['refs'][1]['pitchControlsRaw']=copy.deepcopy(expected)
        same(label+' exact model delta',actual,desired)
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed exact-owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('listener identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('adapter hash',sha(path),owner['installed_after_sha256'])
        copy_path=Path(owner['fixture']['copy']);source=Path(owner['fixture']['source']);fixture=load(source)
        for path in (source,copy_path):same('source/copy hash',sha(path),owner['fixture']['sha256'])
        for rel,status in ((BATCH/'static-replay-v2/report.json','passed_pitch_control_factory_and_mutation_static'),
                           (ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-replay-v2/report.json','passed_pitch_control_read_static')):
            gate=retained(rel);check('static gate',gate['status']==status and all(x['passed'] for x in gate['checks']))
            for x in gate['inputs']:same('retained static '+x['path'],sha(x['path']),x['sha256'])
        mutation=load(BATCH/'static-replay-v2/report.json');reads=load(ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-replay-v2/report.json');ranges=mutation['ranges']+reads['ranges']
        helper=retained(helpers/'report.json');same('helper features',helper['features'],['pitch-controls-read','pitch-controls-write']);same('helper build',helper['status'],'passed')
        for x in helper['sources']+helper['outputs']:same('helper frozen '+x['path'],sha(x.get('snapshot',x['path'])),x['sha256'])
        if not a.read_only:
            gate=retained(a.read_gate);admission=retained(a.read_report)
            check('independent factory gate',gate['status']=='passed_raw_pitch_control_factory_reads' and all(x['passed'] for x in gate['checks']) and any(x['path']==str(a.read_report.resolve()) and x['sha256']==sha(a.read_report) for x in gate['inputs']))
            check('same host/helper admission',admission['status']=='passed_pitch_control_factory_reads' and admission['restored'] and not admission['pending_remote_completion'] and admission['identity']==r['identity'] and admission['creation_filetime']==r['creation_filetime'] and any(x['path']==str(helpers/'report.json') and x['sha256']==sha(helpers/'report.json') for x in admission['inputs']))
        same('expected disposable path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();session_owned=True
        target_id=fixture['tracks'][0]['groups'][0]['groupID'];target=next(g for g in fixture['library'] if g['uuid']==target_id)
        check('file target has no controls',not target['pitchControls']);r['target']={'track':0,'ref':1,'uuid':target_id}
        base=native('baseline');baseline=base['after'];same('native target empty',baseline['tracks'][0]['refs'][1]['pitchControlsRaw'],[])
        if a.read_only:
            v=native('factory','pitch-write','factory');verify_model('factory',v,[])
            final=native('final');same('baseline restored',semantic(final['after']),semantic(baseline));r['status']='passed_pitch_control_factory_reads'
        else:
            for kind in ('point','curve'):
                expected=[{'type':kind,'pos':0,'pitch':0.0}|({'points':[]} if kind=='curve' else {})]
                v=native(kind+'-add','pitch-write','add-'+kind);verify_model(kind+' add',v,expected)
                same(kind+' returned Lua index',v['pitchWrite']['returnedIndex'],1)
                for label,action,want in ((kind+'-add-undo','undo',[]),(kind+'-add-redo','redo',expected),
                                          (kind+'-remove','pitch-write',[]),(kind+'-remove-undo','undo',expected),(kind+'-remove-redo','redo',[])):
                    v=native(label,action,'remove' if action=='pitch-write' else None);verify_model(label,v,want)
            finish();rpc('ui.open_project',{'path':str(copy_path)});changed=False;finish()
            final=native('final-restored');verify_model('final-restored',final,[])
            history=final['after']['history'];same('restored history count/cursor',[history['count'],history['cursor']],[0,0]);same('restored clean',history['stampMismatch'],False)
            r['status']='passed_pitch_control_collections_and_history'
        finish()
        for path in (source,copy_path):same('final source/copy',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r['restored']=True
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and not r['pending_remote_completion'] and session_owned:
            if changed:
                rpc('ui.open_project',{'path':str(copy_path)});r['cleanup_reopened']=True
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls'])}))
if __name__=='__main__':main()
