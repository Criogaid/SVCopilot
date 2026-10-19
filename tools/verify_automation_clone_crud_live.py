"""Recompute detached clone CRUD from original file and raw native records."""
import argparse,copy,json,shutil
from pathlib import Path
from annotate_lock_imports_ida import sha
from automation_interpolation_oracle import evaluate,f32
from extract_automation_clone_crud_ida import ROOT,BATCH,PRIOR
from probe_track_removal_native import projection
from probe_track_retention import equal

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--first',action='store_true');a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':dict.fromkeys(('curves','clones','cloneOperations','mutationCalls','phases','stateReads','pointRecords','scalarValues','newKeys','changedExisting','unchangedCalls','removedKeys','rangeCalls','clearCalls'),0),'limits':['Detached owned clone official closures, two live generations; source/sibling isolation and history observed, not attached mutation/undo, mode changes, bridge, invalid/OOM/per-free/full lifetime/observer/audio.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    def model(v):v=copy.deepcopy(v);v.pop('sessionActive',None);v.pop('automation',None);return v
    try:
        live=load(a.live);check('closed restored controller',live['status']=='passed_automation_clone_crud' and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:check('retained controller input',sha(Path(x['path']))==x['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={x['uuid']:x for x in fixture['library']};exact('exact process identity',live['identity'],owner['after']);check('PID FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for key in ('source','copy'):check('source/copy bytes',sha(Path(owner['fixture'][key]))==owner['fixture']['sha256'])
        static=load(BATCH/'static-replay-v3/report.json');check('new static proof',static['status']=='passed_automation_clone_crud_static' and all(x['passed'] for x in static['checks']))
        for x in static['inputs']:check('retained static proof',sha(Path(x['path']))==x['sha256'])
        defs=load(ROOT/'captures/revalidation-20261018/automation-setters-v1/definitions-live-v1/report.json');check('keyed original definitions',defs['status']=='passed_sample_definition_reads' and len(defs['definitions'])==11 and all(x['passed'] for x in defs['checks']));definitions={x['typeName']:x for x in defs['definitions']}
        for path in ('tools/automation_interpolation_oracle.py','tools/probe_track_removal_native.py'):r['inputs'].append({'path':str(ROOT/path),'sha256':sha(ROOT/path)})
        labels=['new','update','equal','neighbor-one','neighbor-two','missing','reversed','equal-range','half-open','one-key','one-missing','clear-first','clear-first-empty','second-new','clear-second','second-after-clear','second-key','second-empty']
        def state(row,points,query,gui,provider):
            d=definitions[query['type']];trees={'base':points,'selected':[],'original':[],'working':[]};check('actual typed raw object',row['raw']>0 and row['raw']==row['typed']);exact('raw type/mode/provider',[row['canonicalTypeId'],row['canonicalMode'],row['type'],row['provider']],[d['id'],{'linear':0,'cosine':1,'cubic':2}[query['_mode']],query['type'],provider]);exact('four trees',row['trees'],trees);exact('C getter points',row['sdkPoints'],points);exact('official owned getter points',row['official']['points'],points);exact('owned ARRAY statuses',[row['official'][k] for k in ('invokeStatus','decodeStatus','releaseStatus','tag')],[0,0,0,0x1415C0E50]);exact('tree header counts',[x['count'] for x in row['headers']],[len(points),0,0,0]);check('header/root relation',all(x['head']>0 and x['root']>0 and ((x['head']==x['root'])==(x['count']==0)) for x in row['headers']));exact('mode and default',[row['interpolationMethod'],row['definitionDefault'],row['baseCount'],row['workingCount']],[query['_mode'],d['defaultValue'],len(points),0]);exact('owned mode/evaluation statuses',[row[k] for k in ('methodInvokeStatus','methodReleaseStatus','methodTag','evaluationStatus','evaluationGui')],[0,0,0x1415C3A50,0,gui]);exact('positions', [x['blick'] for x in row['evaluations']],query['evaluationQueries'])
            for x in row['evaluations']:
                for key,mode in (('get',query['_mode']),('linear','linear')):
                    v=x[key];exact('owned DOUBLE statuses',[v[k] for k in ('invokeStatus','releaseStatus','tag')],[0,0,0x1415C1000]);exact('independent file and CRUD precision oracle',float(v['value']).hex(),float(evaluate(points,x['blick'],mode,d['defaultValue'])).hex());r['counts']['scalarValues']+=1
            r['counts']['stateReads']+=1;r['counts']['pointRecords']+=len(points)
        snapshots=[];targets=[]
        for step in live['steps']:
            check('terminal run/unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'));check('request bytes',sha(Path(step['request']))==step['request_sha256']);q=load(step['request']);check('response bytes',sha(Path(step['output']))==step['output_sha256']);v=load(step['output']);snapshots.append(v);exact('statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('actual GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);gui=v['guiBefore'];exact('immutable gate request',q['ranges'],static['ranges']);check('actual loaded bytes',len(q['ranges'])==len(v['loadedByteChecks'])==61 and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])));exact('whole model/history unchanged',model(v['before']),model(v['after']));exact('only approved read action',q['action'],'read')
            query=q.get('automationWrite')
            if not query:continue
            ri=query['ref'];g=library[fixture['tracks'][query['track']]['groups'][ri-1]['groupID']] if ri else fixture['tracks'][query['track']]['mainGroup'];exact('source UUID',query['uuid'],g['uuid']);curve=g['parameters'][query['type']];flat=curve['points'];points=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)];query={**query,'_mode':curve['mode']};targets.append((query['uuid'],query['type']));exact('bounded fixed labels',[x['label'] for x in query['cloneMutations']],labels);check('clone explicitly requested',query['cloneRead'] is True)
            exact('source Automation unchanged outside clone allocations',{k:x for k,x in v['before']['automation'].items() if k!='clone'},{k:x for k,x in v['after']['automation'].items() if k!='clone'})
            for endpoint in ('before','after'):
                op=v[endpoint]['automation']['clone'];source=op['sourceBefore'];exact('clone operation GUI/status',[op['status'],op['gui']],[0,gui]);state(source,points,query,gui,source['provider']);exact('source after all mutations/releases',op['sourceAfter'],source);state(op['sourceAfter'],points,query,gui,source['provider']);copies=op['copies'];exact('two owned generations',len(copies),2);raws={source['raw']};heads={x['head'] for x in source['headers']}
                for i,row in enumerate(copies):
                    exact('clone ownership statuses',[row[k] for k in ('generation','table','gui','invokeStatus','tag','releaseStatus','releasedTag','releasedValue')],[i+1,0x141598D88,gui,0,0x1415C38B0,0,0,0]);check('distinct raw/wrapper',row['raw'] not in raws and row['wrapper']>0);raws.add(row['raw']);newheads={x['head'] for x in row['headers']};check('independent sentinels',len(newheads)==4 and not(newheads&heads));heads.update(newheads);state(row,points,query,gui,0);r['counts']['clones']+=1
                m=op['mutations'];exact('mutation status',m['status'],0);exact('one phase per mutation plus baseline',len(m['phases']),len(labels)+1);exact('all calls',len(m['calls']),len(labels));expected=[dict(points),dict(points)]
                for pi,phase in enumerate(m['phases']):
                    exact('phase label',phase['phase'],'before' if pi==0 else labels[pi-1]);exact('phase GUI',phase['gui'],gui);exact('detached mutations do not record project history',phase['history'],v[endpoint]['history'])
                    if pi:
                        request=query['cloneMutations'][pi-1];call=m['calls'][pi-1];name=request['method'].split('.')[1];args=request['args'];ci=request['clone'];check('bounded target',ci in (0,1));old=dict(expected[ci]);new=expected[ci];result=None
                        if name=='add':
                            exact('add arity',len(args),2);key,value=args;check('legal finite value',definitions[query['type']]['range'][0]<=value<=definitions[query['type']]['range'][1]);result=key not in new;new[key]=f32(value)
                            if result:r['counts']['newKeys']+=1
                            elif new!=old:r['counts']['changedExisting']+=1
                        elif name=='remove':
                            check('remove arity1/2',len(args) in (1,2));removed=[k for k in new if (k==args[0] if len(args)==1 else args[0]<=k<max(args))];result=bool(removed)
                            for k in removed:del new[k]
                            r['counts']['removedKeys']+=len(removed);r['counts']['rangeCalls']+=len(args)==2
                        else:exact('official clear',name,'removeAll');exact('clear arity',args,[]);new.clear();r['counts']['clearCalls']+=1
                        r['counts']['unchangedCalls']+=old==new;r['counts']['mutationCalls']+=1
                        exact('call identity',[call[k] for k in ('label','method','clone','arity','gui','table')],[request['label'],request['method'],ci,len(args),gui,int(static['methods'][name]['table'],16)]);exact('invoke/release/input stability',[call[k] for k in ('invokeStatus','releaseStatus','argumentsStable')],[0,0,True]);exact('result tag',call['tag'],0x1415C0CC0 if result is None else 0x1415C3930)
                        if result is not None:exact('BOOL native semantic',call['value']&255,int(result))
                    state(phase['source'],points,query,gui,source['provider']);exact('source exact after each mutation',phase['source'],source)
                    for ci,key in enumerate(('first','second')):
                        row=phase[key];state(row,sorted([[k,value] for k,value in expected[ci].items()]),query,gui,0);exact('same live clone and head identities',[row['raw'],row['vtable'],[h['head'] for h in row['headers']]],[copies[ci]['raw'],copies[ci]['vtable'],[h['head'] for h in copies[ci]['headers']]])
                    r['counts']['phases']+=1
                r['counts']['cloneOperations']+=1
        wanted=1 if a.first or live.get('scenario')=='nonempty-representative' else 8;exact('curve cases',len(targets),wanted);exact('distinct source targets',len(set(targets)),wanted);exact('native steps',len(snapshots),wanted+2);exact('full sample model/history preserved',model(snapshots[-1]['after']),model(snapshots[0]['after']))
        for endpoint in (snapshots[0]['after'],snapshots[-1]['after']):
            basic=copy.deepcopy(endpoint['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent full file projection',equal(basic,projection(fixture)));exact('clean history',[endpoint['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        exact('expected clones',r['counts']['clones'],wanted*4);exact('all actual mutation calls',r['counts']['mutationCalls'],wanted*36);r['counts']['curves']=wanted;r['status']='passed_raw_automation_clone_crud'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
