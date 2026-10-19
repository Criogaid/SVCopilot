"""Replay signed move origin bounds, pitch endpoints, neighbour trims and snapshots."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from note_move_boundary_cases import ROOT,BATCH,PRIOR,cases
from verify_selection_reads_live import model,sha
from probe_track_retention import equal
from probe_track_removal_native import projection
from note_move_boundary_oracle import state

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument("--admission",action="store_true");p.add_argument("--first",action="store_true");a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'cases':0,'phases':0,'methodCalls':0,'moveCalls':0,'noteRecords':0,'officialNoteValues':0,'sdkNoteValues':0,'activeClones':0,'unfinishedTrue':0,'divergentOnsetReads':0,'divergentDurationReads':0,'adjacentPhases':0,'aliasCNoteRecords':0,'aliasCValues':0,'negativeCanonicalNotes':0,'negativeVisibleNotes':0,'offsetSensitiveTimes':0,'preparedZeroDurations':0,'zeroOriginalCopies':0,'divergentPitchReads':0,'pitchEndpoints':0,'originClamps':0,'floorNotes':0},'limits':['Flag0 original-relative move and placement1; real Ref origin bound, valid pitch endpoints only. Full UI events, disabled settings/per-free/render/audio unproved.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        oracle=ROOT/'tools/note_move_boundary_oracle.py';r['inputs'].append({'path':str(oracle),'sha256':sha(oracle)})
        for dependency in ('note_move_boundary_cases.py','note_prepare_clear_cases.py'):r['inputs'].append({'path':str(ROOT/'tools'/dependency),'sha256':sha(ROOT/'tools'/dependency)})
        live=load(a.live);check('terminal restored native controller',live['status']==('passed_note_move_boundaries_admission' if a.admission else 'passed_note_move_boundaries_live') and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:exact('retained controller input',sha(x['path']),x['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);exact('exact native owner',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):exact('source/copy unchanged',sha(path),owner['fixture']['sha256'])
        gate=load(BATCH/'static-replay-v2/report.json');check('original static admission',gate['status']=='passed_note_move_boundaries_static' and all(x['passed'] for x in gate['checks']));read=load(PRIOR/'read-replay-v1/report.json');check('independent read prerequisite',read['status']=='passed_raw_note_resize_reads' and all(x['passed'] for x in read['checks']));snaps=[];actual_cases=[]
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw output hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            check('native terminal and DLL unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'));exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('GUI dispatch',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);exact('immutable gates requested',q['ranges'],gate['ranges']);check('all loaded original bytes',len(v['loadedByteChecks'])==len(q['ranges'])==64 and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('full model/current restored inside native action',model(v['before']),model(v['after']));exact('same sample model/current',model(v['after']),model(snaps[0]['after']))
            if q['action']=='read':exact('read unchanged including history',model(v['before'],True),model(v['after'],True));exact('clean restored history',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);continue
            exact('only move action',q['action'],'note-move-boundaries');query=q['automationWrite'];expected_case=next(x for x in cases(fixture,a.admission,a.first) if x['label']==step['label']);exact('source-defined complete request',query,{**{k:value for k,value in expected_case.items() if k!='label'},'admissionOnly':a.admission});ref=fixture['tracks'][query['track']]['groups'][query['ref']-1];g=next(x for x in fixture['library'] if x['uuid']==ref['groupID']);exact('source group UUID',query['uuid'],g['uuid']);source=[{k:n[k] for k in ('pitch','onset','duration')} for n in g['notes']];exact('actual source Note count',len(source),query['expectedNotes'])
            chosen=query['noteIndices'];deltas=query['moveDeltas'];pitch_deltas=query['pitchDeltas'];left=deltas[0]<0;s=v['noteMove'];gui=v['guiBefore'];actual_cases.append(expected_case);grid=s['gridBefore'];exact('grid/config unchanged',s['gridAfter'],grid)
            for k,value in read['observations'].items():exact('same independently admitted grid '+k,grid[k],value)
            exact('actual C Ref offset from file',s['referenceOffset'],ref['blickOffset']);exact('selection identity',[s['selectionTag'],s['selectionRaw'],s['selectionVtable']],[0x1415C38B0,s['editor']+0xC8,0x14159D2A8]);exact('selection GUI',s['gui'],gui);check('navigation restored',s['navigationRestored'] and s['restoreNavigationStatus']==0 and s['previousRef']!=s['targetRef']);exact('no applied edit after cleanup',s['appliedAfterCleanup'],False);check('history only when requested',not any(k in s for k in ('undo1','redo','undo2')) if a.admission else all(s[k] for k in ('undo1','redo','undo2')));exact('true selection owner cleanup',s['selectionReleaseStatus'],0)
            records=s['references'];exact('all source aliases read',len(records),len(query['referenceAliases']));target=None
            for observed,alias in zip(records,query['referenceAliases']):
                alias_ref=fixture['tracks'][alias['track']]['groups'][alias['ref']-1];exact('source alias location',[observed['track'],observed['ref']],[alias['track'],alias['ref']]);check('true nonzero Ref/group owners',observed['raw']>0 and observed['group']>0);exact('shared source UUID',observed['uuid'],g['uuid']);exact('official and C signed64 Ref offset vs file',[observed['offsetOfficial'],observed['offsetC']],[alias_ref['blickOffset']]*2)
                if alias['track']==query['track'] and alias['ref']==query['ref']:target=observed
            check('target Ref in original aliases',target is not None);exact('actual fifth pointer identity',target['raw'],s['targetRef']);check('all aliases share one actual group',all(x['group']==target['group'] for x in records));check('actual source offset domain',ref['blickOffset']>=0)
            if not a.admission:exact('actual prepare flag used',s['prepareFlagUsed'],0);exact('normal cleanup not normalization fallback',s['normalizedCleanup'],False)
            if a.admission:first=second=source;adj1=adj2=None;delta1=delta2=0
            else:first,adj1,delta1=state(source,chosen,deltas[0],pitch_deltas[0],ref['blickOffset']);second,adj2,delta2=state(source,chosen,deltas[1],pitch_deltas[1],ref['blickOffset'],adj1,first)
            zero1,zero_adj,_=state(source,chosen,deltas[0],pitch_deltas[0],0);zero2,_,_=state(source,chosen,deltas[1],pitch_deltas[1],0,zero_adj,zero1)
            flat=g['parameters'][query['type']]['points'];points=[[flat[i],struct.unpack('<f',struct.pack('<f',flat[i+1]))[0]] for i in range(0,len(flat),2)]
            expected_names=['selected'] if a.admission else ['selected','prepared','moved1','moved2','committed','undo','redo','restored'];exact('actual phases',[x['phase'] for x in s['phases']],expected_names);clones={};original_storage=None
            for phase in s['phases']:
                name=phase['phase'];active=name in ('prepared','moved1','moved2');adj=adj1 if name=='moved1' else adj2 if name=='moved2' else None;canonical=first if name=='moved1' else second if name in ('moved2','committed','redo') else source;visible=canonical if name in ('committed','redo') else source;pending=set(chosen)|({adj} if adj is not None else set()) if active else set()
                exact('phase GUI/current',[phase['gui'],phase['boundRef']],[gui,s['targetRef']]);check('weak Ref alive',phase['weakTokenAlive']!=0);exact('actual pending group/child/track',[phase[k] for k in ('notesPending','controlsPending','trackPending')],[len(pending),0,0]);expected_adj=[0,0]
                if adj is not None:expected_adj[0 if left else 1]=phase['allNotes'][adj]['raw'];r['counts']['adjacentPhases']+=1
                exact('native adjacent pointers match file-derived neighbour',[phase['adjacentLeft'],phase['adjacentRight']],expected_adj);exact('official selected/content/unfinished BOOLs',[phase[k] for k in ('hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits')],[True,True,active]);r['counts']['unfinishedTrue']+=active;exact('source-defined selection',[x['index'] for x in phase['notes']],chosen);exact('no Automation selected keys',phase['points'],[])
                for n in phase['notes']:
                    check('actual official wrapper vs live Note',n['raw']==n['canonical'] and n['raw']>0)
                    for k in ('pitch','onset','duration'):exact('selected actual C visibility '+k,n[k],visible[n['index']][k])
                    exact('selected lyrics preserved',n['lyrics'],g['notes'][n['index']]['lyrics'])
                exact('all source actual Notes',len(phase['allNotes']),len(source))
                for i,n in enumerate(phase['allNotes']):
                    exact('actual Note index',n['index'],i);exact('canonical vs independent file/pixel/snap oracle',n['canonical'],canonical[i]);exact('official vs independent snapshot visibility',n['official'],visible[i]);exact('actual C vs independent snapshot visibility',n['sdk'],visible[i]);snapshot=i in pending;exact('time snapshot active',n['timeActive'],int(snapshot));exact('clone active',n['clone']!=0,snapshot)
                    if snapshot:
                        check('clone distinct from live Note',n['clone']!=n['raw']);exact('typed clone ownership',n['cloneTyped'],n['clone']);exact('saved file times',[n['savedOnset'],n['savedDuration']],[source[i]['onset'],source[i]['duration']]);exact('clone from original file',n['cloneCanonical'],source[i])
                        if i in clones:exact('same clone through live move',n['clone'],clones[i])
                        else:clones[i]=n['clone']
                        r['counts']['activeClones']+=1
                    if name=='prepared':r['counts']['preparedZeroDurations']+=n['canonical']['duration']==0
                    r['counts']['divergentPitchReads']+=n['canonical']['pitch']!=n['sdk']['pitch'];r['counts']['pitchEndpoints']+=n['canonical']['pitch'] in (0,127);r['counts']['floorNotes']+=n['canonical']['duration']==44100000
                    r['counts']['negativeCanonicalNotes']+=n['canonical']['onset']<0;r['counts']['negativeVisibleNotes']+=n['sdk']['onset']<0
                    if name in ('moved1','moved2'):r['counts']['offsetSensitiveTimes']+=sum(n['canonical'][key]!=(zero1 if name=='moved1' else zero2)[i][key] for key in ('onset','duration'))
                    r['counts']['noteRecords']+=1;r['counts']['officialNoteValues']+=3;r['counts']['sdkNoteValues']+=3;r['counts']['divergentOnsetReads']+=n['canonical']['onset']!=n['sdk']['onset'];r['counts']['divergentDurationReads']+=n['canonical']['duration']!=n['sdk']['duration']
                originals=phase['originalNotes']
                if name=='selected':check('inactive originals cache bounded',len(originals)<=128)
                else:
                    exact('prepared originals count',len(originals),len(chosen));exact('originals preserved through move/commit/history',[x['canonical'] for x in originals],[source[i] for i in chosen])
                    r['counts']['zeroOriginalCopies']+=sum(x['canonical']['duration']==0 for x in originals)
                    if name=='prepared':original_storage=phase['originalStorage']
                    else:exact('same originals storage',phase['originalStorage'],original_storage)
                    for j,n in enumerate(originals):exact('original copy312Bstride',n['raw'],original_storage+312*j);check('original separate from live/clone',n['raw'] not in {x['raw'] for x in phase['allNotes']}|{x['clone'] for x in phase['allNotes'] if x['clone']})
                exact('all live alias phase records',len(phase['aliases']),len(records))
                for alias,observed in zip(phase['aliases'],records):
                    exact('same alias Ref/group/offset',[alias['reference'],alias['group'],alias['offset']],[observed['raw'],observed['group'],observed['offsetC']]);exact('all alias Notes read',len(alias['notes']),len(source))
                    for i,n in enumerate(alias['notes']):exact('same shared Note pointer',n['raw'],phase['allNotes'][i]['raw']);exact('actual alias C values vs source/snapshot oracle',{k:n[k] for k in ('pitch','onset','duration')},visible[i]);r['counts']['aliasCNoteRecords']+=1;r['counts']['aliasCValues']+=3
                exact('Automation unchanged',phase['trees'],{'base':points,'selected':[],'original':[],'working':[]})
                for key in ('setsBeforeGetter','setsAfterGetter'):check('point selections empty',all(not x['keys'] for x in phase[key]))
                history=[0,0,False] if name in ('selected','prepared','moved1','moved2') else [1,1,True] if name in ('committed','redo') else [1,0,False];exact('native transaction count/cursor/stamp',[phase['history'][k] for k in ('count','cursor','stampMismatch')],history);r['counts']['phases']+=1
            exact('native move call count',len(s.get('moveCalls',[])),0 if a.admission else 2)
            for op,dt,dp in zip(s.get('moveCalls',[]),deltas,pitch_deltas):exact('real receiver/Ref/fifth and signed time/pitch',[op[k] for k in ('receiver','reference','delta','pitchDelta','reserved','gui')],[s['selectionRaw']+0x38,s['targetRef'],dt,dp,0,gui]);r['counts']['moveCalls']+=1
            if not a.admission:r['counts']['originClamps']+=(delta1!=deltas[0])+(delta2!=deltas[1])
            note_calls={k:0 for k in ('Note.getPitch','Note.getOnset','Note.getDuration')}
            for call in s['calls']:
                method=call['method'];exact('actual native result status/cleanup/GUI',[call['invokeStatus'],call['releaseStatus'],call['gui']],[0,0,gui]);tag=0x1415C0F80 if method=='Note.getPitch' else 0x1415C39B0 if method in ('Note.getOnset','Note.getDuration','NoteGroupReference.getTimeOffset') else 0x1415C0CC0 if method.endswith('.selectNote') else 0x1415C0E50 if method.split('.')[-1] in ('getSelectedNotes','getSelectedPoints') else 0x1415C3930;exact('actual result tag',call['tag'],tag)
                if method in note_calls:note_calls[method]+=1
                r['counts']['methodCalls']+=1
            exact('official getters per case',note_calls,{k:len(source)*(1 if a.admission else 8) for k in note_calls});exact('full method records per case',len(s['calls']),(1 if a.admission else 8)*(5+3*len(source))+4+len(chosen)+len(records));r['counts']['cases']+=1
        exact('source cases actually exercised',actual_cases,cases(fixture,a.admission,a.first));exact('requested source cases',actual_cases,live['cases']);exact('baseline/preserved plus case steps',len(snaps),2+(1 if a.admission else 2)*len(actual_cases));exact('complete sample/current/history finally restored',model(snaps[-1]['after'],True),model(snaps[0]['after'],True))
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for k in ('database','localDatabase','voiceState'):ref.pop(k)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent complete source projection',equal(basic,projection(fixture)))
        opens=[];states=[]
        for row in live['calls']:
            q=row['request'];frame=json.loads(row['response']);check('raw successful RPC',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame);check('only native controller methods',q['method'] in ('ui.open_project','sv_get_project_info','session.status','session.finish'))
            if q['method']=='ui.open_project':opens.append(q['params']['path'])
            if q['method']=='session.status':states.append(frame['result'])
        exact('native sample clean reload per case',opens,[] if a.admission else [Path(owner['fixture']['copy']).as_posix()]*len(actual_cases));exact('final inactive session',states[-1]['active'],False);r['session_states']={'initial':states[0],'final':states[-1]};r['status']='passed_raw_note_move_boundaries_admission' if a.admission else 'passed_raw_note_move_boundaries_live'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
