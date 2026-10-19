"""Independently replay raw divergent Control reads, file oracle and history."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_control_transient_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from probe_pitch_control_collections import semantic
from probe_track_removal_native import projection
from probe_track_retention import equal
def sha(p):return _sha(Path(p))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
def model(v):v=semantic(v);v.pop('history');return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'prepare':0,'transforms':0,'commit':0,'undo':0,'redo':0,'getterRecords':0},
       'limits':['Scoped two attached Point/Curve, finite translations only; full controller, arbitrary affine matrix, nested edits, observer/audio and allocation failures remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);exact('controller terminal',live['status'],'passed_control_transient_and_history')
        check('closed and restored',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('all retained inputs',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        exact('exact ownership identity',live['identity'],owner['after']);check('PID FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for p in (owner['fixture']['source'],owner['fixture']['copy']):exact('fixture unchanged',sha(p),owner['fixture']['sha256'])
        static=load(BATCH/'static-replay-v2/report.json');exact('static gate',static['status'],'passed_control_transient_static')
        check('static passed',all(x['passed'] for x in static['checks']))
        snaps=[];requests=[]
        for step in live['steps']:
            exact('request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);requests.append(q)
            exact('raw output hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            check('native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('GUI and exact PID',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            exact('statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);exact('all admitted code ranges',q['ranges'],static['ranges'])
            check('actual loaded bytes',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            if q['action'] in ('undo','redo'):r['counts'][q['action']]+=1
            if q['action']=='read':exact('read exact model/history',semantic(v['before']),semantic(v['after']))
        exact('all native step count',len(snaps),10)
        baseline=snaps[0]['after']
        for n,ti,ri,index,curve in ((1,6,9,0,False),(5,9,1,1,True)):
            query=requests[n]['pitchWrite'];v=snaps[n];pw=v['pitchWrite'];uuid=fixture['tracks'][ti]['groups'][ri-1]['groupID'];saved=library[uuid]['pitchControls'][index]
            exact('source-mapped request',query,{'mode':'pending-transform','track':ti,'ref':ri,'controlIndex':index,'curve':curve,'uuid':uuid})
            check('bracket exactly once',pw['prepareCalled'] and pw['commitCalled']);r['counts']['prepare']+=1;r['counts']['commit']+=1
            exact('diagnostic statuses',[pw[k] for k in ('beginStatus','finishStatus','status','boundaryStatus','transformRelease1','transformRelease2')],[0]*6)
            exact('callback GUI',pw['gui'],v['guiBefore']);exact('inactive callback',pw['activeAfter'],False)
            first=pw['beforePrepare'];point_pairs=[[saved['points'][i],f32(saved['points'][i+1])] for i in range(0,len(saved['points']),2)] if curve else None
            for key,delta in (('beforePrepare',0),('prepared',0),('transformed1',1),('transformed2',2),('committed',2)):
                phase=pw[key];pending=key in ('prepared','transformed1','transformed2');canonical=phase['control']
                exact('real pending counters',[phase['notesPending'],phase['controlsPending'],phase['deferred'],phase['childActive']],[0,int(pending),0,0])
                exact('owned getter cleanup',phase['ownerReleaseStatus'],0);exact('held session',phase['sessionActive'],True)
                exact('unmodified Note',phase['note'],first['note']);exact('clone presence',bool(canonical['clone']),pending)
                records=[(canonical,delta)]
                if pending:
                    clone=phase['controlClone'];records.append((clone,0));check('independent snapshot identity',clone['object']!=canonical['object'] and clone['id']!=canonical['id'] and clone['provider']==0 and clone['clone']==0)
                    exact('stable snapshot address',canonical['clone'],pw['prepared']['control']['clone']);exact('stable snapshot id',clone['id'],pw['prepared']['controlClone']['id'])
                for item,d in records:
                    r['counts']['getterRecords']+=1
                    exact('correct RTTI type',item['type'],'PitchControlCurve' if curve else 'PitchControlPoint')
                    exact('file+translation canonical/snapshot int64',[item['position'],item['officialPosition']],[saved['pos']+16*d]*2)
                    exact('file+translation exact float32',[item['pitch'],item['officialPitch']],[f32(saved['pitch'])+d]*2)
                    if curve:
                        exact('all208 exact source relative points',item['officialPoints'],point_pairs);exact('array owned result cleanup',[item[k] for k in ('officialStatus','officialTag','officialReleaseStatus')],[0,0x1415C0E50,0])
                if key!='committed':exact('history waits for commit',phase['history'],first['history'])
                exact('canonical identity',canonical['id'],first['control']['id'])
            for step in (1,2):
                exact('six borrowed float coefficients',pw['matrix'+str(step)],[1,0,16*step,0,1,step]);exact('complete virtual target',pw['transformEntry'+str(step)],0x140BEBB80 if curve else 0x140BEC420);r['counts']['transforms']+=1
            want=model(baseline)
            for t in want['tracks']:
                for ref in t['refs']:
                    if ref['uuid']==uuid:
                        ref['pitchControlsRaw'][index]['pos']=saved['pos']+32;ref['pitchControlsRaw'][index]['pitch']=f32(saved['pitch'])+2;ref['pitchControlsRaw'].sort(key=lambda x:x['pos'])
            for offset,expected,cursor in ((0,want,1),(1,model(baseline),0),(2,want,1),(3,model(baseline),0)):
                exact('complete sample exact effect/history roundtrip',model(snaps[n+offset]['after']),expected)
                exact('native history count/cursor/dirty',[snaps[n+offset]['after']['history'][k] for k in ('count','cursor','stampMismatch')],[1,cursor,bool(cursor)])
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState','pitchControlsRaw'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            same('complete independent file Note/ref projection',basic,projection(fixture))
            exact('restored clean history',[endpoint['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        exact('final full model restored',model(snaps[-1]['after']),model(baseline))
        for row in live['calls']:
            v=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and v.get('id')==row['request']['id'] and 'error' not in v)
        exact('counts',r['counts'],{'prepare':2,'transforms':4,'commit':2,'undo':4,'redo':2,'getterRecords':16})
        r['status']='passed_raw_control_transient_and_history'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
