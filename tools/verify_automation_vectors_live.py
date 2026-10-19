"""Replay borrowed vector results, Lua tables, scalar reference and source oracle."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_automation_vectors_ida import ROOT,BATCH
from automation_interpolation_oracle import evaluate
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
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'curves':0,'sourcePoints':0,'vectorCalls':0,'values':0,'luaVectorCalls':0,'luaValues':0,'wireRejections':0,'freedHandles':0},
       'limits':['Normal saved cubic/forced-linear, borrowed INT64 vectors through513 elements and real Lua tables only. No cosine/working overlay/mixed nested owners/escape/huge values/per-free/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);exact('controller terminal',live['status'],'passed_automation_vectors_reads');check('closed preserved',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained inputs',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']};allgroups={**library,**{t['mainGroup']['uuid']:t['mainGroup'] for t in fixture['tracks']}}
        exact('exact owned process',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for p in (owner['fixture']['source'],owner['fixture']['copy']):exact('fixture hash',sha(p),owner['fixture']['sha256'])
        def group(ti,ri):return fixture['tracks'][ti]['mainGroup'] if ri==0 else library[fixture['tracks'][ti]['groups'][ri-1]['groupID']]
        def points(g,kind):
            flat=g['parameters'][kind]['points'];return [[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
        static=load(BATCH/'static-replay-v2/report.json');exact('static gate',static['status'],'passed_automation_vectors_static');check('static checks',all(x['passed'] for x in static['checks']))
        reference=load(ROOT/'captures/revalidation-20261018/automation-interpolation-v1/live-v2/report.json');check('same scalar identity',reference['identity']==live['identity'] and reference['creation_filetime']==live['creation_filetime'] and reference['restored'])
        scalar={}
        for step in reference['steps']:
            exact('retained scalar request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('retained scalar output hash',sha(step['output']),step['output_sha256']);v=load(step['output'])
            if 'automationWrite' in q:
                query=q['automationWrite']
                for row in v['after']['automation']['evaluations']:scalar[(query['uuid'],query['type'],row['blick'])]=[row['get']['value'],row['linear']['value']]
        seen=set();snaps=[]
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw output hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            exact('read only native action',q['action'],'read');check('native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('exact PID/GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
            exact('admitted code ranges',q['ranges'],static['ranges']);check('loaded original bytes',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole captured model/history unchanged',model(v['before']),model(v['after']));exact('whole sample preserved across all reads',model(v['after']),model(snaps[0]['after']))
            query=q.get('automationWrite');exact('read starts without caller session',v['before']['sessionActive'],False);exact('only Lua batches leave owned session for controller',v['after']['sessionActive'],bool(query))
            if not query:continue
            g=group(query['track'],query['ref']);exact('typed file UUID',query['uuid'],g['uuid']);saved=points(g,query['type']);key=(g['uuid'],query['type']);check('unique coverage',key not in seen);seen.add(key)
            r['counts']['curves']+=1;r['counts']['sourcePoints']+=len(saved)
            full=sorted(x[2] for x in scalar if x[:2]==key)
            expected_batches=[[],full[:1],full,full[::-1],[full[-1],full[0],full[-1],full[0],full[len(full)//2],full[len(full)//2]],[full[(i*7)%len(full)] for i in range(513)]]
            exact('intended batch shape/positions',[x['positions'] for x in query['vectorQueries']],expected_batches);exact('batch scenario labels',[x['label'] for x in query['vectorQueries']],['empty','singleton','all','reverse','duplicates','large513'])
            exact('source mode',query['interpolation'],g['parameters'][query['type']]['mode'])
            exact('two native Lua evidence files',len(step['lua']),2)
            for endpoint,lua_ref in zip(('before','after'),step['lua']):
                auto=v[endpoint]['automation'];exact('actual C full point file oracle',auto['points'],saved);exact('file/native mode',[auto['mode'],auto['interpolationMethod']],[2,'cubic'])
                exact('native statuses',[auto[k] for k in ('methodInvokeStatus','methodReleaseStatus','evaluationStatus','vectorLuaStatus')],[0,0,0,0]);exact('real owned mode String',auto['methodTag'],0x1415C3A50)
                exact('normal tree counts',[auto['baseCount'],auto['workingCount']],[len(saved),0]);exact('no repeated scalar calls',auto['evaluations'],[]);exact('all vector batches captured',len(auto['vectors']),6)
                for bi,(batch,positions) in enumerate(zip(auto['vectors'],expected_batches)):
                    exact('ARRAY admission and exact count',[batch['batch'],batch['count'],batch['arrayAdmission']],[bi,len(positions),True])
                    for mi,(method,mode) in enumerate((('get','cubic'),('linear','linear'))):
                        item=batch[method];exact('owned ARRAY result statuses',[item[k] for k in ('invokeStatus','status','releaseStatus','tag')],[0,0,0,0x1415C0E50]);exact('borrowed storage unchanged',item['inputStable'],True);exact('output owner independent',item['outputDistinct'],True)
                        expected=[evaluate(saved,x,mode) for x in positions];exact('vector exact file-only result',item['values'],expected);exact('native IEEE value including zero sign',[float(x).hex() for x in item['values']],[float(x).hex() for x in expected]);exact('retained scalar order/duplicates',item['values'],[scalar[(query['uuid'],query['type'],x)][mi] for x in positions]);r['counts']['vectorCalls']+=1;r['counts']['values']+=len(expected)
                path=Path(auto['vectorLuaOutput']);exact('Lua output path',str(path),lua_ref['path']);exact('raw TSV hash',sha(path),lua_ref['sha256']);r['inputs'].append({'path':str(path),'sha256':sha(path)});lines=path.read_text(encoding='utf-8').splitlines();cursor=0
                check('actual Lua table source captured','local batches=' in auto['vectorLuaSource'] and 'a:get(x)' in auto['vectorLuaSource'] and 'a:getLinear(x)' in auto['vectorLuaSource'])
                for bi,positions in enumerate(expected_batches,1):
                    for method,mode in (('get','cubic'),('getLinear','linear')):
                        exact('Lua table shape',lines[cursor].split('\t'),['V',str(bi),method,str(len(positions))]);cursor+=1;r['counts']['luaVectorCalls']+=1
                        for i,blick in enumerate(positions,1):
                            cells=lines[cursor].split('\t');cursor+=1;exact('Lua exact index/order/input',cells[:5],['N',str(bi),method,str(i),str(blick)]);expected=evaluate(saved,blick,mode);exact('Lua exact file-only value',float(cells[5]),expected);exact('Lua IEEE value including zero sign',float(cells[5]).hex(),float(expected).hex());r['counts']['luaValues']+=1
                exact('no unverified trailing Lua rows',cursor,len(lines))
        expected_nonempty={(g['uuid'],kind) for g in fixture['library'] for kind,c in g['parameters'].items() if c.get('points')}
        exact('all distinct nonempty source curves',seen-{(fixture['tracks'][0]['mainGroup']['uuid'],'pitchDelta')},expected_nonempty);exact('ten native steps',len(snaps),10)
        handles={};session_states=[];session_finishes=[]
        for row in live['calls']:
            request=row['request'];frame=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and frame.get('id')==request['id']);params=request['params']
            if 'error' in frame:
                exact('bridge nested ARRAY rejection code',frame['error']['code'],-32602);exact('rejected method','bridge.call',request['method']);check('only expected ARRAY args rejected',params['method'] in ('get','getLinear') and len(params['args'])==1 and isinstance(params['args'][0],list));check('known curve handle rejected at wire',handles[params['handle']][0]=='curve');r['counts']['wireRejections']+=1;continue
            result=frame['result']
            if request['method']=='session.status':session_states.append(result)
            if request['method']=='session.finish':session_finishes.append(result)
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
            else:raise AssertionError('Unexpected bridge method '+method)
            token=result['__handle__'];check('unique owned handle',token not in handles);handles[token]=value
        exact('no retained bridge owners',handles,{})
        exact('eight owned Lua session completions',session_finishes,[{'ok':True,'commits':x} for x in range(34,42)])
        exact('initial inactive session',session_states[0],{'active':False,'commits':33});exact('final inactive session',session_states[-1],{'active':False,'commits':41})
        exact('each curve session observed active once',[x['commits'] for x in session_states if x['active']],list(range(33,41)))
        check('completion count monotonic and bounded',all(33<=x['commits']<=41 for x in session_states) and all(a['commits']<=b['commits'] for a,b in zip(session_states,session_states[1:])))
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete file Note/ref projection',equal(basic,projection(fixture)));exact('clean history',[endpoint['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        exact('counts',r['counts'],{'curves':8,'sourcePoints':84,'vectorCalls':192,'values':20648,'luaVectorCalls':192,'luaValues':20648,'wireRejections':32,'freedHandles':40})
        r['status']='passed_raw_automation_vectors_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
