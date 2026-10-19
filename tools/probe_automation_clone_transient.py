"""Verify base-only Automation clones while real selected/working trees diverge."""
import argparse,copy,http.client,json,shutil,struct,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_track_retention import equal
from automation_interpolation_oracle import evaluate
from revalidate_live_readonly import snapshot
from extract_automation_clone_ida import ROOT,BATCH
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation','history'):v.pop(k,None)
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
    g=next(g for g in fixture['library'] if any(len(c['points'])==8 for c in g['parameters'].values()));kind=next(k for k,c in g['parameters'].items() if len(c['points'])==8)
    ti,ri=next((ti,ri) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups'],1) if r['groupID']==g['uuid']);flat=g['parameters'][kind]['points'];points=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
    for label,keys in (('partial',[points[0][0],points[-1][0]]),('all',[p[0] for p in points])):
        shifts=[{'time':16,'value':0.125},{'time':32,'value':0.25}];positions=set(queries(points))
        for shift in shifts:
            moved=sorted([[b+shift['time'],f32(v+shift['value'])] if b in keys else [b,v] for b,v in points]);positions.update(queries(moved))
        yield label,{'track':ti,'ref':ri,'uuid':g['uuid'],'type':kind,'interpolation':g['parameters'][kind]['mode'],'cloneRead':True,'selectedKeys':keys,'shifts':shifts,'evaluationQueries':sorted(positions),
            'rangeQueries':[{'begin':-1,'end':points[-1][0]+64},{'begin':points[0][0],'end':points[0][0]+32},{'begin':points[0][0]+1,'end':points[0][0]}]},points

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Core-only transient read bracket, partial/all4 keys and two nonzero shifts. No full GUI controller, collision/clamp/malformed key/vector/observer/audio or per-free proof.']}
    process=None;owned=False;need_restore=False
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
        result=load(target);row.update(output=str(target),output_sha256=sha(target))
        check(label+' GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        same(label+' statuses',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        check(label+' loaded bytes',len(req['ranges'])==len(result['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(result['loadedByteChecks'],req['ranges'])))
        same(label+' whole model/history unchanged',model(result['before']),model(result['after']))
        if query:
            exact('stable original Automation reads',{k:v for k,v in result['before']['automation'].items() if k!='clone'},{k:v for k,v in result['after']['automation'].items() if k!='clone'})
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
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_automation_clone_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['automation','automation-clone'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        r['inputs'].append({'path':str(ROOT/'tools/automation_interpolation_oracle.py'),'sha256':sha(ROOT/'tools/automation_interpolation_oracle.py')})
        proof=retained(BATCH/'reads-replay-v1/report.json');check('all normal clone reads independently proved',proof['status']=='passed_raw_automation_clone_reads' and proof['counts']['curves']==8 and proof['counts']['clones']==32 and all(x['passed'] for x in proof['checks']))
        for x in proof['inputs']:same('retained normal clone evidence',sha(x['path']),x['sha256'])
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        r['coverage']={'cases':0,'phases':0,'scalarValues':0,'rangeResults':0,'emptyVisibleWorkingNonempty':0}
        for label,query,points in cases(fixture):
            need_restore=True;result=native(label,query,'automation-transient');tr=result['transient'];exact('borrowed key storage unchanged',tr['borrowedKeysStable'],True);exact('no applied edit left',tr['appliedAfterCleanup'],False);exact('actual history booleans',[tr[k] for k in ('undo1','redo','undo2')],[True,True,True])
            names=['before','staged','shifted1','shifted2','committed','undo','redo','restored'];exact('eight phases',[p['phase'] for p in tr['phases']],names)
            selected=[p for p in points if p[0] in query['selectedKeys']];base=[p for p in points if p[0] not in query['selectedKeys']]
            moved=[]
            for sh in query['shifts']:moved.append(sorted(base+[[b+sh['time'],f32(v+f32(sh['value']))] for b,v in selected]))
            for phase in tr['phases']:
                name=phase['phase'];active=name in ('staged','shifted1','shifted2');changed=name in ('shifted1','shifted2','committed','redo')
                logical=moved[0] if name=='shifted1' else moved[1] if changed else points
                overlay=selected if name=='staged' else [[b+query['shifts'][0 if name=='shifted1' else 1]['time'],f32(v+query['shifts'][0 if name=='shifted1' else 1]['value'])] for b,v in selected]
                trees={'base':base if active else logical,'selected':overlay if active else [],'original':selected if active else [],'working':logical if active else []};exact('four native trees vs source-derived state',phase['trees'],trees)
                visible=sorted(trees['base']+trees['selected']) if trees['base'] else [];auto=phase['automation'];exact('actual C official visible list',auto['points'],visible)
                if active and not visible and logical:r['coverage']['emptyVisibleWorkingNonempty']+=1
                exact('actual working/base count',[auto['workingCount'],auto['baseCount']],[len(trees['working']),len(trees['base'])])
                for row in auto['evaluations']:
                    for method,mode in (('get','cubic'),('linear','linear')):exact('working-preferred file-only scalar',row[method]['value'],evaluate(logical,row['blick'],mode));r['coverage']['scalarValues']+=1
                for row,q in zip(auto['ranges'],query['rangeQueries']):exact('official visible range',row['points'],[p for p in visible if q['begin']<=p[0]<=max(q['begin'],q['end'])]);r['coverage']['rangeResults']+=1
                h=phase['history'];exact('actual history phase',[h[k] for k in ('count','cursor','stampMismatch')],[0,0,False] if name in ('before','staged','shifted1','shifted2') else [1,1,True] if name in ('committed','redo') else [1,0,False]);r['coverage']['phases']+=1
            r['coverage']['cases']+=1;finish();rpc('ui.open_project',{'path':copy_path.as_posix()});need_restore=False
            restored=native(label+'-clean')['after'];exact('restored all sample tracks',restored['tracks'],baseline['tracks']);file_projection(restored,fixture,check);exact('restored empty history',[restored['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        final=native('final-preserved')['after'];exact('final all sample tracks',final['tracks'],baseline['tracks']);file_projection(final,fixture,check);finish()
        for path in (source,copy_path):exact('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_automation_clone_transient_reads',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            finish()
            if need_restore:
                same('held exact owner before cleanup restore',snapshot(),owner['after']);same('held owned sample path before cleanup restore',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));rpc('ui.open_project',{'path':copy_path.as_posix()});clean=native('cleanup-restored')['after'];file_projection(clean,fixture,check);exact('cleanup all sample tracks',clean['tracks'],baseline['tracks']);exact('cleanup history',[clean['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish();r['restored']=True
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
