"""Replay owning clone generations and base-only transient semantics from source."""
import argparse,copy,json,shutil
from pathlib import Path
from annotate_lock_imports_ida import sha
from automation_interpolation_oracle import evaluate,f32
from extract_automation_clone_ida import ROOT,BATCH
from probe_track_removal_native import projection
from probe_track_retention import equal

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);mode=p.add_mutually_exclusive_group();mode.add_argument('--first',action='store_true');mode.add_argument('--transient',action='store_true');mode.add_argument('--failed-first',action='store_true');a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','inputs':[],'checks':[],'counts':{'curves':0,'phases':0,'cloneOperations':0,'clones':0,'sourceStates':0,'clonePointRecords':0,'sourcePointRecords':0,'scalarValues':0,'emptyCloneWorkingSource':0,'differentScalarValues':0},'limits':['Two owned generations per GUI clone operation; source-backed normal curves or two real staged curves. No mutation of clones, bridge clone, invalid receiver/arity, per-free trace, complete allocation/lifetime/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    def model(v):v=copy.deepcopy(v);v.pop('sessionActive',None);v.pop('automation',None);return v
    try:
        live=load(a.live)
        if a.failed_first:check('known controller-only pointer comparison failure',live['status']=='incomplete' and not live['pending_remote_completion'] and live['failure']=="AssertionError('stable captured Automation reads')")
        else:check('closed restored native controller',live['status']==('passed_automation_clone_transient_reads' if a.transient else 'passed_automation_clone_reads') and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:check('retained controller input',sha(Path(x['path']))==x['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);library={x['uuid']:x for x in fixture['library']};exact('exact owner',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for name in ('source','copy'):check('original fixture bytes',sha(Path(owner['fixture'][name]))==owner['fixture']['sha256'])
        static=load(BATCH/'static-replay-v2/report.json');check('independent static gate',static['status']=='passed_automation_clone_static' and all(x['passed'] for x in static['checks']))
        defs=load(ROOT/'captures/revalidation-20261018/automation-setters-v1/definitions-live-v1/report.json');check('independent original keyed definitions',defs['status']=='passed_sample_definition_reads' and all(x['passed'] for x in defs['checks']) and len(defs['definitions'])==11);definitions={x['typeName']:x for x in defs['definitions']}
        for name in ('automation_interpolation_oracle.py','verify_automation_clone_transient_base.py'):r['inputs'].append({'path':str(ROOT/'tools'/name),'sha256':sha(ROOT/'tools'/name)})
        if a.transient:
            base=load(BATCH/'transient-base-replay-v1/report.json');check('standard transient phases independently verified',base['status']=='passed_raw_automation_clone_transient_base' and all(x['passed'] for x in base['checks']))
            for x in base['inputs']:check('retained transient phase proof',sha(Path(x['path']))==x['sha256'])
        snapshots=[];observed=[]
        def state(row,trees,query,visible,logical,gui,clone=False):
            definition=definitions[query['type']];check('typed actual Automation',row['raw']>0 and row['typed']==row['raw'] and row['vtable']>0);exact('canonical ID/mode vs original definition/file',[row['canonicalTypeId'],row['canonicalMode'],row['type']],[definition['id'],{'linear':0,'cosine':1,'cubic':2}[query['_mode']],query['type']]);exact('four raw trees vs independent source',row['trees'],trees);exact('actual C visible points',row['sdkPoints'],visible)
            exact('official owned ARRAY status',[row['official'][k] for k in ('invokeStatus','decodeStatus','releaseStatus','tag')],[0,0,0,0x1415C0E50]);exact('official visible points',row['official']['points'],visible);exact('raw tree headers count',[x['count'] for x in row['headers']],[len(trees[k]) for k in ('base','selected','original','working')]);check('valid header/root relation',all(x['head']>0 and x['root']>0 and ((x['root']==x['head'])==(x['count']==0)) for x in row['headers']))
            exact('raw evaluation counts',[row['baseCount'],row['workingCount']],[len(trees['base']),len(trees['working'])]);exact('mode String and source default',[row['interpolationMethod'],row['definitionDefault']],[query['_mode'],definition['defaultValue']]);exact('owned mode getter/evaluation statuses',[row[k] for k in ('methodInvokeStatus','methodReleaseStatus','methodTag','evaluationStatus','evaluationGui')],[0,0,0x1415C3A50,0,gui]);exact('all source-defined scalar queries',[x['blick'] for x in row['evaluations']],query['evaluationQueries'])
            for x in row['evaluations']:
                for key,method in (('get',query['_mode']),('linear','linear')):
                    v=x[key];exact('owned scalar DOUBLE statuses',[v[k] for k in ('invokeStatus','releaseStatus','tag')],[0,0,0x1415C1000]);expected=evaluate(logical,x['blick'],method,definition['defaultValue']);exact('source-only scalar including signed zero',float(v['value']).hex(),float(expected).hex());r['counts']['scalarValues']+=1
            r['counts']['clonePointRecords' if clone else 'sourcePointRecords']+=len(visible)
        def operation(op,trees,query,gui):
            exact('successful GUI clone operation',[op['status'],op['gui']],[0,gui]);exact('two generations held/read',len(op['copies']),2);before=op['sourceBefore'];after=op['sourceAfter'];visible=sorted(trees['base']+trees['selected']) if trees['base'] else [];logical=trees['working'] if trees['working'] else trees['base'];state(before,trees,query,visible,logical,gui);state(after,trees,query,visible,logical,gui);exact('source stable after all owning releases',after,before);r['counts']['sourceStates']+=2
            seen={before['raw']};heads={x['head'] for x in before['headers']};check('source owns distinct tree sentinels',len(heads)==4)
            for generation,row in enumerate(op['copies'],1):
                exact('actual clone invocation/result cleanup',[row[k] for k in ('generation','table','gui','invokeStatus','tag','releaseStatus','releasedTag','releasedValue')],[generation,0x141598D88,gui,0,0x1415C38B0,0,0,0]);check('distinct detached live clone',row['raw'] not in seen and row['wrapper']>0 and row['provider']==0);seen.add(row['raw']);exact('same typed Automation primary table',row['vtable'],before['vtable']);newheads={x['head'] for x in row['headers']};check('independent native tree sentinels',len(newheads)==4 and not(newheads&heads));heads.update(newheads)
                clone_trees={'base':trees['base'],'selected':[],'original':[],'working':[]};state(row,clone_trees,query,trees['base'],trees['base'],gui,True)
                if trees['base']:check('nonempty clone root not shared with source',row['headers'][0]['root']!=before['headers'][0]['root'])
                if not trees['base'] and trees['working']:r['counts']['emptyCloneWorkingSource']+=1
                for x,y in zip(row['evaluations'],before['evaluations']):r['counts']['differentScalarValues']+=sum(float(x[k]['value']).hex()!=float(y[k]['value']).hex() for k in ('get','linear'))
                r['counts']['clones']+=1
            r['counts']['cloneOperations']+=1
        for step in live['steps']:
            check('native terminal and unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'));check('request retained',sha(Path(step['request']))==step['request_sha256']);q=load(step['request']);check('native output retained',sha(Path(step['output']))==step['output_sha256']);v=load(step['output']);snapshots.append(v);exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('GUI snapshot',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('exact requested original ranges',q['ranges'],static['ranges']);check('loaded original bytes',len(v['loadedByteChecks'])==len(q['ranges'])==56 and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            before=model(v['before']);after=model(v['after'])
            if a.transient and q['action']=='automation-transient':before.pop('history');after.pop('history')
            exact('whole model retained; edit history checked by phase proof',before,after);query=q.get('automationWrite')
            if not query:continue
            check('clone explicitly requested',query['cloneRead'] is True);ri=query['ref'];g=library[fixture['tracks'][query['track']]['groups'][ri-1]['groupID']] if ri else fixture['tracks'][query['track']]['mainGroup'];exact('source UUID',query['uuid'],g['uuid']);curve=g['parameters'][query['type']];flat=curve['points'];points=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)];query={**query,'_mode':curve['mode']};normal={'base':points,'selected':[],'original':[],'working':[]};observed.append((query['uuid'],query['type']))
            for endpoint in ('before','after'):operation(v[endpoint]['automation']['clone'],normal,query,v['guiBefore'])
            if a.transient:
                exact('only verified transient action',q['action'],'automation-transient');selected=[x for x in points if x[0] in query['selectedKeys']];rest=[x for x in points if x[0] not in query['selectedKeys']]
                for phase in v['transient']['phases']:
                    name=phase['phase'];active=name in ('staged','shifted1','shifted2');sh=query['shifts'][0 if name=='shifted1' else 1];moved=sorted([[b+sh['time'],f32(value+f32(sh['value']))] for b,value in selected]);logical=sorted(rest+moved) if name in ('shifted1','shifted2','committed','redo') else points;trees={'base':rest if active else logical,'selected':(selected if name=='staged' else moved) if active else [],'original':selected if active else [],'working':logical if active else []};operation(phase['automation']['clone'],trees,query,v['guiBefore']);r['counts']['phases']+=1
            else:exact('read-only action',q['action'],'read');exact('only clone allocation varies',{k:x for k,x in v['before']['automation'].items() if k!='clone'},{k:x for k,x in v['after']['automation'].items() if k!='clone'})
        r['counts']['curves']=len(observed);wanted=2 if a.transient else 1 if a.first or a.failed_first else 8;exact('source curve cases',len(observed),wanted);check('normal source targets distinct',a.transient or len(set(observed))==len(observed));exact('native steps',len(snapshots),6 if a.transient else 2 if a.failed_first else wanted+2);exact('final whole model/current/history restored',model(snapshots[-1]['after']),model(snapshots[0]['after']))
        for endpoint in (snapshots[0]['after'],snapshots[-1]['after']):
            basic=copy.deepcopy(endpoint['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete sample projection',equal(basic,projection(fixture)));exact('clean final history',[endpoint['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        if a.transient:exact('all-selected base-only empty clone observations',r['counts']['emptyCloneWorkingSource'],6);check('actual temporary scalar differences',r['counts']['differentScalarValues']>0)
        check('exact clone operation count',r['counts']['clones']==(40 if a.transient else wanted*4));r['status']='passed_raw_automation_clone_failed_first_state' if a.failed_first else 'passed_raw_automation_clone_transient' if a.transient else 'passed_raw_automation_clone_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
