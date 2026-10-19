"""Independently replay native selection arrays, BOOLs and source expectations."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_selection_reads_ida import ROOT,BATCH
from probe_track_removal_native import projection
from probe_track_retention import equal
from revalidate_sample_reads import sha as _sha

def sha(p):return _sha(Path(p))
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def model(v,history=False):
    v=copy.deepcopy(v)
    for key in ('sessionActive','automation'):v.pop(key,None)
    if not history:v.pop('history',None)
    return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'phases':0,'methodCalls':0,'nonemptyNoteArrays':0,'nonemptyPointArrays':0,'unfinishedTrue':0},'limits':['Positive Note/current-group and existing int64 keys; no arbitrary coercion/validation, Note/pitch pending, full GUI edit controller or individual free tracing.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);check('closed terminal live evidence',live['status']=='passed_selection_reads_live' and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained live input',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);exact('exact owner',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):exact('unchanged source/copy',sha(path),owner['fixture']['sha256'])
        gate=load(BATCH/'static-replay-v1/report.json');check('static gate',gate['status']=='passed_selection_reads_static' and all(x['passed'] for x in gate['checks']))
        snaps=[];matrix=None
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw response hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            check('native terminal/unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('worker/GUI boundary',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('immutable gate requested',q['ranges'],gate['ranges']);check('all loaded bytes match',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole model/current unchanged',model(v['before']),model(v['after']));exact('same original sample',model(v['after']),model(snaps[0]['after']))
            if q['action']=='selection-reads':check('only one matrix',matrix is None);matrix=(v,q)
            else:exact('read only other steps',q['action'],'read');exact('read history unchanged',model(v['before'],True),model(v['after'],True))
        exact('three native steps',len(snaps),3);check('one matrix found',matrix is not None);v,q=matrix;query=q['automationWrite'];check('extra library ref',query['ref']>0)
        groupid=fixture['tracks'][query['track']]['groups'][query['ref']-1]['groupID'];g=next(g for g in fixture['library'] if g['uuid']==groupid);exact('file group UUID',query['uuid'],g['uuid']);exact('target source case',[query['track'],query['ref'],query['type']],[6,1,'mouthOpening']);exact('12 actual source notes',len(g['notes']),12)
        flat=g['parameters'][query['type']]['points'];points=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)];exact('four actual source points',len(points),4);keys=[p[0] for p in points];two=[keys[0],keys[3]]
        s=v['selection'];gui=v['guiBefore'];exact('selection embedded object',s['selectionRaw'],s['editor']+0xC8);exact('OBJECT tag/vtable',[s['selectionTag'],s['selectionVtable']],[0x1415C38B0,0x14159D2A8]);exact('selection callback GUI',s['gui'],gui);check('navigation target differs and restored',s['targetRef']!=s['previousRef'] and s['navigationRestored'] and s['restoreNavigationStatus']==0);exact('native owner released',s['selectionReleaseStatus'],0);exact('borrowed stage header unchanged',s['borrowedStageStable'],True);exact('actual no-shift undo',s['noShiftUndo'],True);exact('no action left applied',s['appliedAfterCleanup'],False)
        notes_by_phase=[[],[0],[0,2],[0,2],[2],[],[],[],[],[],[],[],[],[0],[]]
        names=['empty','note0','notes02','notesDuplicate','note2','notesCleared','points2','pointsDuplicate','pointsPending','pointsCommitted','pointsUndo','points4','points3','mixed','cleared'];exact('all intended phase records',[p['phase'] for p in s['phases']],names)
        calls=s['calls'];pointops=[c for c in calls if c['method'].split('.')[-1] in ('selectPoints','unselectPoints')];exact('four ARRAY operations',len(pointops),4);exact('first two selections from file',[c['inputKeys'] for c in pointops[:2]],[two,two]);exact('last removal first file key',pointops[3]['inputKeys'],keys[:1]);check('third selection source-defined',pointops[2]['inputKeys'] in (keys,keys[1:3]));full=pointops[2]['inputKeys']==keys;third=pointops[2]['inputKeys'];after_remove=[k for k in third if k!=keys[0]]
        points_by_phase=[[],[],[],[],[],[],two,two,two,[],[],third,after_remove,after_remove,[]]
        for i,phase in enumerate(s['phases']):
            name=phase['phase'];exact('phase GUI',phase['gui'],gui);exact('live weak ref current target',phase['boundRef'],s['targetRef']);check('live weak token alive',phase['weakTokenAlive']!=0)
            exact('official selected Note indices',[n['index'] for n in phase['notes']],notes_by_phase[i]);exact('official selected Blick keys',phase['points'],points_by_phase[i]);exact('official Note/content/pending BOOLs',[phase[k] for k in ('hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits')],[bool(notes_by_phase[i]),bool(notes_by_phase[i] or points_by_phase[i]),name=='pointsPending'])
            for n in phase['notes']:
                source=g['notes'][n['index']];check('official wrapper equals canonical actual Note',n['raw']==n['canonical'] and n['raw']>0)
                for k in ('pitch','onset','duration','lyrics'):exact('actual C Note data vs untouched file '+k,n[k],source[k])
            for label in ('setsBeforeGetter','setsAfterGetter'):
                sets=phase[label];check('bounded current point set container',0<len(sets)<=128);check('unique ParamIDs',len({(x['type'],x['suffix']) for x in sets})==len(sets));target=[x for x in sets if x['type']==8 and x['suffix']==''];exact('one target point set',len(target),1);exact('canonical native key list',target[0]['keys'],points_by_phase[i]);check('other point selections empty',all(not x['keys'] for x in sets if x is not target[0]))
            exact('getter kept this already-existing set list',phase['setsBeforeGetter'],phase['setsAfterGetter'])
            active=name=='pointsPending';selected=[p for p in points if p[0] in two];rest=[p for p in points if p[0] not in two];expected={'base':rest if active else points,'selected':selected if active else [],'original':selected if active else [],'working':points if active else []};exact('four native trees vs original file',phase['trees'],expected)
            history=[0,0,False] if i<=8 else [1,1,True] if name=='pointsCommitted' else [1,0,False];exact('real history no-shift commit and undo',[phase['history'][k] for k in ('count','cursor','stampMismatch')],history)
            r['counts']['phases']+=1;r['counts']['nonemptyNoteArrays']+=bool(phase['notes']);r['counts']['nonemptyPointArrays']+=bool(phase['points']);r['counts']['unfinishedTrue']+=phase['hasUnfinishedEdits']
        tags={'getSelectedNotes':0x1415C0E50,'getSelectedPoints':0x1415C0E50,'selectNote':0x1415C0CC0,'selectPoints':0x1415C0CC0,'unselectPoints':0x1415C0CC0}
        for c in calls:
            method=c['method'].split('.')[-1];exact('real method status',[c['invokeStatus'],c['releaseStatus'],c['gui']],[0,0,gui]);exact('typed native result tag',c['tag'],tags.get(method,0x1415C3930))
            if method in ('unselectNote','clearNotes','clearAll'):exact('BOOL says no edit committed although selection changed',c['value'],False)
            if method in ('selectPoints','unselectPoints'):check('real borrowed ARRAY admission and storage stable',c['arrayAdmission'] and c['inputStable'])
            r['counts']['methodCalls']+=1
        exact('89 actual selection method calls',len(calls),89);exact('15phase getter calls',sum(c['method'].endswith('.getSelectedNotes') or c['method'].endswith('.getSelectedPoints') for c in calls),30);exact('source-derived Note operation sequence',[(c['method'].split('.')[-1],c['noteIndex']) for c in calls if 'noteIndex' in c],[('selectNote',0),('selectNote',2),('selectNote',0),('unselectNote',0),('selectNote',0)])
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('complete independent sample projection',equal(basic,projection(fixture)))
        exact('full model/current/history restored',model(snaps[-1]['after'],True),model(snaps[0]['after'],True));opens=[];states=[]
        for row in live['calls']:
            q=row['request'];frame=json.loads(row['response']);check('raw successful RPC',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame);check('only expected native controller methods',q['method'] in ('ui.open_project','sv_get_project_info','session.status','session.finish'))
            if q['method']=='ui.open_project':opens.append(q['params']['path'])
            if q['method']=='session.status':states.append(frame['result'])
        exact('one native sample reopen',opens,[Path(owner['fixture']['copy']).as_posix()]);exact('final session inactive',states[-1]['active'],False);r['session_states']={'initial':states[0],'final':states[-1]};r['complete_point_removal_case']=full;r['status']='passed_raw_selection_reads' if full else 'passed_partial_raw_selection_reads'
        if not full:r['coverage_gap']='First live helper labels points4/points3 were intentions; commit notification cleared old keys. Actual third selection and missing-key removal left two points. Rebuild all four to cover successful 4->3 removal.'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
