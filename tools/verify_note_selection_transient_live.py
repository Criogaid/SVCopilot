"""Independently replay divergent Note reads and actual native history."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from extract_note_selection_transient_ida import ROOT,BATCH
from verify_selection_reads_live import model,sha
from probe_track_removal_native import projection
from probe_track_retention import equal

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'cases':0,'phases':0,'methodCalls':0,'noteRecords':0,'officialNoteValues':0,'sdkNoteValues':0,'activeClones':0,'unfinishedTrue':0,'divergentOnsetReads':0,'divergentPitchReads':0},'limits':['Core-only non-resize positive Note moves on one gapped sample group, not full GUI edit controller or adjacent trim/clamp/invalid-delta/individual-free/render/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def exact(s,x,y):
        if x!=y:r['difference']={'label':s,'actual':x,'expected':y}
        check(s,x==y)
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live);check('closed restored native controller',live['status']=='passed_note_selection_transient_live' and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']:exact('retained input bytes',sha(row['path']),row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);exact('exact owned identity',live['identity'],owner['after']);check('PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):exact('unchanged source/copy',sha(path),owner['fixture']['sha256'])
        gate=load(BATCH/'static-replay-v2/report.json');check('static admission',gate['status']=='passed_note_selection_transient_static' and all(x['passed'] for x in gate['checks']));snaps=[];cases=[];prior_originals=None
        for step in live['steps']:
            exact('raw request hash',sha(step['request']),step['request_sha256']);q=load(step['request']);exact('raw response hash',sha(step['output']),step['output_sha256']);v=load(step['output']);snaps.append(v)
            check('native terminal/unloaded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'));exact('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0]);check('GUI worker boundary',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            exact('immutable loaded gates',q['ranges'],gate['ranges']);check('every loaded byte matches original',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            exact('whole model/current restored inside native action',model(v['before']),model(v['after']));exact('same original sample',model(v['after']),model(snaps[0]['after']))
            if q['action']=='read':exact('read model/history unchanged',model(v['before'],True),model(v['after'],True));exact('clean read history',[v['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);continue
            exact('only new action',q['action'],'note-selection-transient');query=q['automationWrite'];exact('sample target',[query['track'],query['ref'],query['type']],[6,1,'mouthOpening']);gid=fixture['tracks'][query['track']]['groups'][query['ref']-1]['groupID'];g=next(g for g in fixture['library'] if g['uuid']==gid);exact('file UUID',query['uuid'],g['uuid']);exact('12 source Notes',len(g['notes']),12)
            targets=[i for i,n in enumerate(g['notes']) if n['pitch']<=125 and (i+1==len(g['notes']) or n['onset']+n['duration']+64<g['notes'][i+1]['onset'])][:2];chosen=query['noteIndices'];check('source-derived single/pair',chosen in (targets[:1],targets));cases.append(chosen)
            expected=[{k:n[k] for k in ('pitch','onset','duration')} for n in g['notes']];flat=g['parameters'][query['type']]['points'];points=[[flat[i],struct.unpack('<f',struct.pack('<f',flat[i+1]))[0]] for i in range(0,len(flat),2)]
            s=v['noteSelection'];gui=v['guiBefore'];exact('selection object identity',[s['selectionTag'],s['selectionRaw'],s['selectionVtable']],[0x1415C38B0,s['editor']+0xC8,0x14159D2A8]);exact('selection GUI',s['gui'],gui);check('actual navigation restored',s['previousRef']!=s['targetRef'] and s['navigationRestored'] and s['restoreNavigationStatus']==0);exact('true selection owner released',s['selectionReleaseStatus'],0);exact('no applied edit remains',s['appliedAfterCleanup'],False);exact('actual undo/redo/undo',[s[k] for k in ('undo1','redo','undo2')],[True,True,True])
            names=['selected','prepared','moved1','moved2','committed','undo','redo','restored'];exact('all eight phases',[p['phase'] for p in s['phases']],names);clones={};original_storage=None
            for phase in s['phases']:
                name=phase['phase'];active=name in ('prepared','moved1','moved2');delta=16 if name=='moved1' else 32 if name in ('moved2','committed','redo') else 0;pitch_delta=delta//16;canonical=copy.deepcopy(expected)
                for i in chosen:canonical[i]['onset']+=delta;canonical[i]['pitch']+=pitch_delta
                visible=canonical if name in ('committed','redo') else expected
                exact('phase GUI/current ref',[phase['gui'],phase['boundRef']],[gui,s['targetRef']]);check('weak token alive',phase['weakTokenAlive']!=0);exact('real pending counters',[phase[k] for k in ('notesPending','controlsPending','trackPending')],[len(chosen) if active else 0,0,0]);exact('adjacent branches not entered',[phase['adjacentLeft'],phase['adjacentRight']],[0,0]);exact('official selection booleans',[phase[k] for k in ('hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits')],[True,True,active]);r['counts']['unfinishedTrue']+=active
                exact('selected Note indices',[n['index'] for n in phase['notes']],chosen);exact('no selected automation keys',phase['points'],[])
                for n in phase['notes']:
                    source=g['notes'][n['index']];check('owned official wrapper vs canonical Note pointer',n['raw']==n['canonical'] and n['raw']>0)
                    for k in ('pitch','onset','duration'):exact('selected actual C reads snapshot visibility',n[k],visible[n['index']][k])
                    exact('selected lyrics preserved',n['lyrics'],source['lyrics'])
                exact('all12 actual Notes',len(phase['allNotes']),12)
                for i,n in enumerate(phase['allNotes']):
                    exact('actual C group Note index',n['index'],i);exact('raw canonical vs file delta',n['canonical'],canonical[i]);exact('official getter vs independently predicted visibility',n['official'],visible[i]);exact('actual SDK vs independently predicted visibility',n['sdk'],visible[i]);snapshot=active and i in chosen;exact('active time snapshot flag',n['timeActive'],int(snapshot));exact('active clone ownership',n['clone']!=0,snapshot)
                    if snapshot:
                        check('clone distinct from live Note',n['clone']!=n['raw']);exact('clone actual RTTI',n['cloneTyped'],n['clone']);exact('saved local times from unchanged file',[n['savedOnset'],n['savedDuration']],[expected[i]['onset'],expected[i]['duration']]);exact('owned Note clone canonical values',n['cloneCanonical'],expected[i])
                        if name=='prepared':clones[i]=n['clone']
                        else:exact('same clone retained across two moves',n['clone'],clones[i])
                        r['counts']['activeClones']+=1
                    r['counts']['divergentPitchReads']+=n['canonical']['pitch']!=n['sdk']['pitch'];r['counts']['divergentOnsetReads']+=n['canonical']['onset']!=n['sdk']['onset'];r['counts']['noteRecords']+=1;r['counts']['officialNoteValues']+=3;r['counts']['sdkNoteValues']+=3
                originals=phase['originalNotes']
                if name=='selected':
                    if prior_originals is not None:exact('retained cache from prior completed case',originals,prior_originals)
                    else:
                        check('initial inactive cache bounded',len(originals)<=128)
                        for old in originals:check('initial retained copy canonical from sample',old['canonical'] in expected)
                else:
                    exact('complete copied originals count',len(originals),len(chosen));exact('original copies remain file baseline',[x['canonical'] for x in originals],[expected[i] for i in chosen])
                    if name=='prepared':original_storage=phase['originalStorage']
                    else:exact('same original storage retained after commit/undo',phase['originalStorage'],original_storage)
                    actual_notes={x['raw'] for x in phase['allNotes']};actual_clones={x['clone'] for x in phase['allNotes'] if x['clone']}
                    for j,n in enumerate(originals):exact('312B complete original stride',n['raw'],phase['originalStorage']+312*j);check('original copy is not raw Note or its clone',n['raw'] not in actual_notes|actual_clones)
                exact('Automation state unchanged',phase['trees'],{'base':points,'selected':[],'original':[],'working':[]})
                for key in ('setsBeforeGetter','setsAfterGetter'):check('all canonical point selections empty',all(not x['keys'] for x in phase[key]))
                history=[0,0,False] if name in ('selected','prepared','moved1','moved2') else [1,1,True] if name in ('committed','redo') else [1,0,False];exact('real transaction count/cursor/stamp',[phase['history'][k] for k in ('count','cursor','stampMismatch')],history);r['counts']['phases']+=1
            prior_originals=s['phases'][-1]['originalNotes'];note_calls={k:0 for k in ('Note.getPitch','Note.getOnset','Note.getDuration')}
            for call in s['calls']:
                method=call['method'];exact('native result status/GUI',[call['invokeStatus'],call['releaseStatus'],call['gui']],[0,0,gui]);tag=0x1415C0F80 if method=='Note.getPitch' else 0x1415C39B0 if method in ('Note.getOnset','Note.getDuration') else 0x1415C0CC0 if method.endswith('.selectNote') else 0x1415C0E50 if method.split('.')[-1] in ('getSelectedNotes','getSelectedPoints') else 0x1415C3930;exact('actual result tag',call['tag'],tag)
                if method in note_calls:note_calls[method]+=1
                r['counts']['methodCalls']+=1
            exact('288 actual official Note getters per case',note_calls,{k:96 for k in note_calls});exact('single/pair total method count',len(s['calls']),332+len(chosen));r['counts']['cases']+=1
        exact('single then pair targets',cases,[[3],[3,11]]);exact('five native terminal steps',len(snaps),5);exact('full model/current/history finally restored',model(snaps[-1]['after'],True),model(snaps[0]['after'],True))
        for endpoint in (snaps[0],snaps[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent whole source projection',equal(basic,projection(fixture)))
        opens=[];states=[]
        for row in live['calls']:
            q=row['request'];frame=json.loads(row['response']);check('raw successful RPC',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame);check('only permitted controller methods',q['method'] in ('ui.open_project','sv_get_project_info','session.status','session.finish'))
            if q['method']=='ui.open_project':opens.append(q['params']['path'])
            if q['method']=='session.status':states.append(frame['result'])
        exact('two native clean reloads',opens,[Path(owner['fixture']['copy']).as_posix()]*2);exact('inactive final session',states[-1]['active'],False);r['session_states']={'initial':states[0],'final':states[-1]};exact('scope coverage',r['counts'],{'cases':2,'phases':16,'methodCalls':667,'noteRecords':192,'officialNoteValues':576,'sdkNoteValues':576,'activeClones':9,'unfinishedTrue':6,'divergentOnsetReads':6,'divergentPitchReads':6});r['status']='passed_raw_note_selection_transient'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
