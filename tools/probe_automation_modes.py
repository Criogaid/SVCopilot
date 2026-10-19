"""Verify missing normal linear/cosine modes via reduced native-loaded fixtures."""
import argparse,copy,http.client,json,shutil,struct,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_track_retention import equal
from automation_cosine_oracle import evaluate
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-modes-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation'):v.pop(k,None)
    return v
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]

def queries(points):
    if not points:return [-1,0,100,705600000]
    positions={-1,0,points[0][0]-1,points[-1][0]+1,*[p[0] for p in points]}
    for (left,_),(right,_) in zip(points,points[1:]):
        gap=right-left
        positions.update((left+1,left+gap//4,left+gap//2,left+(gap*3)//4,right-1))
    return sorted(positions)

def cases(fixture):
    library={g['uuid']:g for g in fixture['library']};result=[]
    for ri,ref in enumerate(fixture['tracks'][0]['groups'],1):
        g=library[ref['groupID']]
        for kind,curve in g['parameters'].items():
            flat=curve.get('points',[])
            if flat:
                pairs=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
                result.append(({'track':0,'ref':ri,'type':kind,'uuid':g['uuid'],'evaluationQueries':queries(pairs),'interpolation':curve['mode']},pairs))
    g=fixture['library'][0];ri=next(i for i,r in enumerate(fixture['tracks'][0]['groups'],1) if r['groupID']==g['uuid']);curve=g['parameters']['pitchDelta'];assert not curve['points']
    result.append(({'track':0,'ref':ri,'type':'pitchDelta','uuid':g['uuid'],'evaluationQueries':queries([]),'interpolation':curve['mode']},[]))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Generated mode0/1 read cases; original Notes/voices/points preserved. No runtime mode setter, undo, vectors, selected/working, huge values, per-free, observer or audio proof.']}
    process=None;owned=False;need_restore=False;sample_copy=None;fixture_rows=[]
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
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
        row={'label':label,'fixture':str(copy_path),'request':str(path),'request_sha256':sha(path)};r['steps'].append(row);r['pending_remote_completion']=True;save()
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
            exact('stable captured Automation reads',result['before']['automation'],result['after']['automation'])
            for endpoint in ('before','after'):
                auto=result[endpoint]['automation'];exact('file interpolation mode',auto['interpolationMethod'],query['interpolation']);exact('mode raw enum',auto['mode'],{'linear':0,'cosine':1,'cubic':2}[query['interpolation']])
                exact('evaluation statuses',[auto[k] for k in ('evaluationStatus','methodInvokeStatus','methodReleaseStatus')],[0,0,0]);exact('mode String tag',auto['methodTag'],0x1415C3A50)
                exact('evaluation GUI',auto['evaluationGui'],result['guiBefore']);exact('no working tree',auto['workingCount'],0)
                exact('all scalar queries retained',[x['blick'] for x in auto['evaluations']],query['evaluationQueries'])
                for row in auto['evaluations']:
                    for method in ('get','linear'):
                        item=row[method];exact('native scalar statuses',[item[k] for k in ('invokeStatus','releaseStatus')],[0,0]);exact('DOUBLE tag',item['tag'],0x1415C1000)
        finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=sample_copy=Path(owner['fixture']['copy']);source_fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v1/report.json');check('static gate',gate['status']=='passed_automation_modes_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['automation'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        for tool in ('automation_cosine_oracle.py','automation_interpolation_oracle.py'):r['inputs'].append({'path':str(ROOT/'tools'/tool),'sha256':sha(ROOT/'tools'/tool)})
        baseline=native('sample-before')['after'];file_projection(baseline,source_fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        r['coverage']={'curves':0,'sourcePoints':0,'queries':0,'nativeEvaluations':0,'bridgeEvaluations':0,'nonlinear':0}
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
                exact('bridge interpolation matches file',rpc('bridge.call',{'method':'getInterpolationMethod','handle':ah,'args':[]}),query['interpolation'])
                for blick in query['evaluationQueries']:
                    for method,mode in (('get',query['interpolation']),('getLinear','linear')):
                        expected=evaluate(points,blick,mode,0.0)
                        exact('bridge file-only '+method+' '+str(blick),rpc('bridge.call',{'method':method,'handle':ah,'args':[blick]}),expected);r['coverage']['bridgeEvaluations']+=1
            finally:
                for handle in reversed(handles):rpc('bridge.free',{'handle':handle})
        fixture_manifest=retained(BATCH/'fixtures-v1/report.json');exact('generated mode fixtures',fixture_manifest['status'],'generated_missing_mode_fixtures');exact('source fixture hash',fixture_manifest['source']['sha256'],owner['fixture']['sha256'])
        fixture_rows=fixture_manifest['fixtures'];r['fixtures']=fixture_rows
        for generated in fixture_rows:
            copy_path=Path(generated['path']);fixture=retained(copy_path);exact('retained generated fixture',sha(copy_path),generated['sha256']);fixture_mode=generated['mode']
            need_restore=True;finish();rpc('ui.open_project',{'path':copy_path.as_posix()});same('loaded fixture path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()))
            loaded_baseline=native(fixture_mode+'-loaded')['after'];file_projection(loaded_baseline,fixture,check);exact('clean generated history',[loaded_baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            for i,(query,points) in enumerate(cases(fixture)):
                result=native(fixture_mode+'-curve-'+str(i),query);same('no model/history mutation across full sample',model(result['after']),model(loaded_baseline))
                for endpoint in ('before','after'):
                    auto=result[endpoint]['automation'];same('actual exported C full points vs file',auto['points'],points)
                    exact('actual base count',auto['baseCount'],len(points))
                    if not points:exact('static/actual keyed pitchDelta default',[auto['typeId'],auto['definitionDefault']],[0,0.0])
                    for row in auto['evaluations']:
                        for method,mode in (('get',query['interpolation']),('linear','linear')):
                            exact('native file-only '+method+' '+str(row['blick']),row[method]['value'],evaluate(points,row['blick'],mode,0.0));r['coverage']['nativeEvaluations']+=1
                r['coverage']['queries']+=len(query['evaluationQueries'])
                r['coverage']['nonlinear']+=sum(evaluate(points,x,query['interpolation'])!=evaluate(points,x,'linear') for x in query['evaluationQueries'])
                official(query,points);r['coverage']['curves']+=1;r['coverage']['sourcePoints']+=len(points);finish()
        r['status']='reads_passed_restore_pending'
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        try:
            if process and owned and not r['pending_remote_completion']:
                finish()
                if need_restore:
                    same('same exact host before restore',snapshot(),owner['after']);actual=Path(rpc('sv_get_project_info')['fileName']).resolve();check('restore only expected disposable state',actual in {sample_copy.resolve(),*[Path(x['path']).resolve() for x in fixture_rows]})
                    rpc('ui.open_project',{'path':sample_copy.as_posix()});copy_path=sample_copy;restored=native('sample-restored')['after'];file_projection(restored,source_fixture,check)
                    exact('restored whole sample tracks',restored['tracks'],baseline['tracks']);exact('restored clean history',[restored['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);same('restored sample path',restored['path'],baseline['path'])
                    for path in (source,sample_copy):exact('final source/copy hash',sha(path),owner['fixture']['sha256'])
                    finish();time.sleep(10);same('10s survival',process.state(),(True,None));r['restored']=True;need_restore=False
                if r['status']=='reads_passed_restore_pending' and r['restored']:r['status']='passed_automation_modes_reads'
        finally:
            if process:process.close()
            save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks']),'coverage':r.get('coverage')}))
if __name__=='__main__':main()
