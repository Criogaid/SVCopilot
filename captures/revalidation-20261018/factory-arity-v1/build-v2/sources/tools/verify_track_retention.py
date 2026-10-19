"""Independent file/raw replay for native Track retention and dirty observations."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/track-retention-v1'
def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--executed-runner-sha256',help='Previously recorded hash of frozen runner when maintained source has changed; never rewrites the execution snapshot.')
    p.add_argument('--content',type=Path);p.add_argument('--final-session',type=Path)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--built-sources',type=Path);p.add_argument('--sources',type=Path)
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve()
    if not live.is_relative_to(BATCH) or not out.is_relative_to(BATCH) or out.exists():raise ValueError('Use NEW batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{'native_steps':0,'tracks':0,'notes':0,'attributes':0,'curves':0,'points':0,'voices':0,'FX':0},'inputs':[],
            'limits':['Official getVoice projection excludes vocalModePreset/vocalModeInherited; their live retention is not proved.',
                      'Sample singers=1 and saved/default spacing only; not a general voice default/inheritance contract.']}
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        if not condition:raise AssertionError(label)
    def compare(label,x,y):
        if type(y) is bool:check(label,type(x) is bool and x==y)
        elif type(y) is int:check(label,type(x) in (int,float) and x==y)
        elif isinstance(y,float) and type(x) in (int,float):check(label,math.isfinite(x) and math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-7))
        elif isinstance(y,dict):
            check(label+' keys',isinstance(x,dict) and x.keys()==y.keys())
            for k in y:compare(label+'/'+k,x[k],y[k])
        elif isinstance(y,list):
            check(label+' count',isinstance(x,list) and len(x)==len(y))
            for i,(actual,expected) in enumerate(zip(x,y)):compare(label+f'/{i}',actual,expected)
        else:check(label,x==y)
    def retained(path):
        path=Path(path).resolve();check('evidence below captures '+str(path),path.is_relative_to(ROOT/'captures'))
        report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def fx(f):
        result=[f['room'][k] for k in ('enabled','positionX','positionY','size','reflectionGain')]+[f['postRoomEq']['enabled']]
        for v in f['postRoomEq']['filters']:result += [v[k] for k in ('freq','gain','q')]
        result += [f['postRoomEq']['lowShelf'][k] for k in ('freq','gain')]+[f['compressor'][k] for k in ('enabled','attack','ratio','threshold')]
        result += [f['reverb']['enabled'],['clean','hall','room'].index(f['reverb']['type'])]+[f['reverb'][k] for k in ('preDelay','decay','dryWetRatio')]
        return result
    def database(track,j):
        local=([track['mainRef']]+track['groups'])[j]['database'];value=copy.deepcopy(local)
        if j>0 and local['name']=='':
            value=copy.deepcopy(track['mainRef']['database'])
            if local['languageOverride']!='':
                value['languageOverride']=local['languageOverride'];value['phonesetOverride']=local['phonesetOverride']
            if local['version']!='-2':value['version']=local['version']
        if value['version']=='-2':value['version']='-1'
        return value
    def attributes(note):
        v=copy.deepcopy(note.get('attributes',{}))
        for key,default in [('phonemes',[]),('languageOverride',''),('phonesetOverride','')]:v.setdefault(key,default)
        for phone in v['phonemes']:
            if 'alt' in phone:check('sample file-only phoneme alt',phone.pop('alt')==0)
        return v
    def group(saved):
        return {'name':saved.get('name',''),'notes':[attributes(n) for n in saved['notes']],
                'curves':{name:{'points':[[c['points'][i],c['points'][i+1]] for i in range(0,len(c['points']),2)],'mode':c['mode'],'type':name}
                          for name,c in saved['parameters'].items()}}
    def voice(local):
        # BADC30 passes Ref+C0 to BCBF20. Its complete byte-checked builder
        # emits six non-NaN scalars, vocalModeParams, singers and spacing.
        # C41CD0/C55350 acoustic reader/writer separately handle preset/inherited;
        # the getter does not expose either. Record that coverage gap instead
        # of assuming preset empty (replay-v1 failed on two Customized values).
        allowed={'paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift',
                 'vocalModeParams','vocalModeInherited','vocalModePreset','choirSeatingSeparation'}
        check('sample voice keys within mapped set',local.keys()<=allowed)
        v={k:copy.deepcopy(value) for k,value in local.items() if k.startswith('param') or k=='vocalModeParams'}
        v.setdefault('vocalModeParams',{});v['singers']=1;v['spacing']=local.get('choirSeatingSeparation',0.699999988079071)
        return v
    def content(fixture,tracks):
        return {'library':{g['uuid']:group(g) for g in fixture['library']},
                'tracks':[{'name':t['name'],'fx':t['mixer']['fxParams'],
                           'refs':[{'voice':voice(ref['voice']),**({'main':group(t['mainGroup'])} if j==0 else {})}
                                   for j,ref in enumerate([t['mainRef']]+t['groups'])]} for t in tracks]}
    try:
        r=retained(live/'report.json');check('runner complete',r['status']=='passed')
        executed_sha,current_sha=sha(live/'tool.py'),sha(ROOT/'tools/probe_track_retention.py')
        report['runner_provenance']={'executed_sha256':executed_sha,'current_sha256':current_sha,
                                     'matches_current':executed_sha==current_sha,'explicit_expected_sha256':a.executed_runner_sha256}
        check('executed runner snapshot',executed_sha==(a.executed_runner_sha256 or current_sha))
        owned=retained(r['ownership']['path']);check('ownership proof',sha(r['ownership']['path'])==r['ownership']['sha256'] and owned['after']==r['identity'] and owned['new_pid']==r['pid'])
        check('detached spawn',owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        source_path=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';source=json.loads(source_path.read_bytes().rstrip(b'\0'))
        check('source unchanged',sha(source_path)==owned['fixture']['sha256'])
        fixtures={}
        for item in r['fixtures']:
            path=Path(item['path']).resolve();data=retained(path);check('fixture hash '+item['name'],sha(path)==item['sha256']);fixtures[str(path)]=data
            restored=copy.deepcopy(data)
            if item['name']=='fx-varied':
                check('FX derivative same track count',len(data['tracks'])==len(source['tracks']))
                for actual,original in zip(restored['tracks'],source['tracks']):actual['mixer']['fxParams']=original['mixer']['fxParams']
            compare('source-only fixture '+item['name'],restored,source)
        build=retained(r['helper_build']['path']);check('helper build hash',sha(r['helper_build']['path'])==r['helper_build']['sha256'] and build['status']=='passed')
        layout_source=next(item for item in build['sources'] if item['path']=='sdk/backend/live/sv_layout.h')
        match=re.search(r'^#define\s+SV_DOC_FIELD_UNDO_STORAGE\s+(0x[0-9a-fA-F]+)\s*$',Path(layout_source['snapshot']).read_text(encoding='utf-8'),re.M)
        check('layout-owned embedded manager offset',match is not None);manager_offset=int(match[1],16)
        for item in build['sources']:check('frozen native source '+item['path'],sha(item['snapshot'])==item['sha256'])
        for item in build['outputs']:check('frozen native binary '+item['path'],sha(item['path'])==item['sha256'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();static={}
        check('static image SHA',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for relative in ('voice-static-v2/voiceBody.json','voice-static-v3/voiceDictionaryBuilder.json',
                         'voice-static-v4/presetRef3.json','voice-static-v4/presetRef4.json','voice-static-v5/copyAcoustic.json'):
            e=retained(BATCH/relative);start,end=int(e['va'],16),int(e['end_va'],16)
            check('voice projection complete bytes '+relative,e['bytes_hex']==image[start-0x140000000:end-0x140000000].hex())
        report['file_only_voice_metadata']=[{'track':i,'ref':j,**{k:ref['voice'][k] for k in ('vocalModePreset','vocalModeInherited') if k in ref['voice']}}
                                           for i,t in enumerate(source['tracks']) for j,ref in enumerate([t['mainRef']]+t['groups'])]
        for item in r['static_evidence']:
            e=retained(item['path']);check('static artifact SHA',sha(item['path'])==item['sha256']);start,end=int(e['va'],16),int(e['end_va'],16)
            check('static whole body '+e['label'],e['bytes_hex']==image[start-0x140000000:end-0x140000000].hex());static[start]=e['bytes_hex']
        frames=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()];compare('raw RPC retained',frames,r['calls'])
        for i,row in enumerate(frames):
            frame=json.loads(row['response']);check(f'RPC{i} completion',row['http_status']==200 and frame.get('id')==row['request']['id'] and 'error' not in frame and not row.get('failure'))
        states=[];removed=None;read_states={};history_counts={'remove':0,'undo':0,'redo':0,'reject':0}
        def native_state(label,s,fixture):
            names=[t['name'] for t in s['tracks']];all_names=[t['name'] for t in fixture['tracks']];by_name={t['name']:t for t in fixture['tracks']};library={g['uuid']:g for g in fixture['library']}
            check(label+' unique ordered source subset',len(names)==len(set(names)) and names==[name for name in all_names if name in names])
            h=s['history'];check(label+' manager ownership/ranges',h['manager']==h['document']+manager_offset and 0<=h['cursor']<=h['count'] and h['stampMismatch']==(h['savedStamp']!=h['currentStamp']))
            check(label+' current index',0<=s['current']<len(names))
            for i,t in enumerate(s['tracks']):
                saved=by_name[t['name']];report['counts']['tracks']+=1;check(label+f'/t{i} index',t['index']==i)
                expected_mixer={k:saved['mixer'][k] for k in ('gainDecibel','pan','mute','solo')};expected_mixer.update(bounced=saved.get('bounced',False),fxValues=fx(saved['mixer']['fxParams']))
                compare(label+f'/t{i} C FX/mixer',t['mixer'],expected_mixer)
                refs=[saved['mainRef']]+saved['groups'];check(label+f'/t{i} Ref count',len(t['refs'])==len(refs))
                for j,(ref,offset) in enumerate(zip(t['refs'],refs)):
                    g=saved['mainGroup'] if j==0 else library[offset['groupID']]
                    check(label+f'/t{i}/r{j} UUID',bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',ref['uuid'])) and (not j or ref['uuid']==g['uuid']))
                    compare(label+f'/t{i}/r{j} name/time/pitch',[ref['name'],ref['offset'],ref['pitchOffset']],[g['name'],offset.get('blickOffset',0),offset.get('pitchOffset',0)])
                    compare(label+f'/t{i}/r{j} effective database',ref['database'],database(saved,j))
                    wanted=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')} for n in g['notes']]
                    compare(label+f'/t{i}/r{j} notes',ref['notes'],wanted);report['counts']['notes']+=len(wanted)
        for i,row in enumerate(r['steps']):
            q=retained(row['request']);v=retained(row['output']);label=f'native{i}'
            check(label+' raw hashes',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' exact identity/completion',v['pid']==r['pid'] and v['guiBefore']==v['guiAfter'] and v['worker']!=v['guiBefore'] and v['snapshotValid'] and v['setupStatus']==0 and v['cleanupStatus']==0 and row['driver_exit']==0)
            log=(live/f'{i:03d}-driver.log').read_text(encoding='utf-8');check(label+' driver evidence',log==row['driver_stdout']+row['driver_stderr'] and 'run terminal 0\nunload thread ' in log and log.endswith('unload terminal 1\n'))
            check(label+' byte ranges',len(q['ranges'])==len(v['loadedByteChecks'])==len(static))
            for expected,actual in zip(q['ranges'],v['loadedByteChecks']):check(label+' bytes '+expected['label'],actual['match'] and actual['actualHex']==expected['hex']==static[expected['address']])
            path=str(Path(q['expectedPath']).resolve());fixture=fixtures[path];before,after=v['before'],v['after']
            native_state(label+' before',before,fixture);native_state(label+' after',after,fixture)
            check(label+' same owned path',str(Path(before['path']).resolve())==str(Path(after['path']).resolve())==path)
            wanted=copy.deepcopy(before['tracks']);bh,ah=before['history'],after['history'];action=q['action'];code=0
            if action=='finish':
                removed=None;check(label+' cold finish session',before['sessionActive'] and not after['sessionActive'])
            elif action=='remove' and q['index']>=len(wanted):
                code=-7;history_counts['reject']+=1;compare(label+' rejected history',ah,bh)
            elif action=='remove':
                index=q['index'];check(label+' covered safe index',index==6 and len(wanted)==len(fixture['tracks']))
                removed={'index':index,'track':copy.deepcopy(wanted.pop(index)),'stamp':ah['currentStamp']};history_counts['remove']+=1
                check(label+' deletion transaction',ah['cursor']==bh['cursor']+1 and ah['savedStamp']==bh['savedStamp'] and ah['stampMismatch'])
            elif action=='undo':
                check(label+' undo source',removed is not None and len(wanted)==len(fixture['tracks'])-1)
                index=removed['index'];item=copy.deepcopy(removed['track']);fresh=after['tracks'][index]['refs'][0]['uuid'];check(label+' fresh main UUID',fresh!=item['refs'][0]['uuid']);item['refs'][0]['uuid']=fresh;wanted.insert(index,item)
                history_counts['undo']+=1;check(label+' undo transaction',ah['cursor']==bh['cursor']-1 and not ah['stampMismatch'] and ah['savedStamp']==bh['savedStamp'])
            elif action=='redo':
                check(label+' redo source',removed is not None and len(wanted)==len(fixture['tracks']));removed['track']=copy.deepcopy(wanted.pop(removed['index']));history_counts['redo']+=1
                check(label+' redo same transaction',ah['cursor']==bh['cursor']+1 and ah['currentStamp']==removed['stamp'] and ah['stampMismatch'])
            else:
                check(label+' read action',action=='read');compare(label+' read history stable',{k:v for k,v in ah.items() if k!='windowTitle'},{k:v for k,v in bh.items() if k!='windowTitle'})
                check(label+' observed title/star',ah['windowTitle'].endswith('*')==ah['stampMismatch']);read_states[path]=after
            for j,t in enumerate(wanted):t['index']=j
            compare(label+' exact C state transition',after['tracks'],wanted);check(label+' C status',v['status']==code)
            if action!='finish':check(label+' retained inactive session',not before['sessionActive'] and not after['sessionActive'])
            states.append((row['rpc_cursor'],path,after));report['counts']['native_steps']+=1
        for entry in r['official']:
            actual=retained(entry['path']);check('official artifact hash '+entry['label'],sha(entry['path'])==entry['sha256'])
            cursor=entry['rpc_begin'];_,path,state=next(item for item in reversed(states) if item[0]<=cursor);fixture=fixtures[path];by_name={t['name']:t for t in fixture['tracks']};tracks=[by_name[t['name']] for t in state['tracks']]
            compare(entry['label']+' complete file projection',actual,content(fixture,tracks))
            # Verify all getter replies independently, maintaining only live
            # bridge handle identities and source object ownership.
            handles={};library={g['uuid']:g for g in fixture['library']};seen=set()
            for fi in range(entry['rpc_begin'],entry['rpc_end']):
                frame=frames[fi];q=frame['request'];reply=json.loads(frame['response'])['result'];params=q['params']
                if q['method']=='bridge.free':
                    handle=params['handle'];check(f'RPC{fi} free retained handle',handle in handles);del handles[handle];continue
                check(f'RPC{fi} getter routing',q['method']=='bridge.call');method=params['method'];args=params.get('args',[]);owner=handles.get(params.get('handle'))
                owner_types={'getProject':None,'getTrack':'Project','getNoteGroup':'Project','getNumTracks':'Project','getNumNoteGroupsInLibrary':'Project',
                             'getMixer':'Track','getGroupReference':'Track','getNumGroups':'Track','getTarget':'Ref','getVoice':'Ref','getFxParams':'Mixer',
                             'getNote':'Group','getNumNotes':'Group','getParameter':'Group','getAttributes':'Note','getAllPoints':'Automation',
                             'getType':'Automation','getInterpolationMethod':'Automation'}
                allowed_type=owner_types.get(method)
                if method=='getName':check(f'RPC{fi} typed name owner',owner is not None and owner[0] in ('Track','Group'))
                elif method=='getUUID':check(f'RPC{fi} typed UUID owner',owner is not None and owner[0] in ('Group','LibraryUnresolved'))
                else:check(f'RPC{fi} typed getter owner',method in owner_types and (owner is None if allowed_type is None else owner is not None and owner[0]==allowed_type))
                indexed={'getTrack':len(tracks),'getNoteGroup':len(library),
                         'getGroupReference':1+len(tracks[owner[1]]['groups']) if method=='getGroupReference' else 0,
                         'getNote':len(owner[1]['notes']) if method=='getNote' else 0}
                if method in indexed:check(f'RPC{fi} 1-based bounded index',len(args)==1 and type(args[0]) is int and 1<=args[0]<=indexed[method])
                elif method=='getParameter':check(f'RPC{fi} named curve lookup',len(args)==1 and args[0] in owner[1]['parameters'])
                else:check(f'RPC{fi} getter arity0',args==[])
                made=None;expected=None
                if method=='getProject':made=('Project',None)
                elif method=='getTrack':made=('Track',args[0]-1)
                elif method=='getMixer':made=('Mixer',owner[1])
                elif method=='getNoteGroup':made=('LibraryUnresolved',args[0]-1)
                elif method=='getGroupReference':made=('Ref',(owner[1],args[0]-1))
                elif method=='getTarget':
                    ti,rj=owner[1];ref=([tracks[ti]['mainRef']]+tracks[ti]['groups'])[rj];made=('Group',tracks[ti]['mainGroup'] if rj==0 else library[ref['groupID']])
                elif method=='getNote':made=('Note',owner[1]['notes'][args[0]-1])
                elif method=='getParameter':made=('Automation',(args[0],owner[1]['parameters'][args[0]]))
                elif method=='getNumTracks':expected=len(tracks)
                elif method=='getNumNoteGroupsInLibrary':expected=len(library)
                elif method=='getNumGroups':expected=1+len(tracks[owner[1]]['groups'])
                elif method=='getUUID':
                    if owner[0]=='LibraryUnresolved':
                        check(f'RPC{fi} unique source library UUID',reply in library and reply not in seen);seen.add(reply);handles[params['handle']]=('Group',library[reply]);expected=reply
                    else:
                        expected=owner[1]['uuid']
                        # Main UUID is regenerated on undo. Correlate the
                        # result to that step's actual public C snapshot.
                        for ti,t in enumerate(tracks):
                            if owner[1] is t['mainGroup']:expected=state['tracks'][ti]['refs'][0]['uuid']
                elif method=='getName':expected=tracks[owner[1]]['name'] if owner[0]=='Track' else owner[1]['name']
                elif method=='getNumNotes':expected=len(owner[1]['notes'])
                elif method=='getAttributes':expected=attributes(owner[1]);report['counts']['attributes']+=1
                elif method=='getFxParams':expected=tracks[owner[1]]['mixer']['fxParams'];report['counts']['FX']+=1
                elif method=='getVoice':
                    ti,rj=owner[1];expected=voice(([tracks[ti]['mainRef']]+tracks[ti]['groups'])[rj]['voice']);report['counts']['voices']+=1
                elif method=='getAllPoints':
                    c=owner[1][1];expected=[[c['points'][i],c['points'][i+1]] for i in range(0,len(c['points']),2)];report['counts']['curves']+=1;report['counts']['points']+=len(expected)
                elif method=='getType':expected=owner[1][0]
                elif method=='getInterpolationMethod':expected=owner[1][1]['mode']
                else:check(f'RPC{fi} known getter',False)
                if made:
                    handle=reply.get('__handle__');check(f'RPC{fi} fresh handle',type(handle) is int and handle>0 and handle not in handles);handles[handle]=made
                else:compare(f'RPC{fi} {method}',reply,expected)
            check(entry['label']+' all owners freed/all library read',not handles and seen==set(library))
        compare('required actions',history_counts,{'remove':2,'undo':4,'redo':2,'reject':2})
        check('required ten full snapshots',len(r['official'])==10 and len(r['cases'])==2)
        check('host cleanup survives',r['host_after_cleanup']=={'alive':True,'exit_code':None} and not r.get('restore_failure') and not r.get('restore_unavailable'))
        check('final restore path',next(row for row in reversed(frames) if row['request']['method']=='ui.open_project')['request']['params']['path']==Path(owned['fixture']['copy']).as_posix())
        if a.content:
            c=retained(a.content/'report.json');check('restored content identity/status',c['status']=='passed' and c['before']==c['after']==owned['after'] and all(item['passed'] for item in c['checks']))
            raw=[json.loads(line) for line in (a.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            class Replay(reads.Audit):
                def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
                def save(self):pass
                def request(self,method,params=None):
                    row=raw[self.index];self.index+=1;q=row['request'];reply=json.loads(row['response'])
                    check(f'restoredRPC{self.index}',q['method']==method and q['params']==(params or {}) and json.loads(row['request_json'])==q and row['http_status']==200 and reply.get('id')==q['id'] and 'error' not in reply and not row.get('failure'))
                    return reply['result']
            saved_fixture,saved_snapshot=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE,reads.snapshot=Path(c['fixture']['path']),lambda:c['before']
                replay=Replay();replay.run(True)
                check('restored raw consumed',replay.index==len(raw)==c['calls'])
                for item in replay.report['checks']:check('restored '+item['path'],item['passed'])
            finally:reads.FIXTURE,reads.snapshot=saved_fixture,saved_snapshot
        if a.final_session:
            f=retained(a.final_session/'report.json');v=retained(a.final_session/'finish.json');q=retained(a.final_session/'request.json')
            check('final exact owner/survival/completion',f['status']=='passed' and f['identity']==owned['after'] and f['remote_completion']=='confirmed' and f['process_after']=={'alive':True,'exit_code':None})
            check('final raw hashes',sha(a.final_session/'finish.json')==f['finish_sha256'] and sha(a.final_session/'request.json')==f['request_sha256'])
            check('final real finish/GUI',q['action']=='finish' and v['snapshotValid'] and v['status']==v['setupStatus']==v['cleanupStatus']==0 and v['pid']==r['pid'] and v['guiBefore']==v['guiAfter'] and v['worker']!=v['guiBefore'])
            check('final session/state',v['before']['sessionActive'] and not v['after']['sessionActive'] and v['before']['tracks']==v['after']['tracks']==load(r['steps'][0]['output'])['before']['tracks'] and v['before']['history']==v['after']['history'])
            check('final loaded bytes',len(v['loadedByteChecks'])==len(q['ranges']) and all(item['match'] and item['actualHex']==want['hex']==static[want['address']] for item,want in zip(v['loadedByteChecks'],q['ranges'])))
            check('final driver/unload',f['driver_exit']==0 and (a.final_session/'driver.log').read_text(encoding='utf-8')==f['driver_stdout']+f['driver_stderr'] and f['driver_stdout'].endswith('unload terminal 1\n'))
            check('no probe module',not any('probe_track_removal_native' in path.casefold() for path in f['module_paths']))
        if a.checkpoint:
            cp=retained(a.checkpoint);notes=retained(cp['notes_path'])
            check('IDA saved/readback/input',cp['status']=='saved_and_readback_passed' and cp['readback_count']==len(notes['rows'])==14 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'] and cp['input_sha256']==hashlib.sha256(image).hexdigest())
        diagnostic={'SV_DOC_FIELD_UNDO_STORAGE':'0x58','SV_UNDO_FIELD_TRANSACTIONS':'0x50',
                    'SV_UNDO_FIELD_TRANSACTION_COUNT':'0x5C','SV_UNDO_FIELD_CURSOR':'0x84',
                    'SV_UNDO_TRANSACTION_FIELD_STAMP':'0x18','SV_DOC_FIELD_SAVED_TRANSACTION_STAMP':'0x2770'}
        def product_tokens(text):
            text=without_comments(text)
            for name in diagnostic:text=re.sub(r'^#define[ \t]+'+name+r'[ \t]+[^\r\n]*','',text,flags=re.M)
            return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S',text)
        if a.built_sources:
            for item in retained(a.built_sources/'manifest.json'):
                relative=Path(item['path']);archive=a.built_sources/relative
                check('frozen built source '+item['path'],sha(archive)==item['sha256'])
                if relative.suffix in ('.dll','.a'):check('unchanged build output '+item['path'],sha(ROOT/relative)==item['sha256'])
                elif relative.parts[0] in ('sdk','adapter') and relative.suffix in ('.c','.cpp','.h','.bat','.def') and 'tests' not in relative.parts:
                    check('built product tokens '+item['path'],product_tokens(archive.read_text(encoding='utf-8'))==product_tokens((ROOT/relative).read_text(encoding='utf-8')))
            before=BATCH/'before-v1'
            for item in retained(before/'manifest.json'):check('preserved batch input '+item['path'],sha(before/item['path'])==item['sha256'])
            def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M))
            old,new=macros(before/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
            check('all previous layout macros retained',{k:new.get(k,'').strip() for k in old}=={k:v.strip() for k,v in old.items()})
            check('only six diagnostic macro additions',{k:new[k].strip() for k in new.keys()-old.keys()}==diagnostic)
            report['layout']={'old_macros':len(old),'current_macros':len(new),'added':diagnostic}
            check('generated catalogue unchanged',sha(before/'sdk/backend/live/sv_thunk_tables.c')==sha(ROOT/'sdk/backend/live/sv_thunk_tables.c'))
        if a.sources:
            manifest=retained(a.sources/'manifest.json')
            for item in manifest:check('final source '+item['path'],sha(a.sources/item['path'])==sha(ROOT/item['path'])==item['sha256'])
            report['final_source_count']=len(manifest)
        report['status']='passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
