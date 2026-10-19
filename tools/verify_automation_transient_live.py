"""Replay divergent four-tree native reads/history against untouched source."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_automation_transient_ida import ROOT,BATCH
from automation_interpolation_oracle import evaluate,f32
from probe_track_removal_native import projection
from probe_track_retention import equal
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'cases':0,'phases':0,'scalarValues':0,'rangeResults':0,'emptyVisibleWorkingNonempty':0},'limits':['Low-level native curve edit, not full GUI drag/selection controller or parent pending bracket. Positive existing keys, two finite noncolliding/nonclamping shifts only. No arbitrary tags/huge values/individual-free/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    def model(v,history=True):
        v=copy.deepcopy(v);v.pop('sessionActive',None);v.pop('automation',None)
        if not history:v.pop('history',None)
        return v
    try:
        live=load(a.live);exact('closed native controller',live['status'],'passed_automation_transient_reads');check('restored terminal evidence',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained input bytes',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        exact('exact owned identity',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for p in (owner['fixture']['source'],owner['fixture']['copy']):exact('source/copy preserved',sha(p),owner['fixture']['sha256'])
        static=load(BATCH/'static-replay-v1/report.json');exact('static gate',static['status'],'passed_automation_transient_static');check('static checks',all(x['passed'] for x in static['checks']))
        snaps=[];selections=[]
        for step in live['steps']:
            exact('raw request retained',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw response retained',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            check('native terminal and unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            exact('native status',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('typed GUI dispatch',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            exact('full loaded range gate',q['ranges'],static['ranges']);check('loaded original code',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole sample content remains',model(v['before'],False),model(v['after'],False));exact('all sample content matches baseline',model(v['after'],False),model(snaps[0]['after'],False))
            query=q.get('automationWrite')
            if q['action']=='read':
                exact('read history unchanged',model(v['before']),model(v['after']));exact('clean read history',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);continue
            exact('only allowed native action',q['action'],'automation-transient');check('fixture library receiver',query['ref']>0);g=library[fixture['tracks'][query['track']]['groups'][query['ref']-1]['groupID']];exact('typed source UUID',query['uuid'],g['uuid'])
            flat=g['parameters'][query['type']]['points'];points=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)];exact('four original source points',len(points),4);exact('cubic source',g['parameters'][query['type']]['mode'],'cubic')
            keys=query['selectedKeys'];check('positive unique existing keys',len(keys) in (2,4) and keys==sorted(set(keys)) and set(keys).issubset({p[0] for p in points}));selections.append(len(keys));exact('two intended nonzero shifts',query['shifts'],[{'time':16,'value':0.125},{'time':32,'value':0.25}])
            tr=v['transient'];exact('borrowed input preserved',tr['borrowedKeysStable'],True);exact('no unapplied cleanup',tr['appliedAfterCleanup'],False);exact('actual history calls',[tr[k] for k in ('undo1','redo','undo2')],[True,True,True]);names=['before','staged','shifted1','shifted2','committed','undo','redo','restored'];exact('all phases',[p['phase'] for p in tr['phases']],names)
            rest=[p for p in points if p[0] not in keys];selected=[p for p in points if p[0] in keys];moved={}
            for name,dt,dv in (('shifted1',16,0.125),('shifted2',32,0.25)):
                new=[[b+dt,f32(v+dv)] for b,v in selected];check('no collision/clamp exercised',len({p[0] for p in rest+new})==4 and all(-1<p[1]<1 for p in new));moved[name]=(new,sorted(rest+new))
            def positions(ps):
                s={-1,0,ps[0][0]-1,ps[-1][0]+1,*[p[0] for p in ps]}
                for (l,_),(h,_) in zip(ps,ps[1:]):s.update((l+1,l+(h-l)//4,l+(h-l)//2,l+3*(h-l)//4,h-1))
                return s
            intended=sorted(positions(points)|positions(moved['shifted1'][1])|positions(moved['shifted2'][1]));exact('all intended source-defined queries',query['evaluationQueries'],intended)
            for phase in tr['phases']:
                name=phase['phase'];active=name in ('staged','shifted1','shifted2');moved_key=name if name.startswith('shifted') else 'shifted2';logical=moved[moved_key][1] if name in ('shifted1','shifted2','committed','redo') else points
                trees={'base':rest if active else logical,'selected':(selected if name=='staged' else moved[moved_key][0]) if active else [],'original':selected if active else [],'working':logical if active else []};exact('four trees from untouched file',phase['trees'],trees);exact('phase GUI',phase['gui'],v['guiBefore'])
                visible=sorted(trees['base']+trees['selected']) if trees['base'] else [];auto=phase['automation'];exact('actual exported C point list',auto['points'],visible);exact('actual base/working counts',[auto['baseCount'],auto['workingCount']],[len(trees['base']),len(trees['working'])]);exact('official mode',[auto['mode'],auto['interpolationMethod']],[2,'cubic']);exact('owned mode String statuses',[auto[k] for k in ('methodInvokeStatus','methodReleaseStatus','methodTag')],[0,0,0x1415C3A50]);exact('evaluation status/GUI',[auto['evaluationStatus'],auto['evaluationGui']],[0,v['guiBefore']])
                if active and not visible and logical:r['counts']['emptyVisibleWorkingNonempty']+=1
                exact('all scalar input positions',[x['blick'] for x in auto['evaluations']],intended)
                for row in auto['evaluations']:
                    for key,mode in (('get','cubic'),('linear','linear')):
                        item=row[key];exact('real owned DOUBLE status',[item[k] for k in ('invokeStatus','releaseStatus','tag')],[0,0,0x1415C1000]);expected=evaluate(logical,row['blick'],mode);exact('working scalar IEEE value including zero sign',float(item['value']).hex(),float(expected).hex());r['counts']['scalarValues']+=1
                exact('range status/GUI',[auto['rangeStatus'],auto['rangeGui']],[0,v['guiBefore']]);exact('all range queries retained',len(auto['ranges']),len(query['rangeQueries']))
                for row,spec in zip(auto['ranges'],query['rangeQueries']):
                    exact('range original input',[row['begin'],row['end']],[spec['begin'],spec['end']]);exact('range owner status',[row[k] for k in ('invokeStatus','decodeStatus','releaseStatus','resultTag')],[0,0,0,0x1415C0E50]);exact('official range visible semantics',row['points'],[p for p in visible if spec['begin']<=p[0]<=max(spec['begin'],spec['end'])]);r['counts']['rangeResults']+=1
                expected=[0,0,False] if name in ('before','staged','shifted1','shifted2') else [1,1,True] if name in ('committed','redo') else [1,0,False];exact('real history/dirty phase',[phase['history'][k] for k in ('count','cursor','stampMismatch')],expected);r['counts']['phases']+=1
            exact('all selected temporary points differ from originals',tr['phases'][2]['trees']['selected']!=selected,True);exact('second shift uses original rather than accumulated delta',tr['phases'][3]['trees']['working'],moved['shifted2'][1]);r['counts']['cases']+=1
        exact('partial/all selections',selections,[2,4]);exact('six native requests',len(snaps),6);exact('final full model/current/history restored',model(snaps[-1]['after']),model(snaps[0]['after']))
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete file projection',equal(basic,projection(fixture)))
        opens=[];sessions=[]
        for row in live['calls']:
            q=row['request'];frame=json.loads(row['response']);check('raw successful RPC',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame)
            if q['method']=='ui.open_project':opens.append(q['params']['path'])
            if q['method']=='session.status':sessions.append(frame['result'])
            check('only expected controller calls',q['method'] in ('ui.open_project','sv_get_project_info','session.status','session.finish'))
        exact('two native sample reloads',opens,[Path(owner['fixture']['copy']).as_posix()]*2);exact('final inactive session',sessions[-1]['active'],False);r['session_states']={'initial':sessions[0],'final':sessions[-1]}
        exact('coverage',r['counts'],{'cases':2,'phases':16,'scalarValues':1792,'rangeResults':48,'emptyVisibleWorkingNonempty':3});r['status']='passed_raw_automation_transient_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
