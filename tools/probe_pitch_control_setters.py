"""Read/admit first, then native Control setters with official history/cleanup."""
import argparse
import copy
import json
import http.client
from pathlib import Path
import shutil
import struct
import subprocess
import time
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_pitch_control_collections import semantic
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-setters-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
CASES=(('point-position',6,9,0,'setter-position',21000000000),('point-pitch',6,9,0,'setter-pitch',-3.125),
       ('curve-position',9,1,1,'setter-position',119000000000),('curve-pitch',9,1,1,'setter-pitch',137.123456789),
       ('curve-points',9,1,1,'setter-points',[207,0,5,0]),('curve-empty',9,1,1,'setter-points',[]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--reads',action='store_true');p.add_argument('--read-report',type=Path);p.add_argument('--read-gate',type=Path)
    a=p.parse_args()
    if not a.reads and not(a.read_report and a.read_gate):p.error('Independent read/input admission report and replay required')
    out=a.out.resolve();helpers=a.helpers.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','read_only':a.reads,'inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Two existing sample Groups, finite position/pitch values and native-owned selected point pairs only.',
                 'No malformed host exception, real pending, arbitrary stale owners, interpolation, per-free/observer or audio proof. No public C setter added.']}
    process=None;session_owned=False;changed=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(path):path=Path(path).resolve();r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def rpc(method,params=None):
        same('alive before '+method,process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}};row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True
        save();c=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            c.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=c.getresponse();raw=response.read(262145)
            row.update(http_status=response.status,response=raw.decode('utf-8'));v=json.loads(raw)
            check('RPC envelope '+method,response.status==200 and v.get('id')==q['id'] and len(raw)<=262144 and 'error' not in v)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return v['result']
        finally:c.close();save()
    def finish():
        if rpc('session.status')['active']:same('finish owned session',rpc('session.finish')['ok'],True)
        same('inactive',rpc('session.status')['active'],False)
    def native(label,action='read',query=None):
        nonlocal changed
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':action,'argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'pitchControlsRead':True,'expectedPath':str(copy_path),'ranges':ranges}
        if query:req['pitchWrite']=query
        path=out/(label+'-request.json');target=out/(label+'-native.json');req['output']=str(target)
        path.write_text(json.dumps(req)+'\n',encoding='utf-8');row={'label':label,'request':str(path),'request_sha256':sha(path)};r['steps'].append(row)
        r['pending_remote_completion']=True
        if action in ('undo','redo') or(query and query['mode'] in ('setter-position','setter-pitch','setter-points')):changed=True
        save()
        v=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(path)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=v.returncode,driver_stdout=v.stdout,driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',v.returncode==0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result=load(target);row.update(output=str(target),output_sha256=sha(target))
        check(label+' GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        same(label+' status',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        check(label+' original loaded bytes',len(ranges)==len(result['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(result['loadedByteChecks'],ranges)))
        if query:
            item=result['pitchWrite'];same(label+' callback/finish',[item[k] for k in ('beginStatus','finishStatus','status')],[0,0,0]);same(label+' callback GUI',item['gui'],result['guiBefore']);same(label+' inactive return',item['activeAfter'],False)
            for key in ('selfReleaseStatus','afterReleaseStatus','sourceReleaseStatus','resultReleaseStatus'):same(label+' '+key,item[key],0)
            for key in ('pendingBefore','pendingAfter'):same(label+' '+key,item[key],[0,0,0])
            if query['mode'] in ('setter-admit','setter-points'):
                same(label+' array admission',item['outerAdmission'],True);same(label+' borrowed storage unchanged',item['borrowedUnchanged'],True)
        if action=='read' or(query and query['mode'] in ('setter-read','setter-admit')):same(label+' read preserves model/history',semantic(result['before']),semantic(result['after']))
        finish();return result
    def target(ti,ri):return library[fixture['tracks'][ti]['groups'][ri-1]['groupID']]
    def expected_pairs(selected):
        points=target(9,1)['pitchControls'][1]['points'];return [[points[2*i],f32(points[2*i+1])] for i in selected]
    def no_history(v):v=semantic(v);v.pop('history');return v
    def expected_model(case):
        label,ti,ri,index,mode,value=case;want=no_history(baseline);uuid=target(ti,ri)['uuid']
        for t in want['tracks']:
            for ref in t['refs']:
                if ref['uuid']!=uuid:continue
                controls=ref['pitchControlsRaw'];item=controls[index]
                if mode=='setter-position':item['pos']=value
                elif mode=='setter-pitch':item['pitch']=f32(value)
                else:item['points']=[list(x) for x in sorted(dict(expected_pairs(value)).items())]
                controls.sort(key=lambda x:x['pos'])
        return want
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed exact-owned host',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('listener',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('adapter hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source);library={g['uuid']:g for g in fixture['library']}
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v1/report.json');check('static gate',gate['status']=='passed_pitch_control_setters_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static source hash',sha(x['path']),x['sha256'])
        reads=retained(ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-replay-v2/report.json');ranges=gate['ranges']+reads['ranges']
        helper=retained(helpers/'report.json');same('helper',helper['status'],'passed');same('features',helper['features'],['pitch-controls-read','pitch-controls-write','pitch-controls-setters'])
        for x in helper['sources']+helper['outputs']:same('frozen helper',sha(x.get('snapshot',x['path'])),x['sha256'])
        if not a.reads:
            admission=retained(a.read_report);proof=retained(a.read_gate)
            check('read and array admission gate',admission['status']=='passed_pitch_control_setter_reads' and admission['restored'] and not admission['pending_remote_completion'] and admission['identity']==r['identity'] and admission['creation_filetime']==r['creation_filetime'] and proof['status']=='passed_raw_pitch_control_setter_reads' and all(x['passed'] for x in proof['checks']))
            check('same helper read gate',any(x['path']==str(helpers/'report.json') and x['sha256']==sha(helpers/'report.json') for x in admission['inputs']) and any(x['path']==str(a.read_report.resolve()) and x['sha256']==sha(a.read_report) for x in proof['inputs']))
        same('loaded copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();session_owned=True
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('baseline clean history',[baseline['history']['count'],baseline['history']['cursor'],baseline['history']['stampMismatch']],[0,0,False])
        if a.reads:
            for label,ti,ri,index,mode,selection in (('point-read',6,9,0,'setter-read',None),('curve-read',9,1,1,'setter-read',None),('pairs-admission',9,1,1,'setter-admit',[207,0,5,0]),('empty-admission',9,1,1,'setter-admit',[])):
                query={'mode':mode,'track':ti,'ref':ri,'controlIndex':index}
                if selection is not None:query['selection']=selection
                v=native(label,'pitch-write',query);same(label+' whole model',semantic(v['after']),semantic(baseline))
                if selection is not None:same(label+' independent file pair input',v['pitchWrite']['inputPairs'],expected_pairs(selection))
            final=native('final');same('final baseline',semantic(final['after']),semantic(baseline));r['status']='passed_pitch_control_setter_reads'
        else:
            for case in CASES:
                label,ti,ri,index,mode,value=case;query={'mode':mode,'track':ti,'ref':ri,'controlIndex':index,'selection' if mode=='setter-points' else 'value':value}
                v=native(label,'pitch-write',query);want=expected_model(case);same(label+' exact full model delta',no_history(v['after']),want)
                item=v['pitchWrite'];same(label+' void',item['resultTag'],0x1415C0CC0);same(label+' id preserved',item['beforeControl']['id'],item['afterControl']['id']);same(label+' newIndex',item['newIndex'],4 if label=='point-position' else 0 if label=='curve-position' else index)
                for key in ('position','pitch'):same(label+' official/raw '+key,item['afterControl'][key],item['afterControl']['official'+key.title()])
                for suffix,action,expected,cursor in (('write',None,want,1),('undo','undo',no_history(baseline),0),('redo','redo',want,1),('final-undo','undo',no_history(baseline),0)):
                    if action:v=native(label+'-'+suffix,action)
                    same(label+' '+suffix+' model',no_history(v['after']),expected)
                    h=v['after']['history'];same(label+' '+suffix+' history',[h['count'],h['cursor'],h['stampMismatch']],[1,cursor,bool(cursor)])
            finish();rpc('ui.open_project',{'path':str(copy_path)});changed=False;finish();final=native('final-restored')
            same('restored full model',no_history(final['after']),no_history(baseline));same('restored clean history',[final['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);r['status']='passed_pitch_control_setters_and_history'
        finish()
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r['restored']=True
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and session_owned and not r['pending_remote_completion']:
            if changed:rpc('ui.open_project',{'path':str(copy_path)});r['cleanup_reopened']=True
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
