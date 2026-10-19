"""Independently replay raw DB setter/no-op/history evidence against the SVP.

Offline only. Does not import live controller or its projection/inheritance code.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/database-setters-v1'
KEYS=('name','language','phoneset','languageOverride','phonesetOverride','backendType','version')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--sources',type=Path);p.add_argument('--checkpoint',type=Path)
    p.add_argument('--restored-voices',type=Path)
    a=p.parse_args();out=a.out.resolve();assert not out.exists() and out.is_relative_to(BATCH)
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{'changed':0,'noops':0,'history':0,'rejected':0}}
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def check(label,value):report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def same(label,x,y):
        if x!=y:report['difference']={'label':label,'actual':x,'expected':y}
        check(label,x==y)
    def tokens(path):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\s]',without_comments(Path(path).read_text(encoding='utf-8')))
    def effective(track,r):
        local=track['refs'][r]['localDatabase'];result=dict(local)
        if r and not local['name']:
            result=dict(track['refs'][0]['localDatabase'])
            if local['languageOverride']:result.update(languageOverride=local['languageOverride'],phonesetOverride=local['phonesetOverride'])
            if local['version']!='-2':result['version']=local['version']
        if result['version']=='-2':result['version']='-1'
        return result
    def canonical(voice):
        floats=[struct.unpack('<I',struct.pack('<f',voice[key]))[0] if key in voice else 0x7fc00000
                for key in ('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')]
        floats.append(struct.unpack('<I',struct.pack('<f',voice.get('choirSeatingSeparation',0.7)))[0])
        return {'floatBits':floats,'singers':voice.get('choirNumStems',1),'inherited':voice.get('vocalModeInherited',True),'preset':voice.get('vocalModePreset','')}
    try:
        live=a.live.resolve();runner=load(live/'report.json');owner=load(runner['ownership']['path']);fixture=load(runner['fixture']['path'])
        check('completed native run',runner['status']=='passed' and not runner['pending_remote_completion'] and not runner.get('cleanup_failure'))
        check('executed controller identity',sha(live/'tool.py')==sha(ROOT/'tools/probe_database_setters.py'))
        check('exact detached ownership',owner['status']=='deployed_and_open_readback_passed' and owner['after']==runner['identity'] and owner['new_pid']==runner['pid'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and sha(runner['ownership']['path'])==runner['ownership']['sha256'])
        check('source and test copy untouched',sha(runner['fixture']['path'])==sha(owner['fixture']['source'])==owner['fixture']['sha256']==runner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',Path(runner['identity']['path']).with_name('dwmapi.dll')):check('deployment '+str(path),sha(path)==owner['installed_after_sha256'])
        baseline=copy.deepcopy(runner['baseline']);library={group['uuid']:group for group in fixture['library']}
        same('all file Tracks',len(baseline),len(fixture['tracks']))
        for t,(got,saved) in enumerate(zip(baseline,fixture['tracks'])):
            same(f't{t} identity',[got['name'],got['index']],[saved['name'],t]);refs=[saved['mainRef']]+saved['groups'];same(f't{t} all Refs',len(got['refs']),len(refs))
            for r,(actual,file_ref) in enumerate(zip(got['refs'],refs)):
                same(f't{t}/r{r} local seven fields',actual['localDatabase'],file_ref['database']);same(f't{t}/r{r} resolved seven fields',actual['database'],effective(got,r))
                same(f't{t}/r{r} acoustic scalar bits/metadata',actual['voiceState'],canonical(file_ref['voice']))
                group=saved['mainGroup'] if not r else library[file_ref['groupID']]
                same(f't{t}/r{r} time/pitch/name',[actual['offset'],actual['pitchOffset'],actual['name']],[file_ref.get('blickOffset',0),file_ref.get('pitchOffset',0),group['name']])
                check(f't{t}/r{r} UUID',bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',actual['uuid'])) if not r else actual['uuid']==group['uuid'])
                same(f't{t}/r{r} note count',len(actual['notes']),len(group['notes']))
                for n,(note,source) in enumerate(zip(actual['notes'],group['notes'])):
                    wanted={key:source.get(key,default) for key,default in [('pitch',None),('onset',None),('duration',None),('lyrics',''),('phonemes',''),('detune',0)]}
                    wanted['language']=source.get('attributes',{}).get('languageOverride','');same(f't{t}/r{r}/n{n} seven fields',note,wanted)
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('unpacked image SHA',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        contracts={}
        for entry in runner['static_evidence']:
            evidence=load(entry['path']);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
            check('retained static '+evidence['label'],sha(entry['path'])==entry['sha256'] and raw[start-0x140000000:end-0x140000000]==bytes.fromhex(evidence['bytes_hex']))
            check('unique static '+evidence['label'],evidence['label'] not in contracts)
            contracts[evidence['label']]={'label':evidence['label'],'address':start,'hex':evidence['bytes_hex']}
        same('eleven complete contracts',len(contracts),11)
        current=copy.deepcopy(baseline);undo=[];redo=[];gui=set()
        for index,row in enumerate(runner['steps']):
            q,value=load(row['request']),load(row['output']);label=f'{index}/{row["label"]}';action=q['action']
            check(label+' raw hashes',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' native worker/GUI/terminal',row['driver_exit']==0 and row['driver_stdout'].endswith('unload terminal 1\n') and value['pid']==runner['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0)
            gui.add(value['guiBefore']);same(label+' exact fixture',str(Path(q['expectedPath']).resolve()),str(Path(runner['fixture']['path']).resolve()))
            for side in ('before','after'):same(label+' '+side+' fixture',str(Path(value[side]['path']).resolve()),str(Path(runner['fixture']['path']).resolve()))
            same(label+' complete before',value['before']['tracks'],current)
            check(label+' complete range count',len(q['ranges'])==len(value['loadedByteChecks'])==11)
            same(label+' exact loaded contracts',sorted(q['ranges'],key=lambda x:x['label']),sorted(contracts.values(),key=lambda x:x['label']))
            for asked,actual in zip(q['ranges'],value['loadedByteChecks']):check(label+' loaded '+asked['label'],actual['match'] and actual['actualHex']==asked['hex'])
            expected=copy.deepcopy(current);status=0
            if action=='database':
                write=q['databaseWrite'];t,r=write['track'],write['ref'];kind=write['target'];record=value['databaseWrite']
                null_object=kind in ('null-ref','null-track');malformed=not write['fields'][0] or 'unterminatedField' in write or 'invalidUtf8Field' in write
                status=-2 if null_object or write.get('nullDescriptor') else -3 if malformed or kind.startswith('wrong-') else 0
                supplied=[]
                for i,text in enumerate(write['fields']):
                    capacity=64 if i==0 else 32;encoded=text.encode('utf-8');check(label+' caller fits '+str(i),len(encoded)<capacity)
                    encoded=encoded+b'\0'*(capacity-len(encoded))
                    if write.get('unterminatedField')==i:encoded=b'x'*capacity
                    if write.get('invalidUtf8Field')==i:encoded=b'\xff\0'+encoded[2:]
                    supplied.append(encoded)
                same(label+' raw caller input',record['callerBeforeHex'],b''.join(supplied).hex());same(label+' caller cleared',record['callerAfterHex'],'dd'*256)
                if status:
                    same(label+' refusal entire snapshot',value['after'],value['before']);report['counts']['rejected']+=1
                else:
                    check(label+' API target',kind in ('track','ref') and (kind!='track' or r==0))
                    expected[t]['refs'][r]['localDatabase']=dict(zip(KEYS,write['fields']))
                    for j,ref in enumerate(expected[t]['refs']):ref['database']=effective(expected[t],j)
                    if expected!=current:
                        undo.append(copy.deepcopy(current));redo=[];report['counts']['changed']+=1
                        same(label+' history increment',value['after']['history']['cursor'],value['before']['history']['cursor']+1)
                    else:
                        same(label+' no-op native history',{k:v for k,v in value['after']['history'].items() if k!='windowTitle'},
                             {k:v for k,v in value['before']['history'].items() if k!='windowTitle'});report['counts']['noops']+=1
                    same(label+' explicit retention',record['activeAfterCall'],q['explicit']);same(label+' captured retention',value['after']['sessionActive'],q['explicit'])
                same(label+' SDK read status',record['readStatus'],0);same(label+' actual C effective read',record['afterSdk'],expected[t]['refs'][r]['database'])
            elif action in ('undo','redo'):
                source,dest=(undo,redo) if action=='undo' else (redo,undo);check(label+' known history state',bool(source))
                dest.append(copy.deepcopy(current));expected=source.pop();report['counts']['history']+=1
                same(label+' native cursor',value['after']['history']['cursor'],value['before']['history']['cursor']+(-1 if action=='undo' else 1))
                check(label+' inactive',not value['after']['sessionActive'])
            else:check(label+' only initial lifecycle',index==0 and action in ('read','finish'))
            same(label+' actual status',value['status'],status);same(label+' complete after',value['after']['tracks'],expected)
            same(label+' dirty token',value['after']['history']['stampMismatch'],expected!=baseline);current=expected
        same('required complete matrix',report['counts'],{'changed':4,'noops':8,'history':12,'rejected':20});same('restored all captured fields',current,baseline);check('single GUI',len(gui)==1)
        same('controller counts independently reproduced',runner['counts'],report['counts']);same('all45 native steps',len(runner['steps']),45)
        for i,row in enumerate(runner['calls']):
            frame=json.loads(row['response']);q=row['request'];check(f'RPC{i} allowed envelope',row['http_status']==200 and q['id']==frame['id'] and 'error' not in frame and not row.get('failure') and q['method'] in ('sv_get_project_info','session.status'))
        check('final inactive RPC',json.loads(runner['calls'][-1]['response'])['result']['active'] is False)
        check('survival/unload',runner['host_after']=={'alive':True,'exit_code':None} and not any('probe_track_removal_native' in path.lower() for path in runner['module_paths']))
        build=load(runner['helper_build']['path']);check('helper build identity',build['status']=='passed' and sha(runner['helper_build']['path'])==runner['helper_build']['sha256'])
        for row in build['sources']+build['outputs']:check('helper frozen '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        for row in load(BATCH/'build-inputs-v1/manifest.json'):
            frozen=BATCH/'build-inputs-v1'/row['path'];check('frozen build input '+row['path'],sha(frozen)==row['sha256'])
            path=ROOT/row['path']
            if Path(row['path']).parts[0] in ('sdk','adapter') and path.suffix in ('.c','.cpp','.h'):check('current compiled tokens '+row['path'],tokens(path)==tokens(frozen))
        proof=load(BATCH/'build-equivalence-v1/report.json');check('archive equivalence',proof['status']=='passed' and len(proof['objects'])==5)
        for row in proof['objects']:check('compiled archive '+row['source'],row['equal'] and sha(row['archive'])==row['archive_sha256'] and sha(row['built'])==sha(row['member'])==row['built_sha256']==row['archive_member_sha256'])
        before=BATCH/'implementation-before-v1';check('public declarations unchanged',tokens(before/'sdk/include/sv_sdk.h')==tokens(ROOT/'sdk/include/sv_sdk.h'))
        def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M))
        old,new=macros(before/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
        check('373 prior layout values retained plus local descriptor offset',len(old)==373 and len(new)==374 and all(new.get(k)==v for k,v in old.items()) and new['SV_REF_FIELD_DATABASE'].strip()=='0x80')
        import pefile
        for relative in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
            def identity(path):
                with pefile.PE(str(path)) as pe:return sorted((s.name or b'',s.ordinal,s.forwarder or b'') for s in pe.DIRECTORY_ENTRY_EXPORT.symbols),sorted(entry.dll for entry in pe.DIRECTORY_ENTRY_IMPORT)
            check('public exports/import dependencies retained '+relative,identity(before/relative)==identity(ROOT/relative))
        if a.restored_voices:
            final=a.restored_voices.resolve();reader=load(final/'report.json')
            check('final canonical reader completed',reader['status']=='passed' and not reader.get('cleanup_failure') and not reader.get('cleanup_unavailable') and not reader['sdk_voice'])
            check('same final owned process/helper/fixture',reader['pid']==runner['pid'] and reader['identity']==runner['identity'] and reader['ownership']==runner['ownership'] and reader['helper_build']==runner['helper_build'] and reader['fixture']==runner['fixture'])
            check('executed final reader source',sha(final/'tool.py')==sha(ROOT/'tools/probe_voice_state.py'))
            same('final three native reads/lifecycle',len(reader['steps']),3);same('final five read contracts',len(reader['static_evidence']),5)
            expected_tracks=copy.deepcopy(baseline)
            for track in expected_tracks:
                track.pop('mixer')
                for ref in track['refs']:ref.pop('database');ref.pop('localDatabase')
            final_contracts={}
            for entry in reader['static_evidence']:
                evidence=load(entry['path']);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
                check('final static '+evidence['label'],sha(entry['path'])==entry['sha256'] and raw[start-0x140000000:end-0x140000000]==bytes.fromhex(evidence['bytes_hex']))
                final_contracts[evidence['label']]={'label':evidence['label'],'address':start,'hex':evidence['bytes_hex']}
            for i,row in enumerate(reader['steps']):
                q,value=load(row['request']),load(row['output']);label=f'final native{i}'
                check(label+' provenance/terminal',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'] and row['driver_exit']==0 and row['driver_stdout'].endswith('unload terminal 1\n'))
                check(label+' read-only exact GUI',q['action'] in ('read','finish') and value['pid']==runner['pid'] and value['guiBefore']==value['guiAfter'] in gui and value['worker']!=value['guiBefore'] and value['snapshotValid'] and value['status']==value['setupStatus']==value['cleanupStatus']==0)
                same(label+' before all content',value['before']['tracks'],expected_tracks);same(label+' after all content',value['after']['tracks'],expected_tracks)
                check(label+' whole loaded count',len(q['ranges'])==len(value['loadedByteChecks'])==5)
                same(label+' contracts',sorted(q['ranges'],key=lambda x:x['label']),sorted(final_contracts.values(),key=lambda x:x['label']))
                for asked,actual in zip(q['ranges'],value['loadedByteChecks']):check(label+' loaded '+asked['label'],actual['match'] and actual['actualHex']==asked['hex'])
            check('final inactive raw',value['after']['sessionActive'] is False)
            expected_voices=[]
            for t,saved in enumerate(fixture['tracks']):
                voices=[]
                for r,file_ref in enumerate([saved['mainRef']]+saved['groups']):
                    voice=baseline[t]['refs'][r]['voiceState'];item={'vocalModeParams':file_ref['voice'].get('vocalModeParams',{}),'singers':voice['singers'],
                        'spacing':struct.unpack('<f',struct.pack('<I',voice['floatBits'][6]))[0]}
                    for key,bits in zip(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength'),voice['floatBits']):
                        if bits&0x7f800000!=0x7f800000 or bits&0x7fffff==0:item[key]=struct.unpack('<f',struct.pack('<I',bits))[0]
                    voices.append(item)
                expected_voices.append(voices)
            same('final one full official collection',len(reader['official']),1);entry=reader['official'][0]
            check('retained final voice JSON',sha(entry['path'])==entry['sha256']);same('all42 final voice/mode dictionaries',load(entry['path']),expected_voices)
            handles={};seen=[]
            for i,row in enumerate(reader['calls']):
                q=row['request'];frame=json.loads(row['response']);params=q['params'];reply=frame['result']
                check(f'finalRPC{i} envelope',row['http_status']==200 and q['id']==frame['id'] and 'error' not in frame and not row.get('failure'))
                if q['method']=='bridge.free':check(f'finalRPC{i} release',params['handle'] in handles);del handles[params['handle']];continue
                if q['method']!='bridge.call':check(f'finalRPC{i} read method',q['method'] in ('sv_get_project_info','session.status'));continue
                method=params['method'];parent=handles.get(params.get('handle'));argv=params['args'];created=None
                if method=='getProject':check(f'finalRPC{i} root',parent is None and not argv);created=('Project',None)
                elif method=='getTrack':check(f'finalRPC{i} Track',parent==('Project',None) and len(argv)==1 and 1<=argv[0]<=len(baseline));created=('Track',argv[0]-1)
                elif method=='getGroupReference':check(f'finalRPC{i} Ref',parent is not None and parent[0]=='Track' and len(argv)==1 and 1<=argv[0]<=len(baseline[parent[1]]['refs']));created=('Ref',(parent[1],argv[0]-1))
                elif method=='getVoice':
                    check(f'finalRPC{i} Voice',parent is not None and parent[0]=='Ref' and not argv);t,r=parent[1];same(f'finalRPC{i} full voice',reply,expected_voices[t][r]);seen.append((t,r))
                elif method=='getNumTracks':check(f'finalRPC{i} count owner',parent==('Project',None));same(f'finalRPC{i} count',reply,len(baseline))
                elif method in ('getName','getNumGroups'):
                    check(f'finalRPC{i} Track getter owner',parent is not None and parent[0]=='Track');same(f'finalRPC{i} Track getter',reply,baseline[parent[1]]['name'] if method=='getName' else len(baseline[parent[1]]['refs']))
                else:check(f'finalRPC{i} allowed getter',False)
                if created:check(f'finalRPC{i} fresh token',type(reply['__handle__']) is int and reply['__handle__'] not in handles);handles[reply['__handle__']]=created
            same('final42 owner routes',seen,[(t,r) for t,voices in enumerate(expected_voices) for r in range(len(voices))]);check('final released handles',not handles)
            check('final survival/unloaded',reader['host_after_cleanup']=={'alive':True,'exit_code':None} and not any('probe_track_removal_native' in path.lower() for path in reader['module_paths']))
            report['counts']['final_official_voices']=len(seen)
        if a.checkpoint:
            cp=load(a.checkpoint);check('saved implementation notes',cp['status']=='saved_and_readback_passed' and cp['readback_count']==3 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if a.sources:
            for row in load(a.sources/'manifest.json'):check('final '+row['path'],sha(a.sources/row['path'])==sha(ROOT/row['path'])==row['sha256'])
        report['status']='passed_sample_database_setters'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
