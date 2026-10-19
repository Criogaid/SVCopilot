"""Read official Automation inclusive ranges against source and actual exported C points."""
import argparse,copy,http.client,json,shutil,struct,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-ranges-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation'):v.pop(k,None)
    return v
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]

def queries(points):
    keys=[p[0] for p in points];first=keys[0] if keys else 100;last=keys[-1] if keys else 200
    second=keys[1] if len(keys)>1 else first
    return [{'label':label,'begin':b,'end':e} for label,b,e in (
        ('all',-1,last+1),('exact-span',first,last),('first',first,first),('last',last,last),
        ('before',first-1,first-1),('after',last+1,last+1),('interior',first+1,last-1),
        ('first-two',first,second),('gap',first+1,second-1),('reversed-key',first,first-1),
        ('reversed-gap',first+1,first),('negative',-10,-1),('zero',0,0))]

def cases(fixture):
    library={g['uuid']:g for g in fixture['library']};seen=set();result=[]
    for ti,t in enumerate(fixture['tracks']):
        for ri,r in enumerate(t['groups'],1):
            g=library[r['groupID']]
            for kind,curve in g['parameters'].items():
                key=(g['uuid'],kind);flat=curve.get('points',[])
                if not flat or key in seen:continue
                seen.add(key);pairs=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
                result.append(({'track':ti,'ref':ri,'type':kind,'uuid':g['uuid'],'rangeQueries':queries(pairs)},pairs))
    main=fixture['tracks'][0]['mainGroup'];assert not main['parameters']['pitchDelta'].get('points')
    result.append(({'track':0,'ref':0,'type':'pitchDelta','uuid':main['uuid'],'rangeQueries':queries([])},[]))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['All seven distinct nonempty sample parameter curves and one empty main-group curve. No selected overlay, arbitrary numeric tag conversion, huge limits, observer/audio or per-free proof.']}
    process=None;owned=False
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
    def native(label,query=None):
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':'read','argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'expectedPath':str(copy_path),'ranges':gate['ranges']}
        if query:req['automationWrite']=query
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
        same(label+' whole model/history unchanged',model(result['before']),model(result['after']))
        if query:
            same('stable captured Automation reads',result['before']['automation'],result['after']['automation'])
            for endpoint in ('before','after'):
                auto=result[endpoint]['automation'];same('typed parameter',auto['type'],query['type']);same('range status',auto['rangeStatus'],0)
                same('range GUI',auto['rangeGui'],result['guiBefore']);same('range table',auto['rangeTable'],0x14159B258)
                for row,q in zip(auto['ranges'],query['rangeQueries']):
                    same('range original endpoints',[row['begin'],row['end']],[q['begin'],q['end']]);same('owned result statuses',[row[k] for k in ('invokeStatus','decodeStatus','releaseStatus')],[0,0,0]);same('ARRAY tag',row['resultTag'],0x1415C0E50)
                same('all queries captured',len(auto['ranges']),len(query['rangeQueries']))
        finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_automation_ranges_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['automation'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        r['coverage']={'curves':0,'sourcePoints':0,'nativeRangeCalls':0,'bridgeRangeCalls':0}
        def official(query,points):
            handles=[]
            def obj(method,handle=None,args=None):
                q={'method':method,'args':args or []}
                if handle is not None:q['handle']=handle
                token=rpc('bridge.call',q)['__handle__'];handles.append(token);return token
            try:
                ph=obj('getProject');th=obj('getTrack',ph,[query['track']+1]);rh=obj('getGroupReference',th,[query['ref']+1]);gh=obj('getTarget',rh)
                same('official file UUID',rpc('bridge.call',{'method':'getUUID','handle':gh,'args':[]}),query['uuid'])
                ah=obj('getParameter',gh,[query['type']]);same('official whole file points',rpc('bridge.call',{'method':'getAllPoints','handle':ah,'args':[]}),points)
                for q in query['rangeQueries']:
                    expected=[p for p in points if q['begin']<=p[0]<=max(q['begin'],q['end'])]
                    same('official range '+q['label'],rpc('bridge.call',{'method':'getPoints','handle':ah,'args':[q['begin'],q['end']]}),expected);r['coverage']['bridgeRangeCalls']+=1
            finally:
                for handle in reversed(handles):rpc('bridge.free',{'handle':handle})
        for i,(query,points) in enumerate(cases(fixture)):
            result=native('curve-'+str(i),query);same('no model/history mutation across full sample',model(result['after']),model(baseline))
            for endpoint in ('before','after'):
                auto=result[endpoint]['automation'];same('actual exported C full points vs file',auto['points'],points)
                for row,q in zip(auto['ranges'],query['rangeQueries']):
                    expected=[p for p in points if q['begin']<=p[0]<=max(q['begin'],q['end'])]
                    same('native file range '+q['label'],row['points'],expected);r['coverage']['nativeRangeCalls']+=1
            official(query,points);r['coverage']['curves']+=1;r['coverage']['sourcePoints']+=len(points);finish()
        final=native('final-preserved')['after'];same('final exact full model/history',model(final),model(baseline));file_projection(final,fixture,check);finish()
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_automation_ranges_reads',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
