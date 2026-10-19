"""Verify divergent native Control transforms, complete model delta and history."""
import argparse,http.client,json,shutil,struct,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_pitch_control_collections import semantic
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/control-transient-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):v=semantic(v);v.pop('history');return v
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Two attached sample Controls, identity plus16/+1 then32/+2 from one snapshot. No arbitrary matrix, full selection controller, allocation failure, observer/audio or per-free proof.']}
    process=None;owned=False;changed=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(path):path=Path(path).resolve();r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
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
    def native(label,query=None,action=None):
        nonlocal changed
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':action or ('pitch-write' if query else 'read'),'argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'pitchControlsRead':True,'expectedPath':str(copy_path),'ranges':gate['ranges']}
        if action in ('undo','redo'):changed=True
        if query:
            req['pitchWrite']=query;changed=True
        path=out/(label+'-request.json');target=out/(label+'-native.json');req['output']=str(target);path.write_text(json.dumps(req)+'\n',encoding='utf-8')
        row={'label':label,'request':str(path),'request_sha256':sha(path)};r['steps'].append(row);r['pending_remote_completion']=True;save()
        v=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(path)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=v.returncode,driver_stdout=v.stdout,driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',v.returncode==0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result=load(target);row.update(output=str(target),output_sha256=sha(target))
        check(label+' GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        same(label+' statuses',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        check(label+' loaded bytes',len(req['ranges'])==len(result['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(result['loadedByteChecks'],req['ranges'])))
        if not query and action is None:same(label+' read preserves model',model(result['before']),model(result['after']))
        if query:
            item=result['pitchWrite'];same('callback/finish',[item[k] for k in ('beginStatus','finishStatus','status','boundaryStatus','transformRelease1','transformRelease2')],[0]*6)
            same('callback GUI',item['gui'],result['guiBefore']);same('inactive return',item['activeAfter'],False)
            check('one acquired/closed bracket',item['prepareCalled'] and item['commitCalled'])
            first=item['beforePrepare'];saved=first['control']
            for key,delta in (('beforePrepare',0),('prepared',0),('transformed1',1),('transformed2',2),('committed',2)):
                phase=item[key];pending=key in ('prepared','transformed1','transformed2')
                same(key+' counters',[phase['notesPending'],phase['controlsPending'],phase['deferred'],phase['childActive']],[0,int(pending),0,0])
                same(key+' getter owner cleanup',phase['ownerReleaseStatus'],0)
                same(key+' Note unchanged',phase['note'],first['note']);same(key+' own session',phase['sessionActive'],True)
                pc=phase['control'];check(key+' exact canonical position',pc['position']==saved['position']+16*delta)
                check(key+' exact canonical pitch',pc['pitch']==saved['pitch']+delta)
                for field in ('position','pitch'):check(key+' exact official canonical '+field,pc['official'+field.title()]==pc[field])
                same(key+' same canonical id',pc['id'],saved['id']);same(key+' clone presence',bool(pc['clone']),pending)
                if pending:
                    clone=phase['controlClone'];check('real typed snapshot',clone['object']!=pc['object'] and clone['id']!=pc['id'] and clone['provider']==0 and clone['clone']==0)
                    for field in ('position','pitch','officialPosition','officialPitch'):check(key+' snapshot remains exact saved '+field,clone[field]==saved[field])
                if query['curve']:
                    same(key+' canonical relative208 points',pc['officialPoints'],saved['officialPoints'])
                    if pending:same(key+' snapshot208 points',phase['controlClone']['officialPoints'],saved['officialPoints'])
                if key!='committed':same(key+' no premature history action',phase['history'],first['history'])
            for i in (1,2):
                same('fixed borrowed matrix'+str(i),item['matrix'+str(i)],[1,0,16*i,0,1,i]);same('actual native entry',item['transformEntry'+str(i)],0x140BEBB80 if query['curve'] else 0x140BEC420)
        finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_control_transient_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['pitch-controls-read','pitch-controls-write','notes','pitch-controls-setters','pitch-controls-pending'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        for relative,status in (('pending-edit-v1/reads-replay-v1/report.json','passed_raw_control_pending_reads'),('pitch-control-setters-v1/replay-v1/report.json','passed_raw_pitch_control_setters_and_history')):
            proof=retained(ROOT/'captures/revalidation-20261018'/relative)
            check('prior independent read/setter gate',proof['status']==status and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:same('prior gate inputs retained',sha(x['path']),x['sha256'])
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        library={g['uuid']:g for g in fixture['library']}
        for ti,ri,index,curve in ((6,9,0,False),(9,1,1,True)):
            uuid=fixture['tracks'][ti]['groups'][ri-1]['groupID'];query={'mode':'pending-transform','track':ti,'ref':ri,'controlIndex':index,'curve':curve,'uuid':uuid}
            label='curve' if curve else 'point';v=native(label+'-transform',query)
            saved=library[uuid]['pitchControls'][index];pc=v['pitchWrite']['beforePrepare']['control']
            check('exact independent source position',pc['position']==saved['pos']);check('exact independent source float32',pc['pitch']==f32(saved['pitch']))
            want=model(baseline)
            for t in want['tracks']:
                for ref in t['refs']:
                    if ref['uuid']==uuid:
                        ref['pitchControlsRaw'][index]['pos']+=32;ref['pitchControlsRaw'][index]['pitch']+=2
                        ref['pitchControlsRaw'].sort(key=lambda x:x['pos'])
            same('complete sample exact delta',model(v['after']),want)
            for suffix,action,expected,cursor in (('write',None,want,1),('undo','undo',model(baseline),0),('redo','redo',want,1),('final-undo','undo',model(baseline),0)):
                if action:v=native(label+'-'+suffix,action=action)
                same(label+' '+suffix+' full model',model(v['after']),expected)
                same(label+' '+suffix+' history',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[1,cursor,bool(cursor)])
        finish();rpc('ui.open_project',{'path':str(copy_path)});changed=False;finish();final=native('final-restored')['after'];same('restored full model',model(final),model(baseline));same('restored clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish()
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_control_transient_and_history',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            if changed:rpc('ui.open_project',{'path':str(copy_path)});r['cleanup_reopened']=True
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
