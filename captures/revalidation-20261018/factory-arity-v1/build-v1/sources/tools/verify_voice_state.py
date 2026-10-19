"""Independent raw replay of canonical voice and preset-bearing Track history.

No live probe imports or host calls. Derive expected values from fixture JSON,
byte-checked constructor/file-loader evidence and requested C action semantics.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-reads-v1'

def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--require-retention',action='store_true');p.add_argument('--checkpoint',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--batch',type=Path,default=BATCH);p.add_argument('--sdk-voice',action='store_true')
    p.add_argument('--build-proof',type=Path);p.add_argument('--built-sources',type=Path);p.add_argument('--executed-runner-sha256')
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve();batch=a.batch.resolve()
    if not batch.is_relative_to(ROOT/'captures') or not live.is_relative_to(batch) or not out.is_relative_to(batch) or out.exists():raise ValueError('Use NEW batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],'counts':{'native_steps':0,'Track_snapshots':0,'Ref_snapshots':0,'Note_snapshots':0,'official_voices':0},
            'limits':['Sample canonical local state only; no effective audible inheritance, preset switching or installed inventory.',
                      'SDK mode proves sample public calls; no arbitrary stale/foreign/pending or all string boundaries on the host.']}
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        if not condition:raise AssertionError(label)
    def compare(label,x,y):
        if type(y) is bool:check(label,type(x) is bool and x==y)
        elif type(y) is int:check(label,type(x) in (int,float) and x==y)
        elif isinstance(y,float):check(label,type(x) in (int,float) and math.isfinite(x) and math.isclose(x,y,rel_tol=1e-7,abs_tol=1e-7))
        elif isinstance(y,dict):
            check(label+' keys',isinstance(x,dict) and x.keys()==y.keys())
            for key in y:compare(label+'/'+key,x[key],y[key])
        elif isinstance(y,list):
            check(label+' count',isinstance(x,list) and len(x)==len(y))
            for i,(v,want) in enumerate(zip(x,y)):compare(label+f'/{i}',v,want)
        else:check(label,x==y)
    def retained(path):
        path=Path(path).resolve();check('captures evidence '+str(path),path.is_relative_to(ROOT/'captures'))
        report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def float32(value):return struct.unpack('<f',struct.pack('<f',value))[0]
    def voice(saved):
        keys=('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')
        raw=[];projection={}
        for key in keys:
            if key in saved:
                value=float32(saved[key]);raw.append(struct.unpack('<I',struct.pack('<f',value))[0]);projection[key]=value
            else:raw.append(2143289344)
        spacing=float32(saved.get('choirSeatingSeparation',0.7));raw.append(struct.unpack('<I',struct.pack('<f',spacing))[0])
        singers=saved.get('choirNumStems',1)
        check('fixture choir count within unclamped range',type(singers) is int and 1<=singers<=16)
        projection.update(vocalModeParams=copy.deepcopy(saved.get('vocalModeParams',{})),singers=singers,spacing=spacing)
        return {'floatBits':raw,'singers':singers,'inherited':saved.get('vocalModeInherited',True),'preset':saved.get('vocalModePreset','')},projection
    def descriptor(track,index):
        raw=([track['mainRef']]+track['groups'])[index]['database'];result=copy.deepcopy(raw)
        if index and raw['name']=='':
            result=copy.deepcopy(track['mainRef']['database'])
            if raw['languageOverride']!='':
                result['languageOverride']=raw['languageOverride'];result['phonesetOverride']=raw['phonesetOverride']
            if raw['version']!='-2':result['version']=raw['version']
        if result['version']=='-2':result['version']='-1'
        return result
    def legacy(track):
        source=track['mainRef']['voice'];_,v=voice(source);db=descriptor(track,0)
        result={'status':'ok','vdbUri':db['name'],'vocalMode':source.get('vocalModePreset',''),
                'database':{('backend' if key=='backendType' else key):value for key,value in db.items()},
                'singers':v['singers'],'spacing':v['spacing']}
        for old,new in zip(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength'),
                           ('loudness','tension','breathiness','gender','toneShift','consonantStrength')):
            if old in v:result[new]=v[old]
        return result
    try:
        r=retained(live/'report.json');check('runner complete',r['status']=='passed')
        check('requested SDK mode',r.get('sdk_voice',False)==a.sdk_voice)
        check('frozen executed runner',sha(live/'tool.py')==(a.executed_runner_sha256 or sha(ROOT/'tools/probe_voice_state.py')))
        owned=retained(r['ownership']['path']);check('owned detached host',sha(r['ownership']['path'])==r['ownership']['sha256'] and owned['after']==r['identity'] and owned['new_pid']==r['pid'] and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        fixture=retained(r['fixture']['path']);check('source/copy unmodified',sha(r['fixture']['path'])==sha(owned['fixture']['source'])==r['fixture']['sha256']==owned['fixture']['sha256'])
        saved_voices=[ref['voice'] for track in fixture['tracks'] for ref in [track['mainRef']]+track['groups']]
        scalar_names=('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')
        report['fixture_coverage']={'refs':len(saved_voices),'nonempty_presets':sum(bool(v.get('vocalModePreset','')) for v in saved_voices),
                                  'preset_labels':sorted({v.get('vocalModePreset','') for v in saved_voices}),
                                  'inherited_true':sum(v.get('vocalModeInherited',True) for v in saved_voices),
                                  'unset_scalars':{key:sum(key not in v for v in saved_voices) for key in scalar_names},
                                  'singer_counts':sorted({v.get('choirNumStems',1) for v in saved_voices}),
                                  'spacing_values':sorted({v.get('choirSeatingSeparation',0.7) for v in saved_voices})}
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative input',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        statics={}
        for item in r['static_evidence']:
            e=retained(item['path']);start,end=int(e['va'],16),int(e['end_va'],16)
            check('whole static body '+e['label'],sha(item['path'])==item['sha256'] and e['bytes_hex']==image[start-0x140000000:end-0x140000000].hex());statics[start]=e['bytes_hex']
        check('all diagnostic contracts',set(statics)==({0x140BADC30,0x140BCBF20,0x140C41CD0,0x140C55350,0x140C18EE0}|({0x140C13070,0x140709AF0} if a.sdk_voice else set())))
        build=retained(r['helper_build']['path']);check('frozen build report',build['status']=='passed' and sha(r['helper_build']['path'])==r['helper_build']['sha256'])
        for item in build['sources']+build['outputs']:check('frozen helper provenance '+item['path'],sha(item.get('snapshot',item['path']))==item['sha256'])
        frames=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()];compare('all raw RPC retained',frames,r['calls'])
        official_indices=set()
        for entry in r['official']:
            begin,end=entry['rpc_begin'],entry['rpc_end']
            check('official bounded disjoint frame range '+entry['label'],0<=begin<end<=len(frames) and not official_indices.intersection(range(begin,end)))
            official_indices.update(range(begin,end))
        for i,row in enumerate(frames):
            reply=json.loads(row['response']);q=row['request'];expected_error=None
            if a.sdk_voice and q['method']=='sv_get_voice':
                index=q['params'].get('trackIndex');expected_error=-32602 if type(index) is not int or not 0<=index<=2147483647 else -32004 if index>=len(fixture['tracks']) else None
            check(f'RPC{i} complete',row['http_status']==200 and reply.get('id')==q['id'] and ('error' in reply if expected_error else 'error' not in reply) and not row.get('failure'))
            if expected_error:
                check(f'RPC{i} precise rejection',reply['error']['code']==expected_error and reply['error']['sdkCode']==(-5 if expected_error==-32602 else -4) and 'result' not in reply)
            if i not in official_indices:
                check(f'RPC{i} non-getter routing',q['method'] in ('session.status','sv_get_project_info','ui.open_project') or expected_error is not None)
                if expected_error:continue
                if q['method']=='ui.open_project':check(f'RPC{i} only restore owned copy',q['params']=={'path':Path(r['fixture']['path']).as_posix()})
                else:
                    check(f'RPC{i} no parameters',q['params']=={})
                    if q['method']=='session.status':check(f'RPC{i} session types',type(reply['result'].get('active')) is bool and type(reply['result'].get('commits')) is int)
                    else:check(f'RPC{i} project path/count',Path(reply['result']['fileName']).resolve()==Path(r['fixture']['path']).resolve() and reply['result']['trackCount']==len(fixture['tracks']))
        library={g['uuid']:g for g in fixture['library']};all_tracks=fixture['tracks'];by_name={t['name']:t for t in all_tracks};full_names=[t['name'] for t in all_tracks]
        def state(label,s,names):
            check(label+' exact fixture path',Path(s['path']).resolve()==Path(r['fixture']['path']).resolve())
            compare(label+' Track order',[t['name'] for t in s['tracks']],names)
            check(label+' current selection',0<=s['current']<len(names))
            for i,t in enumerate(s['tracks']):
                saved=by_name[t['name']];compare(label+f'/t{i} index',t['index'],i);refs=[saved['mainRef']]+saved['groups'];compare(label+f'/t{i} Ref count',len(t['refs']),len(refs));report['counts']['Track_snapshots']+=1
                for j,(v,ref) in enumerate(zip(t['refs'],refs)):
                    group=saved['mainGroup'] if j==0 else library[ref['groupID']];prefix=label+f'/t{i}/r{j}'
                    check(prefix+' UUID',re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',v['uuid']) is not None and (not j or v['uuid']==group['uuid']))
                    compare(prefix+' name/time/pitch',[v['name'],v['offset'],v['pitchOffset']],[group.get('name',''),ref.get('blickOffset',0),ref.get('pitchOffset',0)])
                    compare(prefix+' exact local voice bits/metadata',v['voiceState'],voice(ref['voice'])[0]);report['counts']['Ref_snapshots']+=1
                    expected=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')} for n in group['notes']]
                    compare(prefix+' complete C Note content',v['notes'],expected);report['counts']['Note_snapshots']+=len(expected)
        sdk_steps=0;report['counts'].update(sdk_reads=0,sdk_rejections=0,legacy_voice_reads=0)
        def public_reads(label,v):
            check(label+' SDK complete/worker',v.get('sdkValid') is True and v['sdkVoices']['worker']==v['worker'])
            sdk=v['sdkVoices'];check(label+' all Tracks',len(sdk['tracks'])==len(all_tracks))
            for i,(actual,saved) in enumerate(zip(sdk['tracks'],all_tracks)):
                compare(label+f'/SDK t{i} index',actual['index'],i)
                refs=[saved['mainRef']]+saved['groups'];compare(label+f'/SDK t{i} Ref count',len(actual['refs']),len(refs))
                for j,(value,ref) in enumerate(zip([actual]+actual['refs'],[saved['mainRef']]+refs)):
                    index=max(0,j-1);db=descriptor(saved,index);expected=voice(ref['voice'])[0];expected.pop('inherited');expected['vdbUri']=db['name']
                    if j:compare(label+f'/SDK t{i}/{j} Ref index',value['index'],index)
                    compare(label+f'/SDK t{i}/{j} status',[value['voiceStatus'],value['databaseStatus']],[0,0])
                    compare(label+f'/SDK t{i}/{j} voice',value['voice'],expected);compare(label+f'/SDK t{i}/{j} descriptor',value['database'],db);report['counts']['sdk_reads']+=2
            expected_names=('sv_group_ref_get_voice','sv_track_get_voice','sv_group_ref_get_database','sv_track_get_database')
            check(label+' exactly twelve rejected C calls',len(sdk['rejections'])==12)
            for i,value in enumerate(sdk['rejections']):
                operation,kind=divmod(i,3);compare(label+f'/SDK reject{i} route',[value['api'],value['kind']],[expected_names[operation],kind])
                compare(label+f'/SDK reject{i} typed error',value['status'],-3 if kind==1 else -2)
                if kind!=2:
                    size=struct.calcsize('256s32s6fif' if operation<2 else '64s32s32s32s32s32s32s')
                    compare(label+f'/SDK reject{i} complete canary',[value['outputBytes'],value['beforeHex'],value['afterHex']],[size,'a5'*size,'a5'*size])
                else:check(label+f'/SDK reject{i} NULL output has no byte claim','beforeHex' not in value and 'afterHex' not in value)
                report['counts']['sdk_rejections']+=1
        names=full_names[:];previous=None;previous_cursor=0;removed=None;actions={'remove':0,'undo':0,'redo':0};positions=[];states=[];threads=set()
        for i,row in enumerate(r['steps']):
            q=retained(row['request']);v=retained(row['output']);label=f'native{i}';threads.add(v['guiBefore'])
            check(label+' raw SHA',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' exact PID/GUI/status',v['pid']==r['pid'] and v['guiBefore']==v['guiAfter'] and v['worker']!=v['guiBefore'] and v['snapshotValid'] and v['status']==v['setupStatus']==v['cleanupStatus']==0)
            log=(live/f'{i:03d}-driver.log').read_text(encoding='utf-8');check(label+' load/run/unload',row['driver_exit']==0 and log==row['driver_stdout']+row['driver_stderr'] and 'run terminal 0\nunload thread ' in log and log.endswith('unload terminal 1\n'))
            check(label+' request semantics',q['argument']=='project' and q['voiceState'] and not q['extended'] and not q['explicit'])
            if a.sdk_voice:
                check(label+' SDK only once at first baseline',q.get('sdkVoice')==(i==0))
                if q['sdkVoice']:public_reads(label,v);sdk_steps+=1
                else:check(label+' no repeated SDK call','sdkVoices' not in v and 'sdkValid' not in v)
            check(label+' ranges complete',len(q['ranges'])==len(v['loadedByteChecks'])==len(statics))
            for requested,observed in zip(q['ranges'],v['loadedByteChecks']):check(label+' code '+requested['label'],observed['match'] and observed['actualHex']==requested['hex']==statics[requested['address']])
            if any(frame['request']['method']=='ui.open_project' for frame in frames[previous_cursor:row['rpc_cursor']]):names=full_names[:];previous=None
            before,after=v['before'],v['after'];state(label+' before',before,names)
            if previous is not None:compare(label+' state continuity',before['tracks'],previous['tracks'])
            wanted=copy.deepcopy(before['tracks']);action=q['action']
            if action=='remove':
                index=q['index'];check(label+' required populated preset target',index in (0,8) and names==full_names and bool(by_name[names[index]]['mainRef']['voice']['vocalModePreset']))
                removed={'index':index,'track':wanted.pop(index)};names.pop(index);positions.append(index);actions[action]+=1
            elif action=='undo':
                check(label+' undo source',removed is not None and len(names)==len(full_names)-1)
                index=removed['index'];track=copy.deepcopy(removed['track']);fresh=after['tracks'][index]['refs'][0]['uuid'];check(label+' fresh main UUID',fresh!=track['refs'][0]['uuid']);track['refs'][0]['uuid']=fresh;wanted.insert(index,track);names.insert(index,full_names[index]);actions[action]+=1
            elif action=='redo':
                check(label+' redo source',removed is not None and names==full_names);removed['track']=wanted.pop(removed['index']);names.pop(removed['index']);actions[action]+=1
            else:check(label+' read/finish only',action in ('read','finish'))
            if action=='finish':check(label+' active C finish',before['sessionActive'] and not after['sessionActive'])
            for j,t in enumerate(wanted):t['index']=j
            compare(label+' exact C action transition',after['tracks'],wanted);state(label+' after',after,names)
            previous=after;previous_cursor=row['rpc_cursor'];states.append((row['rpc_cursor'],names[:]));report['counts']['native_steps']+=1
        check('single GUI thread',len(threads)==1)
        for entry in r['official']:
            actual=retained(entry['path']);check('official artifact SHA '+entry['label'],sha(entry['path'])==entry['sha256'])
            begin,end=entry['rpc_begin'],entry['rpc_end'];active_names=next(names for cursor,names in reversed(states) if cursor<=begin);tracks=[by_name[name] for name in active_names]
            compare(entry['label']+' owner names',entry['track_names'],active_names)
            expected=[[voice(ref['voice'])[1] for ref in [t['mainRef']]+t['groups']] for t in tracks];compare(entry['label']+' saved projection',actual,expected)
            handles={}
            for fi in range(begin,end):
                row=frames[fi];q=row['request'];reply=json.loads(row['response'])['result'];params=q['params'];handle=params.get('handle');owner=handles.get(handle)
                if a.sdk_voice and q['method']=='sv_get_voice':
                    index=params.get('trackIndex');check(f'RPC{fi} legacy Track index',type(index) is int and 0<=index<len(tracks))
                    compare(f'RPC{fi} complete legacy canonical result',reply,legacy(tracks[index]));report['counts']['legacy_voice_reads']+=1;continue
                if q['method']=='bridge.free':check(f'RPC{fi} free retained owner',handle in handles);del handles[handle];continue
                check(f'RPC{fi} official getter routing',q['method']=='bridge.call');method=params['method'];args=params.get('args',[]);made=None;value=None
                if method=='getProject':check(f'RPC{fi} root arity',owner is None and args==[]);made=('Project',None)
                elif method=='getTrack':check(f'RPC{fi} Track owner/index',owner==('Project',None) and len(args)==1 and type(args[0]) is int and 1<=args[0]<=len(tracks));made=('Track',args[0]-1)
                elif method=='getGroupReference':check(f'RPC{fi} Ref owner/index',owner is not None and owner[0]=='Track' and len(args)==1 and type(args[0]) is int and 1<=args[0]<=len(expected[owner[1]]));made=('Ref',(owner[1],args[0]-1))
                else:
                    check(f'RPC{fi} getter arity0',args==[])
                    if method=='getNumTracks':check(f'RPC{fi} Project count owner',owner==('Project',None));value=len(tracks)
                    elif method in ('getName','getNumGroups'):check(f'RPC{fi} Track getter owner',owner is not None and owner[0]=='Track');value=tracks[owner[1]]['name'] if method=='getName' else len(expected[owner[1]])
                    elif method=='getVoice':check(f'RPC{fi} Ref getter owner',owner is not None and owner[0]=='Ref');value=expected[owner[1][0]][owner[1][1]];report['counts']['official_voices']+=1
                    else:check(f'RPC{fi} allowed method',False)
                if made:
                    new=reply.get('__handle__');check(f'RPC{fi} fresh handle',type(new) is int and new>0 and new not in handles);handles[new]=made
                else:compare(f'RPC{fi} independently derived {method}',reply,value)
            check(entry['label']+' all handles released',not handles)
        if a.require_retention:compare('required C history',actions,{'remove':2,'undo':4,'redo':2});compare('both preset-bearing removals',positions,[0,8]);check('nine complete official voice snapshots',len(r['official'])==9)
        else:compare('read-only actions',actions,{'remove':0,'undo':0,'redo':0})
        if a.sdk_voice:
            check('one complete public SDK baseline',sdk_steps==1 and report['counts']['sdk_reads']==106 and report['counts']['sdk_rejections']==12 and report['counts']['legacy_voice_reads']==11)
            check('six precise wire rejections',sum('error' in json.loads(row['response']) for row in frames)==6)
        check('final restored names/inactive',names==full_names and not previous['sessionActive'])
        check('exact host survives/module cleanup',r['host_after_cleanup']=={'alive':True,'exit_code':None} and not r.get('cleanup_failure') and not r.get('cleanup_unavailable') and not any('probe_track_removal_native' in path.casefold() for path in r['module_paths']))
        if a.require_retention:check('internal restoration',next(row for row in reversed(frames) if row['request']['method']=='ui.open_project')['request']['params']['path']==Path(r['fixture']['path']).as_posix())
        if a.checkpoint:
            cp=retained(a.checkpoint);check('saved IDA/readback',cp['status']=='saved_and_readback_passed' and cp['readback_count']==(2 if a.sdk_voice else 8) and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        baseline=batch/'before-v1';new_fields={} if a.sdk_voice else {'SV_REF_VOICE_INHERITED':'0x120','SV_REF_VOICE_PRESET':'0x128'}
        def tokens(text):
            text=without_comments(text)
            for name in new_fields:text=re.sub(r'^#define[ \t]+'+name+r'[ \t]+[^\r\n]*','',text,flags=re.M)
            return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S',text)
        for item in retained(baseline/'manifest.json'):
            relative=Path(item['path']);archived=baseline/relative
            check('preserved preexisting source '+item['path'],sha(archived)==item['sha256'])
            if not a.sdk_voice and relative.suffix in ('.dll','.a'):check('product build unchanged '+item['path'],sha(ROOT/relative)==item['sha256'])
            elif not a.sdk_voice and relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                check('product tokens unchanged '+item['path'],tokens(archived.read_text(encoding='utf-8'))==tokens((ROOT/relative).read_text(encoding='utf-8')))
        def macros(path):return {key:value.strip() for key,value in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M)}
        old,new=macros(baseline/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
        check('all previous layout macro values preserved',{key:new.get(key) for key in old}==old)
        check('only canonical metadata field additions',{key:new[key] for key in new.keys()-old.keys()}==new_fields)
        report['layout']={'before_macros':len(old),'after_macros':len(new),'added':new_fields}
        if a.sdk_voice:
            check('required product build evidence',a.build_proof is not None and a.built_sources is not None)
            proof=retained(a.build_proof);check('actual C/archive source identity',proof['status']=='passed' and len(proof['objects'])>=3 and all(item['equal'] and sha(item['archive'])==item['archive_sha256'] and sha(item['member'])==item['built_sha256'] for item in proof['objects']))
            for item in retained(a.built_sources/'manifest.json'):
                relative=Path(item['path']);archived=a.built_sources/relative;check('frozen build source '+item['path'],sha(archived)==item['sha256'])
                if relative.suffix in ('.dll','.a'):check('actual current build '+item['path'],sha(ROOT/relative)==item['sha256'])
                elif relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                    check('compiled product tokens '+item['path'],tokens(archived.read_text(encoding='utf-8'))==tokens((ROOT/relative).read_text(encoding='utf-8')))
        if a.sources:
            for item in retained(a.sources/'manifest.json'):check('final source '+item['path'],sha(a.sources/item['path'])==sha(ROOT/item['path'])==item['sha256'])
        report['conclusion']=('Sample42 Refs canonical scalar bits/preset/inherited match file; '
                              +('C Track0/8 deletion, undo, redo, final undo preserve stored metadata and visible voice.' if a.require_retention else 'Official sparse voice projection and read-only cleanup verified.'))
        if a.sdk_voice:report['conclusion']+=' Corrected public C106 reads/12 typed refusals and11 sparse legacy JSON reads/6 wire refusals independently pass.'
        report['status']='passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
