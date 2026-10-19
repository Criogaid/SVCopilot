"""Replay native-loaded missing-mode fixtures and scalar cosine precision."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_automation_modes_ida import ROOT,BATCH
from automation_cosine_oracle import evaluate
from revalidate_sample_reads import sha as _sha
from probe_track_removal_native import projection
from probe_track_retention import equal
def sha(p):return _sha(Path(p))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
def model(v):
    v=copy.deepcopy(v)
    for k in ('sessionActive','automation'):v.pop(k,None)
    return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'curves':0,'sourcePoints':0,'queries':0,'nativeGet':0,'nativeLinear':0,'bridgeGet':0,'bridgeLinear':0,'bridgeModes':0,'bridgeWholeReads':0,'freedHandles':0,'nonlinear':0},
       'limits':['Mode0/1 reduced read fixtures, scalar INT64 only. No runtime mode setter/undo, vector mode1, working/huge values/individual free/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);exact('controller terminal',live['status'],'passed_automation_modes_reads');check('closed preserved',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained inputs',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);source_fixture=fixture=load(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}}
        exact('exact owned process',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for p in (owner['fixture']['source'],owner['fixture']['copy']):exact('fixture hash',sha(p),owner['fixture']['sha256'])
        def group(ti,ri):return fixture['tracks'][ti]['mainGroup'] if ri==0 else library[fixture['tracks'][ti]['groups'][ri-1]['groupID']]
        def points(g,kind):
            flat=g['parameters'][kind]['points'];return [[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
        static=load(BATCH/'static-replay-v1/report.json');exact('static gate',static['status'],'passed_automation_modes_static');check('static checks',all(x['passed'] for x in static['checks']))
        seen=set();snaps=[];models={};queries_by_key={};fixtures={str(Path(owner['fixture']['copy']).resolve()):source_fixture}
        for meta in live['fixtures']:
            p=Path(meta['path']).resolve();exact('generated fixture retained',sha(p),meta['sha256']);f=load(p);fixtures[str(p)]=f
            exact('missing modes only',meta['mode'] in ('linear','cosine'),True);exact('smaller composition',[len(f['tracks']),len(f['library'])],[1,3]);exact('retained Note population',sum(len(g['notes']) for g in f['library']),43)
            original_track=next(t for t in source_fixture['tracks'] if t['name']==f['tracks'][0]['name']);track=copy.deepcopy(f['tracks'][0]);refs=track.pop('groups');original=copy.deepcopy(original_track);original.pop('groups');exact('all track and voice metadata unchanged',track,original);check('original references retained',len(refs)==3 and all(r in original_track['groups'] for r in refs))
            original_groups={g['uuid']:g for g in source_fixture['library']};sizes=[]
            for gi,g in enumerate(f['library']):
                original=original_groups[g['uuid']];restored=copy.deepcopy(g)
                for kind,curve in restored['parameters'].items():
                    if curve.get('points') or (gi==0 and kind=='pitchDelta'):
                        exact('requested file mode',curve['mode'],meta['mode']);curve['mode']=original['parameters'][kind]['mode']
                    if curve.get('points'):sizes.append(len(curve['points'])//2)
                exact('all group/Note/point/voice data unchanged',restored,original)
            exact('point count scenarios',sorted(sizes),[1,4,25]);metadata=copy.deepcopy(f);metadata['tracks']=source_fixture['tracks'];metadata['library']=source_fixture['library'];exact('other project metadata unchanged',metadata,source_fixture)
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw output hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            exact('read only native action',q['action'],'read');check('native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('exact PID/GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
            exact('admitted code ranges',q['ranges'],static['ranges']);check('loaded original bytes',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole captured model/history unchanged',model(v['before']),model(v['after']));path=str(Path(q['expectedPath']).resolve());fixture=fixtures[path];library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}}
            if path in models:exact('composition unchanged between read batches',model(v['after']),models[path])
            else:
                models[path]=model(v['after']);basic=copy.deepcopy(v['after']['tracks'])
                for ti,t in enumerate(basic):
                    t.pop('mixer')
                    for ref in t['refs']:
                        for field in ('database','localDatabase','voiceState'):ref.pop(field)
                    t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
                check('each loaded composition independently matches file Notes/refs',equal(basic,projection(fixture)))
                exact('each loaded composition clean history',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            query=q.get('automationWrite')
            if not query:continue
            g=group(query['track'],query['ref']);exact('typed file UUID',query['uuid'],g['uuid']);saved=points(g,query['type']);key=(path,g['uuid'],query['type']);queries_by_key[key]=query;check('unique coverage',key not in seen);seen.add(key)
            r['counts']['curves']+=1;r['counts']['sourcePoints']+=len(saved)
            expected_queries={-1,0,100,705600000} if not saved else {-1,0,saved[0][0]-1,saved[-1][0]+1,*[p[0] for p in saved]}
            for (left,_),(right,_) in zip(saved,saved[1:]):
                d=right-left;expected_queries.update((left+1,left+d//4,left+d//2,left+3*d//4,right-1))
            exact('all intended source-defined scalar positions',query['evaluationQueries'],sorted(expected_queries));r['counts']['queries']+=len(expected_queries)
            exact('source interpolation mode',query['interpolation'],g['parameters'][query['type']]['mode'])
            nonlinear=0
            for endpoint in ('before','after'):
                auto=v[endpoint]['automation'];exact('actual C type',auto['type'],query['type']);exact('actual C full point oracle',auto['points'],saved)
                check('typed curve nonnull',auto['raw']!=0);exact('file/native mode',[auto['mode'],auto['interpolationMethod']],[{'linear':0,'cosine':1}[query['interpolation']],query['interpolation']])
                exact('method native String owner',[auto[k] for k in ('methodInvokeStatus','methodReleaseStatus','methodTag')],[0,0,0x1415C3A50])
                exact('normal actual trees',[auto['baseCount'],auto['workingCount']],[len(saved),0]);exact('evaluation status',auto['evaluationStatus'],0);exact('GUI evaluation',auto['evaluationGui'],v['guiBefore'])
                if not saved:exact('raw/static keyed pitchDelta default',[auto['typeId'],auto['definitionDefault']],[0,0.0])
                exact('all query results retained',[x['blick'] for x in auto['evaluations']],sorted(expected_queries))
                for row in auto['evaluations']:
                    for key,mode in (('get',query['interpolation']),('linear','linear')):
                        item=row[key];exact('scalar native DOUBLE status',[item[k] for k in ('invokeStatus','releaseStatus','tag')],[0,0,0x1415C1000])
                        wanted=evaluate(saved,row['blick'],mode,0.0);exact('bit-exact file/precision oracle '+key,item['value'],wanted);exact('IEEE value including zero sign',float(item['value']).hex(),float(wanted).hex());exact('float32 promoted to double',item['value'],f32(item['value']))
                        r['counts']['nativeGet' if key=='get' else 'nativeLinear']+=1
                    if row['get']['value']!=row['linear']['value']:nonlinear+=1
            check('both snapshots nonlinear agreement',nonlinear%2==0);r['counts']['nonlinear']+=nonlinear//2
        expected={(path,g['uuid'],kind) for path,f in fixtures.items() if f is not source_fixture for g in f['library'] for kind,c in g['parameters'].items() if c.get('points')}
        expected|={(path,f['library'][0]['uuid'],'pitchDelta') for path,f in fixtures.items() if f is not source_fixture}
        exact('all generated curve scenarios',seen,expected);exact('twelve native steps',len(snaps),12)
        exact('whole sample tracks restored',snaps[0]['after']['tracks'],snaps[-1]['after']['tracks'])
        fixture=source_fixture;library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}};path=str(Path(owner['fixture']['copy']).resolve());opens=[];sessions=[]
        handles={};bridge_seen={}
        for row in live['calls']:
            request=row['request'];frame=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and frame.get('id')==request['id'] and 'error' not in frame);result=frame['result'];params=request['params']
            if request['method']=='session.status':sessions.append(result)
            if request['method']=='ui.open_project':
                check('no bridge owner across project replacement',not handles);path=str(Path(params['path']).resolve());fixture=fixtures[path];library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}};opens.append(path)
            if request['method']=='bridge.free':
                handle=params['handle'];check('free exactly known owner',handle in handles);del handles[handle];r['counts']['freedHandles']+=1
            if request['method']!='bridge.call':continue
            method=params['method'];args=params.get('args',[]);parent=handles.get(params.get('handle'))
            if method=='getProject':value=('project',)
            elif method=='getTrack':check('project receiver',parent==('project',));value=('track',args[0]-1)
            elif method=='getGroupReference':check('track receiver',parent[0]=='track');value=('ref',parent[1],args[0]-1)
            elif method=='getTarget':check('reference receiver',parent[0]=='ref');value=('group',group(parent[1],parent[2])['uuid'])
            elif method=='getParameter':check('group receiver',parent[0]=='group');value=('curve',parent[1],args[0])
            elif method=='getUUID':exact('bridge UUID from file',result,parent[1]);continue
            elif method=='getInterpolationMethod':
                check('typed bridge curve mode',parent[0]=='curve');exact('official interpolation matches source',result,allgroups[parent[1]]['parameters'][parent[2]]['mode']);r['counts']['bridgeModes']+=1;continue
            elif method in ('getAllPoints','get','getLinear'):
                check('typed bridge curve',parent[0]=='curve');saved=points(allgroups[parent[1]],parent[2]);key=(path,*parent[1:])
                if method=='getAllPoints':expected=saved;r['counts']['bridgeWholeReads']+=1
                else:
                    exact('one scalar argument',len(args),1);expected=evaluate(saved,args[0],allgroups[parent[1]]['parameters'][parent[2]]['mode'] if method=='get' else 'linear',0.0)
                    r['counts']['bridgeGet' if method=='get' else 'bridgeLinear']+=1;bridge_seen.setdefault(key,[]).append((method,args[0]))
                exact('raw official bridge/file-only precision oracle',result,expected)
                if method!='getAllPoints':exact('bridge IEEE value including zero sign',float(result).hex(),float(expected).hex())
                continue
            else:raise AssertionError('Unexpected bridge method '+method)
            token=result['__handle__'];check('unique owned handle',token not in handles);handles[token]=value
        exact('no retained bridge owners',handles,{})
        exact('all bridge curves',set(bridge_seen),seen)
        for key,q in queries_by_key.items():exact('each scalar both official methods once',bridge_seen[key],[(method,blick) for blick in q['evaluationQueries'] for method in ('get','getLinear')])
        exact('only two fixture opens and source restore',opens,[x['path'] for x in live['fixtures']]+[owner['fixture']['copy']]);exact('final inactive session',sessions[-1]['active'],False);check('monotonic session completion counters',all(a['commits']<=b['commits'] for a,b in zip(sessions,sessions[1:])));r['session_states']={'initial':sessions[0],'final':sessions[-1]}
        fixture=source_fixture
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete file Note/ref projection',equal(basic,projection(fixture)));exact('clean history',[endpoint['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        exact('counts',r['counts'],{'curves':8,'sourcePoints':60,'queries':362,'nativeGet':724,'nativeLinear':724,'bridgeGet':362,'bridgeLinear':362,'bridgeModes':8,'bridgeWholeReads':8,'freedHandles':40,'nonlinear':57})
        r['status']='passed_raw_automation_modes_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
