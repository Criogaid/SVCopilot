"""Replay raw native grid/snap reads independently from the live controller."""
import argparse,copy,json,shutil
from pathlib import Path
from extract_note_resize_ida import ROOT,BATCH
from annotate_lock_imports_ida import sha
from probe_track_removal_native import projection
from probe_track_retention import equal

def model(v):
    v=copy.deepcopy(v);v.pop('automation',None);v.pop('sessionActive',None);return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'snapCalls':0,'negativeInputs':0,'leftAdjusted':0,'rightAdjusted':0,'nontrivialResults':0},'limits':['Actual editor division8/snap enabled only; no config writes, automatic modeFF01, disabled mode, synthetic grid, resize or adjacent-note write/history coverage. Preferences observed but meaning awaits model-behavior corroboration.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);check('terminal restored controller',live['status']=='passed_note_resize_read_admission' and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:exact('retained controller input',sha(Path(x['path'])),x['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);gate=load(BATCH/'grid-static-replay-v1/report.json');check('grid identity proof',gate['status']=='passed_note_resize_grid_identity' and all(x['passed'] for x in gate['checks']));exact('held exact owner',live['identity'],owner['after']);check('PID/creation',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):exact('source/copy original bytes',sha(Path(path)),owner['fixture']['sha256'])
        snapshots={};requests={}
        for step in live['steps']:
            exact('raw request hash',sha(Path(step['request'])),step['request_sha256']);q=load(step['request']);exact('raw output hash',sha(Path(step['output'])),step['output_sha256']);v=load(step['output']);snapshots[step['label']]=v;requests[step['label']]=q
            check('native terminal/unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'));exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('GUI dispatch',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('immutable request ranges',q['ranges'],gate['ranges']);check('loaded byte gate',len(q['ranges'])==len(v['loadedByteChecks'])==64 and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('read-only complete model/current/history',model(v['before']),model(v['after']));exact('same original sample/current/history',model(v['after']),model(snapshots['baseline']['after']));exact('no history change',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);exact('only read actions',q['action'],'note-resize-read' if step['label'] in ('metadata','snaps') else 'read')
            basic=copy.deepcopy(v['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for k in ('database','localDatabase','voiceState'):ref.pop(k)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent file full model projection',equal(basic,projection(fixture)))
        exact('four native steps',list(snapshots),['baseline','metadata','snaps','preserved'])
        g=snapshots['metadata']['resizeRead'];actual=snapshots['snaps']['resizeRead'];exact('same unchanged real grid state',{k:v for k,v in actual.items() if k!='snaps'},{k:v for k,v in g.items() if k!='snaps'});exact('actual grid primary derived vtable',g['vtable'],0x1415A23C0);check('real initialized owners',g['grid']>0 and g['editor']>0 and g['preferences']>0 and g['gui']==snapshots['metadata']['guiBefore']);exact('metadata no snap calls',g['snaps'],[])
        # Independent arithmetic for observed positive fixed mode; do not import controller oracle.
        quarter=705600000;raw=g['rawDivision'];check('observed fixed enabled mode',raw==8 and g['snapEnabled']==1);check('positive scale',0<g['scale']<=1);step=quarter//raw
        while step*g['scale']<5:step*=2
        exact('native automatic division from actual scale',g['automaticDivision'],quarter//step);unit=quarter//raw;exact('native minimum',g['minimum'],unit//2);check('even positive unit for independent quotient oracle',unit>0 and unit%2==0)
        query=requests['snaps']['automationWrite'];exact('sample target',[query['track'],query['ref']],[6,1]);groupid=fixture['tracks'][query['track']]['groups'][query['ref']-1]['groupID'];source=next(x for x in fixture['library'] if x['uuid']==groupid);exact('file group identity',query['uuid'],source['uuid']);note=source['notes'][3];expected=[]
        for base in (0,note['onset'],note['onset']+note['duration']):
            for left in (False,True):
                for delta in (-unit,-unit//2,-1,0,1,unit//2,unit):expected.append({'value':base+delta,'minimum':unit//2,'base':base,'left':left})
        exact('42 file/grid-derived requests',query['snapQueries'],expected);exact('42 actual native returns',len(actual['snaps']),42)
        def nearest(value):
            q,rem=divmod(value,unit);return (q+(2*rem>=unit))*unit
        for q,v in zip(expected,actual['snaps']):
            exact('native input echoed',{k:v[k] for k in q},q);rounded=nearest(q['value']);value=rounded
            if q['left'] and q['base']-rounded<q['minimum']:value=nearest(q['value']-q['minimum']);r['counts']['leftAdjusted']+=1
            elif not q['left'] and rounded-q['base']<q['minimum']:value=nearest(q['value']+q['minimum']-1);r['counts']['rightAdjusted']+=1
            exact('native snap vs independent signed quotient oracle',v['result'],value);r['counts']['snapCalls']+=1;r['counts']['negativeInputs']+=q['value']<0;r['counts']['nontrivialResults']+=value!=q['value']
        check('both adjusted edge branches and negative inputs exercised',all(r['counts'][k]>0 for k in ('leftAdjusted','rightAdjusted','negativeInputs','nontrivialResults')));r['observations']={k:g[k] for k in ('vtable','scale','rawDivision','snapEnabled','automaticDivision','minimum','overlaplessPlacement','overlaplessResizing')};states=[]
        for row in live['calls']:
            q=row['request'];frame=json.loads(row['response']);check('raw RPC successful',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame);check('only read controller RPC',q['method'] in ('session.status','sv_get_project_info'))
            if q['method']=='session.status':states.append(frame['result'])
        check('session remained inactive and commit count unchanged',len(states)>1 and all(x==states[0] and x['active']==False for x in states));r['session_state']=states[0]
        for failed in ('read-live-v1','read-live-v2'):
            f=load(BATCH/failed/'report.json');check('failed admission preserved',f['status']=='incomplete' and not f['pending_remote_completion'] and len(f['steps'])==2 and f['failure']=="AssertionError('metadata statuses')");v=load(f['steps'][-1]['output']);exact('failed status',v['status'],-5);check('no snap result after rejected identity','snaps' not in v['resizeRead'])
            if failed=='read-live-v2':exact('diagnostic gate failure located',v['resizeRead']['failureAt'],'grid type identity');exact('rejected actual derived pointer',v['resizeRead']['vtable'],g['vtable'])
        r['status']='passed_raw_note_resize_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
