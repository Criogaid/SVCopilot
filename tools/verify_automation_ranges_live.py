"""Replay actual C/native and bridge ranges against the unchanged source file."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_automation_ranges_ida import ROOT,BATCH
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
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'curves':0,'sourcePoints':0,'nativeRanges':0,'bridgeRanges':0,'bridgeWholeReads':0,'freedHandles':0},
       'limits':['Normal saved curves only; selected overlay/huge endpoints/other numeric tags/concurrent lifetime/observer/audio remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);exact('controller terminal',live['status'],'passed_automation_ranges_reads');check('closed preserved',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained inputs',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}}
        exact('exact owned process',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for p in (owner['fixture']['source'],owner['fixture']['copy']):exact('fixture hash',sha(p),owner['fixture']['sha256'])
        def group(ti,ri):return fixture['tracks'][ti]['mainGroup'] if ri==0 else library[fixture['tracks'][ti]['groups'][ri-1]['groupID']]
        def points(g,kind):
            flat=g['parameters'][kind]['points'];return [[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
        static=load(BATCH/'static-replay-v2/report.json');exact('static gate',static['status'],'passed_automation_ranges_static');check('static checks',all(x['passed'] for x in static['checks']))
        seen=set();snaps=[];scenarios=set()
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw output hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            exact('read only native action',q['action'],'read');check('native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('exact PID/GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
            exact('admitted code ranges',q['ranges'],static['ranges']);check('loaded original bytes',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole captured model/history unchanged',model(v['before']),model(v['after']));exact('whole sample preserved across all reads',model(v['after']),model(snaps[0]['after']))
            query=q.get('automationWrite')
            if not query:continue
            g=group(query['track'],query['ref']);exact('typed file UUID',query['uuid'],g['uuid']);saved=points(g,query['type']);key=(g['uuid'],query['type']);check('unique coverage',key not in seen);seen.add(key)
            r['counts']['curves']+=1;r['counts']['sourcePoints']+=len(saved)
            exact('13 intended scenarios',[x['label'] for x in query['rangeQueries']],['all','exact-span','first','last','before','after','interior','first-two','gap','reversed-key','reversed-gap','negative','zero'])
            if saved:
                first,last=saved[0][0],saved[-1][0]
                for label,pair in [('exact-span',(first,last)),('first',(first,first)),('last',(last,last)),('reversed-key',(first,first-1)),('reversed-gap',(first+1,first))]:
                    actual=next(x for x in query['rangeQueries'] if x['label']==label);exact('source-defined endpoint scenario '+label,(actual['begin'],actual['end']),pair)
            for endpoint in ('before','after'):
                auto=v[endpoint]['automation'];exact('actual C type',auto['type'],query['type']);exact('actual C full point oracle',auto['points'],saved);check('typed curve nonnull',auto['raw']!=0)
                exact('range table',auto['rangeTable'],0x14159B258);exact('range GUI',auto['rangeGui'],v['guiBefore']);exact('range status',auto['rangeStatus'],0);exact('all queries retained',len(auto['ranges']),13)
                for row,case in zip(auto['ranges'],query['rangeQueries']):
                    exact('INT64 original endpoints',[row['begin'],row['end']],[case['begin'],case['end']]);exact('owned ARRAY statuses',[row[k] for k in ('invokeStatus','decodeStatus','releaseStatus')],[0,0,0]);exact('ARRAY tag',row['resultTag'],0x1415C0E50)
                    lower,upper=case['begin'],max(case['begin'],case['end']);expected=[p for p in saved if lower<=p[0]<=upper]
                    exact('exact inclusive source subset '+case['label'],row['points'],expected);r['counts']['nativeRanges']+=1;scenarios.add(case['label'])
        expected_nonempty={(g['uuid'],kind) for g in fixture['library'] for kind,c in g['parameters'].items() if c.get('points')}
        exact('all distinct nonempty source curves',seen-{(fixture['tracks'][0]['mainGroup']['uuid'],'pitchDelta')},expected_nonempty);exact('ten native steps',len(snaps),10)
        handles={};bridge_seen={}
        for row in live['calls']:
            request=row['request'];frame=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and frame.get('id')==request['id'] and 'error' not in frame);result=frame['result'];params=request['params']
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
            elif method in ('getAllPoints','getPoints'):
                check('typed bridge curve',parent[0]=='curve');saved=points(allgroups[parent[1]],parent[2]);key=parent[1:]
                if method=='getAllPoints':expected=saved;r['counts']['bridgeWholeReads']+=1
                else:
                    lower,upper=args[0],max(args);expected=[p for p in saved if lower<=p[0]<=upper];r['counts']['bridgeRanges']+=1;bridge_seen[key]=bridge_seen.get(key,0)+1
                exact('raw official bridge/file inclusive result',result,expected);continue
            else:raise AssertionError('Unexpected bridge method '+method)
            token=result['__handle__'];check('unique owned handle',token not in handles);handles[token]=value
        exact('no retained bridge owners',handles,{});exact('all curve bridge ranges',bridge_seen,{key:13 for key in seen})
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete file Note/ref projection',equal(basic,projection(fixture)));exact('clean history',[endpoint['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        exact('counts',r['counts'],{'curves':8,'sourcePoints':84,'nativeRanges':208,'bridgeRanges':104,'bridgeWholeReads':8,'freedHandles':40})
        r['status']='passed_raw_automation_ranges_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
