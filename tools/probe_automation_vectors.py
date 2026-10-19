"""Verify borrowed INT64 vector input, owned results and real Lua table getters."""
import argparse,copy,http.client,json,shutil,struct,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_track_retention import equal
from automation_interpolation_oracle import evaluate
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-vectors-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation'):v.pop(k,None)
    return v
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]

def cases(fixture):
    from probe_automation_interpolation import cases as scalar_cases
    result=[]
    for query,points in scalar_cases(fixture):
        positions=query.pop('evaluationQueries');query['vectorQueries']=[{'label':label,'positions':v} for label,v in (
            ('empty',[]),('singleton',positions[:1]),('all',positions),('reverse',positions[::-1]),
            ('duplicates',[positions[-1],positions[0],positions[-1],positions[0],positions[len(positions)//2],positions[len(positions)//2]]),
            ('large513',[positions[(i*7)%len(positions)] for i in range(513)]))]
        result.append((query,points))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Normal cubic/forced-linear, borrowed integer-only arrays, empty/one/all/reverse/duplicates/513 elements and real Lua tables. No escaped owner, mixed nested inputs, cosine/working/observer/audio or per-free proof.']}
    process=None;owned=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def retained(path):path=Path(path).resolve();r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def rpc(method,params=None,expected_error=None):
        same('held process alive',process.state(),(True,None));q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}};row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True
        save();c=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            c.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=c.getresponse();raw=response.read(262145);row.update(http_status=response.status,response=raw.decode('utf-8'));v=json.loads(raw)
            check('RPC envelope',response.status==200 and len(raw)<=262144 and v.get('id')==q['id'])
            if expected_error is not None:
                exact('expected wire rejection',v.get('error',{}).get('code'),expected_error);return v['error']
            check('successful RPC result','error' not in v)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return v['result']
        finally:c.close();save()
    def finish():
        if rpc('session.status')['active']:same('finish owned session',rpc('session.finish')['ok'],True)
        same('inactive',rpc('session.status')['active'],False)
    def native(label,query=None):
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':'read','argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'expectedPath':str(copy_path),'ranges':gate['ranges']}
        if query:
            query['luaOutputPrefix']=(out/(label+'-lua')).as_posix();req['automationWrite']=query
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
            left=copy.deepcopy(result['before']['automation']);right=copy.deepcopy(result['after']['automation'])
            for x in (left,right):
                for key in ('vectorLuaSource','vectorLuaOutput'):x.pop(key)
            exact('stable captured vector fields',left,right)
            for endpoint in ('before','after'):
                auto=result[endpoint]['automation'];exact('file interpolation mode',auto['interpolationMethod'],query['interpolation'])
                exact('vector/eval statuses',[auto[k] for k in ('evaluationStatus','vectorLuaStatus','methodInvokeStatus','methodReleaseStatus')],[0,0,0,0]);exact('evaluation GUI',auto['evaluationGui'],result['guiBefore']);exact('no scalar rerun',auto['evaluations'],[])
                exact('six vector batches',len(auto['vectors']),6)
                for batch,spec in zip(auto['vectors'],query['vectorQueries']):
                    exact('batch size',batch['count'],len(spec['positions']));exact('real array admission',batch['arrayAdmission'],True)
                    for method in ('get','linear'):
                        item=batch[method];exact('owned ARRAY statuses',[item[k] for k in ('invokeStatus','releaseStatus','status')],[0,0,0]);exact('ARRAY tag',item['tag'],0x1415C0E50);exact('borrowed input unchanged',item['inputStable'],True);exact('distinct native owner',item['outputDistinct'],True)
                path=Path(auto['vectorLuaOutput']);row.setdefault('lua',[]).append({'path':str(path),'sha256':sha(path)})
        finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_automation_vectors_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['automation'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        r['inputs'].append({'path':str(ROOT/'tools/automation_interpolation_oracle.py'),'sha256':sha(ROOT/'tools/automation_interpolation_oracle.py')})
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        prior=retained(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/live-v2/report.json');proof=retained(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/replay-v1/report.json')
        check('previous scalar read gate',prior['status']=='passed_automation_interpolation_reads' and prior['restored'] and prior['identity']==r['identity'] and prior['creation_filetime']==r['creation_filetime'] and proof['status']=='passed_raw_automation_interpolation_reads' and all(x['passed'] for x in proof['checks']))
        scalar={}
        for step in prior['steps']:
            req=retained(step['request']);v=retained(step['output']);q=req.get('automationWrite')
            if q:
                for row in v['after']['automation']['evaluations']:scalar[(q['uuid'],q['type'],row['blick'])]=[row['get']['value'],row['linear']['value']]
        r['coverage']={'curves':0,'sourcePoints':0,'vectorCalls':0,'values':0,'luaVectorCalls':0,'luaValues':0,'wireRejections':0}
        def wire(query):
            handles=[]
            def obj(method,handle=None,args=None):
                q={'method':method,'args':args or []}
                if handle is not None:q['handle']=handle
                token=rpc('bridge.call',q)['__handle__'];handles.append(token);return token
            try:
                ph=obj('getProject');th=obj('getTrack',ph,[query['track']+1]);rh=obj('getGroupReference',th,[query['ref']+1]);gh=obj('getTarget',rh);ah=obj('getParameter',gh,[query['type']])
                exact('wire target UUID',rpc('bridge.call',{'method':'getUUID','handle':gh,'args':[]}),query['uuid'])
                for positions in ([],query['vectorQueries'][1]['positions']):
                    for method in ('get','getLinear'):rpc('bridge.call',{'method':method,'handle':ah,'args':[positions]},expected_error=-32602);r['coverage']['wireRejections']+=1
            finally:
                for handle in reversed(handles):rpc('bridge.free',{'handle':handle})
        for i,(query,points) in enumerate(cases(fixture)):
            result=native('curve-'+str(i),query);same('no model/history mutation across full sample',model(result['after']),model(baseline))
            for endpoint in ('before','after'):
                auto=result[endpoint]['automation'];same('actual exported C full points vs file',auto['points'],points)
                exact('actual base count',auto['baseCount'],len(points))
                if not points:exact('static/actual keyed pitchDelta default',[auto['typeId'],auto['definitionDefault']],[0,0.0])
                for batch,spec in zip(auto['vectors'],query['vectorQueries']):
                    for mi,(method,mode) in enumerate((('get',query['interpolation']),('linear','linear'))):
                        expected=[evaluate(points,x,mode) for x in spec['positions']]
                        exact('file-only vector '+spec['label']+method,batch[method]['values'],expected)
                        exact('retained scalar evidence same order',batch[method]['values'],[scalar[(query['uuid'],query['type'],x)][mi] for x in spec['positions']])
                        r['coverage']['vectorCalls']+=1;r['coverage']['values']+=len(expected)
                lines=Path(auto['vectorLuaOutput']).read_text(encoding='utf-8').splitlines();cursor=0
                for bi,spec in enumerate(query['vectorQueries'],1):
                    for method,mode in (('get',query['interpolation']),('getLinear','linear')):
                        exact('Lua complete vector header',lines[cursor].split('\t'),['V',str(bi),method,str(len(spec['positions']))]);cursor+=1;r['coverage']['luaVectorCalls']+=1
                        for i,blick in enumerate(spec['positions'],1):
                            cells=lines[cursor].split('\t');cursor+=1;exact('Lua index/order/input',cells[:5],['N',str(bi),method,str(i),str(blick)])
                            exact('Lua exact source value',float(cells[5]),evaluate(points,blick,mode));r['coverage']['luaValues']+=1
                exact('all Lua rows consumed',cursor,len(lines))
            wire(query);r['coverage']['curves']+=1;r['coverage']['sourcePoints']+=len(points);finish()
        final=native('final-preserved')['after'];same('final exact full model/history',model(final),model(baseline));file_projection(final,fixture,check);finish()
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_automation_vectors_reads',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
